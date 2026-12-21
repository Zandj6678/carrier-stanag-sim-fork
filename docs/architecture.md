# Architecture

## 1. Goals

Build a reproducible, dependency-light verification harness for three things
that are usually entangled:

1. **Protocol**: a STANAG 4586-inspired command/telemetry exchange between a
   CUCS and a vehicle-specific module (VSM).
2. **Carrier recovery procedure**: CASE I launch/recovery sequencing,
   clearance, LSO calls and a wave-off gate.
3. **Simulation**: a dry-run flight model, with an optional FlightGear adapter.

The protocol layer, the flight model and the presentation layer are decoupled.
The core runtime is stdlib-only; tests are the only dev dependency.

## 2. Layers

| Layer | Files | Responsibility | May import |
|---|---|---|---|
| Shared model | `messages.py`, `config.py` | Unified commands/state, enums, validated JSON conversion, immutable constants | — |
| Protocol | `stanag/*` | Envelope, JSON codec, adapter, semantic command validation | shared model |
| Flight | `flight/*` | `FlightModel` protocol, carrier ops, dry-run dynamics, CASE I, FG codec | shared model |
| Glue | `bridge.py`, `transport.py` | Fixed-step advance, event merging, in-memory/UDP endpoints | shared model, flight (lazy) |
| Ops data | `ops.py` | SQLite event store, rules, demo catapult model, synthetic feed | stdlib only |
| Apps | `scenario.py`, `demo.py`, `vsm.py`, `cucs.py`, `web.py`, `cli.py` | Scenario playback, UDP services, demo logs, dashboard, ops API | all lower layers |

`stanag` never imports `flight`; `flight` never imports `stanag`. The VSM is
the only place where both meet (via `StanagAdapter` + `Bridge`).

## 3. Runtime data flow

```mermaid
flowchart LR
  S[Scenario JSON] --> C[CUCS client / demo runner]
  C -->|Command| SA[StanagAdapter]
  SA -->|StanagMessage| U[UDP or in-memory endpoint]
  U --> V[VSM service]
  V --> SA2[StanagAdapter.parse_command]
  SA2 --> B[Bridge]
  B --> M[DryRunFlightModel]
  M --> B
  B -->|StateReport| V
  V -->|VEHICLE_STATE| U
  U --> C
  C --> L[Text/JSONL log]
  V -->|SSE| W[Web dashboard]
  M -->|events/state| W
```

### Command sequence

```mermaid
sequenceDiagram
  participant CUCS
  participant VSM
  participant Adapter
  participant Bridge
  participant Model
  CUCS->>Adapter: Command(sequence)
  Adapter->>VSM: MISSION_COMMAND envelope
  VSM->>VSM: drop duplicate/out-of-order sequence
  VSM->>Adapter: parse_command
  Adapter-->>VSM: internal Command
  VSM->>Bridge: handle_command
  Bridge->>Model: apply_command
  Model-->>Bridge: CommandAck
  Bridge-->>VSM: CommandAck
  VSM-->>CUCS: COMMAND_ACK
  loop every tick
    VSM->>Bridge: advance(dt)
    Bridge->>Model: step(dt) x N
    Model-->>Bridge: snapshot (events drained)
    Bridge-->>VSM: merged StateReport
  end
  VSM-->>CUCS: VEHICLE_STATE at telemetry_hz
```

## 4. Messages

Internal dataclasses in `messages.py` are the contract (`Command`,
`CommandAck`, `Event`, `StateReport`, enums `CommandType`, `Mode`, `DeckState`,
`Clearance`, `EventType`). Every wire conversion is validated and raises
`MessageError`; no layer trusts JSON fields blindly.

The STANAG envelope is:

```json
{"header": {"version": "0.1", "cucs_id": 1, "vsm_id": 1,
            "vehicle_id": 101, "message_id": 200,
            "sequence": 7, "timestamp": 1765000000.25},
 "payload": {"command": "GO_AROUND", "params": {}, "sequence": 7}}
```

IDs: `200 MISSION_COMMAND`, `201 COMMAND_ACK`, `300 VEHICLE_STATE`. This is a
**subset**, not full STANAG 4586. Sequence numbers are monotonically increasing
per sender; the VSM drops `sequence <= last_sequence`.

## 5. Dry-run flight model

`DryRunFlightModel` is a point-mass model in a carrier-local frame:

- `+x` down the angled deck / landing direction, `+y` left of centreline,
  altitude MSL in metres.
- Airborne: first-order tracking of airspeed, flight-path angle and heading;
  `ground_speed = airspeed - wind_over_deck`; `sink_rate = -gs*sin(gamma)`.
- Approach guidance: 3.5° glideslope plus vertical-position feedback, lateral
  localizer `psi = clamp(90 + 0.1*y, 70, 110)`.
- Touchdown adjudication: deck footprint → clearance → sink limit → lineup and
  touchdown zone → arrest (`wire-N`), otherwise bolter; `sink > crash_sink` or
  water contact → crash.
- Arrest rollout uses ~3.6 g deceleration so the aircraft stops on the
  200 m angled-deck segment.

`FlightModel` is a Protocol, so `Bridge` can be tested with fakes and the
FlightGear wrapper can reuse the same interface.

## 6. CASE I pattern and LSO

`flight/pattern.py` is a pure state machine; it does not integrate dynamics.
`dry_run` consumes its heading/altitude/speed targets.

```mermaid
stateDiagram-v2
  [*] --> INITIAL
  INITIAL --> BREAK: x >= stern
  BREAK --> DOWNWIND: heading ~ 270 (left turn, 8 deg/s)
  DOWNWIND --> FINAL_TURN: x <= abeam (0.8 NM)
  FINAL_TURN --> GROOVE: heading ~ 090 (left, 4 deg/s) and y <= 0.7 NM
  GROOVE --> [*]: touchdown / waveoff
```

Geometry defaults (approximate, not NATOPS): initial 2.5 NM / 244 m /
180 m/s; downwind 203 m / 70 m/s at 0.8 NM abeam; final capture 111 m at
0.8 NM; 3.5° glideslope. The turn radii are chosen so the final turn rolls out
near the centreline; the normal localizer then establishes the aircraft without
an artificial large crab. A `final_turn_expired()` guard waves off instead of
circling forever when a custom configuration cannot converge.

At GROOVE:

- deck clear → `CarrierOps.evaluate_request` grants clearance, mode `LANDING`,
  event `CLEARANCE_GRANTED` + initial LSO `roger ball`;
- LSO calls every 2 s (change-only): `high`/`low`, `lineup left/right`,
  `power`, `roger ball`;
- 3/4 NM gate: clearance missing, |height error| > 15 m or |lateral| > 8 m →
  `WAVEOFF`, mode `GO_AROUND`, deck cleared.

`REQUEST_LANDING` before GROOVE returns `not established`; touchdown without
clearance bolters.

## 7. CUCS/VSM transport

`transport.py` defines an `Endpoint` protocol with two implementations:

- `InMemoryEndpoint` pair (queue-based) for fast deterministic end-to-end tests;
- `UdpEndpoint` over `asyncio.DatagramProtocol`, one JSON message per datagram,
  Windows `ConnectionRefusedError` tolerated.

`VsmService` decodes commands, drops duplicates, dispatches to `Bridge`, and
emits telemetry on a **sim-time** schedule (`telemetry_hz`), attaching events
to the first message of a batch. `CucsClient` sends scenario steps when the
latest telemetry says `sim_time >= step.at`, so it works with any time scale.

## 8. Web dashboard

`web.py` is a stdlib `ThreadingHTTPServer`:

- `DashboardApp` owns one run at a time: a background thread advances a
  `Bridge` in wall-clock ticks (`tick = min(0.05, telemetry_interval/time_scale)`)
  and broadcasts frames to SSE clients.
- Pause is an `Event` check before each tick; stop is a separate `Event`
  awaited as the pacing sleep, so paused clients do not busy-loop.
- One `queue.Queue(maxsize=256)` per SSE client (oldest frame dropped) prevents
  a stalled browser from growing memory.
- `GET /events` streams `data: <json>\n\n`; `meta` on connect, `snapshot`,
  `event`, `ack`, `protocol`, `done`, `idle`.
- REST: `/api/meta`, `/api/latest`, `/api/run`, `/api/control`,
  `/api/replay?scenario=&upto=`.
- `/api/replay` runs the deterministic scenario offline through `run_demo` and
  returns all reports/events; it powers `?static=1` (screenshots, offline
  capture, debugging) without a long-lived connection.
- Only the three fixed assets are served; POST bodies are capped at 8 KiB;
  scenario names must exist in `scenarios/`.

Frontend (`webui/`) is vanilla HTML/CSS/JS. The black stage draws a carrier-
local top-down view (deck, touchdown zone, wires, range rings, trail, aircraft,
simplified FLOLS) on Canvas; the cards draw glideslope and sink-rate charts with
the dataviz palette (validated for `#ffffff` and `#000000`). Liquid Glass is
restricted to the top bar, segmented controls and HUD chips; content surfaces
stay solid. Charts have `<details>` table twins, hover tooltips and
`prefers-reduced-motion`/`prefers-reduced-transparency` fallbacks.

## 9. Ops event console and store

`ops.py` is independent of the flight/protocol layers; `web.py` exposes it on
the same server as the flight dashboard.

```mermaid
flowchart LR
  P[POST /api/ops/ingest] --> N[normalize]
  G[fake generator] --> S[OpsStore.ingest]
  N --> S
  S --> E[enrich + rule pack]
  E --> DB[(SQLite ops.db)]
  DB --> Q[summary / events / dims / runs]
  S -->|subscribers| SSE[ops_event SSE]
  SSE --> UI[/ops UI]
  Q --> UI
```

**Schema** — `events` (PK `event_id`, timestamp, source/type/severity,
mission/sortie/aircraft/pilot/phase, JSON payload, rule pack), `catapult_runs`
(one row per launch event), `dim_aircraft`, `dim_pilots`, `dim_missions`,
`rule_packs`. Reference rows are seeded with `INSERT OR IGNORE`; event inserts
are idempotent by `event_id`. SQLite uses `check_same_thread=False` plus an
`RLock` shared by the HTTP threads and the generator thread.

**Rules v3.1** — waveoff/bolter/deck-foul/maintenance escalate `info` to
`warning`; arrests get an `OK`/`OK CUT` grade from sink rate; a CAS brief with
friendlies closer than 300 m sets `danger_close` and a flag; launch events run
the catapult model and copy its result/decision into the payload and
`catapult_runs`. Rule flags are returned to the caller and broadcast.

**Demo catapult model** — `simulate_catapult(mode, weight_lb, wod_kt, ...)`
uses a mean longitudinal acceleration over a 95 m stroke plus a 1.08 peak
factor; steam is driven by pressure, EMALS by energy. It returns end speed,
peak G, limiter warnings (`END SPEED BELOW MINIMUM`, `PEAK G ABOVE LIMIT`,
`LOW WOD`) and a GO/NO-GO decision. These numbers are illustrative, not
operational data.

**Sortie lifecycle** — `SortieDirector` replaces independent random event
selection with a per-aircraft state machine:
`HANGAR → DECK (DECK_READY) → LAUNCH → AIRBORNE → CHECK_IN → BALL_CALL → LSO_CALL →
ARREST | WAVEOFF | BOLTER → (go-around → BALL_CALL → …) → ARREST → DECK →
CLEAR_DECK → HANGAR → …`. Randomness chooses aircraft, mission, timing, launch
GO/NO-GO, reasons and outcome, but transitions are causal: a waveoff/bolter can
only be followed by a new approach, never by that aircraft's next catapult
launch; NO-GO launches return to the deck; deck fouls and maintenance reschedule
the launch. `auto_ops` (托管) keeps at most two `DECK_READY` aircraft, promotes
one hangar aircraft at a time via `DECK_MOVE` events, and launches through a
single catapult slot spaced 6–12 s apart; manual mode disables automatic
promotion/launch so the operator drives each `to_deck`/`launch`/`to_hangar`
step. Initial conditions mix hangar, deck-ready, airborne and approach aircraft.

**Telemetry** — every event carries a nested `payload.state` with aircraft
type, callsign, mission type, speed, altitude, VSI, glideslope/lineup error,
AoA, G, throttle, fuel, heading, bank, pitch, gear, flaps, loadout, damage,
clearance and wire. When no lifecycle event is due, the director emits a
`TELEMETRY` event with jittered/evolving state. The stream is rate-limited
(0.1–20 events/s total) and telemetry is non-key, so it never enters the
key-event feed.

**Fake generator** — a daemon thread asks the director for the next event,
ingests it through the same store and lets the store subscriber broadcast the
**processed** event to SSE. The HTTP layer must not also register an
`on_event` callback; doing so emits every frame twice (covered by a regression
test).

**HTTP surface** — `GET /ops` + `/ops/console.css` + `/ops/console.js`;
`POST /api/ops/ingest`, `/api/ops/fake`, `/api/ops/catapult/simulate`,
`/api/ops/command`; `GET /api/ops/{summary,entities,events,aircraft,pilots,
missions,catapult,pipeline}` and `/api/ops/stream`. `entities` snapshots every
aircraft's phase/action/full state and the current `ops_mode` under the
director lock, so operator selection is independent of the simulated focus
aircraft. `command` supports `auto|manual|to_deck|to_hangar|launch|clear|
waveoff`; it mutates the director's state machine (hangar/deck moves, single
catapult slot, approach-only clear/waveoff) before the resulting event is
ingested. The stream sends `ops_meta` on connect and one `ops_event` per
committed insert. The store is lazily opened so the original flight-dashboard
tests stay file-free; tests use `ops_db_path=":memory:"`.

**Frontend (`opsui/`)** — a rebuilt multi-entity operator station in three
columns plus a bottom operations strip. Left: aircraft roster sorted by
workflow priority, click-to-select, observer/take-control toggle. Centre: a
phosphor vector sensor display combining an oscilloscope reference with a
War-Thunder-style sensor FOV: pure black background with no scene grid,
glowing green/cyan vector lines, a solid-shaded CVN-73 carrier with vector edge
highlights (hull, angled deck, wires, island/mast, elevators, catapults, FLOLS,
wake), wide-angle
lens warp and an `OSC · GLIDE / LINEUP` XY scope inset without a grid. The
selected aircraft is a type-specific vector model (F/A-18E/F twin-tail/twin-
engine, EA-18G with jamming pods, F-35C single-engine stealth) with stores;
every other aircraft is its own 3D type-specific wireframe placed at a
different altitude/range/bearing (deck aircraft sit on the deck), not a flat
target box. No pitch ladder or reference lines cross the aircraft; the HUD is
limited to side tapes, throttle/fuel, AoA/G and clearance. Drag to orbit and
wheel-zoom still work.
Right: full state for the selected aircraft plus key events and operator
commands. Bottom: a launch/recovery management panel with `托管/手动` mode and
three live queues (机库 → 升甲板; 甲板待命 → 弹射/送机库; 进近/回收 → 许可/复飞),
compact steam/EMALS catapult controls, recovery/readiness aggregates and data
bus. SSE events never change the operator's selection; only clicks do. Only
actionable event types enter the feed; ball/LSO/check-in/telemetry frames drive
state and HUD only.

## 10. Testing strategy

- Unit: validated message conversion, codec errors, adapter parameter rules,
  carrier adjudication order, pattern transitions, LSO classification.
- Integration: `Bridge` chunking/event merge, in-memory CUCS↔VSM end-to-end,
  CASE I end-to-end, UDP loopback smoke.
- Web: real `ThreadingHTTPServer` on port 0, REST contracts, pause/resume
  timing, SSE frames via a raw socket, replay truncation.
- Ops: store seeding/idempotency/rule enrichment, catapult GO/NO-GO bounds,
  sortie-cycle coherence (go-around cannot launch), full telemetry state,
  entity snapshots and operator clear/waveoff/launch commands, fake-generator
  throughput, duplicate-frame regression, ops REST endpoints, ops SSE stream,
  `/ops` assets.
- Demo: five scenarios assert outcomes and on-deck arrest; coverage ~88%.

## 11. Fidelity and limits

This is a **procedure-faithful demo**, not an operational simulator:

- no 6-DOF aerodynamics, no carrier motion, no burble, no gear/wire dynamics;
- CASE I geometry and LSO calls are simplified approximations;
- STANAG subset is illustrative;
- catapult physics, rule thresholds and synthetic events are demo values;
- FlightGear support is a codec + wrapper; live wiring is not included.

## 12. Extension points

- Implement `FlightModel` with JSBSim (via FlightGear) and inject it into
  `Bridge`/`VsmService`.
- Add CASE II/III states and ACLS; extend `PatternPhase` or add a parallel
  procedure controller.
- Add moving-deck offsets to the touchdown adjudication.
- Replace the SSE hub with a different transport without touching the model.
- Feed `/api/ops/ingest` from real data-link/CAS gateways, and swap SQLite for
  PostgreSQL/ClickHouse behind the same `OpsStore` query surface.
