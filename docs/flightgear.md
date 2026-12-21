# FlightGear / JSBSim adapter (experimental)

> **Status**: the text codec and wrapper are implemented and unit-tested, but
> **not validated against a live FlightGear process** in this repository (FG is
> not installed on the development machine). Treat the XML files and property
> names below as an integration starting point, not a turn-key setup.

## 1. What exists

`src/carrier_sim/flight/flightgear.py` provides:

- `FGState` / `FGControls` dataclasses with unit conversions
  (`altitude_m`, `airspeed_mps`, `sink_rate_mps`);
- `parse_state_line()` / `format_state_line()` for the 11-field state line;
- `parse_control_line()` / `format_control_line()` for the 6-field control line;
- `FlightGearModel`, an experimental `FlightModel`-shaped wrapper: ingest an
  `FGState` via `update_state()`, receive commands (mode/clearance only, no
  dynamics), and `snapshot()` the last state in the internal schema.

Not included: a UDP reader/writer loop, FlightGear launch management, autopilot
or ACLS feedback, carrier scenery, arresting-wire physics.

## 2. Data path

```text
FlightGear (JSBSim)  --generic out-->  UDP :5500  -->  your reader
      ▲                                                   │
      │                                                   ▼
      └──────── UDP :5501 <-- your writer <-- FlightGearModel.snapshot()
```

Both directions are newline-separated ASCII, one line per sample.

## 3. State line (FG → framework), 11 fields

| # | Field | Unit | Suggested FG property |
|---|---|---|---|
| 0 | altitude_ft | ft | `/position/altitude-ft` |
| 1 | latitude_deg | deg | `/position/latitude-deg` |
| 2 | longitude_deg | deg | `/position/longitude-deg` |
| 3 | airspeed_kt | kt | `/velocities/airspeed-kt` |
| 4 | vertical_speed_fpm | ft/min | `/velocities/vertical-speed-fps` × 60 |
| 5 | heading_deg | deg | `/orientation/heading-deg` |
| 6 | pitch_deg | deg | `/orientation/pitch-deg` |
| 7 | roll_deg | deg | `/orientation/roll-deg` |
| 8 | gear_down | 0/1 | `/controls/gear/gear-down` |
| 9 | flaps_deg | deg | `/controls/flight/flaps` × 30 |
| 10 | throttle | 0..1 | `/controls/engines/engine/throttle` |

`FGState.sink_rate_mps = -vertical_speed_fpm * 0.00508` (positive = descending).

## 4. Control line (framework → FG), 6 fields

| # | Field | Range | Suggested FG property |
|---|---|---|---|
| 0 | throttle | 0..1 | `/controls/engines/engine/throttle` |
| 1 | elevator | -1..1 | `/controls/flight/elevator` |
| 2 | aileron | -1..1 | `/controls/flight/aileron` |
| 3 | rudder | -1..1 | `/controls/flight/rudder` |
| 4 | gear_down | 0/1 | `/controls/gear/gear-down` |
| 5 | flaps_deg | deg | `/controls/flight/flaps` × 1/30 |

`format_control_line()` returns ASCII with a trailing `\n`.

## 5. Protocol XML

Two files are provided in `flightgear/`:

- [`carrier_state.xml`](../flightgear/carrier_state.xml) — `<output>` section;
- [`carrier_controls.xml`](../flightgear/carrier_controls.xml) — `<input>` section.

Copy them to `$FG_ROOT/Protocol/` (Windows: `C:\Program Files\FlightGear\data\Protocol\`,
depending on your install) and launch FlightGear:

```text
fgfs --aircraft=c172p --airport=KSFO ^
  --generic=socket,out,10,127.0.0.1,5500,udp,carrier_state ^
  --generic=socket,in,10,127.0.0.1,5501,udp,carrier_controls
```

Caveats to verify on your FG version:

- `<factor>60</factor>` converts fps to fpm for the state line;
- gear-down may print `true/false` instead of `1/0` — either change the chunk to
  an int/boolean form that prints 0/1 or extend `parse_state_line()`;
- the flaps factor direction on the input side may differ; adjust to your
  aircraft's normalized flap property;
- property names vary by aircraft/FG generation (engine array indexing is a
  common difference).

These files use `<factor>` per the FG generic-protocol documentation; run a
quick `nc`/PowerShell UDP listener first to confirm the actual line shape.

## 6. Minimal wiring example

`FlightGearModel` deliberately does not open sockets, so the caller controls
timing and control law. A minimal loop:

```python
import socket

from carrier_sim.config import SimConfig
from carrier_sim.flight.flightgear import (
    FGControls,
    FlightGearModel,
    format_control_line,
    parse_state_line,
)

cfg = SimConfig(carrier_lat_deg=37.62, carrier_lon_deg=-122.38)
model = FlightGearModel(cfg)

rx = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
rx.bind(("127.0.0.1", 5500))
rx.settimeout(0.5)
tx = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

while True:
    try:
        data, _ = rx.recvfrom(2048)
    except socket.timeout:
        continue
    try:
        model.update_state(parse_state_line(data.decode("ascii").strip()))
    except ValueError:
        continue

    report = model.snapshot()
    # Placeholder mapping: this is an interface demo, not a landing controller.
    controls = FGControls(
        throttle=report.throttle,
        elevator=0.0,
        aileron=0.0,
        rudder=0.0,
        gear_down=report.gear_down,
        flaps_deg=report.flaps_deg,
    )
    tx.sendto(format_control_line(controls), ("127.0.0.1", 5501))
```

For a real closed loop you would drive elevator/throttle from an autopilot or
ACLS and feed the resulting state back through the same objects.

## 7. Coordinate mapping

`FlightGearModel._local_offset()` uses an equirectangular approximation:

- `x` = east metres from `carrier_lat_deg/carrier_lon_deg`,
- `y` = north metres.

The carrier is at the origin of the simulation frame. Set the carrier reference
in `SimConfig` (defaults `0, 0`) to the aircraft's spawn location, or spawn the
aircraft at that reference. All carrier geometry (deck 200 m, 3.5° glideslope,
touchdown zone) is unchanged.

## 8. Validation checklist

1. Start FG with the two `--generic` options; confirm lines on `:5500`.
2. Check field count, units, sign of vertical speed, gear token, flaps scale.
3. Spawn on a runway first; verify `FlightGearModel.snapshot()` produces
   plausible `x/y/altitude/airspeed/sink_rate`.
4. Only then attempt an approach geometry; expect to tune or replace the
   placeholder control mapping.

## 9. Honest limits

- No 6-DOF model lives in this repository; FlightGear/JSBSim provides it.
- No carrier scenery, moving deck, burble or arresting-wire dynamics.
- No live FG validation has been performed here; the XML/property mapping is
  the most likely place to need adjustment.
- This path does not make the demo "operational" or a reproduction of real
  US Navy procedures.
