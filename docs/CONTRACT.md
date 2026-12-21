# Implementation contract (authoritative)

This document is the single source of truth for the parallel implementation
agents. Shared files are already written and are **read-only**:

- `src/carrier_sim/messages.py` — internal message model + validated conversions
- `src/carrier_sim/config.py` — `SimConfig`, `NM`
- `scenarios/*.json` — scenario files (read-only)
- `pyproject.toml`, `.gitignore`, `Makefile`, this file

Do **not** edit those files. If something looks inconsistent, implement to this
contract and mention it in your final report.

## Environment

- Project root: `D:\ClaudeWorkspace\carrier-stanag-sim`
- Interpreter: `D:\ClaudeWorkspace\carrier-stanag-sim\.venv\Scripts\python.exe`
- Runtime dependencies: standard library only. Dev deps: pytest, pytest-cov.
- Python >= 3.10 syntax (no `typing.Self`, no `enum.StrEnum`).
- Run scoped tests like:

```powershell
& 'D:\ClaudeWorkspace\carrier-stanag-sim\.venv\Scripts\python.exe' -m pytest 'D:\ClaudeWorkspace\carrier-stanag-sim\tests\test_stanag.py' -q -p no:cacheprovider
```

- `make` is **not installed** on this machine; do not use it.
- Do not install packages.
- Do not create files outside your ownership. No README/docs changes in the
  implementation phase.

## Layering (imports only point downwards)

```
messages, config
      ↓
stanag/{constants,messages,codec,adapter}
      ↓
flight/{model,carrier,dry_run,flightgear}
      ↓
bridge, transport, scenario, demo
      ↓
vsm, cucs, cli, __main__
```

`stanag` must not import `flight`/`bridge`. `flight` must not import `stanag`.

## Wire protocol (STANAG-inspired minimal subset)

Envelope (JSON object, compact UTF-8, max 60 000 bytes):

```json
{
  "header": {
    "version": "0.1",
    "cucs_id": 1,
    "vsm_id": 1,
    "vehicle_id": 101,
    "message_id": 200,
    "sequence": 7,
    "timestamp": 1765000000.25
  },
  "payload": { }
}
```

Message IDs (`IntEnum`): `MISSION_COMMAND = 200`, `COMMAND_ACK = 201`,
`VEHICLE_STATE = 300`.

Payloads use exactly the helpers in `messages.py`:
- command: `command_to_dict` / `command_from_dict`
- ack: `ack_to_dict` / `ack_from_dict`
- state: `state_to_dict` / `state_from_dict`

The subset is deliberately simplified; docs must say so. Do not claim full
STANAG 4586 conformance.

---

# Agent A — `stanag` layer

Owns:
- `src/carrier_sim/stanag/__init__.py`
- `src/carrier_sim/stanag/constants.py`
- `src/carrier_sim/stanag/messages.py`
- `src/carrier_sim/stanag/codec.py`
- `src/carrier_sim/stanag/adapter.py`
- `tests/test_stanag.py`

## constants.py

```python
PROTOCOL_VERSION = "0.1"
DEFAULT_CUCS_ID = 1
DEFAULT_VSM_ID = 1
DEFAULT_VEHICLE_ID = 101
MAX_DATAGRAM_BYTES = 60_000

class MessageId(IntEnum):
    MISSION_COMMAND = 200
    COMMAND_ACK = 201
    VEHICLE_STATE = 300
```

## messages.py (STANAG envelope; do not confuse with internal messages.py)

```python
@dataclass(frozen=True)
class StanagHeader:
    cucs_id: int
    vsm_id: int
    vehicle_id: int
    message_id: int
    sequence: int
    timestamp: float
    version: str = PROTOCOL_VERSION

@dataclass(frozen=True)
class StanagMessage:
    header: StanagHeader
    payload: Mapping[str, Any]
```

Provide `to_dict()`/`from_dict()` on both **with strict validation**
(ids 0..65535, sequence >= 0, timestamp >= 0 and finite, version str,
message_id int, payload object). Raise `MessageError` on violation.

## codec.py

```python
class ProtocolError(MessageError): ...

def encode(message: StanagMessage) -> bytes
def decode(data: bytes) -> StanagMessage
```

- `encode`: `json.dumps(..., ensure_ascii=False, separators=(",", ":"), sort_keys=False)`
  encoded UTF-8; raise `ProtocolError` if result exceeds `MAX_DATAGRAM_BYTES`.
- `decode`: reject non-bytes-likes, invalid UTF-8, invalid JSON, non-object
  root, missing/invalid header fields, unknown `message_id`. All errors are
  `ProtocolError` with a useful message.
- Round-trip must preserve header and payload.

## adapter.py

```python
class AdapterError(MessageError): ...

class StanagAdapter:
    def __init__(
        self,
        cucs_id: int = DEFAULT_CUCS_ID,
        vsm_id: int = DEFAULT_VSM_ID,
        vehicle_id: int = DEFAULT_VEHICLE_ID,
    ) -> None: ...

    def make_command(self, command: Command, sequence: int,
                     timestamp: float | None = None) -> StanagMessage
    def parse_command(self, message: StanagMessage) -> Command
    def make_ack(self, ack: CommandAck, sequence: int,
                 timestamp: float | None = None) -> StanagMessage
    def parse_ack(self, message: StanagMessage) -> CommandAck
    def make_state(self, report: StateReport, sequence: int,
                   timestamp: float | None = None) -> StanagMessage
    def parse_state(self, message: StanagMessage) -> StateReport
```

`timestamp=None` means `time.time()`. Each `make_*` sets the correct
`message_id`; each `parse_*` rejects a wrong `message_id` with `AdapterError`.

Semantic command validation in `make_command` **and** `parse_command`
(shared helper), raising `AdapterError`:

| command | params |
|---|---|
| TAKEOFF, APPROACH, REQUEST_LANDING, GO_AROUND | must be empty |
| SET_SPEED | `airspeed` number in [30, 200]; no other keys |
| SET_HEADING | `heading_deg` number in [0, 360]; no other keys |
| SET_ALTITUDE | `altitude` number in [0, 5000]; no other keys |
| NAV_TO | `x`,`y` numbers in [-200000, 200000]; no other keys |
| RESET | `initial` string in `INITIAL_STATES`; no other keys |

Unknown command names are rejected by `command_from_dict`. Preserve
`sequence`/`issued_at` through command round-trips; `make_command` uses the
provided sequence for the envelope and sets `issued_at=timestamp`.

`parse_state` must round-trip `state_to_dict` output including events.

## tests/test_stanag.py

At least:
- header/message round-trip; bad id/sequence/version raise
- encode/decode UTF-8 round-trip; invalid JSON/bytes/unknown message id raise
- oversized encode raises
- command → envelope → command for every command type + params
- wrong message_id rejected in each `parse_*`
- each semantic validation failure raises `AdapterError`
- ack and state round-trip including events/deck/clearance enums
- `MAX_DATAGRAM_BYTES` constant used

Aim for thorough coverage of this layer. `carrier_sim` is importable because
`pyproject.toml` sets `pythonpath = ["src"]`.

---

# Agent B — `flight` layer

Owns:
- `src/carrier_sim/flight/__init__.py`
- `src/carrier_sim/flight/model.py`
- `src/carrier_sim/flight/carrier.py`
- `src/carrier_sim/flight/dry_run.py`
- `src/carrier_sim/flight/flightgear.py`
- `tests/test_flight.py`
- `tests/test_carrier.py`

## model.py

```python
class FlightModel(Protocol):
    def reset(self, initial: str = "final") -> None: ...
    def apply_command(self, command: Command) -> CommandAck: ...
    def step(self, dt: float) -> None: ...
    def snapshot(self) -> StateReport: ...
```

`INITIAL_STATES = {"deck", "final", "airborne"}`. Unknown initial → `ValueError`.
`snapshot()` returns the current state **and drains** accumulated events.

## carrier.py

```python
class CarrierOps:
    def __init__(self, config: SimConfig) -> None: ...
    deck_state: DeckState          # property
    clearance: Clearance           # property
    def reset(self) -> None: ...   # CLEAR / NONE
    def set_busy(self) -> None
    def set_clear(self) -> None
    def clear_clearance(self) -> None
    def evaluate_request(
        self, *, range_m: float, lateral_m: float,
        heading_deg: float,
    ) -> tuple[Clearance, str]:
        """Return (GRANTED, "cleared") or (DENIED, reason) and update state.
        Conditions: range <= clearance_max_range_nm*NM, |lateral_m| <=
        clearance_max_offset, heading error to 90 deg <= clearance_max_lateral_deg,
        deck CLEAR. Heading error is the wrapped absolute difference."""
```

Deck state/clearance are stored via these methods; the flight model reads them
when building `StateReport`.

## dry_run.py — `DryRunFlightModel(config: SimConfig)`

Implements `FlightModel`. SI units. Carrier-local frame from `messages.py`.
Public attributes: `config`, `sim_time`.

### reset(initial)

Sets `sim_time=0.0`, clears pending events, appends one `RESET` event
(sim_time 0.0), carrier reset to CLEAR/NONE.

- `"deck"`: mode GROUND, x=-80, y=0, altitude=deck_altitude, airspeed=0,
  ground_speed=0, heading=90, flight_path=0, throttle=0, gear down, flaps 0.
- `"final"`: mode APPROACH, x=-3*NM, y=0,
  altitude = deck_altitude + tan(radians(glideslope_deg))*(touchdown_aim_x - x),
  airspeed=approach_airspeed, ground_speed=airspeed-wind_over_deck,
  flight_path=-glideslope_deg, heading=90, throttle=0.45, gear down, flaps 30.
- `"airborne"`: mode CRUISE, x=-8*NM, y=0, altitude=600, airspeed=80,
  ground_speed=68, heading=90, flight_path=0, throttle=0.6, gear up, flaps 0.

### apply_command(command) → CommandAck

Return `CommandAck(sequence=command.sequence, command=command.type,
accepted=..., reason=...)`. Rejections must have a non-empty `reason`.
`RESET` is always accepted and calls `reset(params["initial"])`.
`CRASH` mode rejects everything except RESET.

- `TAKEOFF`: GROUND only → mode TAKEOFF, throttle 1, event `CATAPULT_LAUNCH`
  (detail `"catapult"`). Otherwise accepted=False.
- `SET_SPEED` (`params["airspeed"]`): airborne modes only (not GROUND/ROLLOUT)
  → updates commanded airspeed. On deck rejected.
- `SET_HEADING` (`heading_deg`): airborne only → commanded heading, clears nav.
- `SET_ALTITUDE` (`altitude`): airborne only → commanded altitude.
- `NAV_TO` (`x`,`y`): airborne only → store nav target.
- `APPROACH`: airborne only → mode APPROACH unless already LANDING; gear down,
  flaps 30, commanded speed = approach_airspeed.
- `REQUEST_LANDING`: GROUND/ROLLOUT → accepted=False (`"aircraft on deck"`).
  Airborne:
  - if already GRANTED → accepted=True, reason `"already cleared"`, no new event.
  - else call `CarrierOps.evaluate_request(range_m=hypot(x,y),
    lateral_m=y, heading_deg=heading)`. On GRANTED: mode LANDING, event
    `CLEARANCE_GRANTED`. On DENIED: event `CLEARANCE_DENIED` (detail=reason).
    Always accepted=True (the request itself was processed).
- `GO_AROUND`: airborne only → mode GO_AROUND, clearance NONE, deck CLEAR,
  event `GO_AROUND_INITIATED`, commanded speed 75, target climb angle +5 deg.
  Rejected on deck.

Ignored commands on ROLLOUT (other than RESET) are rejected.

### step(dt)

Advance `sim_time += dt` and integrate. Suggested simplified dynamics
(free to tune, but the observable acceptance criteria below must hold):

- airborne: `ground_speed = max(0, airspeed - wind_over_deck)`;
  `vx = gs*cos(gamma)*sin(heading)`, `vy = gs*cos(gamma)*cos(heading)`
  (heading degrees, 90 = +x); `dz = gs*sin(gamma)`.
- first-order tracking: airspeed → target (time constant ~4 s),
  gamma → gamma_cmd (~1 s), heading → psi_cmd (~1.5 s, wrap ±180).
- `sink_rate = -gs*sin(gamma)` (positive = descending).
- APPROACH/LANDING guidance:
  - `alt_des = deck_alt + tan(glideslope)*(touchdown_aim_x - x)` (floor at
    deck_alt),
  - `vs_cmd = -gs*tan(glideslope) + 0.05*(alt_des - altitude)`, clamped to
    `[-max_descent_rate, +2]`,
  - `gamma_cmd = degrees(asin(clamp(vs_cmd/max(gs,1), -0.35, 0.35)))`,
  - `psi_cmd = clamp(90 + 0.1*y, 70, 110)`,
  - commanded speed = approach_airspeed (SET_SPEED overrides until next
    APPROACH).
- CLIMB/GO_AROUND: commanded speed 75, gamma_cmd +8 (CLIMB) / +5 (GO_AROUND).
  When altitude >= pattern_altitude → mode CRUISE.
- CRUISE: altitude hold via `gamma_cmd = clamp(0.02*(target_alt - altitude),
  -3, 3)` (target_alt defaults to pattern_altitude); NAV_TO steers heading to
  the target point.
- TAKEOFF (on deck): accelerate 25 m/s² up to `catapult_end_speed`, x advances
  with speed; at `x >= deck_x_max` become airborne: mode CLIMB, altitude =
  deck_alt, gamma target +8, gear retracts when altitude > 60, deck CLEAR.
- ROLLOUT (on deck): decelerate at `rollout_decel`, x += speed*dt; at
  speed <= 0.5 → GROUND, event `ROLLOUT_COMPLETE`, clearance NONE, deck CLEAR.
- Touchdown check each airborne step when `altitude <= deck_alt + 1e-6`:
  - if `deck_x_min <= x <= deck_x_max` and `|y| <= deck_half_width`:
    - clearance != GRANTED → `BOLTER` (detail `"no clearance"`), mode
      GO_AROUND, gamma +5, speed 75, deck CLEAR.
    - sink_rate > crash_sink → `CRASH` event, mode CRASH.
    - sink_rate <= max_touchdown_sink and `|y| <= lineup_half_width` and
      `touchdown_zone[0] <= x <= touchdown_zone[1]` → arrest: altitude =
      deck_alt, mode ROLLOUT, event `TOUCHDOWN_ARRESTED` (detail = nearest
      arresting wire as `"wire-2"`, 1-based), deck BUSY, clearance NONE.
    - otherwise → `BOLTER` (detail `"missed wires"`), mode GO_AROUND.
  - else if `altitude <= 0` → `CRASH` event (sea), mode CRASH.
- CRASH freezes the aircraft.

### Acceptance criteria (your tests must assert these)

- `final` reset: altitude ≈ 361.6 ± 5 m, mode APPROACH.
- REQUEST_LANDING at t=0 from `final` → clearance GRANTED, mode LANDING.
- Stepping 0.05 s for 130 s from `final` with clearance granted produces a
  `TOUCHDOWN_ARRESTED` event and mode ROLLOUT/GROUND, altitude ≈ 20.
- Approach sink after capture is between 3.0 and 3.6 m/s.
- GO_AROUND at t=50 s → mode GO_AROUND, altitude increases over the next 20 s,
  event `GO_AROUND_INITIATED`.
- `deck` + TAKEOFF → event `CATAPULT_LAUNCH`; after 20 s altitude >
  deck_alt + 30 and mode in {CLIMB, CRUISE}; deck CLEAR once airborne.
- `airborne` reset (8 NM) + REQUEST_LANDING → clearance DENIED.
- REQUEST_LANDING on deck → accepted False.
- From `final` without clearance, touchdown → `BOLTER` event and GO_AROUND.
- Unknown command params/types rejected with accepted False or ValueError at
  reset; snapshot drains events (second snapshot has no events).

### flightgear.py (optional real mode, documented as experimental)

Text protocol (FlightGear `generic` I/O), not binary FGNet:

```python
@dataclass(frozen=True)
class FGState:
    altitude_ft: float
    latitude_deg: float
    longitude_deg: float
    airspeed_kt: float
    vertical_speed_fpm: float
    heading_deg: float
    pitch_deg: float
    roll_deg: float
    gear_down: bool
    flaps_deg: float
    throttle: float
    # properties: altitude_m, airspeed_mps, sink_rate_mps (= -vertical_speed_fpm*0.00508)

def parse_state_line(line: str) -> FGState
def format_state_line(state: FGState) -> str

@dataclass(frozen=True)
class FGControls:
    throttle: float
    elevator: float
    aileron: float
    rudder: float
    gear_down: bool
    flaps_deg: float

def format_control_line(controls: FGControls) -> bytes
def parse_control_line(line: str) -> FGControls

class FlightGearModel:  # implements FlightModel loosely; experimental
    def __init__(self, config: SimConfig): ...
    def update_state(self, state: FGState) -> None
    def reset(self, initial: str = "final") -> None
    def apply_command(self, command: Command) -> CommandAck
    def step(self, dt: float) -> None
    def snapshot(self) -> StateReport
```

- State line: 11 whitespace-separated fields in the order above; gear is
  `0`/`1`; parse strips whitespace, rejects wrong field count with `ValueError`.
- Control line: 6 fields `throttle elevator aileron rudder gear flaps`,
  trailing newline, ASCII.
- `FlightGearModel` keeps the last `FGState`, uses config carrier lat/lon with
  an equirectangular approximation for local x (east) / y (north), reports
  sink_rate from vertical speed, `mode` APPROACH/LANDING/GO_AROUND driven by
  received commands, `deck_state=CLEAR` unless a landing is in progress, and
  `clearance` GRANTED after a valid REQUEST_LANDING within range (reuse
  CarrierOps). No network I/O in unit tests.

## tests

`tests/test_flight.py`: reset values, guidance/sink, clearance grant/deny,
touchdown arrest, bolter, crash (e.g. force altitude/state), go-around,
takeoff, commands/acks, event draining, FlightGear codec round-trips.
`tests/test_carrier.py`: CarrierOps state machine and every denial reason.

Use `SimConfig(time_scale=1.0, ...)` where speed matters; stepping is done by
calling `model.step(0.05)` directly.

---

# Agent C — apps layer

Owns:
- `src/carrier_sim/transport.py`
- `src/carrier_sim/bridge.py`
- `src/carrier_sim/scenario.py`
- `src/carrier_sim/demo.py`
- `src/carrier_sim/vsm.py`
- `src/carrier_sim/cucs.py`
- `src/carrier_sim/cli.py`
- `src/carrier_sim/__main__.py`
- `tests/test_bridge.py`
- `tests/test_e2e.py`

You may **read** `D:\ClaudeWorkspace\carrier-stanag-sim\scenarios\*.json`.
Agent B is implementing `flight.dry_run.DryRunFlightModel` and
`flight.model.FlightModel` in parallel with you; code against this contract,
not against B's files.

## transport.py

```python
class Endpoint(Protocol):
    async def send(self, data: bytes) -> None: ...
    async def recv(self) -> bytes: ...
    async def close(self) -> None: ...

class InMemoryEndpoint:
    def __init__(self) -> None: ...
    async def send(self, data: bytes) -> None: ...   # delivers to peer
    async def recv(self) -> bytes: ...
    async def close(self) -> None: ...

def make_in_memory_pair() -> tuple[InMemoryEndpoint, InMemoryEndpoint]

class UdpEndpoint(asyncio.DatagramProtocol):
    # constructor arg: default_remote: tuple[str,int] | None = None
    async def send(self, data: bytes) -> None  # default_remote or last sender
    async def recv(self) -> bytes
    local_addr -> tuple[str,int]
    async def close(self) -> None

async def open_udp_endpoint(host: str, port: int = 0,
                            remote: tuple[str,int] | None = None) -> UdpEndpoint
```

`InMemoryEndpoint` uses an `asyncio.Queue`; closing makes subsequent
`recv()` raise `ConnectionError` after draining? Keep simple: `recv()` awaits
the queue; after close, raise `ConnectionError` immediately. `send` after
close raises `ConnectionError`.

UDP: no binary framing beyond one datagram = one message; `ConnectionRefusedError`
on Windows should be swallowed in `error_received` (just ignore/log).

## bridge.py

```python
class Bridge:
    def __init__(self, config: SimConfig, model: FlightModel | None = None)
    @property state -> StateReport          # last snapshot, no draining
    def reset(self, initial: str = "final") -> StateReport
    def handle_command(self, command: Command) -> CommandAck
    def advance(self, real_dt: float) -> StateReport
```

- Default model: `DryRunFlightModel(config)`.
- `advance`: sim_dt = real_dt * config.time_scale; step the model in chunks of
  `config.dt` (last chunk may be shorter, never zero); merge all events from
  each snapshot; return final state with merged events and clear them.
- `state` returns the cached report (events may be empty).
- Pure in-process; no asyncio.

## scenario.py

```python
class ScenarioError(ValueError): ...

@dataclass(frozen=True)
class ScenarioStep:
    at: float
    command: CommandType
    params: Mapping[str, Any]

@dataclass(frozen=True)
class Scenario:
    name: str
    description: str
    initial: str
    duration_s: float
    steps: tuple[ScenarioStep, ...]

def load_scenario(name_or_path: str,
                  scenario_dir: Path | None = None) -> Scenario
```

- If the argument is an existing file, load it; otherwise resolve
  `<project_root>/scenarios/<name>.json` where project root is
  `Path(__file__).resolve().parents[2]`; also try `<cwd>/scenarios/<name>.json`.
  Append `.json` if missing.
- Validate: name non-empty, initial in `INITIAL_STATES`, duration > 0,
  steps at >= 0 sorted, command in `CommandType`, params object. JSON errors →
  `ScenarioError`.
- Provide `Scenario.pending_at(sim_time) -> bool` if useful; dispatching logic
  belongs to callers.

## demo.py

```python
@dataclass(frozen=True)
class DemoResult:
    scenario: Scenario
    outcome: str                 # ARRESTED / GO_AROUND / BOLTER / CRASH / TAKEOFF / TIMEOUT
    final_state: StateReport
    events: tuple[Event, ...]    # every event observed during the run
    reports: tuple[StateReport, ...]
    log_path: Path | None

def run_demo(config: SimConfig, scenario: Scenario,
             log_path: Path | None = None,
             out: Callable[[str], None] | None = None) -> DemoResult
```

- Create a `Bridge`, `reset(scenario.initial)`.
- Dispatch steps in order whenever `sim_time >= step.at`; log `ACK` lines.
- Advance with `real_dt = config.telemetry_interval / config.time_scale`
  (one telemetry period per iteration) until `sim_time >= duration_s`, CRASH,
  or a hard cap of 1e6 iterations.
- Log one `STATE` line per telemetry period and one `EVENT` line per event.
  Add every event to the result.
- Outcome mapping (first matching terminal event): CRASH → `"CRASH"`;
  TOUCHDOWN_ARRESTED → `"ARRESTED"`; BOLTER → `"BOLTER"`;
  GO_AROUND_INITIATED → `"GO_AROUND"`; CATAPULT_LAUNCH (and no others) →
  `"TAKEOFF"`; otherwise `"TIMEOUT"`. Prefer the **last** terminal event if
  multiple (e.g. BOLTER after an approach). Simpler: scan terminal events in
  order of priority [CRASH > ARRESTED > BOLTER > GO_AROUND > TAKEOFF].
- Log format (ASCII, `\n`), also passed to `out` if provided:

```
# carrier-stanag-sim demo
scenario=nominal_landing initial=final duration_s=130.0 time_scale=20.0
t=    0.00 ACK    REQUEST_LANDING accepted=True reason=cleared
t=    0.00 EVENT  CLEARANCE_GRANTED detail=cleared
t=    0.00 STATE  mode=LANDING x=-5556.0 y=0.0 alt=361.6 gs=53.0 sink=3.24 thr=0.45 deck=CLEAR clr=GRANTED
...
RESULT ARRESTED sim_time=105.45 x=... y=... alt=20.0
```

  `t` width 8, 2 decimals; x/y/alt 1 decimal; gs/sink/thr 2 decimals;
  event type left-justified width 22.
- If `log_path`, create parent dirs and write the same lines (UTF-8).
- Demo dispatch uses `Bridge`, not sockets.

## vsm.py

```python
class VsmService:
    def __init__(self, config: SimConfig = SimConfig(),
                 vehicle_id: int = DEFAULT_VEHICLE_ID,
                 cucs_id: int = DEFAULT_CUCS_ID,
                 vsm_id: int = DEFAULT_VSM_ID)
    bridge: Bridge
    adapter: StanagAdapter
    def handle_datagram(self, data: bytes) -> list[bytes]
    def advance(self, real_dt: float) -> list[bytes]
    async def run(self, endpoint: Endpoint,
                  duration_s: float | None = None,
                  tick: float = 0.05) -> StateReport
```

- `handle_datagram`: decode; only MISSION_COMMAND accepted. Track
  `_last_sequence` per vehicle (single vehicle) and **drop** duplicates or
  out-of-order commands (return `[]`). Parse via adapter; adapter/parse errors
  produce a single encoded ACK with `accepted=False` and reason
  `f"rejected: {exc}"` using the envelope's sequence when parseable, else `[]`.
  Valid command → `bridge.handle_command` → encoded ACK.
- `advance`: `report = bridge.advance(real_dt)`. Telemetry scheduling in **sim
  time**: keep `_next_telemetry` (init 0.0) and `_pending_events`. Extend
  pending events with report events. While `report.sim_time >= _next_telemetry`
  emit one encoded VEHICLE_STATE (events attached on the **first** message of
  this batch, then cleared) and increment `_next_telemetry` by
  `config.telemetry_interval`. Sequence increments for every sent message.
  Return list of datagrams.
- `run`: create a pump task reading `endpoint.recv()` and replying via
  `endpoint.send` (handle `ConnectionError` gracefully), main loop:
  `await asyncio.sleep(tick)`, `advance(tick)`, send telemetry; stop when
  `bridge.state.sim_time >= duration_s` (if given). Cancel pump and return
  final state. Must not crash when the endpoint closes.

## cucs.py

```python
@dataclass(frozen=True)
class CucsResult:
    reports: tuple[StateReport, ...]
    acks: tuple[CommandAck, ...]
    timed_out: bool

class CucsClient:
    def __init__(self, endpoint: Endpoint, config: SimConfig,
                 scenario: Scenario, adapter: StanagAdapter | None = None)
    async def run(self, timeout_s: float = 30.0) -> CucsResult
```

- Sequence starts at 1 for commands.
- Send all steps with `at <= 0` immediately, then for every received state
  report send steps whose `at <= report.sim_time`, in file order.
- Decode incoming datagrams: ACK → collect; VEHICLE_STATE → collect.
  Ignore malformed messages.
- Loop until all steps sent and last report `sim_time >= scenario.duration_s`,
  or wall-clock `timeout_s` elapses (`timed_out=True`).
- Receive with `asyncio.wait_for(endpoint.recv(), 0.1)`; on `asyncio.TimeoutError`
  continue; on `ConnectionError` stop.
- No sockets created here; endpoint injected.

## cli.py / __main__.py

```python
def main(argv: list[str] | None = None) -> int
```

Subcommands (argparse):

- `demo --scenario NAME_OR_PATH [--time-scale X] [--duration S] [--log PATH]`
  - Load scenario; apply overrides via `dataclasses.replace` on `SimConfig`;
    if `--duration`, `dataclasses.replace(scenario, duration_s=...)`.
  - Run `run_demo` with `out=print`; print `RESULT`.
  - Return 0 normally, 2 if outcome == "CRASH", 1 on user/load errors
    (catch `ScenarioError`/`ValueError`).
- `vsm [--host 127.0.0.1] [--port 5000] [--duration S]`
  - `asyncio.run`: open UDP endpoint bound to host/port, print
    `vsm listening on host:port` (flush), `await service.run(endpoint,
    duration_s=args.duration)`.
- `cucs [--host 127.0.0.1] [--port 5000] [--scenario NAME] [--timeout S]`
  - open UDP endpoint with `remote=(host, port)`; run `CucsClient`; print a
    compact summary (final state line + ack count); return 0/1.

`__main__.py`: `from .cli import main; raise SystemExit(main())`.

## tests

`tests/test_bridge.py`: command/ack plumbing, advance scales sim time,
events merged/drained, model injection, reset.

`tests/test_e2e.py`:
- In-memory pair: `VsmService(config)`, `CucsClient(...)`, run both with
  `asyncio.gather`/`asyncio.wait_for` under a fast config
  (`time_scale=500.0, telemetry_hz=20.0`) for `nominal_landing`; assert an
  ACK was received and telemetry reports include a TOUCHDOWN_ARRESTED event.
- UDP loopback smoke test with ephemeral ports (`port=0`), short duration,
  wrapped in a 10 s timeout; must be reliable on Windows.
- Scenario loading (built-in + invalid), duplicate sequence dropped by VSM,
  malformed datagram ignored/acknowledged.

Keep e2e runtime under ~3 s each.

---

# Integration phase

After A/B/C finish, the integrator runs the whole suite and all four demos,
fixes interface mismatches with minimal edits (they may touch any file), and
ensures:

- `python -m pytest` passes.
- All four scenario demos produce the expected outcome.
- `logs/sample_run.log` exists (from `nominal_landing`).

Report failing tests, fixes, and any contract deviations.
