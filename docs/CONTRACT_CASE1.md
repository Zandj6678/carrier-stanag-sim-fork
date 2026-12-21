# Phase 2 contract — CASE I spatial pattern + LSO procedure

> **Implementation note (final)**: the shipped defaults are 0.8 NM abeam,
> 111 m final capture altitude, 8 deg/s break and 4 deg/s final turn, with a
> 5 deg rollout tolerance. The groove uses the shared localizer (no artificial
> large crab), clearance is granted through `CarrierOps.evaluate_request`, and
> `CaseIPattern.final_turn_expired()` provides the bounded wave-off guard.
> The numbers in the historical text below are superseded where they differ.

Extends the verified minimal framework with a real (simplified) CASE I
left-hand pattern: INITIAL → BREAK → DOWNWIND → FINAL TURN → GROOVE, plus
check-in, LSO callouts and a 3/4 NM waveoff gate.

**Read first:** `docs/CONTRACT.md`, `messages.py`, `config.py`,
`flight/dry_run.py`, `flight/carrier.py`, `stanag/adapter.py`,
`demo.py`, `tests/` (whole suite). Run the existing suite before changing
anything; it must be green before and after this phase.

This is still a simplified point-mass model: **no 6-DOF, no moving deck, no
burble, no CASE II/III.** Do not claim otherwise in code/docs.

## Files to change

- `src/carrier_sim/messages.py` — add enums/initial state (see below)
- `src/carrier_sim/config.py` — add pattern/LSO constants + validation
- `src/carrier_sim/flight/pattern.py` — NEW: `CaseIPattern` state machine
- `src/carrier_sim/flight/dry_run.py` — pattern guidance, LSO calls, gate
- `src/carrier_sim/flight/__init__.py` — export new pieces
- `src/carrier_sim/stanag/adapter.py` — validate two new commands
- `scenarios/case1_pattern.json` — NEW scenario
- `tests/test_pattern.py` — NEW tests
- `tests/test_stanag.py`, `tests/test_flight.py`, `tests/test_e2e.py`,
  `tests/test_bridge.py` — update only where new enum members/commands
  invalidate existing parametrizations (no deletions)
- `Makefile` demo-all — add the CASE I demo
- Do NOT touch README/docs in this phase (docs phase follows).

## Shared model additions (messages.py)

```python
INITIAL_STATES = frozenset({"deck", "final", "initial", "airborne"})

class CommandType(str, Enum):
    ...
    CHECK_IN = "CHECK_IN"
    ENTER_PATTERN = "ENTER_PATTERN"

class Mode(str, Enum):
    ...
    PATTERN = "PATTERN"

class EventType(str, Enum):
    ...
    CHECK_IN = "CHECK_IN"
    PATTERN_PHASE = "PATTERN_PHASE"      # detail = INITIAL/BREAK/DOWNWIND/FINAL_TURN/GROOVE
    LSO_CALL = "LSO_CALL"                # detail = "roger ball"/"high"/"low"/"lineup left"/...
    WAVEOFF = "WAVEOFF"                  # detail = reason
```

Keep all existing members and the conversion helpers unchanged.

## Config additions (all SI, validated in `__post_init__`)

```python
pattern_initial_range_nm: float = 2.5
pattern_initial_altitude: float = 244.0      # MSL, ~800 ft AGL
pattern_downwind_altitude: float = 203.0     # MSL, ~600 ft AGL
pattern_final_altitude: float = 156.0        # MSL at 1.2 NM capture
pattern_abm_nm: float = 1.2                  # downwind abeam distance
pattern_initial_speed: float = 180.0
pattern_break_speed: float = 120.0
pattern_downwind_speed: float = 70.0
pattern_final_speed: float = 65.0
pattern_break_turn_rate_deg_s: float = 10.0
pattern_final_turn_rate_deg_s: float = 8.0
lso_gate_nm: float = 0.75
lso_call_interval: float = 2.0
lso_glideslope_tolerance_m: float = 15.0
lso_lineup_tolerance_m: float = 8.0
lso_speed_tolerance: float = 4.0
```

Validate: positive ranges/speeds/rates, alt ordering
`pattern_final_altitude < pattern_downwind_altitude < pattern_initial_altitude`,
`0 < lso_gate_nm < pattern_abm_nm`, tolerance/interval positive.
All defaults must satisfy the current glideslope geometry:
`pattern_final_altitude == deck_altitude + tan(glideslope)*pattern_abm_nm*NM`
(within 1 m).

## New commands

`CHECK_IN`, `ENTER_PATTERN` — empty params, validated by the adapter exactly
like TAKEOFF/APPROACH (reject any keys).

## flight/pattern.py

```python
class PatternPhase(str, Enum):
    INITIAL = "INITIAL"
    BREAK = "BREAK"
    DOWNWIND = "DOWNWIND"
    FINAL_TURN = "FINAL_TURN"
    GROOVE = "GROOVE"

@dataclass(frozen=True)
class PatternTarget:
    heading_deg: float | None   # None = hold current
    altitude: float
    airspeed: float
    turn_rate_deg_s: float | None  # None = normal first-order tracking
    turn_direction: int            # -1 left, +1 right, 0 none

class CaseIPattern:
    def __init__(self, config: SimConfig)
    phase: PatternPhase
    def reset(self) -> None
    def update(self, *, x: float, y: float, heading_deg: float,
               altitude: float, airspeed: float,
               sim_time: float) -> PatternTarget
    def on_phase_change(self) -> PatternPhase | None
```

- `update` returns guidance targets for the current phase and advances the
  phase when that phase's transition condition is met (conditions below).
- Phase transitions must be observable through `on_phase_change()` (returns
  the new phase once, then None) so the model can emit `PATTERN_PHASE` events.
- Geometry (carrier-local frame, +x = BRC 090, left-hand pattern to +y):

| phase | target heading | altitude | speed | transition |
|---|---|---|---|---|
| INITIAL | 090 (cross-track y→0) | 244 | 180 | `x >= -0.05*NM` (abeam stern) |
| BREAK | left turn 10 deg/s to 270 | 203 | 120 | wrapped heading error to 270 <= 10 deg |
| DOWNWIND | 270 + clamp(0.001*(1.2*NM - y), -15, 15) | 203 | 70 | `x <= -pattern_abm_nm*NM` |
| FINAL_TURN | left turn 8 deg/s to 090 | 156 | 65 | wrapped error to 90 <= 15 deg **and** `y <= 0.7*NM` |
| GROOVE | None (hand off to approach guidance) | — | — | touchdown / waveoff |

- `heading_deg` uses the messages.py convention (0 = +y, 90 = +x).
- Left turn from 090 to 270 must be an actual 180 deg turn (decreasing
  heading through 0), not a shortest-path ambiguity.

## dry_run.py integration

- `_pattern: CaseIPattern | None`; reset() clears it.
- `ENTER_PATTERN` (airborne, not GROUND/ROLLOUT): mode PATTERN, pattern reset,
  event `PATTERN_PHASE` detail INITIAL, gear up, flaps 0, throttle 0.7.
  Rejected on deck/rollout.
- `CHECK_IN`: airborne only. Always accepted; event `CHECK_IN` detail
  `"cleared approach"` when `carrier.deck_state == CLEAR`, else
  `"hold, deck busy"`. Does not change mode.
- While mode PATTERN:
  - call `pattern.update(...)` each step; use its heading target with the
    specified turn rate/direction (rate-limited turn, no first-order snap),
    altitude hold (gamma toward the target via the existing first-order
    schedule), and commanded airspeed.
  - emit `PATTERN_PHASE` for each newly entered phase.
  - when phase becomes GROOVE: hand off to the existing APPROACH/LANDING
    glideslope guidance. If deck CLEAR: auto-grant clearance
    (`CarrierOps.evaluate_request`, mode LANDING, event `CLEARANCE_GRANTED`
    detail `"LSO cleared to land"`), emit an initial `LSO_CALL` `"roger ball"`.
    If deck BUSY: `WAVEOFF` (detail `"deck foul"`), mode GO_AROUND.
  - LSO calls while GROOVE: at most every `lso_call_interval` sim seconds,
    emitting `LSO_CALL` only when the category changes. Categories, in order:
    `"high"`/`"low"` if `|altitude - alt_des| > lso_glideslope_tolerance_m`
    (high when above), else `"lineup left"`/`"lineup right"` if
    `|y| > lso_lineup_tolerance_m` (left when y > 0), else `"power"` if
    `|airspeed - 65| > lso_speed_tolerance`, else `"roger ball"`.
  - Gate at `distance = (touchdown_aim_x - x)` <= `lso_gate_nm*NM`:
    if clearance != GRANTED or `|altitude - alt_des| > 15` or
    `|y| > 8` → event `WAVEOFF` (detail `"gate"`), mode GO_AROUND,
    clearance NONE, deck CLEAR.
- `REQUEST_LANDING` while mode PATTERN and phase != GROOVE:
  accepted=True, clearance DENIED, reason `"not established"`, event
  `CLEARANCE_DENIED`. Normal evaluate in GROOVE.
- Touchdown/waveoff/bolter/arrest logic stays as-is. After touchdown phase
  is cleared.
- `initial` reset: x=-pattern_initial_range_nm*NM, y=0,
  altitude=pattern_initial_altitude, airspeed=180, gs=168, heading=90,
  mode CRUISE, gear up, flaps 0, throttle=0.55.

## Scenario

`scenarios/case1_pattern.json`:

```json
{
  "name": "case1_pattern",
  "description": "CASE I left-hand pattern: initial, break, downwind, final, groove with LSO clearance.",
  "initial": "initial",
  "duration_s": 190.0,
  "steps": [
    {"at": 0.0, "command": "CHECK_IN", "params": {}},
    {"at": 0.0, "command": "ENTER_PATTERN", "params": {}}
  ]
}
```

Expected demo outcome: `ARRESTED`, with `PATTERN_PHASE` events in order
INITIAL, BREAK, DOWNWIND, FINAL_TURN, GROOVE and at least one `LSO_CALL`.
Runtime must stay under ~10 s at the default 20x time scale.

## Test acceptance (tests/test_pattern.py + updates)

- `CaseIPattern` unit: starts INITIAL; transitions in the exact order;
  BREAK turns left (heading decreases from 90 through 0 toward 270, never
  through 180); target speeds/altitudes per phase.
- Full run from `initial` with CHECK_IN + ENTER_PATTERN: all phases in order,
  no position jumps (`step distance <= speed*dt + 5 m`), heading reaches
  `270 ± 20` on downwind and `90 ± 25` at groove, touchdown arrested.
- `CHECK_IN` with deck busy → detail starts with `"hold"`.
- `REQUEST_LANDING` on downwind → `CLEARANCE_DENIED` / reason
  `"not established"`.
- Gate waveoff: once in GROOVE, inject a large altitude offset (test-only
  attribute change), step until `WAVEOFF`; mode GO_AROUND.
- LSO call classification: high/low, lineup left/right, power, roger ball.
- Adapter accepts CHECK_IN/ENTER_PATTERN with empty params and rejects
  extra params.
- Existing suite (stanag/flight/apps/e2e) stays green. E2E uses
  `nominal_landing`; add one in-memory CASE I e2e if runtime stays < 3 s
  (time_scale 500).

## Verification commands

```powershell
& 'D:\ClaudeWorkspace\carrier-stanag-sim\.venv\Scripts\python.exe' -m pytest -q
& 'D:\ClaudeWorkspace\carrier-stanag-sim\.venv\Scripts\python.exe' -m carrier_sim demo --scenario case1_pattern --log logs/case1_pattern.log
& 'D:\ClaudeWorkspace\carrier-stanag-sim\.venv\Scripts\python.exe' -m pytest -q --cov=carrier_sim --cov-report=term-missing
```

Report: files changed, full test counts, demo outcome, coverage, deviations.
