# Web dashboard contract — Apple design language + zero-dependency SSE

Add a local, real-time dashboard for the carrier simulation. **Zero runtime
dependencies**: Python stdlib HTTP server + Server-Sent Events; vanilla
HTML/CSS/JS; no CDN, no build step, works offline. This is a demo surface for
the verified simulation, not an operational system.

Read first: `docs/CONTRACT.md`, `docs/CONTRACT_CASE1.md`, `messages.py`,
`config.py`, `demo.py`, `cli.py`, `scenario.py`.

## Files

- `src/carrier_sim/web.py` — HTTP server, runner thread, SSE hub
- `src/carrier_sim/webui/index.html`
- `src/carrier_sim/webui/style.css`
- `src/carrier_sim/webui/app.js`
- `tests/test_web.py`
- `cli.py` — add `web` subcommand
- `Makefile` — add `web` target

Do not touch flight/protocol code in this phase.

## Server

### CLI

```
carrier-sim web [--host 127.0.0.1] [--port 8080] [--scenario case1_pattern]
                [--time-scale 20]
```

Loopback by default. Print `dashboard: http://host:port` and serve until
Ctrl-C.

### HTTP API (JSON unless noted)

- `GET /` → index.html (text/html; utf-8)
- `GET /style.css`, `/app.js` → static assets from `webui/`
- `GET /api/meta` →
  `{"scenarios":[{"name","description","initial","duration_s"}...],
    "run":{"scenario","time_scale","status":"idle|running|paused|done",
    "outcome":null|"ARRESTED"|..., "sim_time":0.0}}`
- `POST /api/run` body `{"scenario":"<built-in name>","time_scale":20}` →
  `202 {"ok":true}`; unknown scenario / bad speed → `400 {"ok":false,"error":...}`.
  Starts a new run, stopping any current run first.
- `POST /api/control` body `{"action":"pause"|"resume"|"stop"|"restart"}` →
  `200 {"ok":true,"status":...}`. `restart` restarts the current scenario.
- `GET /api/latest` → the most recent SSE snapshot object, or
  `{"type":"idle"}` if nothing has run.
- `GET /events` → `text/event-stream`. Each event is one line:
  `data: <json>\n\n`. Keep-alive comment (`: ping\n\n`) every 15 s.

Security: bind loopback by default; cap POST bodies at 8 KiB; only built-in
scenario names from the project `scenarios/` directory are accepted; only the
three fixed assets are served (no path traversal, no arbitrary files).

### SSE message types (all objects have `type`)

```json
{"type":"meta","run":{"scenario":"case1_pattern","time_scale":20.0,
 "status":"running","outcome":null,"sim_time":0.0},
 "scenarios":[...]}
{"type":"snapshot","seq":12,"state":{...state_to_dict...},"phase":null}
{"type":"event","seq":12,"event":{...event_to_dict...}}
{"type":"ack","seq":12,"ack":{...ack_to_dict...}}
{"type":"protocol","direction":"cucs->vsm|vsm->cucs","message_id":200,
 "sequence":7,"payload":{...}}
{"type":"done","outcome":"ARRESTED","state":{...},"events":[...]}
{"type":"idle"}
```

- `state_to_dict` is from `messages.py`; strip `events` from the snapshot state
  and send them as separate `event` messages (same seq).
- `phase` is the most recent `PATTERN_PHASE` detail, else `null`.
- `protocol` frames are for display only: wrap commands/acks/state in a
  `StanagMessage` via `StanagAdapter` and emit header fields + payload.
- Send a `meta` frame on connect and whenever status changes.

### Runner thread

- One `Bridge` per run; `Bridge.reset(scenario.initial)`.
- Wall tick 0.05 s; `advance(tick)` (Bridge applies `config.time_scale`).
- Dispatch scenario steps when `sim_time >= step.at` (log ACK, emit `protocol`
  and `ack` frames).
- Emit snapshot + event frames at the config telemetry cadence (2 Hz sim time);
  keep the latest snapshot for `/api/latest`.
- On `sim_time >= scenario.duration_s` or CRASH: stop, emit `done` with the
  outcome (same classification as `demo.py`), set status `done`.
- Pause/resume via an `threading.Event`; stop via a flag; a new run stops the
  old thread and joins it (bounded wait). No busy loops while paused.
- All shared state guarded by a `threading.Lock`; SSE clients each get a
  bounded `queue.Queue` (drop oldest on overflow).

## Frontend design — Apple, not a template dashboard

Use the Apple design system vocabulary (see the loaded design reference):

Tokens (light page, black immersive stage):
```css
--page:#f5f5f7; --card:#ffffff; --ink:#1d1d1f;
--ink-2:rgba(0,0,0,.8); --ink-3:rgba(0,0,0,.48);
--blue:#0071e3; --link:#0066cc; --link-dark:#2997ff;
--black:#000; --dark-card:#1d1d1f; --dark-surface:#272729;
--hairline:rgba(0,0,0,.10); --radius:8px; --radius-lg:12px;
```
- Type: `system-ui, -apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', Arial,
  sans-serif`; mono `ui-monospace, 'SF Mono', 'Cascadia Mono', Consolas,
  monospace`. Display 40–56px/600/lh 1.07–1.1/negative tracking; body 17px/400;
  captions 14/12px. No serif, no weight 800+.
- Layout rhythm: sticky **Liquid Glass** top bar (48px, translucent dark +
  `backdrop-filter: saturate(180%) blur(20px)`, 1px inset specular highlight);
  then a full-width **black stage** with the top-down recovery view and
  overlaid glass HUD chips; then a `--page` section with white content cards.
- Liquid Glass is allowed ONLY on navigation/controls/HUD chips (functional
  layer). Content cards, charts and tables are solid surfaces. Provide
  `@supports not (backdrop-filter: blur(1px))` and
  `prefers-reduced-transparency` fallbacks (solid `#1d1d1f` with border).
- Apple accent `--blue` only for interactive elements/focus rings. Status
  colors are separate and always paired with icon + text label.
- Cards: no borders, 8–12px radius, depth via surface layering; the single
  soft shadow `rgba(0,0,0,.22) 3px 5px 30px` only for floating elements.
- No gradients/textures as page backgrounds; no more than one accent hue in
  the UI chrome.

### Content (responsive: 1440 / 1024 / 834 / 640)

1. **Top bar**: wordmark "Carrier Recovery" (17/600), scenario segmented
   control (pill, glass), Run / Pause / Resume, speed segmented 1×/5×/20×.
2. **Black stage** (canvas, ~460px min-height):
   - Top-down carrier-local view: angled deck rectangle with touchdown zone
     and 3 arresting wires, centreline, BRC 090 label, 1 NM range rings.
   - Full path trail from run start; aircraft marker with heading; phase label
     (INITIAL/BREAK/DOWNWIND/FINAL_TURN/GROOVE).
   - HUD glass chips: altitude, airspeed, sink rate, clearance/deck state.
3. **Stat tiles**: four solid cards — ALT, AIRSPEED, SINK, CLEARANCE — big
   proportional figures, small captions, status icon+label.
4. **Glideslope section**: side-profile chart (distance-to-touchdown vs
   altitude in ft) with the 3.5° reference line and the live aircraft dot.
   One y-axis. Hairline solid grid. Endpoint direct label. Hover crosshair +
   tooltip; a `<details>` table view twin with the sampled values.
5. **Sink-rate chart**: time series of touchdown-relevant sink rate with the
   4.5 m/s limit as a labelled reference line (not a second axis). Table twin.
6. **Event timeline**: newest first; LSO calls and waveoffs visually distinct;
   time + type + detail; no color-only meaning.
7. **Protocol stream**: monospace, capped at 200 lines, direction tag
   (CUCS→VSM / VSM→CUCS), message id, sequence, compact JSON payload.
8. Footer note: "Simplified research demo — not operational or certified."

### Charts (dataviz rules — mandatory)

- Use the validated categorical palette, one fixed slot per series; never
  dual-axis; solid hairline grid; thin 2px lines; ≥8px markers; legend for
  ≥2 series, direct-label selectively.
- Light cards use the light palette; the black stage uses the dark steps
  validated against pure black (`#000`). **Run the palette validator** from
  the dataviz skill (`node scripts/validate_palette.js`) for the exact hex set
  and both surfaces before shipping; fix any FAIL.
- Every chart has a table-view twin; hover/focus shows the same values;
  `prefers-reduced-motion` disables non-essential animation.
- Status colors (`good #0ca30c`, `warning #fab219`, `serious #ec835a`,
  `critical #d03b3b`) only for state, with icon+label.

### Accessibility

- Focus ring `2px solid #0071e3`; semantic landmarks and labels; `aria-live`
  on status/events; canvas has a text summary equivalent; controls ≥44px tall.

## Tests (tests/test_web.py)

- Start `ThreadingHTTPServer` on port 0 in a thread; use `http.client`:
  - `/` serves HTML containing the wordmark; assets served with correct types
  - `/api/meta` lists the built-in scenarios including `case1_pattern`
  - `/api/run` starts; `/api/latest` returns a snapshot with sim_time > 0
  - invalid scenario → 400; oversized body → 413/400
  - pause stops sim_time growth (bounded tolerance), resume continues
  - SSE `/events` yields a `meta` frame then a `snapshot` frame within ~3 s
  - stop joins the runner; no thread leak
- Do not launch a real browser in pytest. Visual verification is a separate
  agent step (Edge headless screenshot, optional).

## Verification

```powershell
& '...\.venv\Scripts\python.exe' -m pytest -q
& '...\.venv\Scripts\python.exe' -m carrier_sim web --port 8080 --scenario case1_pattern
# open http://127.0.0.1:8080, confirm live pattern + LSO calls
node <dataviz>/scripts/validate_palette.js "<hex set>" --surface "#ffffff" --mode light
node <dataviz>/scripts/validate_palette.js "<hex set>" --surface "#000000" --mode dark
```

## Phase 2 addendum — `/ops` event console

This extends the same server; the phase 1 contract above is unchanged.

- **Files**: `src/carrier_sim/ops.py`, `src/carrier_sim/opsui/{index.html,
  console.css, console.js}`, `tests/test_ops.py`; `web.py` routes;
  `cli.py --ops-db`.
- **Store**: SQLite `events`, `catapult_runs`, `dim_aircraft`, `dim_pilots`,
  `dim_missions`, `rule_packs`; lazy open so old tests stay file-free.
  `ingest()` normalizes → enriches → applies rule pack v3.1 → idempotent insert
  → notifies subscribers.
- **Endpoints**:
  - `GET /ops` + `/ops/console.css` + `/ops/console.js` (fixed assets only)
  - `GET /api/ops/summary|events|aircraft|pilots|missions|catapult|pipeline`
  - `GET /api/ops/entities` — current per-aircraft state snapshot (used for
    click-to-switch in the multi-entity console); includes `running`.
  - `GET /api/ops/stream` — SSE: `ops_meta` on connect, `ops_event` per insert
  - `POST /api/ops/ingest` — raw JSON event, `202 {"ok":true,"event":...}`
  - `POST /api/ops/fake` — `{"action":"start"|"stop","rate":...,"seed":...}`
  - `POST /api/ops/catapult/simulate` — steam/EMALS demo model
  - `POST /api/ops/command` — operator authority:
    `{"aircraft_id":...,"action":"clear"|"waveoff"|"launch"}`. Requires the
    fake feed; clear/waveoff require an approach, launch requires deck/maint.
- **Rules**: waveoff/bolter/deck-foul/maintenance escalate to `warning`; arrest
  grade from sink rate; CAS friendlies <300 m ⇒ `danger_close`; launch events
  add decision/end speed/peak G/rule flags and a `catapult_runs` row.
- **Flow**: the fake feed is a per-aircraft `SortieDirector` state machine
  (launch → mission → check-in → ball → LSO → arrest/waveoff/bolter → deck),
  not independent random events. A go-around must re-enter the approach before
  another launch; NO-GO/deck-foul/maintenance reschedule the launch.
- **Telemetry**: each event carries `payload.state` (speed, altitude, VSI,
  glide/lineup error, AoA, G, throttle, fuel, heading, bank, pitch, gear,
  flaps, loadout, damage, clearance, wire); a non-key `TELEMETRY` event keeps
  the HUD live when no lifecycle event is due. `initial_state(ac, pilot, mission)`
  provides the same baseline state for entities before the fake feed starts.
- **Causal detail**: LSO calls (`LINEUP` / `POWER` / `ON & ON`) and recovery
  outcomes (`GLIDESLOPE` / `LINEUP` / `DECK FOUL` waveoff reasons, `MISSED WIRES`
  / `HOOK SKIP` bolter reasons, `ARREST` sink/lineup/grade) derive from the
  evolving approach state rather than independent random draws. A cleared
  launch clears `damage` and tops off `fuel_pct`; in-flight telemetry consumes
  fuel; go-around telemetry climbs and accelerates. Identical seeds reproduce
  the same event sequence (timestamps/IDs aside).
- **FastAPI parity**: `tests/test_ops_api_contract.py` asserts the exact
  JSON/SSE shapes `frontend/src/services/opsApi.js` consumes. Run it against
  the FastAPI implementation with
  `OPS_API_BASE=http://127.0.0.1:8000 pytest -q tests/test_ops_api_contract.py`.
- **UI rule**: the rebuilt console is a multi-entity operator station. The left
  rail lists every aircraft and is the only way the HUD/selected-data panel
  changes aircraft; SSE events never steal the operator's selection. The centre
  combines an oscilloscope-style phosphor vector display with a War-Thunder-
  style sensor FOV: black background with no scene grid, green/cyan vector
  lines, a solid-shaded CVN-73 carrier with vector edges, wide-angle warp, type-specific
  3D wireframe aircraft for every entity (F/A-18E/F, EA-18G, F-35C) at
  different altitude/range/bearing, and a no-grid XY scope inset. No pitch
  ladder or reference lines cross the selected aircraft; HUD is limited to side
  tapes, throttle/fuel, AoA/G, clearance decision and LSO. Drag to orbit, wheel
  to zoom; click an aircraft to switch. The right panel shows the selected
  aircraft's full state. In Observe mode commands are disabled; in Take
  Control mode the operator can issue clearance/waveoff/launch commands. Only
  key actionable events enter the event feed; ball/LSO/check-in/telemetry
  update state but do not add rows.
- **Tests**: seed/idempotency/rules/catapult bounds, sortie-cycle coherence,
  full telemetry state, fake generator, duplicate-frame regression, entity
  snapshot + operator commands, REST contracts, ops SSE via raw socket, `/ops`
  assets. No browser in pytest.
- **Security**: same loopback bind, 8 KiB POST cap and fixed-asset table; the
  SQLite path is server-configured (`--ops-db`), never taken from a request.
