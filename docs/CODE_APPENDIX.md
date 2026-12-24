# 项目完整代码附录

本文件由脚本从仓库自动生成，包含项目全部源码、前端、测试、场景、配置、CI workflow 和 GitHub PR 模板文件。
说明文档见 [PROJECT_GUIDE.md](PROJECT_GUIDE.md)。

## 文件清单

1. `.github/pull_request_template.md` (27 行)
2. `.github/workflows/ci.yml` (19 行)
3. `.gitignore` (13 行)
4. `Makefile` (41 行)
5. `flightgear/carrier_controls.xml` (52 行)
6. `flightgear/carrier_state.xml` (85 行)
7. `pyproject.toml` (43 行)
8. `scenarios/bolter.json` (9 行)
9. `scenarios/case1_pattern.json` (10 行)
10. `scenarios/catapult_takeoff.json` (9 行)
11. `scenarios/go_around.json` (11 行)
12. `scenarios/nominal_landing.json` (10 行)
13. `src/carrier_sim/__init__.py` (3 行)
14. `src/carrier_sim/__main__.py` (5 行)
15. `src/carrier_sim/bridge.py` (112 行)
16. `src/carrier_sim/cli.py` (161 行)
17. `src/carrier_sim/config.py` (152 行)
18. `src/carrier_sim/cucs.py` (138 行)
19. `src/carrier_sim/demo.py` (210 行)
20. `src/carrier_sim/flight/__init__.py` (39 行)
21. `src/carrier_sim/flight/carrier.py` (127 行)
22. `src/carrier_sim/flight/dry_run.py` (896 行)
23. `src/carrier_sim/flight/flightgear.py` (421 行)
24. `src/carrier_sim/flight/model.py` (36 行)
25. `src/carrier_sim/flight/pattern.py` (189 行)
26. `src/carrier_sim/messages.py` (340 行)
27. `src/carrier_sim/ops.py` (1295 行)
28. `src/carrier_sim/ops_demos.py` (410 行)
29. `src/carrier_sim/opsui/console.css` (366 行)
30. `src/carrier_sim/opsui/console.js` (2152 行)
31. `src/carrier_sim/opsui/index.html` (231 行)
32. `src/carrier_sim/scenario.py` (184 行)
33. `src/carrier_sim/stanag/__init__.py` (36 行)
34. `src/carrier_sim/stanag/adapter.py` (317 行)
35. `src/carrier_sim/stanag/codec.py` (85 行)
36. `src/carrier_sim/stanag/constants.py` (24 行)
37. `src/carrier_sim/stanag/messages.py` (154 行)
38. `src/carrier_sim/transport.py` (176 行)
39. `src/carrier_sim/vsm.py` (212 行)
40. `src/carrier_sim/web.py` (1133 行)
41. `src/carrier_sim/webui/app.js` (1269 行)
42. `src/carrier_sim/webui/index.html` (175 行)
43. `src/carrier_sim/webui/style.css` (737 行)
44. `tests/test_bridge.py` (205 行)
45. `tests/test_carrier.py` (143 行)
46. `tests/test_e2e.py` (296 行)
47. `tests/test_flight.py` (611 行)
48. `tests/test_ops.py` (837 行)
49. `tests/test_pattern.py` (608 行)
50. `tests/test_stanag.py` (690 行)
51. `tests/test_web.py` (291 行)

## 1. `.github/pull_request_template.md`

````toml
## 改了什么

- 

## 怎么测试

<!-- 已配置 GitHub Actions CI（.github/workflows/ci.yml）；同时请在本地跑全量 pytest 并贴结果。 -->
- [ ] `python -m pytest -q`（原有 396 个基线用例 + 新增用例全部通过）
- [ ] 前端 JS 改动通过 `node --check`（如涉 Vue 构建，写明 `npm run build`）
- [ ] 手工验证（写清步骤）

## 影响范围

- [ ] 协议 / 消息字段
- [ ] 飞行模型 / CASE I
- [ ] SQLite / 规则 / 状态机
- [ ] REST / SSE 接口
- [ ] 前端 `/ops` / `/`
- [ ] 文档 / README

## 检查清单

- [ ] 新增功能有测试
- [ ] README / docs 已同步
- [ ] 没有提交 `.venv`、`data/*.db`、`.coverage`
- [ ] 固定演示只读逻辑、核心 REST/SSE 契约和事件去重未被破坏
- [ ] 已找至少 1 名组员 Review
````

## 2. `.github/workflows/ci.yml`

````markdown
name: CI

on:
  push:
    branches: [main]
  pull_request:

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.13"
      - name: Install
        run: python -m pip install -e ".[dev]"
      - name: Test
        run: python -m pytest -q
````

## 3. `.gitignore`

````toml
.venv/
__pycache__/
*.py[cod]
.pytest_cache/
.coverage
htmlcov/
build/
dist/
*.egg-info/
logs/*.jsonl
logs/*.tmp
data/*.db
data/*.db-*
````

## 4. `Makefile`

````toml
PYTHON ?= python
ifeq ($(OS),Windows_NT)
PY := .venv/Scripts/python.exe
else
PY := .venv/bin/python
endif

.PHONY: venv install test cov demo demo-all web ops clean

venv:
	$(PYTHON) -m venv .venv

install:
	$(PY) -m pip install -e ".[dev]"

test:
	$(PY) -m pytest

cov:
	$(PY) -m pytest --cov=carrier_sim --cov-report=term-missing

demo:
	$(PY) -m carrier_sim demo --scenario nominal_landing --log logs/sample_run.log

demo-all:
	$(PY) -m carrier_sim demo --scenario nominal_landing --log logs/nominal_landing.log
	$(PY) -m carrier_sim demo --scenario go_around --log logs/go_around.log
	$(PY) -m carrier_sim demo --scenario bolter --log logs/bolter.log
	$(PY) -m carrier_sim demo --scenario catapult_takeoff --log logs/catapult_takeoff.log
	$(PY) -m carrier_sim demo --scenario case1_pattern --log logs/case1_pattern.log

web:
	$(PY) -m carrier_sim web --scenario case1_pattern --port 8080

ops:
	$(PY) -m carrier_sim web --scenario case1_pattern --port 8080 --ops-db data/ops.db

clean:
	$(PY) -m pytest --cache-clear >/dev/null 2>&1 || true
	rm -rf .pytest_cache .coverage htmlcov
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
````

## 5. `flightgear/carrier_controls.xml`

````xml
<?xml version="1.0" encoding="UTF-8"?>
<!--
  FlightGear generic protocol: ASC input of the 6-field control line.

  Install as $FG_ROOT/Protocol/carrier_controls.xml, then launch FlightGear
  with the generic socket input option:
    generic=socket,in,10,127.0.0.1,5501,udp,carrier_controls

  Field order MUST match carrier_sim/flight/flightgear.py:
    throttle elevator aileron rudder gear_down flaps_deg

  Notes:
  - flaps_deg is sent in degrees; the factor converts it to the normalized
    0..1 FG property for the demo's 0/30 deg schedule.  Verify the factor
    direction for your FG version.
  - gear_down is sent as 1/0 in an ASCII line and parsed as a bool.
  - Elevator/aileron/rudder are normalized -1..1.
  This file is provided for integration; it has not been validated against a
  live FlightGear build in this repository.
-->
<PropertyList>
  <input>
    <line_separator>newline</line_separator>
    <var_separator>space</var_separator>

    <chunk>
      <type>double</type>
      <node>/controls/engines/engine/throttle</node>
    </chunk>
    <chunk>
      <type>double</type>
      <node>/controls/flight/elevator</node>
    </chunk>
    <chunk>
      <type>double</type>
      <node>/controls/flight/aileron</node>
    </chunk>
    <chunk>
      <type>double</type>
      <node>/controls/flight/rudder</node>
    </chunk>
    <chunk>
      <type>bool</type>
      <node>/controls/gear/gear-down</node>
    </chunk>
    <chunk>
      <type>double</type>
      <node>/controls/flight/flaps</node>
      <factor>0.0333333</factor>
    </chunk>
  </input>
</PropertyList>
````

## 6. `flightgear/carrier_state.xml`

````xml
<?xml version="1.0" encoding="UTF-8"?>
<!--
  FlightGear generic protocol: ASC output of the 11-field carrier state line.

  Install as $FG_ROOT/Protocol/carrier_state.xml, then launch FlightGear with
  the generic socket output option:
    generic=socket,out,10,127.0.0.1,5500,udp,carrier_state

  Field order MUST match carrier_sim/flight/flightgear.py:
    altitude_ft latitude_deg longitude_deg airspeed_kt vertical_speed_fpm
    heading_deg pitch_deg roll_deg gear_down flaps_deg throttle

  Notes:
  - vertical-speed-fps is multiplied by 60 to report feet per minute.
  - flaps 0..1 is scaled by 30 to match the demo flap schedule (0/30 deg).
  - gear-down is emitted as an integer 1/0 for this codec.  If your FG
    version prints true/false, either change the chunk type/property or
    extend parse_state_line().
  This file is provided for integration; it has not been validated against a
  live FlightGear build in this repository.
-->
<PropertyList>
  <output>
    <line_separator>newline</line_separator>
    <var_separator>space</var_separator>

    <chunk>
      <type>float</type>
      <format>%.6f</format>
      <node>/position/altitude-ft</node>
    </chunk>
    <chunk>
      <type>float</type>
      <format>%.9f</format>
      <node>/position/latitude-deg</node>
    </chunk>
    <chunk>
      <type>float</type>
      <format>%.9f</format>
      <node>/position/longitude-deg</node>
    </chunk>
    <chunk>
      <type>float</type>
      <format>%.6f</format>
      <node>/velocities/airspeed-kt</node>
    </chunk>
    <chunk>
      <type>float</type>
      <format>%.6f</format>
      <node>/velocities/vertical-speed-fps</node>
      <factor>60</factor>
    </chunk>
    <chunk>
      <type>float</type>
      <format>%.6f</format>
      <node>/orientation/heading-deg</node>
    </chunk>
    <chunk>
      <type>float</type>
      <format>%.6f</format>
      <node>/orientation/pitch-deg</node>
    </chunk>
    <chunk>
      <type>float</type>
      <format>%.6f</format>
      <node>/orientation/roll-deg</node>
    </chunk>
    <chunk>
      <type>int</type>
      <format>%d</format>
      <node>/controls/gear/gear-down</node>
    </chunk>
    <chunk>
      <type>float</type>
      <format>%.6f</format>
      <node>/controls/flight/flaps</node>
      <factor>30</factor>
    </chunk>
    <chunk>
      <type>float</type>
      <format>%.6f</format>
      <node>/controls/engines/engine/throttle</node>
    </chunk>
  </output>
</PropertyList>
````

## 7. `pyproject.toml`

````toml
[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.build_meta"

[project]
name = "carrier-stanag-sim"
version = "0.1.0"
description = "Minimal carrier landing + STANAG 4586 + FlightGear/JSBSim verification framework"
readme = "README.md"
requires-python = ">=3.10"
license = { text = "MIT" }
authors = [{ name = "carrier-stanag-sim maintainers" }]
dependencies = []

[project.optional-dependencies]
dev = ["pytest>=8.0", "pytest-cov>=5.0"]

[project.scripts]
carrier-sim = "carrier_sim.cli:main"

[tool.setuptools.packages.find]
where = ["src"]

[tool.setuptools.package-data]
carrier_sim = ["webui/*.html", "webui/*.css", "webui/*.js", "opsui/*.html", "opsui/*.css", "opsui/*.js"]

[tool.pytest.ini_options]
pythonpath = ["src"]
testpaths = ["tests"]
addopts = "-q"

[tool.coverage.run]
source = ["carrier_sim"]
omit = ["*/__main__.py"]

[tool.coverage.report]
show_missing = true
skip_covered = false
exclude_lines = [
    "pragma: no cover",
    "if TYPE_CHECKING:",
    "raise NotImplementedError",
]
````

## 8. `scenarios/bolter.json`

````json
{
  "name": "bolter",
  "description": "No landing clearance requested: touch-down is waved off as a bolter, aircraft climbs away.",
  "initial": "final",
  "duration_s": 130.0,
  "steps": [
    {"at": 0.0, "command": "SET_SPEED", "params": {"airspeed": 65.0}}
  ]
}
````

## 9. `scenarios/case1_pattern.json`

````json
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
````

## 10. `scenarios/catapult_takeoff.json`

````json
{
  "name": "catapult_takeoff",
  "description": "Catapult launch from the deck, climb out along the deck axis.",
  "initial": "deck",
  "duration_s": 90.0,
  "steps": [
    {"at": 0.0, "command": "TAKEOFF", "params": {}}
  ]
}
````

## 11. `scenarios/go_around.json`

````json
{
  "name": "go_around",
  "description": "Cleared approach, then commanded go-around at t=50s; aircraft climbs away.",
  "initial": "final",
  "duration_s": 120.0,
  "steps": [
    {"at": 0.0, "command": "REQUEST_LANDING", "params": {}},
    {"at": 0.0, "command": "SET_SPEED", "params": {"airspeed": 65.0}},
    {"at": 50.0, "command": "GO_AROUND", "params": {}}
  ]
}
````

## 12. `scenarios/nominal_landing.json`

````json
{
  "name": "nominal_landing",
  "description": "3 NM final, landing clearance granted at t=0, arrested landing.",
  "initial": "final",
  "duration_s": 130.0,
  "steps": [
    {"at": 0.0, "command": "REQUEST_LANDING", "params": {}},
    {"at": 0.0, "command": "SET_SPEED", "params": {"airspeed": 65.0}}
  ]
}
````

## 13. `src/carrier_sim/__init__.py`

````python
"""Minimal carrier landing / STANAG 4586 / FlightGear verification framework."""

__version__ = "0.1.0"
````

## 14. `src/carrier_sim/__main__.py`

````python
"""``python -m carrier_sim`` entry point."""

from .cli import main

raise SystemExit(main())
````

## 15. `src/carrier_sim/bridge.py`

````python
"""In-process bridge between decoded commands and the flight model.

The bridge owns a :class:`~carrier_sim.flight.model.FlightModel`, resets it,
dispatches commands and advances the simulation in fixed chunks of
``config.dt``.  It performs no I/O and no asyncio work; the network layers
(``vsm``/``cucs``) sit on top of it.
"""

from __future__ import annotations

import dataclasses
import logging
from typing import TYPE_CHECKING

from .config import SimConfig
from .messages import Command, CommandAck, Event, StateReport

if TYPE_CHECKING:  # pragma: no cover - typing only, keeps the import lazy
    from .flight.model import FlightModel

logger = logging.getLogger(__name__)

# Guard against pathological dt/time_scale combinations.
_MAX_CHUNKS = 1_000_000


def _strip_events(report: StateReport) -> StateReport:
    return dataclasses.replace(report, events=())


class Bridge:
    """Glue object: reset/dispatch/advance around a flight model."""

    def __init__(self, config: SimConfig, model: "FlightModel | None" = None) -> None:
        self.config = config
        if model is None:
            # Imported lazily so this module (and its unit tests) do not
            # depend on the flight layer being importable.
            from .flight.dry_run import DryRunFlightModel

            model = DryRunFlightModel(config)
        self._model = model

        # Establish a well-defined initial state so ``state`` is always valid.
        self._model.reset("final")
        self._state: StateReport = _strip_events(self._model.snapshot())

    @property
    def state(self) -> StateReport:
        """Return the most recently produced report (events stripped)."""

        return self._state

    def reset(self, initial: str = "final") -> StateReport:
        """Reset the model and return the resulting report (with events)."""

        self._model.reset(initial)
        report = self._model.snapshot()
        self._state = _strip_events(report)
        return report

    def handle_command(self, command: Command) -> CommandAck:
        """Dispatch a command to the flight model and return its ack."""

        return self._model.apply_command(command)

    def flush(self) -> StateReport:
        """Drain model events/state after out-of-band commands (e.g. final tick)."""

        report = self._model.snapshot()
        self._state = _strip_events(report)
        return report

    def advance(self, real_dt: float) -> StateReport:
        """Advance by ``real_dt * time_scale`` simulated seconds.

        The model is stepped in chunks of at most ``config.dt`` (the final
        chunk may be shorter but is never zero).  Events produced during all
        chunks are merged into the returned report and cleared afterwards.
        """

        if real_dt < 0:
            raise ValueError("real_dt must be non-negative")

        sim_dt = real_dt * self.config.time_scale
        if sim_dt <= 0.0:
            return _strip_events(self._state)

        tol = 1e-9
        dt_cap = self.config.dt
        remaining = sim_dt
        events: list[Event] = []
        last: StateReport | None = None
        chunks = 0

        while remaining > tol:
            chunk = dt_cap if remaining >= dt_cap else remaining
            self._model.step(chunk)
            last = self._model.snapshot()
            events.extend(last.events)
            remaining -= chunk
            chunks += 1
            if chunks >= _MAX_CHUNKS:  # pragma: no cover - defensive
                logger.warning("advance() hit the chunk cap")
                break

        if last is None:  # pragma: no cover - sim_dt > 0 guarantees a chunk
            return _strip_events(self._state)

        merged = dataclasses.replace(last, events=tuple(events))
        self._state = _strip_events(merged)
        return merged
````

## 16. `src/carrier_sim/cli.py`

````python
"""Command-line interface: ``demo``, ``vsm`` and ``cucs`` subcommands."""

from __future__ import annotations

import argparse
import asyncio
import dataclasses
import sys
from pathlib import Path
from typing import Sequence

from .config import SimConfig
from .cucs import CucsClient, CucsResult
from .demo import run_demo
from .scenario import ScenarioError, load_scenario
from .transport import open_udp_endpoint
from .vsm import VsmService
from .web import WebError, serve as serve_dashboard


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="carrier-sim",
        description=(
            "Minimal carrier landing / STANAG 4586-inspired simulator "
            "(simplified subset, not full conformance)."
        ),
    )
    sub = parser.add_subparsers(dest="command", required=True)

    demo = sub.add_parser("demo", help="run a scenario offline and print a log")
    demo.add_argument("--scenario", required=True, help="scenario name or path")
    demo.add_argument("--time-scale", type=float, default=None)
    demo.add_argument("--duration", type=float, default=None)
    demo.add_argument("--log", type=Path, default=None)

    vsm = sub.add_parser("vsm", help="run the VSM over UDP")
    vsm.add_argument("--host", default="127.0.0.1")
    vsm.add_argument("--port", type=int, default=5000)
    vsm.add_argument("--duration", type=float, default=None)

    cucs = sub.add_parser("cucs", help="drive a running VSM over UDP")
    cucs.add_argument("--host", default="127.0.0.1")
    cucs.add_argument("--port", type=int, default=5000)
    cucs.add_argument("--scenario", default="nominal_landing")
    cucs.add_argument("--timeout", type=float, default=30.0)

    web = sub.add_parser("web", help="serve the real-time browser dashboard")
    web.add_argument("--host", default="127.0.0.1")
    web.add_argument("--port", type=int, default=8080)
    web.add_argument("--scenario", default="case1_pattern")
    web.add_argument("--time-scale", type=float, default=20.0)
    web.add_argument(
        "--ops-db",
        default=None,
        help="SQLite event store for /ops (default: data/ops.db)",
    )

    return parser


def _cmd_demo(args: argparse.Namespace) -> int:
    try:
        config = SimConfig()
        if args.time_scale is not None:
            config = dataclasses.replace(config, time_scale=args.time_scale)
        scenario = load_scenario(args.scenario)
        if args.duration is not None:
            scenario = dataclasses.replace(scenario, duration_s=args.duration)
    except (ScenarioError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    result = run_demo(config, scenario, log_path=args.log, out=print)
    return 2 if result.outcome == "CRASH" else 0


def _cmd_vsm(args: argparse.Namespace) -> int:
    async def go() -> None:
        endpoint = await open_udp_endpoint(args.host, args.port)
        try:
            host, port = endpoint.local_addr
            print(f"vsm listening on {host}:{port}", flush=True)
            service = VsmService()
            await service.run(endpoint, duration_s=args.duration)
        finally:
            await endpoint.close()

    asyncio.run(go())
    return 0


def _cmd_cucs(args: argparse.Namespace) -> int:
    try:
        scenario = load_scenario(args.scenario)
    except (ScenarioError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    async def go() -> CucsResult:
        endpoint = await open_udp_endpoint(
            args.host, 0, remote=(args.host, args.port)
        )
        try:
            client = CucsClient(endpoint, SimConfig(), scenario)
            return await client.run(timeout_s=args.timeout)
        finally:
            await endpoint.close()

    result: CucsResult = asyncio.run(go())

    accepted = sum(1 for ack in result.acks if ack.accepted)
    if result.reports:
        final = result.reports[-1]
        print(
            f"final sim_time={final.sim_time:.2f} mode={final.mode.value} "
            f"alt={final.altitude:.1f} deck={final.deck_state.value} "
            f"clr={final.clearance.value}"
        )
    else:
        print("final <no telemetry received>")
    print(
        f"acks={len(result.acks)} accepted={accepted} "
        f"reports={len(result.reports)} timed_out={result.timed_out}"
    )
    return 0 if (result.reports and not result.timed_out) else 1


def _cmd_web(args: argparse.Namespace) -> int:
    try:
        serve_dashboard(
            host=args.host,
            port=args.port,
            scenario=args.scenario,
            time_scale=args.time_scale,
            ops_db_path=args.ops_db,
        )
    except (WebError, ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    """Parse ``argv`` and dispatch; return a process exit code."""

    parser = _build_parser()
    args = parser.parse_args(argv)
    if args.command == "demo":
        return _cmd_demo(args)
    if args.command == "vsm":
        return _cmd_vsm(args)
    if args.command == "cucs":
        return _cmd_cucs(args)
    if args.command == "web":
        return _cmd_web(args)
    parser.error("unknown command")  # pragma: no cover - argparse enforces
    return 2  # pragma: no cover


__all__ = ["main"]
````

## 17. `src/carrier_sim/config.py`

````python
"""Immutable simulation configuration (single source of truth for constants)."""

from __future__ import annotations

import math
from dataclasses import dataclass

NM = 1852.0  # metres in one nautical mile


@dataclass(frozen=True)
class SimConfig:
    """Tunable constants for the dry-run flight model and the carrier deck.

    Defaults describe a 3.5 deg glideslope onto a 100 m angled-deck segment
    with 12 m/s wind over deck.  Everything is SI unless the name says
    otherwise.
    """

    # --- time -------------------------------------------------------------
    dt: float = 0.05
    time_scale: float = 20.0
    telemetry_hz: float = 2.0

    # --- carrier / deck ---------------------------------------------------
    deck_altitude: float = 20.0
    deck_x_min: float = -100.0
    deck_x_max: float = 100.0
    deck_half_width: float = 14.0
    touchdown_aim_x: float = 30.0
    touchdown_zone: tuple[float, float] = (0.0, 60.0)
    arresting_wires_x: tuple[float, float, float] = (10.0, 30.0, 50.0)
    lineup_half_width: float = 8.0
    carrier_lat_deg: float = 0.0
    carrier_lon_deg: float = 0.0

    # --- approach / landing ----------------------------------------------
    glideslope_deg: float = 3.5
    max_touchdown_sink: float = 4.5
    crash_sink: float = 9.0
    max_descent_rate: float = 7.0
    approach_airspeed: float = 65.0
    wind_over_deck: float = 12.0
    pattern_altitude: float = 300.0
    catapult_end_speed: float = 75.0
    # Arresting-gear deceleration: ~3.6 g, stops a 53 m/s rollout in ~40 m so the
    # aircraft remains on the angled-deck segment even from a late touchdown.
    rollout_decel: float = 35.0
    clearance_max_range_nm: float = 5.0
    clearance_max_lateral_deg: float = 20.0
    clearance_max_offset: float = 50.0

    # --- CASE I pattern ---------------------------------------------------
    pattern_initial_range_nm: float = 2.5
    pattern_initial_altitude: float = 244.0  # MSL, ~735 ft AGL (deck +20 m)
    pattern_downwind_altitude: float = 203.0  # MSL, ~600 ft AGL
    pattern_final_altitude: float = 111.0  # MSL at 0.8 NM capture
    pattern_abm_nm: float = 0.8  # downwind abeam distance
    pattern_initial_speed: float = 180.0
    pattern_break_speed: float = 120.0
    pattern_downwind_speed: float = 70.0
    pattern_final_speed: float = 65.0
    # Turn radii are chosen so the final turn diameter roughly matches the
    # break-out lateral offset: the aircraft rolls out near the centreline and
    # the normal localizer can establish it before the 3/4 NM gate (rather than
    # relying on an unrealistic large crab angle).
    pattern_break_turn_rate_deg_s: float = 8.0
    pattern_final_turn_rate_deg_s: float = 4.0

    # --- LSO (landing signal officer) -------------------------------------
    lso_gate_nm: float = 0.75
    lso_call_interval: float = 2.0
    lso_glideslope_tolerance_m: float = 15.0
    lso_lineup_tolerance_m: float = 8.0
    lso_speed_tolerance: float = 4.0

    def __post_init__(self) -> None:
        if self.dt <= 0:
            raise ValueError("dt must be positive")
        if self.time_scale <= 0:
            raise ValueError("time_scale must be positive")
        if self.telemetry_hz <= 0:
            raise ValueError("telemetry_hz must be positive")
        if self.deck_x_min >= self.deck_x_max:
            raise ValueError("deck_x_min must be < deck_x_max")
        if self.deck_half_width <= 0 or self.lineup_half_width <= 0:
            raise ValueError("deck/lineup widths must be positive")
        if self.lineup_half_width > self.deck_half_width:
            raise ValueError("lineup_half_width must be <= deck_half_width")
        low, high = self.touchdown_zone
        if not (self.deck_x_min <= low < high <= self.deck_x_max):
            raise ValueError("touchdown_zone must lie inside the deck")
        if not (0.0 < self.glideslope_deg < 10.0):
            raise ValueError("glideslope_deg must be in (0, 10)")
        if not (0.0 < self.max_touchdown_sink < self.crash_sink):
            raise ValueError("require 0 < max_touchdown_sink < crash_sink")
        if not (0.0 < self.max_descent_rate):
            raise ValueError("max_descent_rate must be positive")
        if not (0.0 < self.wind_over_deck < self.approach_airspeed):
            raise ValueError("wind_over_deck must be below approach_airspeed")
        if self.catapult_end_speed <= 0 or self.rollout_decel <= 0:
            raise ValueError("catapult_end_speed and rollout_decel must be positive")

        # CASE I pattern geometry.
        if self.pattern_initial_range_nm <= 0 or self.pattern_abm_nm <= 0:
            raise ValueError("pattern ranges must be positive")
        pattern_speeds = (
            self.pattern_initial_speed,
            self.pattern_break_speed,
            self.pattern_downwind_speed,
            self.pattern_final_speed,
        )
        if any(speed <= 0 for speed in pattern_speeds):
            raise ValueError("pattern speeds must be positive")
        if (
            self.pattern_break_turn_rate_deg_s <= 0
            or self.pattern_final_turn_rate_deg_s <= 0
        ):
            raise ValueError("pattern turn rates must be positive")
        if not (
            self.pattern_final_altitude
            < self.pattern_downwind_altitude
            < self.pattern_initial_altitude
        ):
            raise ValueError(
                "require pattern_final_altitude < pattern_downwind_altitude "
                "< pattern_initial_altitude"
            )
        if not (0.0 < self.lso_gate_nm < self.pattern_abm_nm):
            raise ValueError("require 0 < lso_gate_nm < pattern_abm_nm")
        if self.lso_call_interval <= 0:
            raise ValueError("lso_call_interval must be positive")
        if (
            self.lso_glideslope_tolerance_m <= 0
            or self.lso_lineup_tolerance_m <= 0
            or self.lso_speed_tolerance <= 0
        ):
            raise ValueError("LSO tolerances must be positive")
        # The capture altitude must sit on the 3.5 deg glideslope at the
        # abeam distance so the groove hand-off is seamless.
        glide_at_abm = self.deck_altitude + math.tan(
            math.radians(self.glideslope_deg)
        ) * self.pattern_abm_nm * NM
        if abs(self.pattern_final_altitude - glide_at_abm) > 1.0:
            raise ValueError(
                "pattern_final_altitude must match the glideslope altitude at "
                f"the abeam distance ({glide_at_abm:.2f} m)"
            )

    @property
    def telemetry_interval(self) -> float:
        return 1.0 / self.telemetry_hz
````

## 18. `src/carrier_sim/cucs.py`

````python
"""CUCS client: drive a VSM with a scenario over an arbitrary endpoint.

The client sends mission commands in file order as telemetry reaches the
scheduled time, collecting acks and state reports.  It never opens sockets
itself; the endpoint is injected by the caller.
"""

from __future__ import annotations

import asyncio
import logging
import time
from dataclasses import dataclass

from .config import SimConfig
from .messages import Command, CommandAck, MessageError, StateReport
from .scenario import Scenario
from .stanag.adapter import AdapterError, StanagAdapter
from .stanag.codec import ProtocolError, decode, encode
from .stanag.constants import MessageId
from .transport import Endpoint

logger = logging.getLogger(__name__)

_RECV_POLL = 0.1


@dataclass(frozen=True)
class CucsResult:
    """Outcome of a CUCS run."""

    reports: tuple[StateReport, ...]
    acks: tuple[CommandAck, ...]
    timed_out: bool


class CucsClient:
    """A scripted CUCS that plays back a :class:`Scenario`."""

    def __init__(
        self,
        endpoint: Endpoint,
        config: SimConfig,
        scenario: Scenario,
        adapter: StanagAdapter | None = None,
    ) -> None:
        self.endpoint = endpoint
        self.config = config
        self.scenario = scenario
        self.adapter = adapter if adapter is not None else StanagAdapter()
        self._sequence = 0

    async def _send_step(self, step_index: int) -> None:
        step = self.scenario.steps[step_index]
        self._sequence += 1
        sequence = self._sequence
        command = Command(
            type=step.command,
            params=dict(step.params),
            sequence=sequence,
            issued_at=time.time(),
        )
        try:
            message = self.adapter.make_command(command, sequence=sequence)
        except (AdapterError, MessageError) as exc:
            logger.warning("skipping command %s: %s", step.command.value, exc)
            return
        await self.endpoint.send(encode(message))

    async def run(self, timeout_s: float = 30.0) -> CucsResult:
        """Play the scenario and return observed reports/acks."""

        reports: list[StateReport] = []
        acks: list[CommandAck] = []
        steps = self.scenario.steps
        index = 0
        timed_out = False
        start = time.monotonic()

        # Send everything due at the start of the run.
        while index < len(steps) and steps[index].at <= 0.0:
            await self._send_step(index)
            index += 1

        while True:
            done = (
                index >= len(steps)
                and bool(reports)
                and reports[-1].sim_time >= self.scenario.duration_s
            )
            if done:
                break
            if time.monotonic() - start >= timeout_s:
                timed_out = True
                break

            try:
                data = await asyncio.wait_for(
                    self.endpoint.recv(), timeout=_RECV_POLL
                )
            except asyncio.TimeoutError:
                continue
            except (ConnectionError, OSError):
                break

            try:
                message = decode(data)
            except ProtocolError as exc:
                logger.debug("ignoring malformed datagram: %s", exc)
                continue

            message_id = message.header.message_id
            if message_id == int(MessageId.COMMAND_ACK):
                try:
                    acks.append(self.adapter.parse_ack(message))
                except (AdapterError, MessageError) as exc:
                    logger.debug("ignoring bad ack: %s", exc)
                continue

            if message_id == int(MessageId.VEHICLE_STATE):
                try:
                    report = self.adapter.parse_state(message)
                except (AdapterError, MessageError) as exc:
                    logger.debug("ignoring bad state: %s", exc)
                    continue
                reports.append(report)
                while index < len(steps) and steps[index].at <= report.sim_time:
                    await self._send_step(index)
                    index += 1

        return CucsResult(
            reports=tuple(reports),
            acks=tuple(acks),
            timed_out=timed_out,
        )


__all__ = ["CucsClient", "CucsResult"]
````

## 19. `src/carrier_sim/demo.py`

````python
"""Offline demo runner: replay a scenario through a :class:`Bridge`.

Produces a deterministic, ASCII log of acks, events and telemetry and
classifies the outcome of the run.  No sockets are involved.
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from .bridge import Bridge
from .config import SimConfig
from .messages import (
    Command,
    CommandAck,
    Event,
    EventType,
    Mode,
    StateReport,
)
from .scenario import Scenario, ScenarioStep

logger = logging.getLogger(__name__)

_MAX_ITERATIONS = 1_000_000

# Terminal event -> reported outcome, in priority order.
_OUTCOME_PRIORITY: tuple[tuple[EventType, str], ...] = (
    (EventType.CRASH, "CRASH"),
    (EventType.TOUCHDOWN_ARRESTED, "ARRESTED"),
    (EventType.BOLTER, "BOLTER"),
    (EventType.WAVEOFF, "WAVEOFF"),
    (EventType.GO_AROUND_INITIATED, "GO_AROUND"),
    (EventType.CATAPULT_LAUNCH, "TAKEOFF"),
)


@dataclass(frozen=True)
class DemoResult:
    """Everything observed during a demo run."""

    scenario: Scenario
    outcome: str
    final_state: StateReport
    events: tuple[Event, ...]
    reports: tuple[StateReport, ...]
    log_path: Path | None
    acks: tuple[CommandAck, ...] = ()


def _format_ack(t: float, ack: CommandAck) -> str:
    return (
        f"t={t:8.2f} ACK    {ack.command.value} "
        f"accepted={ack.accepted} reason={ack.reason}"
    )


def _format_event(event: Event) -> str:
    return f"t={event.sim_time:8.2f} EVENT  {event.type.value:<22} detail={event.detail}"


def _format_state(t: float, report: StateReport) -> str:
    return (
        f"t={t:8.2f} STATE  mode={report.mode.value} "
        f"x={report.x:.1f} y={report.y:.1f} alt={report.altitude:.1f} "
        f"gs={report.ground_speed:.2f} sink={report.sink_rate:.2f} "
        f"thr={report.throttle:.2f} deck={report.deck_state.value} "
        f"clr={report.clearance.value}"
    )


def classify_outcome(events: list[Event] | tuple[Event, ...]) -> str:
    """Map observed events to the demo outcome label (priority ordered)."""

    present = {event.type for event in events}
    for event_type, outcome in _OUTCOME_PRIORITY:
        if event_type in present:
            return outcome
    return "TIMEOUT"


def _make_command(step: ScenarioStep, index: int) -> Command:
    return Command(
        type=step.command,
        params=dict(step.params),
        sequence=index + 1,
        issued_at=time.time(),
    )


def run_demo(
    config: SimConfig,
    scenario: Scenario,
    log_path: Path | None = None,
    out: Callable[[str], None] | None = None,
) -> DemoResult:
    """Run ``scenario`` against a fresh bridge and optionally write a log."""

    lines: list[str] = []

    def emit(line: str) -> None:
        lines.append(line)
        if out is not None:
            out(line)

    bridge = Bridge(config)
    state = bridge.reset(scenario.initial)
    reports: list[StateReport] = [state]
    events: list[Event] = list(state.events)
    acks: list[CommandAck] = []

    emit("# carrier-stanag-sim demo")
    emit(
        f"scenario={scenario.name} initial={scenario.initial} "
        f"duration_s={scenario.duration_s} time_scale={config.time_scale}"
    )
    for event in state.events:
        emit(_format_event(event))

    real_dt = config.telemetry_interval / config.time_scale
    step_index = 0
    iterations = 0
    crashed = state.mode is Mode.CRASH

    # Dispatch any commands that are already due at t=0.
    step_index = _dispatch_due(
        scenario, step_index, state.sim_time, bridge, emit, acks
    )
    emit(_format_state(state.sim_time, state))

    while state.sim_time < scenario.duration_s and not crashed:
        if iterations >= _MAX_ITERATIONS:  # pragma: no cover - defensive
            logger.warning("demo hit the iteration cap")
            break

        state = bridge.advance(real_dt)
        reports.append(state)
        for event in state.events:
            emit(_format_event(event))
            events.append(event)
        emit(_format_state(state.sim_time, state))
        iterations += 1

        if state.mode is Mode.CRASH:
            crashed = True
            continue

        step_index = _dispatch_due(
            scenario, step_index, state.sim_time, bridge, emit, acks
        )

    tail = bridge.flush()
    state = tail
    if tail.events:
        reports.append(tail)
    for event in tail.events:
        emit(_format_event(event))
        events.append(event)

    outcome = classify_outcome(events)
    final = state
    emit(
        f"RESULT {outcome} sim_time={final.sim_time:.2f} "
        f"x={final.x:.1f} y={final.y:.1f} alt={final.altitude:.1f}"
    )

    result = DemoResult(
        scenario=scenario,
        outcome=outcome,
        final_state=final,
        events=tuple(events),
        reports=tuple(reports),
        log_path=log_path,
        acks=tuple(acks),
    )

    if log_path is not None:
        path = Path(log_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    return result


def _dispatch_due(
    scenario: Scenario,
    step_index: int,
    sim_time: float,
    bridge: Bridge,
    emit: Callable[[str], None],
    acks: list[CommandAck],
) -> int:
    """Send every step with ``at <= sim_time`` in file order; return new index."""

    while step_index < len(scenario.steps):
        step = scenario.steps[step_index]
        if step.at > sim_time:
            break
        ack = bridge.handle_command(_make_command(step, step_index))
        acks.append(ack)
        emit(_format_ack(sim_time, ack))
        step_index += 1
    return step_index


__all__ = ["DemoResult", "classify_outcome", "run_demo"]
````

## 20. `src/carrier_sim/flight/__init__.py`

````python
"""Flight layer: carrier state, dry-run model and experimental FlightGear glue.

The package deliberately depends only on :mod:`carrier_sim.messages` and
:mod:`carrier_sim.config` (never on the ``stanag`` layer).
"""

from __future__ import annotations

from .carrier import CarrierOps
from .dry_run import DryRunFlightModel, classify_lso_call
from .flightgear import (
    FGControls,
    FGState,
    FlightGearModel,
    format_control_line,
    format_state_line,
    parse_control_line,
    parse_state_line,
)
from .model import INITIAL_STATES, FlightModel
from .pattern import CaseIPattern, PatternPhase, PatternTarget

__all__ = [
    "CarrierOps",
    "CaseIPattern",
    "DryRunFlightModel",
    "FGControls",
    "FGState",
    "FlightGearModel",
    "FlightModel",
    "INITIAL_STATES",
    "PatternPhase",
    "PatternTarget",
    "classify_lso_call",
    "format_control_line",
    "format_state_line",
    "parse_control_line",
    "parse_state_line",
]
````

## 21. `src/carrier_sim/flight/carrier.py`

````python
"""Carrier deck / landing-clearance state machine.

``CarrierOps`` owns the two pieces of carrier state the flight layer needs:
whether the deck is available (``CLEAR``/``BUSY``) and the current landing
clearance (``Clearance``).  The dry-run model mutates it through
:meth:`CarrierOps.set_busy` / :meth:`CarrierOps.set_clear` and asks it to
adjudicate landing requests via :meth:`CarrierOps.evaluate_request`.
"""

from __future__ import annotations

import math

from ..config import NM, SimConfig
from ..messages import Clearance, DeckState

__all__ = ["CarrierOps"]

# The approach is flown towards +x, i.e. heading 90 degrees.
APPROACH_HEADING_DEG = 90.0

REASON_CLEARED = "cleared"
REASON_OUT_OF_RANGE = "out of range"
REASON_LATERAL_OFFSET = "lateral offset"
REASON_HEADING_ERROR = "heading error"
REASON_DECK_BUSY = "deck busy"


def wrap180(angle_deg: float) -> float:
    """Wrap an angle difference into ``[-180, 180)`` degrees."""
    return (angle_deg + 180.0) % 360.0 - 180.0


class CarrierOps:
    """Deck availability plus landing-clearance state machine."""

    def __init__(self, config: SimConfig) -> None:
        self._config = config
        self._deck_state: DeckState = DeckState.CLEAR
        self._clearance: Clearance = Clearance.NONE

    # -- read-only properties ------------------------------------------------
    @property
    def config(self) -> SimConfig:
        return self._config

    @property
    def deck_state(self) -> DeckState:
        return self._deck_state

    @property
    def clearance(self) -> Clearance:
        return self._clearance

    # -- explicit state transitions -----------------------------------------
    def reset(self) -> None:
        """Return to a freshly recovered deck: ``CLEAR`` / ``NONE``."""
        self._deck_state = DeckState.CLEAR
        self._clearance = Clearance.NONE

    def set_busy(self) -> None:
        """Mark the deck as occupied (e.g. after an arrested landing)."""
        self._deck_state = DeckState.BUSY

    def set_clear(self) -> None:
        """Mark the deck as available."""
        self._deck_state = DeckState.CLEAR

    def clear_clearance(self) -> None:
        """Drop any active landing clearance."""
        self._clearance = Clearance.NONE

    def grant_clearance(self) -> None:
        """Force a landing clearance (used by the LSO auto-clearance hand-off)."""
        self._clearance = Clearance.GRANTED

    def deny_clearance(self) -> None:
        """Record a denied clearance (e.g. a request made before the groove)."""
        self._clearance = Clearance.DENIED

    # -- request adjudication ------------------------------------------------
    def evaluate_request(
        self,
        *,
        range_m: float,
        lateral_m: float,
        heading_deg: float,
    ) -> tuple[Clearance, str]:
        """Adjudicate a landing request and update the stored clearance.

        Conditions, checked in order: within ``clearance_max_range_nm``,
        lateral offset within ``clearance_max_offset``, heading within
        ``clearance_max_lateral_deg`` of 90 degrees, and the deck ``CLEAR``.

        Returns ``(Clearance.GRANTED, "cleared")`` or
        ``(Clearance.DENIED, reason)``.
        """
        range_m = _finite(range_m, "range_m")
        lateral_m = _finite(lateral_m, "lateral_m")
        heading_deg = _finite(heading_deg, "heading_deg")

        cfg = self._config
        max_range = cfg.clearance_max_range_nm * NM

        if range_m > max_range:
            result = (Clearance.DENIED, REASON_OUT_OF_RANGE)
        elif abs(lateral_m) > cfg.clearance_max_offset:
            result = (Clearance.DENIED, REASON_LATERAL_OFFSET)
        elif abs(wrap180(heading_deg - APPROACH_HEADING_DEG)) > cfg.clearance_max_lateral_deg:
            result = (Clearance.DENIED, REASON_HEADING_ERROR)
        elif self._deck_state is not DeckState.CLEAR:
            result = (Clearance.DENIED, REASON_DECK_BUSY)
        else:
            result = (Clearance.GRANTED, REASON_CLEARED)

        self._clearance = result[0]
        return result


def _finite(value: float, name: str) -> float:
    """Coerce ``value`` to a finite float or raise :class:`ValueError`."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a number")
    result = float(value)
    if not math.isfinite(result):
        raise ValueError(f"{name} must be finite")
    return result
````

## 22. `src/carrier_sim/flight/dry_run.py`

````python
"""Deterministic dry-run point-mass flight model.

This is the workhorse used by every unit test, demo and the in-process
bridge.  It is deliberately a *simplified* kinematic model: first-order
tracking of airspeed, flight-path angle and heading, a fixed 3.5 degree
glideslope onto the deck, and a small mode state machine covering catapult
launch, approach, arrest, bolter, go-around and crash.

Coordinate frame (see :mod:`carrier_sim.messages`): +x down the deck,
+y to the left of the approach centreline, +z altitude in metres.
"""

from __future__ import annotations

import logging
import math
from typing import Optional, Tuple

from ..config import NM, SimConfig
from ..messages import (
    INITIAL_STATES,
    Clearance,
    Command,
    CommandAck,
    CommandType,
    DeckState,
    Event,
    EventType,
    Mode,
    StateReport,
)
from .carrier import CarrierOps, wrap180
from .model import FlightModel
from .pattern import CaseIPattern, PatternPhase

__all__ = ["DryRunFlightModel", "classify_lso_call"]

_LOG = logging.getLogger(__name__)

# -- tuning constants -------------------------------------------------------
_CATAPULT_ACCEL = 25.0  # m/s^2
_TAU_SPEED = 4.0  # s, airspeed tracking
_TAU_GAMMA = 1.0  # s, flight-path tracking
_TAU_HEADING = 1.5  # s, heading tracking
_CLIMB_GAMMA = 8.0  # deg, CLIMB
_GO_AROUND_GAMMA = 5.0  # deg, GO_AROUND / bolter
_CLIMB_SPEED = 75.0  # m/s, CLIMB / GO_AROUND commanded speed
_APPROACH_ALTURE_GAIN = 0.05  # 1/s vertical-position feedback on the glideslope
_LOCALIZER_GAIN = 0.1  # deg/m lateral guidance
_GLIDE_CLAMP = 0.35  # |sin(gamma)| clamp
_VS_CLIMB_LIMIT = 2.0  # m/s, max positive glidepath correction
_CRUISE_ALT_GAIN = 0.02  # deg/m
_CRUISE_GAMMA_LIMIT = 3.0  # deg
# Pattern phases must actually shed altitude between legs (244 -> 203 -> 156 m
# over the available legs) or the aircraft reaches the groove high and the
# glideslope guidance has to dive to capture.  A steeper proportional gain than
# the gentle cruise hold is used so each leg's altitude is reached before the
# transition, keeping the groove hand-off seamless.
_PATTERN_ALT_GAIN = 0.06  # deg/m
_GEAR_RETRACT_ALT = 60.0  # m above deck to retract gear on climb-out
_AIRBORNE_MODES = frozenset(
    {
        Mode.CLIMB,
        Mode.CRUISE,
        Mode.APPROACH,
        Mode.LANDING,
        Mode.PATTERN,
        Mode.GO_AROUND,
    }
)
_DECK_MODES = frozenset({Mode.GROUND, Mode.TAKEOFF, Mode.ROLLOUT})
# Fixed 3/4 NM gate limits from the contract, independent of the (tunable)
# LSO call-classification tolerances so loosening a call tolerance cannot
# loosen the hard safety gate.
_GATE_GLIDESLOPE_M = 15.0
_GATE_LINEUP_M = 8.0
# Fixed airspeed reference for the "power" LSO category (contract: 65 m/s).
_LSO_REFERENCE_SPEED = 65.0
# FINAL_TURN convergence guard lives in CaseIPattern.final_turn_expired().
_LSO_DECK_CLEARED = "cleared approach"
_LSO_HOLD = "hold, deck busy"
_LSO_ROGER_BALL = "roger ball"


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def _as_float_param(params: object, key: str) -> Optional[float]:
    """Return ``params[key]`` as a finite float, or ``None`` if invalid."""
    if not hasattr(params, "get"):
        return None
    value = params.get(key)  # type: ignore[union-attr]
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    result = float(value)
    if not math.isfinite(result):
        return None
    return result


def classify_lso_call(
    *,
    altitude: float,
    alt_des: float,
    y: float,
    airspeed: float,
    config: SimConfig,
) -> str:
    """Classify the LSO call for the current groove state.

    Categories are checked in order: glideslope (high/low), lineup
    (left/right), power, then ``"roger ball"`` when established.
    """

    if not (
        math.isfinite(altitude)
        and math.isfinite(alt_des)
        and math.isfinite(y)
        and math.isfinite(airspeed)
    ):
        # Non-finite state cannot be adjudicated; report "power" rather than
        # silently accepting it as an established "roger ball".
        return "power"
    if abs(altitude - alt_des) > config.lso_glideslope_tolerance_m:
        return "high" if altitude > alt_des else "low"
    if abs(y) > config.lso_lineup_tolerance_m:
        return "lineup left" if y > 0.0 else "lineup right"
    if abs(airspeed - _LSO_REFERENCE_SPEED) > config.lso_speed_tolerance:
        return "power"
    return _LSO_ROGER_BALL


class DryRunFlightModel(FlightModel):
    """A one-dimensional point-mass model of a carrier approach."""

    def __init__(self, config: SimConfig) -> None:
        self.config = config
        self.sim_time = 0.0
        self.carrier = CarrierOps(config)
        self._events: list[Event] = []
        # dynamic state (all SI, degrees for angles)
        self._mode: Mode = Mode.GROUND
        self._x = 0.0
        self._y = 0.0
        self._altitude = config.deck_altitude
        self._airspeed = 0.0
        self._ground_speed = 0.0
        self._sink_rate = 0.0
        self._heading = 90.0
        self._flight_path = 0.0
        self._throttle = 0.0
        self._gear_down = True
        self._flaps = 0.0
        # command state
        self._speed_cmd = 0.0
        self._heading_cmd: Optional[float] = None
        self._target_alt = config.pattern_altitude
        self._nav_target: Optional[Tuple[float, float]] = None
        # CASE I pattern / LSO state
        self._pattern: Optional[CaseIPattern] = None
        self._pattern_handoff = False
        self._lso_last_call = ""
        self._lso_last_time = -math.inf
        self.reset("final")

    # -- read-only view ------------------------------------------------------
    @property
    def mode(self) -> Mode:
        return self._mode

    # -- reset ---------------------------------------------------------------
    def reset(self, initial: str = "final") -> None:
        """Reset to ``deck``, ``final`` or ``airborne``; unknown -> ValueError."""
        if initial not in INITIAL_STATES:
            raise ValueError(
                f"unknown initial state {initial!r}; expected one of "
                f"{sorted(INITIAL_STATES)}"
            )
        cfg = self.config
        self.sim_time = 0.0
        self._events = []
        self.carrier.reset()
        self._heading_cmd = None
        self._target_alt = cfg.pattern_altitude
        self._nav_target = None
        self._pattern = None
        self._pattern_handoff = False
        self._lso_last_call = ""
        self._lso_last_time = -math.inf

        if initial == "deck":
            self._mode = Mode.GROUND
            self._x = -80.0
            self._y = 0.0
            self._altitude = cfg.deck_altitude
            self._airspeed = 0.0
            self._ground_speed = 0.0
            self._heading = 90.0
            self._flight_path = 0.0
            self._throttle = 0.0
            self._gear_down = True
            self._flaps = 0.0
            self._speed_cmd = 0.0
            self._sink_rate = 0.0
        elif initial == "final":
            self._mode = Mode.APPROACH
            self._x = -3.0 * NM
            self._y = 0.0
            self._altitude = self._glide_altitude(self._x)
            self._airspeed = cfg.approach_airspeed
            self._ground_speed = max(0.0, cfg.approach_airspeed - cfg.wind_over_deck)
            self._heading = 90.0
            self._flight_path = -cfg.glideslope_deg
            self._throttle = 0.45
            self._gear_down = True
            self._flaps = 30.0
            self._speed_cmd = cfg.approach_airspeed
            self._sink_rate = -self._ground_speed * math.sin(
                math.radians(self._flight_path)
            )
        elif initial == "initial":
            # Start of the CASE I initial leg, 2.5 NM abeam the stern.
            self._mode = Mode.CRUISE
            self._x = -cfg.pattern_initial_range_nm * NM
            self._y = 0.0
            self._altitude = cfg.pattern_initial_altitude
            self._airspeed = cfg.pattern_initial_speed
            self._ground_speed = max(
                0.0, cfg.pattern_initial_speed - cfg.wind_over_deck
            )
            self._heading = 90.0
            self._flight_path = 0.0
            self._throttle = 0.55
            self._gear_down = False
            self._flaps = 0.0
            self._speed_cmd = cfg.pattern_initial_speed
            self._sink_rate = 0.0
        else:  # airborne
            self._mode = Mode.CRUISE
            self._x = -8.0 * NM
            self._y = 0.0
            self._altitude = 600.0
            self._airspeed = 80.0
            self._ground_speed = 68.0
            self._heading = 90.0
            self._flight_path = 0.0
            self._throttle = 0.6
            self._gear_down = False
            self._flaps = 0.0
            self._speed_cmd = 80.0
            self._sink_rate = 0.0

        self._append_event(EventType.RESET, "")

    # -- command handling ----------------------------------------------------
    def apply_command(self, command: Command) -> CommandAck:
        """Apply a single command and return its acknowledgement."""
        if not isinstance(command.type, CommandType):
            return self._ack(command, False, "unknown command")
        if self._mode is Mode.CRASH and command.type is not CommandType.RESET:
            return self._reject(command, "aircraft crashed")

        handler = _COMMAND_HANDLERS.get(command.type)
        if handler is None:  # pragma: no cover - every enum member is mapped
            return self._ack(command, False, "unsupported command")
        return handler(self, command)

    def _ack(self, command: Command, accepted: bool, reason: str = "") -> CommandAck:
        return CommandAck(
            sequence=command.sequence,
            command=command.type,
            accepted=accepted,
            reason=reason,
        )

    def _reject(self, command: Command, reason: str) -> CommandAck:
        return self._ack(command, False, reason)

    def _cmd_reset(self, command: Command) -> CommandAck:
        initial = "final"
        params = command.params
        if hasattr(params, "get") and params.get("initial") is not None:  # type: ignore[union-attr]
            initial = params["initial"]  # type: ignore[index]
        self.reset(initial)  # raises ValueError on an unknown initial state
        return self._ack(command, True, "reset")

    def _cmd_takeoff(self, command: Command) -> CommandAck:
        if self._mode is not Mode.GROUND:
            return self._reject(command, "not on deck")
        cfg = self.config
        self._mode = Mode.TAKEOFF
        self._throttle = 1.0
        self._speed_cmd = cfg.catapult_end_speed
        # A catapult launch starts from the shuttle, not from wherever the
        # previous rollout stopped on deck.
        self._x = cfg.deck_x_min + 20.0
        self._y = 0.0
        self._altitude = cfg.deck_altitude
        self._airspeed = 0.0
        self._ground_speed = 0.0
        self._heading = 90.0
        self._flight_path = 0.0
        self._sink_rate = 0.0
        self._append_event(EventType.CATAPULT_LAUNCH, "catapult")
        return self._ack(command, True, "catapult")

    def _cmd_set_speed(self, command: Command) -> CommandAck:
        if self._mode not in _AIRBORNE_MODES:
            return self._reject(command, "aircraft on deck")
        if self._mode is Mode.PATTERN:
            return self._reject(command, "pattern active")
        if self._mode in (Mode.CLIMB, Mode.GO_AROUND):
            return self._reject(command, "climb-out guidance active")
        airspeed = _as_float_param(command.params, "airspeed")
        if airspeed is None or airspeed < 0.0:
            return self._reject(command, "invalid airspeed")
        self._speed_cmd = airspeed
        return self._ack(command, True, "accepted")

    def _cmd_set_heading(self, command: Command) -> CommandAck:
        if self._mode not in _AIRBORNE_MODES:
            return self._reject(command, "aircraft on deck")
        if self._mode is Mode.PATTERN:
            return self._reject(command, "pattern active")
        if self._mode in (Mode.APPROACH, Mode.LANDING):
            return self._reject(command, "approach guidance active")
        heading = _as_float_param(command.params, "heading_deg")
        if heading is None:
            return self._reject(command, "invalid heading")
        self._heading_cmd = heading % 360.0
        self._nav_target = None
        return self._ack(command, True, "accepted")

    def _cmd_set_altitude(self, command: Command) -> CommandAck:
        if self._mode not in _AIRBORNE_MODES:
            return self._reject(command, "aircraft on deck")
        if self._mode is Mode.PATTERN:
            return self._reject(command, "pattern active")
        if self._mode is not Mode.CRUISE:
            return self._reject(command, "altitude guidance active")
        altitude = _as_float_param(command.params, "altitude")
        if altitude is None:
            return self._reject(command, "invalid altitude")
        self._target_alt = altitude
        return self._ack(command, True, "accepted")

    def _cmd_nav_to(self, command: Command) -> CommandAck:
        if self._mode not in _AIRBORNE_MODES:
            return self._reject(command, "aircraft on deck")
        if self._mode is Mode.PATTERN:
            return self._reject(command, "pattern active")
        if self._mode is not Mode.CRUISE:
            return self._reject(command, "guidance active")
        x = _as_float_param(command.params, "x")
        y = _as_float_param(command.params, "y")
        if x is None or y is None:
            return self._reject(command, "invalid nav target")
        self._nav_target = (x, y)
        self._heading_cmd = None
        return self._ack(command, True, "accepted")

    def _cmd_approach(self, command: Command) -> CommandAck:
        if self._mode not in _AIRBORNE_MODES:
            return self._reject(command, "aircraft on deck")
        if self._mode is not Mode.LANDING:
            self._mode = Mode.APPROACH
        self._gear_down = True
        self._flaps = 30.0
        self._speed_cmd = self.config.approach_airspeed
        self._nav_target = None
        self._heading_cmd = None
        return self._ack(command, True, "accepted")

    def _cmd_request_landing(self, command: Command) -> CommandAck:
        if self._mode in (Mode.GROUND, Mode.ROLLOUT, Mode.TAKEOFF):
            return self._reject(command, "aircraft on deck")
        if self._mode is Mode.CRASH:
            return self._reject(command, "aircraft crashed")
        if (
            self._mode is Mode.PATTERN
            and self._pattern is not None
            and self._pattern.phase is not PatternPhase.GROOVE
        ):
            self.carrier.deny_clearance()
            self._append_event(EventType.CLEARANCE_DENIED, "not established")
            return self._ack(command, True, "not established")
        if self.carrier.clearance is Clearance.GRANTED:
            return self._ack(command, True, "already cleared")

        range_m = math.hypot(self._x, self._y)
        result, reason = self.carrier.evaluate_request(
            range_m=range_m,
            lateral_m=self._y,
            heading_deg=self._heading,
        )
        if result is Clearance.GRANTED:
            self._mode = Mode.LANDING
            self._gear_down = True
            self._flaps = 30.0
            self._speed_cmd = self.config.approach_airspeed
            self._append_event(EventType.CLEARANCE_GRANTED, reason)
        else:
            self._append_event(EventType.CLEARANCE_DENIED, reason)
        return self._ack(command, True, reason)

    def _cmd_go_around(self, command: Command) -> CommandAck:
        if self._mode not in _AIRBORNE_MODES:
            return self._reject(command, "aircraft on deck")
        self._mode = Mode.GO_AROUND
        self.carrier.clear_clearance()
        self.carrier.set_clear()
        self._speed_cmd = _CLIMB_SPEED
        self._throttle = 1.0
        self._nav_target = None
        self._heading_cmd = None
        self._pattern = None
        self._append_event(EventType.GO_AROUND_INITIATED, "")
        return self._ack(command, True, "accepted")

    def _cmd_check_in(self, command: Command) -> CommandAck:
        if not self._is_airborne():
            return self._reject(command, "aircraft on deck")
        detail = (
            _LSO_DECK_CLEARED
            if self.carrier.deck_state is DeckState.CLEAR
            else _LSO_HOLD
        )
        self._append_event(EventType.CHECK_IN, detail)
        return self._ack(command, True, detail)

    def _cmd_enter_pattern(self, command: Command) -> CommandAck:
        if not self._is_airborne():
            return self._reject(command, "aircraft on deck")
        # Entering the pattern drops any stale clearance from a prior approach
        # so the reported state matches an un-cleared pattern.
        self.carrier.clear_clearance()
        self._pattern = CaseIPattern(self.config)
        self._pattern_handoff = False
        self._lso_last_call = ""
        self._lso_last_time = -math.inf
        self._mode = Mode.PATTERN
        self._gear_down = False
        self._flaps = 0.0
        self._throttle = 0.7
        self._speed_cmd = self.config.pattern_initial_speed
        self._heading_cmd = None
        self._nav_target = None
        self._append_event(EventType.PATTERN_PHASE, PatternPhase.INITIAL.value)
        return self._ack(command, True, "accepted")

    def _is_airborne(self) -> bool:
        return self._mode not in _DECK_MODES and self._mode is not Mode.CRASH

    # -- integration ---------------------------------------------------------
    def step(self, dt: float) -> None:
        """Advance ``dt`` seconds of simulated time."""
        if dt <= 0.0 or not math.isfinite(dt):
            raise ValueError("dt must be a positive finite number")
        self.sim_time += dt
        mode = self._mode

        if mode is Mode.CRASH:
            return
        if mode is Mode.GROUND:
            return
        if mode is Mode.TAKEOFF:
            self._step_takeoff(dt)
        elif mode is Mode.ROLLOUT:
            self._step_rollout(dt)
        else:
            self._step_airborne(dt)

    def _glide_altitude(self, x: float) -> float:
        cfg = self.config
        alt = cfg.deck_altitude + math.tan(math.radians(cfg.glideslope_deg)) * (
            cfg.touchdown_aim_x - x
        )
        return max(alt, cfg.deck_altitude)

    def _step_takeoff(self, dt: float) -> None:
        cfg = self.config
        speed = min(self._airspeed + _CATAPULT_ACCEL * dt, cfg.catapult_end_speed)
        self._airspeed = speed
        self._ground_speed = speed
        self._x += speed * dt
        self._sink_rate = 0.0
        self._flight_path = 0.0
        self._altitude = cfg.deck_altitude
        if self._x >= cfg.deck_x_max and self._airspeed >= cfg.catapult_end_speed - 1e-6:
            # Airborne: continue as a climb-out.
            self._mode = Mode.CLIMB
            self._altitude = cfg.deck_altitude
            self._flight_path = 0.0
            self._speed_cmd = _CLIMB_SPEED
            self._throttle = 1.0
            self.carrier.set_clear()

    def _step_rollout(self, dt: float) -> None:
        cfg = self.config
        speed = max(0.0, self._ground_speed - cfg.rollout_decel * dt)
        self._ground_speed = speed
        self._airspeed = speed
        self._x += speed * dt
        self._altitude = cfg.deck_altitude
        self._sink_rate = 0.0
        self._flight_path = 0.0
        if speed <= 0.5:
            self._ground_speed = 0.0
            self._airspeed = 0.0
            self._mode = Mode.GROUND
            self._throttle = 0.0
            self.carrier.clear_clearance()
            self.carrier.set_clear()
            self._append_event(EventType.ROLLOUT_COMPLETE, "")

    def _step_airborne(self, dt: float) -> None:
        cfg = self.config
        mode = self._mode
        airspeed = self._airspeed
        gs = max(0.0, airspeed - cfg.wind_over_deck)
        speed_target, gamma_cmd, psi_cmd, turn_rate = self._guidance(mode, gs)

        # First-order tracking towards the commanded targets.
        airspeed += (speed_target - airspeed) * min(1.0, dt / _TAU_SPEED)
        gamma = self._flight_path + (gamma_cmd - self._flight_path) * min(
            1.0, dt / _TAU_GAMMA
        )
        if turn_rate is not None:
            # Rate-limited reversal (pattern break / final turn): no snap.
            rate_deg_s, direction = turn_rate
            heading = self._heading + rate_deg_s * direction * dt
        else:
            heading = self._heading + wrap180(psi_cmd - self._heading) * min(
                1.0, dt / _TAU_HEADING
            )
        heading %= 360.0

        self._airspeed = max(0.0, airspeed)
        self._flight_path = gamma
        self._heading = heading
        self._ground_speed = max(0.0, self._airspeed - cfg.wind_over_deck)

        # Integrate the point mass.
        gs = self._ground_speed
        rad_gamma = math.radians(gamma)
        rad_psi = math.radians(heading)
        vx = gs * math.cos(rad_gamma) * math.sin(rad_psi)
        vy = gs * math.cos(rad_gamma) * math.cos(rad_psi)
        dz = gs * math.sin(rad_gamma)
        self._x += vx * dt
        self._y += vy * dt
        self._altitude += dz * dt
        self._sink_rate = -dz

        self._post_integration_checks()
        self._pattern_post_step()

    def _guidance(
        self, mode: Mode, gs: float
    ) -> tuple[float, float, float, Optional[tuple[float, int]]]:
        """Return ``(speed_target, gamma_cmd_deg, psi_cmd_deg, turn_rate)``.

        ``turn_rate`` is ``None`` for first-order heading tracking, or a
        ``(rate_deg_s, direction)`` pair for a rate-limited turn.
        """
        cfg = self.config
        if mode is Mode.PATTERN or (
            mode is Mode.LANDING
            and self._pattern is not None
            and self._pattern.phase is PatternPhase.GROOVE
        ):
            return self._pattern_guidance(gs)

        if mode in (Mode.APPROACH, Mode.LANDING):
            alt_des = self._glide_altitude(self._x)
            vs_cmd = -gs * math.tan(math.radians(cfg.glideslope_deg))
            vs_cmd += _APPROACH_ALTURE_GAIN * (alt_des - self._altitude)
            vs_cmd = _clamp(vs_cmd, -cfg.max_descent_rate, _VS_CLIMB_LIMIT)
            ratio = _clamp(vs_cmd / max(gs, 1.0), -_GLIDE_CLAMP, _GLIDE_CLAMP)
            gamma_cmd = math.degrees(math.asin(ratio))
            psi_cmd = _clamp(90.0 + _LOCALIZER_GAIN * self._y, 70.0, 110.0)
            return self._speed_cmd, gamma_cmd, psi_cmd, None

        if mode is Mode.CLIMB:
            return _CLIMB_SPEED, _CLIMB_GAMMA, self._climb_heading(), None
        if mode is Mode.GO_AROUND:
            return _CLIMB_SPEED, _GO_AROUND_GAMMA, self._climb_heading(), None

        # CRUISE
        gamma_cmd = _clamp(
            _CRUISE_ALT_GAIN * (self._target_alt - self._altitude),
            -_CRUISE_GAMMA_LIMIT,
            _CRUISE_GAMMA_LIMIT,
        )
        return self._speed_cmd, gamma_cmd, self._cruise_heading(), None

    # -- CASE I pattern guidance ---------------------------------------------
    def _pattern_guidance(
        self, gs: float
    ) -> tuple[float, float, float, Optional[tuple[float, int]]]:
        """Guidance for the current pattern phase (pre-groove or groove)."""
        pattern = self._pattern
        assert pattern is not None  # only called when a pattern is active

        target = pattern.update(
            x=self._x,
            y=self._y,
            heading_deg=self._heading,
            altitude=self._altitude,
            airspeed=self._airspeed,
            sim_time=self.sim_time,
        )
        entered = pattern.on_phase_change()
        if entered is not None:
            self._append_event(EventType.PATTERN_PHASE, entered.value)

        if pattern.phase is PatternPhase.GROOVE:
            return self._groove_guidance(gs)

        # Abort a FINAL_TURN that cannot converge to the groove condition (the
        # final-turn radius may be too small to recover the break's lateral
        # offset for some valid configs); otherwise the model would circle the
        # pattern forever.
        if pattern.final_turn_expired(self.sim_time):
            self._abort_pattern("pattern")
            return _CLIMB_SPEED, _GO_AROUND_GAMMA, self._climb_heading(), None

        # Altitude hold/tracking through the existing first-order gamma
        # schedule; use the stronger pattern gain so the descent schedule is
        # actually tracked leg-to-leg.
        gamma_cmd = _clamp(
            _PATTERN_ALT_GAIN * (target.altitude - self._altitude),
            -_CRUISE_GAMMA_LIMIT,
            _CRUISE_GAMMA_LIMIT,
        )
        heading_cmd = (
            self._heading if target.heading_deg is None else target.heading_deg
        )
        turn_rate: Optional[tuple[float, int]] = None
        if target.turn_rate_deg_s is not None and target.turn_direction != 0:
            turn_rate = (target.turn_rate_deg_s, target.turn_direction)
        return target.airspeed, gamma_cmd, heading_cmd, turn_rate

    def _groove_guidance(
        self, gs: float
    ) -> tuple[float, float, float, Optional[tuple[float, int]]]:
        """Groove: LSO clearance hand-off plus glideslope/localizer guidance."""
        if not self._pattern_handoff:
            self._pattern_handoff = True
            result, reason = self.carrier.evaluate_request(
                range_m=math.hypot(self._x, self._y),
                lateral_m=self._y,
                heading_deg=self._heading,
            )
            if result is Clearance.GRANTED:
                self._mode = Mode.LANDING
                self._gear_down = True
                self._flaps = 30.0
                self._speed_cmd = self.config.approach_airspeed
                self._append_event(EventType.CLEARANCE_GRANTED, "LSO cleared to land")
                self._emit_lso_call(_LSO_ROGER_BALL)
            else:
                detail = "deck foul" if reason == "deck busy" else reason
                self._abort_pattern(detail)
                return _CLIMB_SPEED, _GO_AROUND_GAMMA, self._climb_heading(), None

        cfg = self.config
        alt_des = self._glide_altitude(self._x)
        vs_cmd = -gs * math.tan(math.radians(cfg.glideslope_deg))
        vs_cmd += _APPROACH_ALTURE_GAIN * (alt_des - self._altitude)
        vs_cmd = _clamp(vs_cmd, -cfg.max_descent_rate, _VS_CLIMB_LIMIT)
        ratio = _clamp(vs_cmd / max(gs, 1.0), -_GLIDE_CLAMP, _GLIDE_CLAMP)
        gamma_cmd = math.degrees(math.asin(ratio))
        # Same localizer law as the straight-in APPROACH guidance.
        psi_cmd = _clamp(90.0 + _LOCALIZER_GAIN * self._y, 70.0, 110.0)
        return self._speed_cmd, gamma_cmd, psi_cmd, None

    def _climb_heading(self) -> float:
        if self._heading_cmd is not None:
            return self._heading_cmd
        return self._heading

    def _cruise_heading(self) -> float:
        if self._nav_target is not None:
            dx = self._nav_target[0] - self._x
            dy = self._nav_target[1] - self._y
            if math.hypot(dx, dy) > 5.0:
                return math.degrees(math.atan2(dx, dy)) % 360.0
        if self._heading_cmd is not None:
            return self._heading_cmd
        return self._heading

    def _post_integration_checks(self) -> None:
        cfg = self.config
        mode = self._mode
        if mode in (Mode.APPROACH, Mode.LANDING) and self._altitude <= cfg.deck_altitude + 1e-6:
            self._handle_touchdown()
        elif self._altitude <= 0.0:
            self._handle_sea_crash()
        elif mode is Mode.CLIMB and self._altitude >= cfg.pattern_altitude:
            self._mode = Mode.CRUISE
            self._gear_down = False
            self._flaps = 0.0
        elif mode is Mode.GO_AROUND and self._altitude >= cfg.pattern_altitude:
            self._mode = Mode.CRUISE
            self._gear_down = False
            self._flaps = 0.0
        elif mode in (Mode.CLIMB, Mode.GO_AROUND) and self._altitude > cfg.deck_altitude + _GEAR_RETRACT_ALT:
            self._gear_down = False
            self._flaps = 0.0

    def _handle_touchdown(self) -> None:
        cfg = self.config
        on_deck = (
            cfg.deck_x_min <= self._x <= cfg.deck_x_max
            and abs(self._y) <= cfg.deck_half_width
        )
        if not on_deck:
            if self._altitude <= 0.0:
                self._handle_sea_crash()
            return

        if self.carrier.deck_state is not DeckState.CLEAR:
            self._bolter("deck busy")
            return
        if self.carrier.clearance is not Clearance.GRANTED:
            self._bolter("no clearance")
            return
        if self._sink_rate > cfg.crash_sink:
            self._crash("hard landing")
            return
        low, high = cfg.touchdown_zone
        lined_up = abs(self._y) <= cfg.lineup_half_width
        in_zone = low <= self._x <= high
        if self._sink_rate <= cfg.max_touchdown_sink and lined_up and in_zone:
            self._arrest()
            return
        self._bolter("missed wires")

    def _arrest(self) -> None:
        cfg = self.config
        self._altitude = cfg.deck_altitude
        self._mode = Mode.ROLLOUT
        self._flight_path = 0.0
        self._sink_rate = 0.0
        self._throttle = 0.0
        wire = min(cfg.arresting_wires_x, key=lambda w: abs(w - self._x))
        index = cfg.arresting_wires_x.index(wire) + 1
        self._append_event(EventType.TOUCHDOWN_ARRESTED, f"wire-{index}")
        self.carrier.set_busy()
        self.carrier.clear_clearance()
        self._pattern = None

    def _bolter(self, detail: str) -> None:
        cfg = self.config
        self._mode = Mode.GO_AROUND
        self.carrier.clear_clearance()
        self.carrier.set_clear()
        self._append_event(EventType.BOLTER, detail)
        # Snap into the go-around attitude so the wave-off climbs away.
        self._altitude = max(self._altitude, cfg.deck_altitude)
        self._flight_path = _GO_AROUND_GAMMA
        self._airspeed = max(self._airspeed, _CLIMB_SPEED)
        self._speed_cmd = _CLIMB_SPEED
        self._throttle = 1.0
        self._sink_rate = 0.0
        self._heading_cmd = None
        self._nav_target = None
        self._pattern = None

    def _handle_sea_crash(self) -> None:
        self._mode = Mode.CRASH
        self._pattern = None
        self._airspeed = 0.0
        self._ground_speed = 0.0
        self._sink_rate = 0.0
        self._throttle = 0.0
        self._append_event(EventType.CRASH, "sea")

    def _crash(self, detail: str) -> None:
        self._mode = Mode.CRASH
        self._pattern = None
        self._airspeed = 0.0
        self._ground_speed = 0.0
        self._sink_rate = 0.0
        self._throttle = 0.0
        self._append_event(EventType.CRASH, detail)

    # -- pattern gate / LSO calls -------------------------------------------
    def _abort_pattern(self, detail: str) -> None:
        """Wave off out of the pattern: GO_AROUND, clear clearance, free deck."""
        self._append_event(EventType.WAVEOFF, detail)
        self._mode = Mode.GO_AROUND
        self.carrier.clear_clearance()
        self.carrier.set_clear()
        self._speed_cmd = _CLIMB_SPEED
        self._throttle = 1.0
        self._heading_cmd = None
        self._nav_target = None
        self._pattern = None

    def _pattern_post_step(self) -> None:
        """Run the 3/4 NM wave-off gate and periodic LSO calls in the groove."""
        pattern = self._pattern
        if pattern is None or pattern.phase is not PatternPhase.GROOVE:
            return
        if self._mode is not Mode.LANDING:
            return

        cfg = self.config
        alt_des = self._glide_altitude(self._x)
        # A non-finite state cannot be adjudicated; treat it as a gate failure
        # rather than letting NaN comparisons silently disable the wave-off.
        if not (math.isfinite(self._altitude) and math.isfinite(self._y)):
            self._abort_pattern("gate")
            return
        distance = cfg.touchdown_aim_x - self._x
        if distance <= cfg.lso_gate_nm * NM:
            off_glide = abs(self._altitude - alt_des) > _GATE_GLIDESLOPE_M
            off_lineup = abs(self._y) > _GATE_LINEUP_M
            if (
                self.carrier.clearance is not Clearance.GRANTED
                or self.carrier.deck_state is not DeckState.CLEAR
                or off_glide
                or off_lineup
            ):
                self._abort_pattern("gate")
                return

        self._maybe_lso_call(alt_des)

    def _maybe_lso_call(self, alt_des: float) -> None:
        cfg = self.config
        if self.sim_time - self._lso_last_time < cfg.lso_call_interval:
            return
        category = classify_lso_call(
            altitude=self._altitude,
            alt_des=alt_des,
            y=self._y,
            airspeed=self._airspeed,
            config=cfg,
        )
        if category != self._lso_last_call:
            self._emit_lso_call(category)

    def _emit_lso_call(self, category: str) -> None:
        self._lso_last_call = category
        self._lso_last_time = self.sim_time
        self._append_event(EventType.LSO_CALL, category)

    # -- events / snapshot ---------------------------------------------------
    def _append_event(self, event_type: EventType, detail: str = "") -> None:
        self._events.append(
            Event(type=event_type, detail=detail, sim_time=self.sim_time)
        )

    def snapshot(self) -> StateReport:
        """Return the current state and drain accumulated events."""
        events = tuple(self._events)
        self._events.clear()
        return StateReport(
            sim_time=self.sim_time,
            mode=self._mode,
            x=self._x,
            y=self._y,
            altitude=self._altitude,
            airspeed=self._airspeed,
            ground_speed=self._ground_speed,
            sink_rate=self._sink_rate,
            heading_deg=self._heading % 360.0,
            flight_path_deg=self._flight_path,
            throttle=_clamp(self._throttle, 0.0, 1.0),
            gear_down=self._gear_down,
            flaps_deg=self._flaps,
            deck_state=self.carrier.deck_state,
            clearance=self.carrier.clearance,
            events=events,
        )


# Command dispatch table (populated after the methods are defined so the
# class body stays readable).
_COMMAND_HANDLERS = {
    CommandType.RESET: DryRunFlightModel._cmd_reset,
    CommandType.TAKEOFF: DryRunFlightModel._cmd_takeoff,
    CommandType.SET_SPEED: DryRunFlightModel._cmd_set_speed,
    CommandType.SET_HEADING: DryRunFlightModel._cmd_set_heading,
    CommandType.SET_ALTITUDE: DryRunFlightModel._cmd_set_altitude,
    CommandType.NAV_TO: DryRunFlightModel._cmd_nav_to,
    CommandType.APPROACH: DryRunFlightModel._cmd_approach,
    CommandType.REQUEST_LANDING: DryRunFlightModel._cmd_request_landing,
    CommandType.GO_AROUND: DryRunFlightModel._cmd_go_around,
    CommandType.CHECK_IN: DryRunFlightModel._cmd_check_in,
    CommandType.ENTER_PATTERN: DryRunFlightModel._cmd_enter_pattern,
}
````

## 23. `src/carrier_sim/flight/flightgear.py`

````python
"""Experimental FlightGear bridge (``generic`` text I/O, not binary FGNet).

This module is *experimental* and is not used by the demo or the in-process
tests.  It contains:

* a tiny text codec for FlightGear's ``generic`` protocol (11 whitespace
  separated state fields in, 6 control fields out), and
* :class:`FlightGearModel`, a thin adapter that reports the last received
  FlightGear state as a :class:`~carrier_sim.messages.StateReport` and reuses
  :class:`~carrier_sim.flight.carrier.CarrierOps` for landing clearance.

No network I/O happens here; callers own the socket.
"""

from __future__ import annotations

import logging
import math
from dataclasses import dataclass
from typing import Optional, Tuple

from ..config import NM, SimConfig
from ..messages import (
    INITIAL_STATES,
    Clearance,
    Command,
    CommandAck,
    CommandType,
    DeckState,
    Event,
    EventType,
    Mode,
    StateReport,
)
from .carrier import CarrierOps

__all__ = [
    "FGState",
    "FGControls",
    "FlightGearModel",
    "format_control_line",
    "format_state_line",
    "parse_control_line",
    "parse_state_line",
]

_LOG = logging.getLogger(__name__)

EARTH_RADIUS_M = 6_371_000.0
_FT_TO_M = 0.3048
_KT_TO_MPS = 0.514444
_FPM_TO_MPS = 0.00508  # 0.3048 / 60
_STATE_FIELD_COUNT = 11
_CONTROL_FIELD_COUNT = 6


@dataclass(frozen=True)
class FGState:
    """One decoded FlightGear state line (imperial units as sent)."""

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

    @property
    def altitude_m(self) -> float:
        return self.altitude_ft * _FT_TO_M

    @property
    def airspeed_mps(self) -> float:
        return self.airspeed_kt * _KT_TO_MPS

    @property
    def sink_rate_mps(self) -> float:
        """Positive when descending (FlightGear reports positive climbing)."""
        return -self.vertical_speed_fpm * _FPM_TO_MPS


@dataclass(frozen=True)
class FGControls:
    """One encoded control line (FlightGear ``generic`` output)."""

    throttle: float
    elevator: float
    aileron: float
    rudder: float
    gear_down: bool
    flaps_deg: float


def _parse_gear(token: str) -> bool:
    if token == "1":
        return True
    if token == "0":
        return False
    raise ValueError(f"gear field must be 0 or 1, got {token!r}")


def parse_state_line(line: str) -> FGState:
    """Decode an 11-field FlightGear state line.

    Raises :class:`ValueError` on a wrong field count or a non-numeric field.
    """
    fields = line.split()
    if len(fields) != _STATE_FIELD_COUNT:
        raise ValueError(
            f"state line needs {_STATE_FIELD_COUNT} fields, got {len(fields)}"
        )
    try:
        altitude_ft = float(fields[0])
        latitude_deg = float(fields[1])
        longitude_deg = float(fields[2])
        airspeed_kt = float(fields[3])
        vertical_speed_fpm = float(fields[4])
        heading_deg = float(fields[5])
        pitch_deg = float(fields[6])
        roll_deg = float(fields[7])
        gear_down = _parse_gear(fields[8])
        flaps_deg = float(fields[9])
        throttle = float(fields[10])
    except ValueError as exc:
        raise ValueError(f"malformed state line: {exc}") from exc
    return FGState(
        altitude_ft=altitude_ft,
        latitude_deg=latitude_deg,
        longitude_deg=longitude_deg,
        airspeed_kt=airspeed_kt,
        vertical_speed_fpm=vertical_speed_fpm,
        heading_deg=heading_deg,
        pitch_deg=pitch_deg,
        roll_deg=roll_deg,
        gear_down=gear_down,
        flaps_deg=flaps_deg,
        throttle=throttle,
    )


def format_state_line(state: FGState) -> str:
    """Encode a state as an 11-field, whitespace separated line (no newline)."""
    return " ".join(
        (
            f"{state.altitude_ft:.6f}",
            f"{state.latitude_deg:.9f}",
            f"{state.longitude_deg:.9f}",
            f"{state.airspeed_kt:.6f}",
            f"{state.vertical_speed_fpm:.6f}",
            f"{state.heading_deg:.6f}",
            f"{state.pitch_deg:.6f}",
            f"{state.roll_deg:.6f}",
            "1" if state.gear_down else "0",
            f"{state.flaps_deg:.6f}",
            f"{state.throttle:.6f}",
        )
    )


def format_control_line(controls: FGControls) -> bytes:
    """Encode controls as six ASCII fields plus a trailing newline."""
    line = " ".join(
        (
            f"{controls.throttle:.6f}",
            f"{controls.elevator:.6f}",
            f"{controls.aileron:.6f}",
            f"{controls.rudder:.6f}",
            "1" if controls.gear_down else "0",
            f"{controls.flaps_deg:.6f}",
        )
    )
    return (line + "\n").encode("ascii")


def parse_control_line(line: str) -> FGControls:
    """Decode a six-field control line; raises :class:`ValueError` when invalid."""
    fields = line.split()
    if len(fields) != _CONTROL_FIELD_COUNT:
        raise ValueError(
            f"control line needs {_CONTROL_FIELD_COUNT} fields, got {len(fields)}"
        )
    try:
        return FGControls(
            throttle=float(fields[0]),
            elevator=float(fields[1]),
            aileron=float(fields[2]),
            rudder=float(fields[3]),
            gear_down=_parse_gear(fields[4]),
            flaps_deg=float(fields[5]),
        )
    except ValueError as exc:
        raise ValueError(f"malformed control line: {exc}") from exc


class FlightGearModel:
    """Experimental :class:`FlightModel`-shaped wrapper around FlightGear.

    It does not integrate dynamics; :meth:`update_state` ingests a decoded
    FlightGear state and :meth:`snapshot` reports it back in the internal
    schema.  Modes and clearance are driven by the received commands.
    """

    def __init__(self, config: SimConfig) -> None:
        self.config = config
        self.sim_time = 0.0
        self.carrier = CarrierOps(config)
        self._events: list[Event] = []
        self._state: Optional[FGState] = None
        self._mode: Mode = Mode.APPROACH
        self._x = -3.0 * NM
        self._y = 0.0
        self._altitude = config.deck_altitude
        self._airspeed = config.approach_airspeed
        self._ground_speed = max(0.0, config.approach_airspeed - config.wind_over_deck)
        self._sink_rate = 0.0
        self._heading = 90.0
        self._flight_path = -config.glideslope_deg
        self._throttle = 0.45
        self._gear_down = True
        self._flaps = 30.0
        self._speed_cmd = config.approach_airspeed
        self.reset("final")

    # -- state ingestion -----------------------------------------------------
    def update_state(self, state: FGState) -> None:
        """Adopt the newest FlightGear state and map it into the local frame."""
        cfg = self.config
        self._state = state
        self._altitude = state.altitude_m
        self._airspeed = state.airspeed_mps
        self._ground_speed = max(0.0, state.airspeed_mps - cfg.wind_over_deck)
        self._sink_rate = state.sink_rate_mps
        self._heading = state.heading_deg % 360.0
        self._flight_path = state.pitch_deg
        self._throttle = state.throttle
        self._gear_down = state.gear_down
        self._flaps = state.flaps_deg
        self._x, self._y = self._local_offset(
            state.latitude_deg, state.longitude_deg
        )

    def _local_offset(self, lat_deg: float, lon_deg: float) -> Tuple[float, float]:
        cfg = self.config
        x = (
            math.radians(lon_deg - cfg.carrier_lon_deg)
            * EARTH_RADIUS_M
            * math.cos(math.radians(cfg.carrier_lat_deg))
        )
        y = math.radians(lat_deg - cfg.carrier_lat_deg) * EARTH_RADIUS_M
        return x, y

    # -- FlightModel-ish surface --------------------------------------------
    def reset(self, initial: str = "final") -> None:
        """Reset the wrapper; does not reset the external simulator."""
        if initial not in INITIAL_STATES:
            raise ValueError(
                f"unknown initial state {initial!r}; expected one of "
                f"{sorted(INITIAL_STATES)}"
            )
        cfg = self.config
        self.sim_time = 0.0
        self._events = []
        self.carrier.reset()
        self._state = None
        self._speed_cmd = cfg.approach_airspeed if initial == "final" else 80.0
        if initial == "deck":
            self._mode = Mode.GROUND
            self._x, self._y = -80.0, 0.0
            self._altitude = cfg.deck_altitude
            self._airspeed, self._ground_speed = 0.0, 0.0
            self._sink_rate = 0.0
            self._heading, self._flight_path = 90.0, 0.0
            self._throttle, self._gear_down, self._flaps = 0.0, True, 0.0
            self._speed_cmd = 0.0
        elif initial == "final":
            self._mode = Mode.APPROACH
            self._x, self._y = -3.0 * NM, 0.0
            self._altitude = cfg.deck_altitude + math.tan(
                math.radians(cfg.glideslope_deg)
            ) * (cfg.touchdown_aim_x - self._x)
            self._airspeed = cfg.approach_airspeed
            self._ground_speed = max(0.0, cfg.approach_airspeed - cfg.wind_over_deck)
            self._sink_rate = self._ground_speed * math.sin(
                math.radians(cfg.glideslope_deg)
            )
            self._heading, self._flight_path = 90.0, -cfg.glideslope_deg
            self._throttle, self._gear_down, self._flaps = 0.45, True, 30.0
        else:  # airborne
            self._mode = Mode.CRUISE
            self._x, self._y = -8.0 * NM, 0.0
            self._altitude = 600.0
            self._airspeed, self._ground_speed = 80.0, 68.0
            self._sink_rate = 0.0
            self._heading, self._flight_path = 90.0, 0.0
            self._throttle, self._gear_down, self._flaps = 0.6, False, 0.0
        self._append_event(EventType.RESET, "")

    def apply_command(self, command: Command) -> CommandAck:
        """Apply a command; only mode/clearance logic, no dynamics."""
        if not isinstance(command.type, CommandType):
            return CommandAck(command.sequence, command.type, False, "unknown command")
        handler = _FG_HANDLERS.get(command.type)
        if handler is None:  # pragma: no cover
            return CommandAck(command.sequence, command.type, False, "unsupported")
        return handler(self, command)

    def _airborne(self) -> bool:
        return self._mode not in (Mode.GROUND, Mode.ROLLOUT, Mode.TAKEOFF) and (
            self._mode is not Mode.CRASH
        )

    def step(self, dt: float) -> None:
        """Advance the local clock; dynamics come from :meth:`update_state`."""
        if dt <= 0.0 or not math.isfinite(dt):
            raise ValueError("dt must be a positive finite number")
        self.sim_time += dt

    def snapshot(self) -> StateReport:
        """Return the last received state, draining accumulated events."""
        events = tuple(self._events)
        self._events.clear()
        deck_state = (
            DeckState.BUSY if self._mode is Mode.LANDING else self.carrier.deck_state
        )
        return StateReport(
            sim_time=self.sim_time,
            mode=self._mode,
            x=self._x,
            y=self._y,
            altitude=self._altitude,
            airspeed=self._airspeed,
            ground_speed=self._ground_speed,
            sink_rate=self._sink_rate,
            heading_deg=self._heading % 360.0,
            flight_path_deg=self._flight_path,
            throttle=max(0.0, min(1.0, self._throttle)),
            gear_down=self._gear_down,
            flaps_deg=self._flaps,
            deck_state=deck_state,
            clearance=self.carrier.clearance,
            events=events,
        )

    # -- command handlers ----------------------------------------------------
    def _append_event(self, event_type: EventType, detail: str = "") -> None:
        self._events.append(
            Event(type=event_type, detail=detail, sim_time=self.sim_time)
        )

    def _cmd_reset(self, command: Command) -> CommandAck:
        initial = "final"
        params = command.params
        if hasattr(params, "get") and params.get("initial") is not None:  # type: ignore[union-attr]
            initial = params["initial"]  # type: ignore[index]
        self.reset(initial)
        return CommandAck(command.sequence, command.type, True, "reset")

    def _cmd_takeoff(self, command: Command) -> CommandAck:
        if self._mode is not Mode.GROUND:
            return CommandAck(command.sequence, command.type, False, "not on deck")
        self._mode = Mode.TAKEOFF
        self._append_event(EventType.CATAPULT_LAUNCH, "catapult")
        return CommandAck(command.sequence, command.type, True, "catapult")

    def _cmd_approach(self, command: Command) -> CommandAck:
        if not self._airborne():
            return CommandAck(command.sequence, command.type, False, "aircraft on deck")
        if self._mode is not Mode.LANDING:
            self._mode = Mode.APPROACH
        self._gear_down = True
        self._flaps = 30.0
        return CommandAck(command.sequence, command.type, True, "accepted")

    def _cmd_request_landing(self, command: Command) -> CommandAck:
        if not self._airborne():
            return CommandAck(command.sequence, command.type, False, "aircraft on deck")
        if self.carrier.clearance is Clearance.GRANTED:
            return CommandAck(command.sequence, command.type, True, "already cleared")
        result, reason = self.carrier.evaluate_request(
            range_m=math.hypot(self._x, self._y),
            lateral_m=self._y,
            heading_deg=self._heading,
        )
        if result is Clearance.GRANTED:
            self._mode = Mode.LANDING
            self._append_event(EventType.CLEARANCE_GRANTED, reason)
        else:
            self._append_event(EventType.CLEARANCE_DENIED, reason)
        return CommandAck(command.sequence, command.type, True, reason)

    def _cmd_go_around(self, command: Command) -> CommandAck:
        if not self._airborne():
            return CommandAck(command.sequence, command.type, False, "aircraft on deck")
        self._mode = Mode.GO_AROUND
        self.carrier.clear_clearance()
        self.carrier.set_clear()
        self._append_event(EventType.GO_AROUND_INITIATED, "")
        return CommandAck(command.sequence, command.type, True, "accepted")

    def _cmd_generic(self, command: Command) -> CommandAck:
        if not self._airborne():
            return CommandAck(command.sequence, command.type, False, "aircraft on deck")
        return CommandAck(command.sequence, command.type, True, "accepted")


_FG_HANDLERS = {
    CommandType.RESET: FlightGearModel._cmd_reset,
    CommandType.TAKEOFF: FlightGearModel._cmd_takeoff,
    CommandType.APPROACH: FlightGearModel._cmd_approach,
    CommandType.REQUEST_LANDING: FlightGearModel._cmd_request_landing,
    CommandType.GO_AROUND: FlightGearModel._cmd_go_around,
    CommandType.SET_SPEED: FlightGearModel._cmd_generic,
    CommandType.SET_HEADING: FlightGearModel._cmd_generic,
    CommandType.SET_ALTITUDE: FlightGearModel._cmd_generic,
    CommandType.NAV_TO: FlightGearModel._cmd_generic,
}
````

## 24. `src/carrier_sim/flight/model.py`

````python
"""Flight-model contract implemented by the dry-run and FlightGear adapters.

The ``flight`` package depends only on :mod:`carrier_sim.messages` and
:mod:`carrier_sim.config` (it must never import the ``stanag`` layer).  Any
concrete model exposes four operations: :meth:`reset`, :meth:`apply_command`,
:meth:`step` and :meth:`snapshot`.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from ..messages import INITIAL_STATES, Command, CommandAck, StateReport

__all__ = ["FlightModel", "INITIAL_STATES"]


@runtime_checkable
class FlightModel(Protocol):
    """Minimal interface shared by every flight model.

    ``step`` advances the simulation by ``dt`` seconds of simulated time.
    ``snapshot`` returns the current state and drains any accumulated events.
    """

    def reset(self, initial: str = "final") -> None:
        """Reset the model to one of :data:`INITIAL_STATES`."""

    def apply_command(self, command: Command) -> CommandAck:
        """Apply a command and return the acknowledgement."""

    def step(self, dt: float) -> None:
        """Integrate the model forward by ``dt`` seconds."""

    def snapshot(self) -> StateReport:
        """Return the current state, draining accumulated events."""
````

## 25. `src/carrier_sim/flight/pattern.py`

````python
"""CASE I left-hand landing pattern state machine.

A deliberately simplified kinematic pattern for the dry-run model::

    INITIAL -> BREAK -> DOWNWIND -> FINAL_TURN -> GROOVE

``CaseIPattern`` is a pure guidance/state machine.  It does not integrate any
dynamics; callers pass in the current aircraft state each step and receive a
:class:`PatternTarget` describing the heading, altitude, speed and (for the
reversals) the rate-limited turn to fly.  Phase transitions are reported once
through :meth:`CaseIPattern.on_phase_change` so the model can emit
``PATTERN_PHASE`` events.

Coordinate frame follows :mod:`carrier_sim.messages`: +x down the deck (+BRC
090), +y to the left of the approach centreline, altitude in metres MSL.
Headings use the same convention (0 = +y, 90 = +x).
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Optional

from ..config import NM, SimConfig

__all__ = ["CaseIPattern", "PatternPhase", "PatternTarget"]


class PatternPhase(str, Enum):
    """The five phases of the simplified CASE I pattern."""

    INITIAL = "INITIAL"
    BREAK = "BREAK"
    DOWNWIND = "DOWNWIND"
    FINAL_TURN = "FINAL_TURN"
    GROOVE = "GROOVE"


@dataclass(frozen=True)
class PatternTarget:
    """Guidance target for the current pattern phase.

    ``heading_deg`` of ``None`` means "hold current heading" (the groove hands
    off to the approach guidance).  ``turn_rate_deg_s`` of ``None`` means the
    heading is tracked first-order; otherwise the heading is rate-limited at
    ``turn_rate_deg_s`` in ``turn_direction`` (-1 left, +1 right, 0 none).
    """

    heading_deg: Optional[float]
    altitude: float
    airspeed: float
    turn_rate_deg_s: Optional[float]
    turn_direction: int


def _wrap180(angle_deg: float) -> float:
    return (angle_deg + 180.0) % 360.0 - 180.0


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


class CaseIPattern:
    """Simplified CASE I pattern state machine (see module docstring)."""

    def __init__(self, config: SimConfig) -> None:
        self.config = config
        self.phase: PatternPhase = PatternPhase.INITIAL
        self._pending: Optional[PatternPhase] = None
        self._phase_start: float = 0.0

    # -- lifecycle -----------------------------------------------------------
    def reset(self) -> None:
        """Return to the start of the initial leg."""
        self.phase = PatternPhase.INITIAL
        self._pending = None
        self._phase_start = 0.0

    def final_turn_expired(self, sim_time: float) -> bool:
        """True when FINAL_TURN has exceeded a full reversal plus slack.

        The lateral geometry is not guaranteed to converge for every positive
        turn-rate combination; the model uses this signal to wave off instead
        of circling the pattern forever.
        """
        if self.phase is not PatternPhase.FINAL_TURN:
            return False
        budget = 30.0 + 180.0 / self.config.pattern_final_turn_rate_deg_s
        return sim_time - self._phase_start > budget

    def on_phase_change(self) -> Optional[PatternPhase]:
        """Return the newly entered phase once, then ``None``."""
        pending = self._pending
        self._pending = None
        return pending

    # -- transitions ---------------------------------------------------------
    def _transition(
        self, x: float, y: float, heading_deg: float, sim_time: float
    ) -> None:
        """Advance at most one phase based on the supplied current state."""

        cfg = self.config
        if self.phase is PatternPhase.INITIAL:
            if x >= -0.05 * NM:
                self.phase = PatternPhase.BREAK
        elif self.phase is PatternPhase.BREAK:
            if abs(_wrap180(270.0 - heading_deg)) <= 10.0:
                self.phase = PatternPhase.DOWNWIND
        elif self.phase is PatternPhase.DOWNWIND:
            if x <= -cfg.pattern_abm_nm * NM:
                self.phase = PatternPhase.FINAL_TURN
        elif self.phase is PatternPhase.FINAL_TURN:
            # Require an almost complete rollout: handing off at 15 deg of
            # heading error leaves too much lateral offset for the 3/4 NM gate.
            if abs(_wrap180(90.0 - heading_deg)) <= 5.0 and y <= 0.7 * NM:
                self.phase = PatternPhase.GROOVE
        # GROOVE is terminal until reset().

    def _mark_phase_start(self, sim_time: float) -> None:
        self._phase_start = sim_time

    def update(
        self,
        *,
        x: float,
        y: float,
        heading_deg: float,
        altitude: float,
        airspeed: float,
        sim_time: float,
    ) -> PatternTarget:
        """Return guidance for the current phase, advancing it if due."""

        previous = self.phase
        self._transition(x, y, heading_deg, sim_time)
        if self.phase is not previous:
            self._pending = self.phase
            self._mark_phase_start(sim_time)

        cfg = self.config
        if self.phase is PatternPhase.INITIAL:
            return PatternTarget(
                heading_deg=90.0,
                altitude=cfg.pattern_initial_altitude,
                airspeed=cfg.pattern_initial_speed,
                turn_rate_deg_s=None,
                turn_direction=0,
            )
        if self.phase is PatternPhase.BREAK:
            return PatternTarget(
                heading_deg=270.0,
                altitude=cfg.pattern_downwind_altitude,
                airspeed=cfg.pattern_break_speed,
                turn_rate_deg_s=cfg.pattern_break_turn_rate_deg_s,
                turn_direction=-1,
            )
        if self.phase is PatternPhase.DOWNWIND:
            # Cross-track bias towards the configured abeam offset.  The gain
            # must be strong enough to null a few hundred metres of break-out
            # offset during the downwind leg; 0.001 deg/m was far too weak.
            target_heading = 270.0 + _clamp(
                0.05 * (cfg.pattern_abm_nm * NM - y), -15.0, 15.0
            )
            return PatternTarget(
                heading_deg=target_heading,
                altitude=cfg.pattern_downwind_altitude,
                airspeed=cfg.pattern_downwind_speed,
                turn_rate_deg_s=None,
                turn_direction=0,
            )
        if self.phase is PatternPhase.FINAL_TURN:
            return PatternTarget(
                heading_deg=90.0,
                altitude=cfg.pattern_final_altitude,
                airspeed=cfg.pattern_final_speed,
                turn_rate_deg_s=cfg.pattern_final_turn_rate_deg_s,
                turn_direction=-1,
            )
        # GROOVE: hand off to the approach guidance.
        return PatternTarget(
            heading_deg=None,
            altitude=cfg.pattern_final_altitude,
            airspeed=cfg.pattern_final_speed,
            turn_rate_deg_s=None,
            turn_direction=0,
        )
````

## 26. `src/carrier_sim/messages.py`

````python
"""Unified internal messages shared by the protocol, bridge and flight layers.

Coordinate frame (carrier-local, simplified 2-D):
    +x  along the angled deck / landing direction (the aircraft flies towards +x)
    +y  lateral offset, positive to the left of the approach centreline
    +z  altitude above mean sea level, metres

All physical quantities are SI unless the field name says otherwise.  Every
wire-facing conversion lives here so the STANAG codec, the demo logger and the
tests all agree on one schema.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Mapping

INITIAL_STATES = frozenset({"deck", "final", "initial", "airborne"})


class MessageError(ValueError):
    """A payload cannot be converted into a valid internal message."""


class CommandType(str, Enum):
    TAKEOFF = "TAKEOFF"
    NAV_TO = "NAV_TO"
    APPROACH = "APPROACH"
    REQUEST_LANDING = "REQUEST_LANDING"
    GO_AROUND = "GO_AROUND"
    SET_SPEED = "SET_SPEED"
    SET_HEADING = "SET_HEADING"
    SET_ALTITUDE = "SET_ALTITUDE"
    RESET = "RESET"
    CHECK_IN = "CHECK_IN"
    ENTER_PATTERN = "ENTER_PATTERN"


class Mode(str, Enum):
    GROUND = "GROUND"
    TAKEOFF = "TAKEOFF"
    CLIMB = "CLIMB"
    CRUISE = "CRUISE"
    APPROACH = "APPROACH"
    LANDING = "LANDING"
    PATTERN = "PATTERN"
    ROLLOUT = "ROLLOUT"
    GO_AROUND = "GO_AROUND"
    CRASH = "CRASH"


class DeckState(str, Enum):
    CLEAR = "CLEAR"
    BUSY = "BUSY"


class Clearance(str, Enum):
    NONE = "NONE"
    REQUESTED = "REQUESTED"
    GRANTED = "GRANTED"
    DENIED = "DENIED"


class EventType(str, Enum):
    CATAPULT_LAUNCH = "CATAPULT_LAUNCH"
    TOUCHDOWN_ARRESTED = "TOUCHDOWN_ARRESTED"
    BOLTER = "BOLTER"
    GO_AROUND_INITIATED = "GO_AROUND_INITIATED"
    CLEARANCE_GRANTED = "CLEARANCE_GRANTED"
    CLEARANCE_DENIED = "CLEARANCE_DENIED"
    CRASH = "CRASH"
    ROLLOUT_COMPLETE = "ROLLOUT_COMPLETE"
    RESET = "RESET"
    CHECK_IN = "CHECK_IN"
    PATTERN_PHASE = "PATTERN_PHASE"
    LSO_CALL = "LSO_CALL"
    WAVEOFF = "WAVEOFF"


@dataclass(frozen=True)
class Command:
    """A vehicle command after STANAG decoding / before model dispatch."""

    type: CommandType
    params: Mapping[str, Any] = field(default_factory=dict)
    sequence: int = 0
    issued_at: float = 0.0


@dataclass(frozen=True)
class CommandAck:
    sequence: int
    command: CommandType
    accepted: bool
    reason: str = ""


@dataclass(frozen=True)
class Event:
    type: EventType
    detail: str = ""
    sim_time: float = 0.0


@dataclass(frozen=True)
class StateReport:
    sim_time: float
    mode: Mode
    x: float
    y: float
    altitude: float
    airspeed: float
    ground_speed: float
    sink_rate: float
    heading_deg: float
    flight_path_deg: float
    throttle: float
    gear_down: bool
    flaps_deg: float
    deck_state: DeckState
    clearance: Clearance
    events: tuple[Event, ...] = ()


# ---------------------------------------------------------------------------
# Validated dict <-> dataclass conversion
# ---------------------------------------------------------------------------

def _get(data: Mapping[str, Any], key: str, ctx: str) -> Any:
    if key not in data:
        raise MessageError(f"{ctx}: missing field {key!r}")
    return data[key]


def _as_str(data: Mapping[str, Any], key: str, ctx: str) -> str:
    value = _get(data, key, ctx)
    if not isinstance(value, str) or not value:
        raise MessageError(f"{ctx}: field {key!r} must be a non-empty string")
    return value


def _as_int(
    data: Mapping[str, Any],
    key: str,
    ctx: str,
    low: int | None = None,
    high: int | None = None,
) -> int:
    value = _get(data, key, ctx)
    if isinstance(value, bool) or not isinstance(value, int):
        raise MessageError(f"{ctx}: field {key!r} must be an integer")
    if low is not None and value < low:
        raise MessageError(f"{ctx}: field {key!r} must be >= {low}")
    if high is not None and value > high:
        raise MessageError(f"{ctx}: field {key!r} must be <= {high}")
    return value


def _as_float(
    data: Mapping[str, Any],
    key: str,
    ctx: str,
    low: float | None = None,
    high: float | None = None,
) -> float:
    value = _get(data, key, ctx)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise MessageError(f"{ctx}: field {key!r} must be a number")
    result = float(value)
    if low is not None and result < low:
        raise MessageError(f"{ctx}: field {key!r} must be >= {low}")
    if high is not None and result > high:
        raise MessageError(f"{ctx}: field {key!r} must be <= {high}")
    return result


def _as_optional_str(data: Mapping[str, Any], key: str, ctx: str) -> str:
    """Like :func:`_as_str` but permits the empty string (optional field).

    ``event_to_dict``/``ack_to_dict`` always emit ``detail``/``reason`` (their
    defaults are ``""``), so strict non-empty validation here would break the
    round-trip guarantee mandated by the contract.
    """

    value = _get(data, key, ctx)
    if not isinstance(value, str):
        raise MessageError(f"{ctx}: field {key!r} must be a string")
    return value


def _as_bool(data: Mapping[str, Any], key: str, ctx: str) -> bool:
    value = _get(data, key, ctx)
    if not isinstance(value, bool):
        raise MessageError(f"{ctx}: field {key!r} must be a boolean")
    return value


def _as_mapping(data: Mapping[str, Any], key: str, ctx: str) -> Mapping[str, Any]:
    value = data.get(key, {})
    if value is None:
        return {}
    if not isinstance(value, Mapping):
        raise MessageError(f"{ctx}: field {key!r} must be an object")
    return value


def _as_enum(enum_cls: type[Enum], value: Any, ctx: str) -> Any:
    if not isinstance(value, str):
        raise MessageError(f"{ctx}: enum value must be a string")
    try:
        return enum_cls(value)
    except ValueError as exc:
        allowed = ", ".join(member.value for member in enum_cls)
        raise MessageError(f"{ctx}: {value!r} is not one of [{allowed}]") from exc


def command_to_dict(command: Command) -> dict[str, Any]:
    return {
        "command": command.type.value,
        "params": dict(command.params),
        "sequence": command.sequence,
        "issued_at": command.issued_at,
    }


def command_from_dict(data: Mapping[str, Any]) -> Command:
    if not isinstance(data, Mapping):
        raise MessageError("command: payload must be an object")
    ctx = "command"
    name = _as_str(data, "command", ctx)
    try:
        command_type = CommandType(name)
    except ValueError as exc:
        raise MessageError(f"{ctx}: unknown command {name!r}") from exc
    params = dict(_as_mapping(data, "params", ctx))
    sequence = _as_int(data, "sequence", ctx, low=0) if "sequence" in data else 0
    issued_at = (
        _as_float(data, "issued_at", ctx) if "issued_at" in data else 0.0
    )
    return Command(
        type=command_type,
        params=params,
        sequence=sequence,
        issued_at=issued_at,
    )


def ack_to_dict(ack: CommandAck) -> dict[str, Any]:
    return {
        "command": ack.command.value,
        "sequence": ack.sequence,
        "accepted": ack.accepted,
        "reason": ack.reason,
    }


def ack_from_dict(data: Mapping[str, Any]) -> CommandAck:
    if not isinstance(data, Mapping):
        raise MessageError("ack: payload must be an object")
    ctx = "ack"
    name = _as_str(data, "command", ctx)
    try:
        command_type = CommandType(name)
    except ValueError as exc:
        raise MessageError(f"{ctx}: unknown command {name!r}") from exc
    return CommandAck(
        sequence=_as_int(data, "sequence", ctx, low=0),
        command=command_type,
        accepted=_as_bool(data, "accepted", ctx),
        reason=_as_optional_str(data, "reason", ctx) if "reason" in data else "",
    )


def event_to_dict(event: Event) -> dict[str, Any]:
    return {
        "event": event.type.value,
        "detail": event.detail,
        "sim_time": event.sim_time,
    }


def event_from_dict(data: Mapping[str, Any]) -> Event:
    if not isinstance(data, Mapping):
        raise MessageError("event: must be an object")
    ctx = "event"
    return Event(
        type=_as_enum(EventType, _get(data, "event", ctx), ctx),
        detail=_as_optional_str(data, "detail", ctx) if "detail" in data else "",
        sim_time=_as_float(data, "sim_time", ctx),
    )


def state_to_dict(report: StateReport) -> dict[str, Any]:
    return {
        "sim_time": report.sim_time,
        "mode": report.mode.value,
        "x": report.x,
        "y": report.y,
        "altitude": report.altitude,
        "airspeed": report.airspeed,
        "ground_speed": report.ground_speed,
        "sink_rate": report.sink_rate,
        "heading_deg": report.heading_deg,
        "flight_path_deg": report.flight_path_deg,
        "throttle": report.throttle,
        "gear_down": report.gear_down,
        "flaps_deg": report.flaps_deg,
        "deck_state": report.deck_state.value,
        "clearance": report.clearance.value,
        "events": [event_to_dict(event) for event in report.events],
    }


def state_from_dict(data: Mapping[str, Any]) -> StateReport:
    if not isinstance(data, Mapping):
        raise MessageError("state: payload must be an object")
    ctx = "state"
    raw_events = data.get("events", [])
    if not isinstance(raw_events, (list, tuple)):
        raise MessageError(f"{ctx}: field 'events' must be a list")
    events = tuple(event_from_dict(item) for item in raw_events)
    return StateReport(
        sim_time=_as_float(data, "sim_time", ctx, low=0.0),
        mode=_as_enum(Mode, _get(data, "mode", ctx), ctx),
        x=_as_float(data, "x", ctx),
        y=_as_float(data, "y", ctx),
        altitude=_as_float(data, "altitude", ctx),
        airspeed=_as_float(data, "airspeed", ctx, low=0.0),
        ground_speed=_as_float(data, "ground_speed", ctx),
        sink_rate=_as_float(data, "sink_rate", ctx),
        heading_deg=_as_float(data, "heading_deg", ctx),
        flight_path_deg=_as_float(data, "flight_path_deg", ctx),
        throttle=_as_float(data, "throttle", ctx, low=0.0, high=1.0),
        gear_down=_as_bool(data, "gear_down", ctx),
        flaps_deg=_as_float(data, "flaps_deg", ctx, low=0.0),
        deck_state=_as_enum(DeckState, _get(data, "deck_state", ctx), ctx),
        clearance=_as_enum(Clearance, _get(data, "clearance", ctx), ctx),
        events=events,
    )
````

## 27. `src/carrier_sim/ops.py`

````python
"""Operations event store, rules and synthetic event generator (SQLite, stdlib).

This module is the data side of the operational management UI:

    raw event -> normalize -> enrich -> rules -> SQLite -> aggregates/API

It is deliberately small and local (SQLite).  The rule thresholds and the
catapult model are simplified demo values, not operational data.
"""

from __future__ import annotations

import json
import math
import random
import sqlite3
import threading
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Iterable

__all__ = [
    "FakeEventGenerator",
    "OpsStore",
    "RULE_VERSION",
    "SortieDirector",
    "simulate_catapult",
]

RULE_VERSION = "3.1"
KEY_EVENT_TYPES = (
    "ARREST",
    "WAVEOFF",
    "BOLTER",
    "CATAPULT_LAUNCH",
    "DECK_FOUL",
    "MAINT_DISCREPANCY",
    "CAS_BRIEF",
    "CRASH",
    "DECK_MOVE",
)
_PEAK_FACTOR = 1.08
_DEFAULT_DB = Path(__file__).resolve().parents[2] / "data" / "ops.db"

EVENT_SOURCES = {"CATCC", "LSO", "DECK", "MAINT", "SIM", "METOC", "FAC", "JTAC", "STANAG", "API"}
SEVERITIES = ("info", "caution", "warning", "critical")

AIRCRAFT_SEED = [
    ("FA18-112", "F/A-18E", "VFA-27", "MC", 92, "A2A 4x", "M-2041", 42, "Radar BIT"),
    ("FA18-113", "F/A-18E", "VFA-27", "MC", 88, "A2G 2x", "M-2041", 44, "-"),
    ("FA18-114", "F/A-18F", "VFA-27", "MC", 76, "A2A 2x", "M-2042", 38, "ECS"),
    ("FA18-115", "F/A-18E", "VFA-27", "PMC", 64, "-", "-", 110, "Hydraulic leak"),
    ("FA18-116", "F/A-18E", "VFA-27", "MC", 95, "A2G 4x", "M-2044", 51, "-"),
    ("EA18-117", "EA-18G", "VAQ-131", "MC", 81, "EW pod", "M-2044", 57, "-"),
    ("FA18-118", "F/A-18F", "VFA-27", "NMC", 22, "-", "-", None, "Engine vibration"),
    ("FA18-119", "F/A-18E", "VFA-27", "MC", 90, "A2A 4x", "M-2042", 46, "-"),
    ("F35-120", "F-35C", "VFA-147", "PMC", 58, "A2G 2x", "M-2046", 92, "ALIS sync"),
    ("F35-121", "F-35C", "VFA-147", "MC", 84, "A2G 2x", "M-2046", 88, "-"),
]

PILOT_SEED = [
    ("P-019", "VIPER 11", "LCDR", "CASE I/II/III · LSO", 12, 1850, 42, "OK"),
    ("P-020", "VIPER 12", "LT", "CASE I/II · SEC LEAD", 4, 1120, 28, "OK"),
    ("P-021", "VIPER 21", "LCDR", "CASE I/III · TANKER", 18, 2010, 51, "OK"),
    ("P-022", "VIPER 22", "LTJG", "CASE I", 2, 480, 11, "CURRENCY"),
    ("P-023", "VIPER 31", "LT", "CASE I/II", 9, 990, 24, "OK"),
    ("P-024", "VIPER 32", "LT", "CASE I/III · LSO", 7, 1410, 38, "OK"),
    ("P-025", "RAMP 01", "LCDR", "CASE III · NIGHT", 21, 2300, 63, "DNS"),
    ("P-026", "SHELL 01", "LT", "TANKER · CASE I/II", 6, 1280, 31, "OK"),
]

MISSION_SEED = [
    ("M-2041", "STRIKE", "4x F/A-18E", 10, 38, "LAUNCHED"),
    ("M-2042", "CAP", "2x F/A-18F", 32, 46, "RECOVERING"),
    ("M-2043", "TANKER", "1x F/A-18E", 55, 32, "PLANNED"),
    ("M-2044", "EW", "2x EA-18G", 64, 40, "PLANNED"),
    ("M-2045", "SAR", "1x MH-60S", 40, 20, "STANDBY"),
    ("M-2046", "STRIKE", "2x F-35C", 20, 30, "MAINT"),
]

RULE_SEED = [
    ("waveoff_detection", "2.3", 1),
    ("touchdown_dispersion", "1.8", 1),
    ("autograde_lso", "3.1", 1),
    ("readiness_score", "3.1", 1),
    ("danger_close_cas", "1.2", 1),
]


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _as_float(value: Any, default: float) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return default
    return number if math.isfinite(number) else default


def simulate_catapult(
    mode: str,
    weight_lb: float,
    wod_kt: float,
    *,
    pressure_psi: float = 3800.0,
    energy_mj: float = 80.0,
    stroke_m: float = 95.0,
) -> dict[str, Any]:
    """Simplified launch model for the demo UI (not operational data).

    The numbers are plausible ranges for a demonstrator, not a specific
    catapult or aircraft performance model.
    """

    if not isinstance(mode, str) or mode.lower() not in {"steam", "emals"}:
        raise ValueError(f"unsupported catapult mode {mode!r}; expected 'steam' or 'emals'")
    mode = mode.lower()
    weight_lb = max(20000.0, min(80000.0, _as_float(weight_lb, 46000.0)))
    wod_kt = max(0.0, min(45.0, _as_float(wod_kt, 25.0)))
    pressure_psi = max(2000.0, min(5200.0, _as_float(pressure_psi, 3800.0)))
    energy_mj = max(20.0, min(140.0, _as_float(energy_mj, 80.0)))
    stroke_m = max(70.0, min(110.0, _as_float(stroke_m, 95.0)))

    if mode == "emals":
        end_speed_kt = (
            118.0
            + 0.22 * energy_mj
            + 0.55 * wod_kt
            - 0.00055 * (weight_lb - 46000.0)
            + 0.05 * (stroke_m - 95.0)
        )
        v_mps = end_speed_kt * 0.514444
        drive_label = f"{energy_mj:.0f} MJ"
    else:
        end_speed_kt = (
            96.0
            + 0.013 * pressure_psi
            + 0.55 * wod_kt
            - 0.00060 * (weight_lb - 46000.0)
            + 0.06 * (stroke_m - 95.0)
        )
        v_mps = end_speed_kt * 0.514444
        drive_label = f"{pressure_psi:.0f} PSI"

    # Mean longitudinal acceleration over the stroke, with a small peak
    # factor for the early-stroke spike (demo simplification).
    mean_g = (v_mps**2) / (2.0 * stroke_m * 9.81)
    peak_g = _PEAK_FACTOR * mean_g

    min_end_speed = 135.0
    max_g = 4.2
    warnings: list[str] = []
    if end_speed_kt < min_end_speed:
        warnings.append("END SPEED BELOW MINIMUM")
    if peak_g > max_g:
        warnings.append("PEAK G ABOVE LIMIT")
    if wod_kt < 20.0:
        warnings.append("LOW WOD")
    decision = "GO" if not warnings else "NO-GO"
    return {
        "mode": mode,
        "drive": drive_label,
        "weight_lb": round(weight_lb),
        "wod_kt": round(wod_kt, 1),
        "stroke_m": round(stroke_m, 1),
        "end_speed_kt": round(end_speed_kt, 1),
        "peak_g": round(peak_g, 2),
        "min_end_speed_kt": min_end_speed,
        "max_g": max_g,
        "decision": decision,
        "warnings": warnings,
        "model": "demo-simplified-v0.1",
    }


class OpsStore:
    """SQLite-backed event store with a tiny rule/enrichment pipeline."""

    def __init__(self, path: str | Path | None = None) -> None:
        self.path = str(path) if path is not None else str(_DEFAULT_DB)
        if self.path != ":memory:":
            Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._conn = sqlite3.connect(self.path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._subscribers: list[Callable[[dict[str, Any]], None]] = []
        self._init_schema()
        self._seed()

    # -- schema / seed ------------------------------------------------------
    def _init_schema(self) -> None:
        with self._lock:
            self._conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS events (
                    event_id TEXT PRIMARY KEY,
                    event_time TEXT NOT NULL,
                    ingest_time TEXT NOT NULL,
                    source TEXT NOT NULL,
                    type TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    mission_id TEXT,
                    sortie_id TEXT,
                    aircraft_id TEXT,
                    pilot_id TEXT,
                    phase TEXT,
                    payload TEXT NOT NULL,
                    rule_pack TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_events_time ON events(event_time);
                CREATE INDEX IF NOT EXISTS idx_events_type ON events(type);
                CREATE INDEX IF NOT EXISTS idx_events_aircraft ON events(aircraft_id);

                CREATE TABLE IF NOT EXISTS dim_aircraft (
                    aircraft_id TEXT PRIMARY KEY,
                    type TEXT, squadron TEXT, status TEXT, fuel_pct REAL,
                    ordnance TEXT, next_mission TEXT, turn_min REAL,
                    last_discrepancy TEXT
                );
                CREATE TABLE IF NOT EXISTS dim_pilots (
                    pilot_id TEXT PRIMARY KEY,
                    callsign TEXT, rank TEXT, quals TEXT, currency_days INTEGER,
                    hours INTEGER, lso_passes INTEGER, status TEXT
                );
                CREATE TABLE IF NOT EXISTS dim_missions (
                    mission_id TEXT PRIMARY KEY,
                    type TEXT, assets TEXT, start_min INTEGER, duration_min INTEGER,
                    status TEXT
                );
                CREATE TABLE IF NOT EXISTS catapult_runs (
                    run_id TEXT PRIMARY KEY,
                    event_time TEXT NOT NULL,
                    aircraft_id TEXT,
                    mode TEXT,
                    weight_lb REAL,
                    wod_kt REAL,
                    drive TEXT,
                    end_speed_kt REAL,
                    peak_g REAL,
                    decision TEXT,
                    payload TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS rule_packs (
                    name TEXT PRIMARY KEY,
                    version TEXT NOT NULL,
                    enabled INTEGER NOT NULL,
                    updated_at TEXT NOT NULL
                );
                """
            )
            self._conn.commit()

    def _seed(self) -> None:
        with self._lock:
            cur = self._conn.cursor()
            cur.executemany(
                "INSERT OR IGNORE INTO dim_aircraft VALUES (?,?,?,?,?,?,?,?,?)",
                AIRCRAFT_SEED,
            )
            cur.executemany(
                "INSERT OR IGNORE INTO dim_pilots VALUES (?,?,?,?,?,?,?,?)",
                PILOT_SEED,
            )
            cur.executemany(
                "INSERT OR IGNORE INTO dim_missions VALUES (?,?,?,?,?,?)",
                MISSION_SEED,
            )
            now = _utc_now()
            cur.executemany(
                "INSERT OR IGNORE INTO rule_packs VALUES (?,?,?,?)",
                [(name, ver, enabled, now) for name, ver, enabled in RULE_SEED],
            )
            self._conn.commit()

    def close(self) -> None:
        with self._lock:
            self._conn.close()

    # -- subscriptions ------------------------------------------------------
    def subscribe(self, callback: Callable[[dict[str, Any]], None]) -> None:
        with self._lock:
            self._subscribers.append(callback)

    def _notify(self, event: dict[str, Any]) -> None:
        for callback in list(self._subscribers):
            try:
                callback(event)
            except Exception:  # pragma: no cover - isolate subscriber failures
                pass

    # -- ingest / rules -----------------------------------------------------
    def ingest(self, raw: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(raw, dict):
            raise ValueError("event must be a JSON object")
        event = self._normalize(raw)
        event = self._apply_rules(event)
        payload_text = json.dumps(event.get("payload", {}), ensure_ascii=False, sort_keys=True)
        with self._lock:
            existing = self._conn.execute(
                "SELECT event_id FROM events WHERE event_id = ?", (event["event_id"],)
            ).fetchone()
            if existing:
                event["duplicate"] = True
                return event
            self._conn.execute(
                """INSERT INTO events (
                    event_id, event_time, ingest_time, source, type, severity,
                    mission_id, sortie_id, aircraft_id, pilot_id, phase, payload, rule_pack
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    event["event_id"], event["event_time"], event["ingest_time"],
                    event["source"], event["type"], event["severity"],
                    event.get("mission_id"), event.get("sortie_id"),
                    event.get("aircraft_id"), event.get("pilot_id"),
                    event.get("phase"), payload_text, RULE_VERSION,
                ),
            )
            if event["type"] == "CATAPULT_LAUNCH":
                launch = event.get("payload", {})
                self._conn.execute(
                    "INSERT OR IGNORE INTO catapult_runs VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                    (
                        event["event_id"], event["event_time"], event.get("aircraft_id"),
                        launch.get("mode"), launch.get("weight_lb"), launch.get("wod_kt"),
                        launch.get("drive"), launch.get("end_speed_kt"), launch.get("peak_g"),
                        launch.get("decision"), payload_text,
                    ),
                )
            self._conn.commit()
        event["duplicate"] = False
        self._notify(event)
        return event

    def _normalize(self, raw: dict[str, Any]) -> dict[str, Any]:
        now = _utc_now()
        event_id = str(raw.get("event_id") or f"evt-{uuid.uuid4().hex[:12]}")
        event_time = str(raw.get("event_time") or now)
        source = str(raw.get("source") or "API").upper()
        type_ = str(raw.get("type") or "UNKNOWN").upper()
        severity = str(raw.get("severity") or "info").lower()
        if severity not in SEVERITIES:
            severity = "info"
        payload = raw.get("payload") or {}
        if not isinstance(payload, dict):
            payload = {"value": payload}

        def optional_id(value: Any) -> str | None:
            if value is None:
                return None
            if isinstance(value, (list, dict, tuple, set)):
                raise ValueError("event identifier fields must be scalar")
            return str(value)

        return {
            "event_id": event_id,
            "event_time": event_time,
            "ingest_time": now,
            "source": source if source in EVENT_SOURCES else "API",
            "type": type_,
            "severity": severity,
            "mission_id": optional_id(raw.get("mission_id")),
            "sortie_id": optional_id(raw.get("sortie_id")),
            "aircraft_id": optional_id(raw.get("aircraft_id")),
            "pilot_id": optional_id(raw.get("pilot_id")),
            "phase": optional_id(raw.get("phase")),
            "payload": payload,
            "rule_pack": RULE_VERSION,
        }

    def _apply_rules(self, event: dict[str, Any]) -> dict[str, Any]:
        payload = dict(event.get("payload") or {})
        flags: list[str] = []
        type_ = event["type"]
        if type_ in {"WAVEOFF", "BOLTER", "DECK_FOUL", "MAINT_DISCREPANCY"}:
            if event["severity"] == "info":
                event["severity"] = "warning"
        if type_ == "ARREST":
            payload.setdefault("grade", "OK" if _as_float(payload.get("sink_fpm"), 700) <= 800 else "OK CUT")
        if type_ == "CATAPULT_LAUNCH":
            mode = str(payload.get("mode") or "steam").lower()
            result = simulate_catapult(
                mode,
                _as_float(payload.get("weight_lb"), 46000),
                _as_float(payload.get("wod_kt"), 25),
                energy_mj=_as_float(payload.get("energy_mj"), 80),
                pressure_psi=_as_float(payload.get("pressure_psi"), 3800),
                stroke_m=_as_float(payload.get("stroke_m"), 95),
            )
            payload.update(result)
            if result["decision"] == "NO-GO":
                event["severity"] = "warning"
                flags.append("CATAPULT_NO_GO")
            else:
                event["severity"] = "info"
                flags.append("CATAPULT_GO")
        if type_ == "CAS_BRIEF":
            friendlies = payload.get("friendlies") or {}
            if isinstance(friendlies, dict):
                distance = _as_float(friendlies.get("distance_m"), 9999)
                close = bool(friendlies.get("danger_close")) or distance < 300
                if close:
                    payload["danger_close"] = True
                    event["severity"] = "warning"
                    flags.append("DANGER_CLOSE")
        if flags:
            payload["rule_flags"] = flags
        event["payload"] = payload
        return event

    # -- queries ------------------------------------------------------------
    def _rows(self, sql: str, params: Iterable[Any] = ()) -> list[dict[str, Any]]:
        with self._lock:
            return [dict(row) for row in self._conn.execute(sql, tuple(params)).fetchall()]

    def events(self, limit: int = 50, type_: str | None = None,
               source: str | None = None, key_only: bool = False) -> list[dict[str, Any]]:
        limit = max(1, min(500, int(limit)))
        sql = "SELECT * FROM events"
        clauses: list[str] = []
        params: list[Any] = []
        if type_:
            clauses.append("type = ?")
            params.append(type_.upper())
        if source:
            clauses.append("source = ?")
            params.append(source.upper())
        if key_only:
            key_types = tuple(t for t in KEY_EVENT_TYPES if t != "CAS_BRIEF")
            placeholders = ",".join("?" for _ in key_types)
            clauses.append(
                f"(type IN ({placeholders}) OR "
                "(type = 'CAS_BRIEF' AND payload LIKE '%\"danger_close\"%true%'))"
            )
            params.extend(key_types)
        if clauses:
            sql += " WHERE " + " AND ".join(clauses)
        sql += " ORDER BY event_time DESC LIMIT ?"
        params.append(limit)
        rows = self._rows(sql, params)
        for row in rows:
            try:
                row["payload"] = json.loads(row["payload"])
            except json.JSONDecodeError:
                row["payload"] = {}
        return rows

    def latest_aircraft_states(self) -> dict[str, dict[str, Any]]:
        """Latest stored event carrying a non-empty state, per aircraft."""
        rows = self._rows(
            """SELECT aircraft_id, payload
               FROM events
               WHERE aircraft_id IS NOT NULL
                 AND payload LIKE '%"state"%'
               ORDER BY event_time DESC, rowid DESC"""
        )
        latest: dict[str, dict[str, Any]] = {}
        for row in rows:
            aircraft_id = row["aircraft_id"]
            if aircraft_id in latest:
                continue
            try:
                payload = json.loads(row["payload"])
            except (TypeError, json.JSONDecodeError):
                continue
            state = payload.get("state") if isinstance(payload, dict) else None
            if isinstance(state, dict) and state:
                latest[aircraft_id] = state
        return latest

    def aircraft(self) -> list[dict[str, Any]]:
        return self._rows("SELECT * FROM dim_aircraft ORDER BY aircraft_id")

    def pilots(self) -> list[dict[str, Any]]:
        return self._rows("SELECT * FROM dim_pilots ORDER BY callsign")

    def missions(self) -> list[dict[str, Any]]:
        return self._rows("SELECT * FROM dim_missions ORDER BY mission_id")

    def catapult_runs(self, limit: int = 20) -> list[dict[str, Any]]:
        limit = max(1, min(200, int(limit)))
        rows = self._rows(
            "SELECT * FROM catapult_runs ORDER BY event_time DESC LIMIT ?", (limit,)
        )
        for row in rows:
            try:
                row["payload"] = json.loads(row["payload"])
            except json.JSONDecodeError:
                row["payload"] = {}
        return rows

    def rules(self) -> list[dict[str, Any]]:
        return self._rows("SELECT * FROM rule_packs ORDER BY name")

    def summary(self) -> dict[str, Any]:
        with self._lock:
            total = self._conn.execute("SELECT COUNT(*) FROM events").fetchone()[0]
            catapults = self._conn.execute("SELECT COUNT(*) FROM catapult_runs").fetchone()[0]
            by_severity = {
                row["severity"]: row["n"]
                for row in self._conn.execute(
                    "SELECT severity, COUNT(*) AS n FROM events GROUP BY severity"
                )
            }
            by_type = {
                row["type"]: row["n"]
                for row in self._conn.execute(
                    "SELECT type, COUNT(*) AS n FROM events GROUP BY type"
                )
            }
            recovery = {
                row["type"]: row["n"]
                for row in self._conn.execute(
                    "SELECT type, COUNT(*) AS n FROM events "
                    "WHERE type IN ('ARREST','WAVEOFF','BOLTER') GROUP BY type"
                )
            }
        passes = recovery.get("ARREST", 0) + recovery.get("WAVEOFF", 0) + recovery.get("BOLTER", 0)
        boarding = (recovery.get("ARREST", 0) / passes * 100.0) if passes else 0.0
        return {
            "db": {"path": self.path, "events": total, "catapult_runs": catapults},
            "counts": {"total": total, "by_severity": by_severity, "by_type": by_type},
            "recovery": {
                "passes": passes,
                "arrest": recovery.get("ARREST", 0),
                "waveoff": recovery.get("WAVEOFF", 0),
                "bolter": recovery.get("BOLTER", 0),
                "boarding_rate": round(boarding, 1),
            },
            "rule_pack": RULE_VERSION,
        }

    def pipeline_health(self) -> dict[str, Any]:
        summary = self.summary()
        return {
            "rule_pack": RULE_VERSION,
            "tables": {
                "events": summary["db"]["events"],
                "catapult_runs": summary["db"]["catapult_runs"],
                "aircraft": len(self.aircraft()),
                "pilots": len(self.pilots()),
                "missions": len(self.missions()),
            },
            "rules": self.rules(),
            "db_path": self.path,
        }


class SortieDirector:
    """Coherent per-aircraft sortie lifecycle generator.

    Each aircraft follows a real recovery cycle rather than independent random
    events::

        DECK -> LAUNCH -> AIRBORNE -> CHECK_IN -> BALL_CALL -> LSO_CALL
             -> ARREST | WAVEOFF | BOLTER
             -> (go-around -> BALL_CALL -> ... -> ARREST) -> DECK -> ...

    Randomness chooses aircraft, mission, timings and outcomes, but a waveoff
    can never be followed by the same aircraft's next catapult launch: the jet
    must first fly a go-around and recover.
    """

    def __init__(
        self,
        store: OpsStore,
        rng: random.Random,
        clock: Callable[[], float] | None = None,
    ) -> None:
        self.store = store
        self._rng = rng
        self._clock = clock or time.monotonic
        self._lock = threading.RLock()
        self._sorties: list[dict[str, Any]] = []
        self._focus: dict[str, Any] | None = None
        self.auto_ops = True
        self._launch_free_at = 0.0
        self._build_fleet()

    # -- fleet setup --------------------------------------------------------
    def _build_fleet(self) -> None:
        aircraft = self.store.aircraft()
        pilots = self.store.pilots()
        missions = self.store.missions()
        if not aircraft or not pilots or not missions:
            return
        mission_by_id = {m["mission_id"]: m for m in missions}
        now = self._clock()
        for index, ac in enumerate(aircraft):
            pilot = pilots[index % len(pilots)]
            mission = mission_by_id.get(ac.get("next_mission")) or missions[index % len(missions)]
            state = self._base_state(ac, pilot, mission)
            phase = "HANGAR"
            action = "HANGAR"
            due = now + self._rng.uniform(6.0, 24.0)
            if ac.get("status") == "NMC":
                phase = "MAINT"
                action = "MAINT"
                due = now + self._rng.uniform(8.0, 20.0)
                self._set_deck(state)
                state.update({"gear": "UP", "flaps": "UP"})
            else:
                roll = self._rng.random()
                if roll < 0.25:
                    # Already on mission when the feed starts.
                    phase = "AIRBORNE"
                    action = "CHECK_IN"
                    due = now + self._rng.uniform(2.0, 14.0)
                    self._set_airborne(state)
                elif roll < 0.45:
                    # Already in the pattern; no fake launch in this session.
                    phase = "APPROACH"
                    action = "BALL"
                    due = now + self._rng.uniform(1.0, 8.0)
                    self._set_approach(state)
                elif roll < 0.60:
                    # Spot two aircraft on deck ready at start.
                    phase = "DECK"
                    action = "DECK_READY"
                    due = now + self._rng.uniform(1.5, 5.0)
                    self._set_deck(state)
                else:
                    # Remainder wait in the hangar; auto mode brings them up.
                    self._set_deck(state)
                    state.update({"gear": "UP", "flaps": "UP"})
            self._sorties.append({
                "aircraft": ac,
                "pilot": pilot,
                "mission": mission,
                "phase": phase,
                "action": action,
                "due": due,
                "retries": 0,
                "state": state,
            })
        approaches = [s for s in self._sorties if s["phase"] == "APPROACH"]
        self._focus = approaches[0] if approaches else None

    def _base_state(
        self, ac: dict[str, Any], pilot: dict[str, Any], mission: dict[str, Any]
    ) -> dict[str, Any]:
        damage = ac.get("last_discrepancy")
        return {
            "aircraft_type": ac.get("type") or "UNKNOWN",
            "squadron": ac.get("squadron") or "—",
            "callsign": pilot.get("callsign") or "—",
            "mission_type": mission.get("type") or "—",
            "speed_kt": 0.0,
            "alt_ft": 0.0,
            "vsi_fpm": 0.0,
            "glideslope_error_deg": 0.0,
            "lineup_m": 0.0,
            "aoa_deg": 0.0,
            "g": 1.0,
            "throttle_pct": 0,
            "fuel_pct": float(ac.get("fuel_pct") or 70.0),
            "heading_deg": 90.0,
            "bank_deg": 0.0,
            "pitch_deg": 0.0,
            "gear": "DOWN",
            "flaps": "FULL",
            "loadout": ac.get("ordnance") or "—",
            "damage": damage if damage and damage != "-" else "NONE",
            "clearance": "—",
            "wire": None,
        }

    def _set_airborne(self, state: dict[str, Any]) -> None:
        state.update({
            "speed_kt": round(self._rng.uniform(300.0, 430.0), 1),
            "alt_ft": float(self._rng.randint(8000, 26000)),
            "vsi_fpm": float(self._rng.randint(-300, 900)),
            "glideslope_error_deg": 0.0,
            "lineup_m": 0.0,
            "aoa_deg": round(self._rng.uniform(2.5, 5.5), 1),
            "g": round(self._rng.uniform(1.0, 1.4), 2),
            "throttle_pct": self._rng.randint(55, 85),
            "heading_deg": float(self._rng.choice([90, 120, 180, 270])),
            "bank_deg": float(self._rng.randint(-20, 20)),
            "pitch_deg": round(self._rng.uniform(-2.0, 5.0), 1),
            "gear": "UP",
            "flaps": "UP",
            "clearance": "—",
            "wire": None,
        })

    def _set_approach(self, state: dict[str, Any], alt_ft: int = 380) -> None:
        state.update({
            "speed_kt": round(self._rng.uniform(132.0, 142.0), 1),
            "alt_ft": float(alt_ft),
            "vsi_fpm": float(-self._rng.randint(650, 780)),
            "glideslope_error_deg": round(self._rng.uniform(-0.4, 0.4), 2),
            "lineup_m": round(self._rng.uniform(-5.0, 5.0), 1),
            "aoa_deg": round(self._rng.uniform(7.6, 8.8), 1),
            "g": 1.0,
            "throttle_pct": self._rng.randint(55, 70),
            "heading_deg": 90.0,
            "bank_deg": round(self._rng.uniform(-1.5, 1.5), 1),
            "pitch_deg": round(self._rng.uniform(3.0, 4.5), 1),
            "gear": "DOWN",
            "flaps": "FULL",
            "clearance": "CLEARED",
            "wire": None,
        })

    def _set_deck(self, state: dict[str, Any], wire: int | None = None) -> None:
        state.update({
            "speed_kt": 0.0,
            "alt_ft": 0.0,
            "vsi_fpm": 0.0,
            "glideslope_error_deg": 0.0,
            "lineup_m": 0.0,
            "aoa_deg": 0.0,
            "g": 1.0,
            "throttle_pct": 0,
            "heading_deg": 90.0,
            "bank_deg": 0.0,
            "pitch_deg": 0.0,
            "gear": "DOWN",
            "flaps": "FULL",
            "clearance": "—",
            "wire": wire,
        })

    # -- scheduling ---------------------------------------------------------
    def _later(self, sortie: dict[str, Any], action: str, low: float, high: float) -> None:
        sortie["action"] = action
        sortie["due"] = self._clock() + self._rng.uniform(low, high)

    def _event(
        self,
        sortie: dict[str, Any],
        type_: str,
        severity: str,
        source: str,
        phase: str,
        extra: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        payload = dict(extra or {})
        payload["state"] = dict(sortie["state"])
        payload["state"]["phase"] = sortie["phase"]
        return {
            "event_id": f"evt-{uuid.uuid4().hex[:12]}",
            "event_time": _utc_now(),
            "source": source,
            "type": type_,
            "severity": severity,
            "mission_id": sortie["mission"]["mission_id"],
            "aircraft_id": sortie["aircraft"]["aircraft_id"],
            "pilot_id": sortie["pilot"]["pilot_id"],
            "phase": phase,
            "payload": payload,
        }

    def next_event(self) -> dict[str, Any]:
        with self._lock:
            now = self._clock()
            due = [sortie for sortie in self._sorties if sortie["due"] <= now]
            if due:
                sortie = min(due, key=lambda item: item["due"])
                return self._advance(sortie)
            return self._telemetry()

    # -- operator-facing state / commands ----------------------------------
    def snapshot_entities(self) -> list[dict[str, Any]]:
        """Current state of every aircraft, safe to call from an HTTP thread."""
        with self._lock:
            now = self._clock()
            entities: list[dict[str, Any]] = []
            for sortie in self._sorties:
                state = dict(sortie["state"])
                state["phase"] = sortie["phase"]
                entities.append({
                    "aircraft_id": sortie["aircraft"]["aircraft_id"],
                    "pilot_id": sortie["pilot"]["pilot_id"],
                    "callsign": state.get("callsign"),
                    "type": state.get("aircraft_type"),
                    "squadron": state.get("squadron"),
                    "mission_id": sortie["mission"]["mission_id"],
                    "mission_type": sortie["mission"].get("type"),
                    "phase": sortie["phase"],
                    "action": sortie["action"],
                    "status": sortie["aircraft"].get("status"),
                    "retries": sortie["retries"],
                    "due_in": round(max(0.0, sortie["due"] - now), 1),
                    "state": state,
                })
            # Approach traffic first, then airborne, then deck, maintenance.
            priority = {
                "FINAL": 0, "APPROACH": 1, "GROOVE": 2, "GO_AROUND": 3,
                "AIRBORNE": 4, "MARSHAL": 5, "DECK": 6,
                "HANGAR": 7, "MAINT": 8,
            }
            entities.sort(key=lambda item: (priority.get(item["phase"], 9), item["callsign"] or ""))
            return entities

    def _find_sortie(self, aircraft_id: str) -> dict[str, Any] | None:
        for sortie in self._sorties:
            if sortie["aircraft"]["aircraft_id"] == aircraft_id:
                return sortie
        return None

    def force_waveoff(self, aircraft_id: str, reason: str = "CONTROL") -> dict[str, Any] | None:
        with self._lock:
            sortie = self._find_sortie(aircraft_id)
            if sortie is None or sortie["phase"] not in {"FINAL", "APPROACH", "GROOVE"}:
                return None
            state = sortie["state"]
            state.update({
                "speed_kt": 155.0,
                "alt_ft": 120.0,
                "vsi_fpm": 2500.0,
                "aoa_deg": 8.5,
                "g": 1.2,
                "throttle_pct": 95,
                "bank_deg": 15.0,
                "pitch_deg": 10.0,
                "gear": "DOWN",
                "flaps": "HALF",
                "clearance": "WAVEOFF",
            })
            sortie["phase"] = "GO_AROUND"
            sortie["retries"] += 1
            self._later(sortie, "BALL", 10.0, 18.0)
            self._focus = sortie
            return self._event(
                sortie, "WAVEOFF", "warning", "LSO", "FINAL", {"reason": reason}
            )

    def force_clearance(self, aircraft_id: str) -> dict[str, Any] | None:
        with self._lock:
            sortie = self._find_sortie(aircraft_id)
            if sortie is None or sortie["phase"] not in {"FINAL", "APPROACH", "GROOVE"}:
                return None
            sortie["state"]["clearance"] = "CLEARED"
            return self._event(
                sortie, "LSO_CALL", "info", "LSO", "GROOVE",
                {"call": "ROGER BALL"},
            )

    def set_auto_ops(self, enabled: bool) -> bool:
        with self._lock:
            self.auto_ops = bool(enabled)
            return self.auto_ops

    def force_to_deck(self, aircraft_id: str, reason: str = "CONTROL") -> dict[str, Any] | None:
        with self._lock:
            sortie = self._find_sortie(aircraft_id)
            if sortie is None or sortie["phase"] not in {"HANGAR", "MAINT"}:
                return None
            self._set_deck(sortie["state"])
            sortie["state"]["damage"] = "NONE"
            sortie["phase"] = "DECK"
            self._later(sortie, "DECK_READY", 1.0, 3.0)
            return self._event(
                sortie, "DECK_MOVE", "info", "DECK", "DECK",
                {"direction": "up", "reason": reason},
            )

    def force_to_hangar(self, aircraft_id: str, reason: str = "CONTROL") -> dict[str, Any] | None:
        with self._lock:
            sortie = self._find_sortie(aircraft_id)
            if sortie is None or sortie["phase"] != "DECK":
                return None
            if sortie["action"] == "LAUNCH":
                return None
            self._set_deck(sortie["state"])
            sortie["state"].update({"gear": "UP", "flaps": "UP"})
            sortie["phase"] = "HANGAR"
            self._later(sortie, "HANGAR", 8.0, 16.0)
            return self._event(
                sortie, "DECK_MOVE", "info", "DECK", "HANGAR",
                {"direction": "down", "reason": reason},
            )

    def force_launch(self, aircraft_id: str) -> bool:
        with self._lock:
            sortie = self._find_sortie(aircraft_id)
            if sortie is None or sortie["phase"] != "DECK":
                return False
            if sortie["action"] not in {"DECK_READY", "CLEAR_DECK", "HANGAR"}:
                return False
            self._set_deck(sortie["state"])
            sortie["state"]["damage"] = "NONE"
            sortie["phase"] = "DECK"
            sortie["action"] = "LAUNCH"
            sortie["due"] = max(self._clock(), self._launch_free_at)
            return True

    # -- lifecycle ----------------------------------------------------------
    def _do_launch(self, sortie: dict[str, Any]) -> dict[str, Any]:
        now = self._clock()
        state = sortie["state"]
        roll = self._rng.random()
        if roll < 0.06:
            sortie["phase"] = "DECK"
            self._set_deck(state)
            self._launch_free_at = now + 2.0
            self._later(sortie, "DECK_READY", 3.0, 7.0)
            return self._event(
                sortie, "DECK_FOUL", "warning", "DECK", "DECK",
                {"reason": self._rng.choice(["ELEVATOR MOVING", "FOD", "PERSONNEL"])},
            )
        if roll < 0.10:
            description = self._rng.choice(["HYDRAULIC LEAK", "RADAR BIT", "ECS"])
            state["damage"] = description
            sortie["phase"] = "MAINT"
            self._later(sortie, "HANGAR", 8.0, 16.0)
            return self._event(
                sortie, "MAINT_DISCREPANCY", "warning", "MAINT", "MAINT",
                {"description": description},
            )

        mode = "emals" if self._rng.random() < 0.45 else "steam"
        weight = self._rng.randint(42000, 54000)
        wod = self._rng.randint(18, 32)
        energy = self._rng.randint(55, 120)
        pressure = self._rng.randint(3000, 5000)
        result = simulate_catapult(
            mode, weight, wod, energy_mj=energy, pressure_psi=pressure
        )
        state.update({
            "speed_kt": result["end_speed_kt"],
            "alt_ft": 40.0,
            "vsi_fpm": 3000.0,
            "aoa_deg": 6.0,
            "g": min(result["peak_g"], 5.0),
            "throttle_pct": 100,
            "heading_deg": 90.0,
            "bank_deg": 8.0,
            "pitch_deg": 9.0,
            "gear": "UP",
            "flaps": "UP",
            "clearance": "—",
            "wire": None,
        })
        extra = {
            "mode": mode,
            "weight_lb": weight,
            "wod_kt": wod,
            "energy_mj": energy,
            "pressure_psi": pressure,
            "stroke_m": 95,
            "end_speed_kt": result["end_speed_kt"],
            "peak_g": result["peak_g"],
            "decision": result["decision"],
            "warnings": result["warnings"],
        }
        if result["decision"] == "NO-GO":
            sortie["phase"] = "DECK"
            self._set_deck(state)
            self._launch_free_at = now + 3.0
            self._later(sortie, "DECK_READY", 5.0, 9.0)
            return self._event(
                sortie, "CATAPULT_LAUNCH", "warning", "SIM", "LAUNCH", extra
            )

        sortie["phase"] = "AIRBORNE"
        self._focus = sortie
        self._launch_free_at = now + self._rng.uniform(6.0, 12.0)
        mission_type = sortie["mission"].get("type")
        if mission_type in {"STRIKE", "EW"} and self._rng.random() < 0.45:
            self._later(sortie, "CAS", 3.0, 8.0)
        else:
            self._later(sortie, "CHECK_IN", 4.0, 10.0)
        return self._event(sortie, "CATAPULT_LAUNCH", "info", "SIM", "LAUNCH", extra)

    def _advance(self, sortie: dict[str, Any]) -> dict[str, Any]:
        action = sortie["action"]
        state = sortie["state"]
        if action == "MAINT":
            description = self._rng.choice(["HYDRAULIC LEAK", "RADAR BIT", "ECS"])
            state["damage"] = description
            sortie["phase"] = "MAINT"
            self._later(sortie, "HANGAR", 8.0, 16.0)
            return self._event(
                sortie, "MAINT_DISCREPANCY", "warning", "MAINT", "MAINT",
                {"description": description},
            )

        if action == "HANGAR":
            if self.auto_ops:
                deck_ready = sum(
                    1 for s in self._sorties
                    if s["phase"] == "DECK" and s["action"] == "DECK_READY"
                )
                if deck_ready < 2:
                    sortie["phase"] = "DECK"
                    self._set_deck(state)
                    state["damage"] = "NONE"
                    self._later(sortie, "DECK_READY", 1.5, 4.0)
                    return self._event(
                        sortie, "DECK_MOVE", "info", "DECK", "DECK",
                        {"direction": "up", "reason": "AUTO"},
                    )
            self._later(sortie, "HANGAR", 4.0, 9.0)
            return self._telemetry()

        if action == "DECK_READY":
            if self.auto_ops and self._clock() >= self._launch_free_at:
                return self._do_launch(sortie)
            self._later(sortie, "DECK_READY", 1.0, 2.5)
            return self._telemetry()

        if action == "LAUNCH":
            if self._clock() < self._launch_free_at:
                sortie["due"] = self._launch_free_at
                return self._telemetry()
            return self._do_launch(sortie)

        if action == "CLEAR_DECK":
            self._set_deck(state)
            state.update({"gear": "UP", "flaps": "UP"})
            sortie["phase"] = "HANGAR"
            self._later(sortie, "HANGAR", 10.0, 20.0)
            return self._event(
                sortie, "DECK_MOVE", "info", "DECK", "HANGAR",
                {"direction": "down", "reason": "CLEAR"},
            )

        if action == "CAS":
            friendlies = self._rng.randint(180, 700)
            self._set_airborne(state)
            self._later(sortie, "CHECK_IN", 3.0, 8.0)
            return self._event(
                sortie, "CAS_BRIEF", "info", "FAC", "CAS", {
                    "target": "TECHNICAL / 2 VEHICLES",
                    "target_location": "4QFJ12345678",
                    "friendlies": {
                        "distance_m": friendlies,
                        "danger_close": friendlies < 300,
                    },
                    "laser_code": "1688",
                },
            )

        if action == "CHECK_IN":
            marshal_alt = self._rng.choice([5000, 7000, 9000])
            state.update({
                "speed_kt": round(self._rng.uniform(260.0, 330.0), 1),
                "alt_ft": float(marshal_alt),
                "vsi_fpm": 0.0,
                "glideslope_error_deg": 0.0,
                "lineup_m": 0.0,
                "aoa_deg": round(self._rng.uniform(3.0, 5.0), 1),
                "g": 1.0,
                "throttle_pct": self._rng.randint(55, 75),
                "heading_deg": 90.0,
                "bank_deg": round(self._rng.uniform(-10.0, 10.0), 1),
                "pitch_deg": 0.0,
                "gear": "UP",
                "flaps": "UP",
                "clearance": "—",
            })
            sortie["phase"] = "MARSHAL"
            self._later(sortie, "BALL", 4.0, 10.0)
            self._focus = sortie
            return self._event(
                sortie, "CHECK_IN", "info", "SIM", "MARSHAL",
                {"marshal_alt_ft": marshal_alt},
            )

        if action in {"BALL", "BALL_CALL"}:
            self._set_approach(state)
            glide = round(self._rng.uniform(-0.4, 0.4), 2)
            lineup = round(self._rng.uniform(-5.0, 5.0), 1)
            sink = self._rng.randint(620, 820)
            state["glideslope_error_deg"] = glide
            state["lineup_m"] = lineup
            state["vsi_fpm"] = float(-sink)
            sortie["phase"] = "FINAL"
            self._later(sortie, "LSO", 1.5, 3.5)
            self._focus = sortie
            return self._event(
                sortie, "BALL_CALL", "info", "SIM", "GROOVE", {
                    "glideslope_error_deg": glide,
                    "lineup_m": lineup,
                    "sink_fpm": sink,
                },
            )

        if action == "LSO":
            call = self._rng.choice(["POWER", "LINEUP", "ON & ON"])
            self._later(sortie, "OUTCOME", 1.5, 3.0)
            return self._event(
                sortie, "LSO_CALL", "caution", "LSO", "GROOVE", {"call": call}
            )

        if action == "OUTCOME":
            return self._outcome(sortie)

        # Defensive fallback: never emit impossible transitions silently.
        self._later(sortie, "HANGAR", 5.0, 10.0)
        return self._telemetry()

    def _outcome(self, sortie: dict[str, Any]) -> dict[str, Any]:
        state = sortie["state"]
        roll = self._rng.random()
        if sortie["retries"] >= 2:
            outcome = "ARREST"
        elif roll < 0.16:
            outcome = "WAVEOFF"
        elif roll < 0.28:
            outcome = "BOLTER"
        else:
            outcome = "ARREST"

        if outcome == "WAVEOFF":
            state.update({
                "speed_kt": 155.0,
                "alt_ft": 120.0,
                "vsi_fpm": 2500.0,
                "aoa_deg": 8.5,
                "g": 1.2,
                "throttle_pct": 95,
                "bank_deg": 15.0,
                "pitch_deg": 10.0,
                "gear": "DOWN",
                "flaps": "HALF",
                "clearance": "WAVEOFF",
            })
            sortie["phase"] = "GO_AROUND"
            sortie["retries"] += 1
            self._later(sortie, "BALL", 10.0, 18.0)
            return self._event(
                sortie, "WAVEOFF", "warning", "LSO", "FINAL",
                {"reason": self._rng.choice(["GLIDESLOPE", "LINEUP", "DECK FOUL"])},
            )

        if outcome == "BOLTER":
            state.update({
                "speed_kt": 150.0,
                "alt_ft": 10.0,
                "vsi_fpm": 600.0,
                "aoa_deg": 9.5,
                "g": 1.3,
                "throttle_pct": 100,
                "bank_deg": 0.0,
                "pitch_deg": 8.0,
                "gear": "DOWN",
                "flaps": "FULL",
                "clearance": "WAVEOFF",
            })
            sortie["phase"] = "GO_AROUND"
            sortie["retries"] += 1
            self._later(sortie, "BALL", 12.0, 20.0)
            return self._event(
                sortie, "BOLTER", "warning", "LSO", "TOUCHDOWN",
                {"reason": self._rng.choice(["MISSED WIRES", "HOOK SKIP"])},
            )

        wire = self._rng.choice([2, 3, 3, 4])
        sink = self._rng.randint(620, 820)
        lineup = round(self._rng.uniform(-4.0, 4.0), 1)
        self._set_deck(state, wire=wire)
        sortie["phase"] = "DECK"
        sortie["retries"] = 0
        self._later(sortie, "CLEAR_DECK", 8.0, 14.0)
        self._focus = None
        return self._event(
            sortie, "ARREST", "info", "LSO", "TOUCHDOWN", {
                "wire": wire,
                "sink_fpm": sink,
                "lineup_m": lineup,
                "grade": "OK" if sink <= 800 else "OK CUT",
            },
        )

    # -- telemetry ----------------------------------------------------------
    def _focus_sortie(self) -> dict[str, Any] | None:
        if self._focus is not None and self._focus["phase"] in {
            "FINAL", "APPROACH", "GROOVE",
        }:
            return self._focus
        for sortie in self._sorties:
            if sortie["phase"] in {"FINAL", "APPROACH", "GROOVE"}:
                return sortie
        if self._focus is not None and self._focus["phase"] not in {"DECK", "MAINT"}:
            return self._focus
        for sortie in self._sorties:
            if sortie["phase"] in {"AIRBORNE", "MARSHAL", "GO_AROUND"}:
                return sortie
        return self._sorties[0] if self._sorties else None

    def _evolve(self, state: dict[str, Any], phase: str) -> None:
        if phase in {"FINAL", "APPROACH", "GROOVE"}:
            state["alt_ft"] = max(40.0, state["alt_ft"] - self._rng.uniform(6.0, 18.0))
            state["speed_kt"] = round(
                min(150.0, max(125.0, state["speed_kt"] + self._rng.uniform(-2.0, 2.0))), 1
            )
            state["vsi_fpm"] = float(-self._rng.randint(650, 790))
            state["glideslope_error_deg"] = round(
                max(-0.7, min(0.7, state.get("glideslope_error_deg", 0.0)
                              + self._rng.uniform(-0.06, 0.06))), 2
            )
            state["lineup_m"] = round(
                max(-8.0, min(8.0, state.get("lineup_m", 0.0)
                              + self._rng.uniform(-0.5, 0.5))), 1
            )
            state["aoa_deg"] = round(self._rng.uniform(7.2, 9.0), 1)
            state["g"] = round(self._rng.uniform(0.95, 1.08), 2)
            state["heading_deg"] = 90.0 + self._rng.uniform(-1.0, 1.0)
            state["bank_deg"] = self._rng.uniform(-2.0, 2.0)
            state["pitch_deg"] = round(self._rng.uniform(3.0, 4.5), 1)
        elif phase in {"AIRBORNE", "MARSHAL", "GO_AROUND"}:
            state["alt_ft"] = max(100.0, state["alt_ft"] + self._rng.uniform(-120.0, 120.0))
            state["speed_kt"] = round(
                min(480.0, max(220.0, state["speed_kt"] + self._rng.uniform(-4.0, 4.0))), 1
            )
            state["vsi_fpm"] = float(self._rng.randint(-900, 900))
            state["glideslope_error_deg"] = 0.0
            state["lineup_m"] = 0.0
            state["aoa_deg"] = round(self._rng.uniform(2.5, 6.0), 1)
            state["g"] = round(self._rng.uniform(1.0, 1.5), 2)
            state["heading_deg"] = (state["heading_deg"] + self._rng.uniform(-2.0, 2.0)) % 360
            state["bank_deg"] = self._rng.uniform(-25.0, 25.0)
            state["pitch_deg"] = round(self._rng.uniform(-3.0, 6.0), 1)
        elif phase == "DECK":
            state["speed_kt"] = 0.0
            state["alt_ft"] = 0.0
            state["vsi_fpm"] = 0.0

    def _telemetry(self) -> dict[str, Any]:
        sortie = self._focus_sortie()
        if sortie is None:  # pragma: no cover - seeded stores always have aircraft
            return {
                "event_id": f"evt-{uuid.uuid4().hex[:12]}",
                "event_time": _utc_now(),
                "source": "SIM",
                "type": "TELEMETRY",
                "severity": "info",
                "phase": "DECK",
                "payload": {"state": {}},
            }
        self._evolve(sortie["state"], sortie["phase"])
        return self._event(
            sortie, "TELEMETRY", "info", "SIM", sortie["phase"]
        )


class FakeEventGenerator:
    """Synthetic feed backed by coherent per-aircraft sortie cycles."""

    def __init__(self, store: OpsStore, seed: int = 7, rate: float = 2.0,
                 on_event: Callable[[dict[str, Any]], None] | None = None) -> None:
        self.store = store
        self._rng = random.Random(seed)
        self.rate = max(0.1, min(20.0, float(rate)))
        self._on_event = on_event
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._director: SortieDirector | None = None

    @property
    def running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def start(self, rate: float | None = None) -> None:
        if rate is not None:
            self.rate = max(0.1, min(20.0, float(rate)))
        if self.running:
            return
        self._director = SortieDirector(self.store, self._rng)
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, name="fake-events", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        thread = self._thread
        if thread is not None and thread is not threading.current_thread():
            thread.join(timeout=2.0)
        self._thread = None

    def director(self) -> SortieDirector:
        if self._director is None:
            self._director = SortieDirector(self.store, self._rng)
        return self._director

    def generate(self) -> dict[str, Any]:
        return self.director().next_event()

    def snapshot_entities(self) -> list[dict[str, Any]]:
        return self.director().snapshot_entities()

    def _run(self) -> None:
        while not self._stop.is_set():
            event = self.generate()
            processed = self.store.ingest(event)
            if self._on_event is not None:
                self._on_event(processed)
            self._stop.wait(1.0 / self.rate)
````

## 28. `src/carrier_sim/ops_demos.py`

````python
"""Deterministic, publicly-modelled carrier operation demos.

The random ``SortieDirector`` is useful for fuzzing, but a classroom demo needs
the same event sequence every time.  These three scripts use the same public
event vocabulary as the rest of the project (deck move, catapult launch,
check-in, ball call, LSO call, waveoff, bolter, arrest, deck foul, maintenance
discrepancy, CAS brief) and are documented in ``docs/DEMO_EVENTS.md``.

Nothing here reproduces a classified or unverified incident.
"""

from __future__ import annotations

import threading
import uuid
from typing import Any, Callable

from .ops import (
    AIRCRAFT_SEED,
    MISSION_SEED,
    PILOT_SEED,
    OpsStore,
    _utc_now,
)


DEMO_SPECS: dict[str, dict[str, Any]] = {
    "recovery_cycle": {
        "name": "演示 1 · 常规弹射与回收循环",
        "description": "机库 → 升甲板 → 弹射 → 报到 → 球叫 → LSO → 拦阻 → 送回机库",
        "reference": "公开航母作业流程中的弹射、着舰信号与拦阻回收事件类型",
    },
    "waveoff_bolter": {
        "name": "演示 2 · 复飞与逃逸复飞",
        "description": "进近复飞 → 重新进近 → 未挂索逃逸 → 再次进近 → 正常拦阻",
        "reference": "公开 LSO 着舰分级资料中的 WAVEOFF / BOLTER / ARREST 处置",
    },
    "deck_emergency": {
        "name": "演示 3 · 甲板异常与弹射中止",
        "description": "升甲板 → 甲板异物 → 弹射 NO-GO → 维修异常 → 重新弹射 → 近距 CAS",
        "reference": "公开航母甲板作业中的 DECK_FOUL、维护异常、弹射中止与 CAS 风险通报",
    },
}


def _base_state(ac: tuple, pilot: tuple, mission: tuple) -> dict[str, Any]:
    aircraft_id, type_, squadron, status, fuel, ordnance, mission_id, _, discrepancy = ac
    damage = discrepancy if discrepancy and discrepancy != "-" else "NONE"
    return {
        "aircraft_type": type_,
        "squadron": squadron,
        "callsign": pilot[1],
        "mission_type": mission[1],
        "speed_kt": 0.0,
        "alt_ft": 0.0,
        "vsi_fpm": 0.0,
        "glideslope_error_deg": 0.0,
        "lineup_m": 0.0,
        "aoa_deg": 0.0,
        "g": 1.0,
        "throttle_pct": 0,
        "fuel_pct": float(fuel),
        "heading_deg": 90.0,
        "bank_deg": 0.0,
        "pitch_deg": 0.0,
        "gear": "UP",
        "flaps": "UP",
        "loadout": ordnance or "—",
        "damage": damage,
        "clearance": "—",
        "wire": None,
        "phase": "HANGAR",
    }


def _initial_entities() -> dict[str, dict[str, Any]]:
    entities: dict[str, dict[str, Any]] = {}
    for index, ac in enumerate(AIRCRAFT_SEED):
        pilot = PILOT_SEED[index % len(PILOT_SEED)]
        mission = MISSION_SEED[index % len(MISSION_SEED)]
        state = _base_state(ac, pilot, mission)
        if ac[3] == "NMC":
            state.update({"phase": "MAINT", "damage": ac[8] or "MAINTENANCE"})
        entities[ac[0]] = {
            "aircraft_id": ac[0],
            "pilot_id": pilot[0],
            "callsign": pilot[1],
            "type": ac[1],
            "squadron": ac[2],
            "mission_id": mission[0],
            "mission_type": mission[1],
            "phase": state["phase"],
            "action": state["phase"],
            "status": ac[3],
            "retries": 0,
            "state": state,
        }
    return entities


def _deck(state: dict[str, Any], action: str = "DECK_READY") -> None:
    state.update({
        "speed_kt": 0.0, "alt_ft": 0.0, "vsi_fpm": 0.0,
        "aoa_deg": 0.0, "g": 1.0, "throttle_pct": 0,
        "heading_deg": 90.0, "bank_deg": 0.0, "pitch_deg": 0.0,
        "gear": "DOWN", "flaps": "FULL", "clearance": "—", "wire": None,
    })


def _approach(state: dict[str, Any]) -> None:
    state.update({
        "speed_kt": 135.0, "alt_ft": 620.0, "vsi_fpm": -710.0,
        "glideslope_error_deg": 0.0, "lineup_m": 0.0, "aoa_deg": 8.2,
        "g": 1.0, "throttle_pct": 62, "heading_deg": 90.0,
        "bank_deg": 0.0, "pitch_deg": 3.6, "gear": "DOWN",
        "flaps": "FULL", "clearance": "CLEARED", "wire": None,
    })


def _airborne(state: dict[str, Any], phase: str = "AIRBORNE") -> None:
    state.update({
        "speed_kt": 300.0, "alt_ft": 5000.0, "vsi_fpm": 0.0,
        "glideslope_error_deg": 0.0, "lineup_m": 0.0, "aoa_deg": 4.0,
        "g": 1.0, "throttle_pct": 65, "heading_deg": 90.0,
        "bank_deg": 0.0, "pitch_deg": 0.0, "gear": "UP",
        "flaps": "UP", "clearance": "—", "wire": None,
    })
    state["phase"] = phase


def _step(
    aircraft_id: str,
    event_type: str,
    phase: str,
    action: str,
    source: str = "SIM",
    severity: str = "info",
    payload: dict[str, Any] | None = None,
    state_patch: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "aircraft_id": aircraft_id,
        "type": event_type,
        "phase": phase,
        "action": action,
        "source": source,
        "severity": severity,
        "payload": payload or {},
        "state": state_patch or {},
    }


DEMO_SCRIPTS: dict[str, list[dict[str, Any]]] = {
    "recovery_cycle": [
        _step("FA18-112", "DECK_MOVE", "DECK", "DECK_READY", "DECK",
              payload={"direction": "up", "reason": "AUTO"}),
        _step("FA18-112", "CATAPULT_LAUNCH", "AIRBORNE", "CHECK_IN", "SIM",
              payload={
                  "mode": "steam", "weight_lb": 47000, "wod_kt": 27,
                  "pressure_psi": 3800, "energy_mj": 80, "stroke_m": 95,
              },
              state_patch={"speed_kt": 148.0, "alt_ft": 80.0, "vsi_fpm": 3000.0,
                           "gear": "UP", "flaps": "UP"}),
        _step("FA18-112", "CHECK_IN", "MARSHAL", "CHECK_IN", "SIM",
              payload={"marshal_alt_ft": 5000}),
        _step("FA18-112", "BALL_CALL", "FINAL", "BALL", "SIM",
              payload={"glideslope_error_deg": 0.0, "lineup_m": 0.0, "sink_fpm": 710}),
        _step("FA18-112", "LSO_CALL", "FINAL", "LSO", "LSO", "caution",
              payload={"call": "ROGER BALL"}),
        _step("FA18-112", "ARREST", "DECK", "CLEAR_DECK", "LSO",
              payload={"sink_fpm": 710, "wire": 3, "grade": "OK"},
              state_patch={"clearance": "—", "wire": 3}),
        _step("FA18-112", "DECK_MOVE", "HANGAR", "HANGAR", "DECK",
              payload={"direction": "down", "reason": "CLEAR"},
              state_patch={"gear": "UP", "flaps": "UP"}),
    ],
    "waveoff_bolter": [
        _step("FA18-116", "WAVEOFF", "GO_AROUND", "BALL", "LSO", "warning",
              payload={"reason": "LINEUP"},
              state_patch={"speed_kt": 155.0, "alt_ft": 420.0, "vsi_fpm": 2500.0,
                           "clearance": "WAVEOFF", "gear": "DOWN", "flaps": "HALF"}),
        _step("FA18-116", "BALL_CALL", "FINAL", "BALL", "SIM",
              payload={"glideslope_error_deg": 0.1, "lineup_m": 1.2, "sink_fpm": 730}),
        _step("FA18-116", "LSO_CALL", "FINAL", "LSO", "LSO", "caution",
              payload={"call": "POWER"}),
        _step("FA18-116", "BOLTER", "GO_AROUND", "BALL", "LSO", "warning",
              payload={"reason": "MISSED WIRES"},
              state_patch={"speed_kt": 150.0, "alt_ft": 380.0, "vsi_fpm": 2300.0,
                           "clearance": "WAVEOFF", "gear": "DOWN", "flaps": "HALF"}),
        _step("FA18-116", "BALL_CALL", "FINAL", "BALL", "SIM",
              payload={"glideslope_error_deg": 0.0, "lineup_m": 0.4, "sink_fpm": 705}),
        _step("FA18-116", "LSO_CALL", "FINAL", "LSO", "LSO", "caution",
              payload={"call": "ROGER BALL"}),
        _step("FA18-116", "ARREST", "DECK", "CLEAR_DECK", "LSO",
              payload={"sink_fpm": 705, "wire": 2, "grade": "OK"},
              state_patch={"clearance": "—", "wire": 2}),
    ],
    "deck_emergency": [
        _step("FA18-114", "DECK_MOVE", "DECK", "DECK_READY", "DECK",
              payload={"direction": "up", "reason": "MAINT COMPLETE"},
              state_patch={"damage": "NONE"}),
        _step("FA18-114", "DECK_FOUL", "DECK", "DECK_READY", "DECK", "warning",
              payload={"reason": "FOD"}),
        _step("FA18-114", "CATAPULT_LAUNCH", "DECK", "DECK_READY", "SIM", "warning",
              payload={
                  "mode": "steam", "weight_lb": 51000, "wod_kt": 12,
                  "pressure_psi": 2100, "energy_mj": 30, "stroke_m": 95,
              }),
        _step("FA18-118", "MAINT_DISCREPANCY", "MAINT", "MAINT", "MAINT", "warning",
              payload={"description": "HYDRAULIC LEAK"},
              state_patch={"damage": "HYDRAULIC LEAK"}),
        _step("FA18-114", "CATAPULT_LAUNCH", "AIRBORNE", "CHECK_IN", "SIM",
              payload={
                  "mode": "steam", "weight_lb": 47000, "wod_kt": 27,
                  "pressure_psi": 3900, "energy_mj": 80, "stroke_m": 95,
              },
              state_patch={"speed_kt": 148.0, "alt_ft": 80.0, "vsi_fpm": 3000.0,
                           "gear": "UP", "flaps": "UP"}),
        _step("FA18-114", "CHECK_IN", "MARSHAL", "CHECK_IN", "SIM",
              payload={"marshal_alt_ft": 5000}),
        _step("FA18-114", "CAS_BRIEF", "CAS", "CAS", "FAC", "warning",
              payload={
                  "target": "TECHNICAL / 2 VEHICLES",
                  "target_location": "4QFJ12345678",
                  "friendlies": {"distance_m": 180, "danger_close": True},
                  "laser_code": "1688",
              }),
    ],
}


class ScriptedDemoDirector:
    """Read-only deterministic actor with the same snapshot API as SortieDirector."""

    def __init__(self, demo: str = "recovery_cycle") -> None:
        if demo not in DEMO_SCRIPTS:
            raise ValueError(f"unknown demo {demo!r}")
        self.demo = demo
        self.auto_ops = True
        self.supports_commands = False
        self._lock = threading.RLock()
        self._entities = _initial_entities()
        self._index = 0
        self._cycle = 0
        self._prepare_aircraft()

    def _prepare_aircraft(self) -> None:
        ids = {step["aircraft_id"] for step in DEMO_SCRIPTS[self.demo]}
        if self.demo == "recovery_cycle":
            self._entities["FA18-112"]["phase"] = "HANGAR"
        elif self.demo == "waveoff_bolter":
            entity = self._entities["FA18-116"]
            entity["phase"] = "FINAL"
            entity["state"]["phase"] = "FINAL"
            _approach(entity["state"])
        elif self.demo == "deck_emergency":
            self._entities["FA18-118"]["phase"] = "MAINT"
            self._entities["FA18-118"]["state"]["phase"] = "MAINT"
        for aircraft_id in ids:
            entity = self._entities[aircraft_id]
            entity["state"]["phase"] = entity["phase"]

    def reset(self) -> None:
        self._entities = _initial_entities()
        self._prepare_aircraft()

    def next_event(self) -> dict[str, Any]:
        with self._lock:
            steps = DEMO_SCRIPTS[self.demo]
            if self._index >= len(steps):
                self._cycle += 1
                self._index = 0
                self.reset()
            index = self._index
            step = steps[index]
            self._index += 1
            aircraft_id = step["aircraft_id"]
            entity = self._entities[aircraft_id]
            state = entity["state"]
            phase = step["phase"]
            entity["phase"] = phase
            state["phase"] = phase
            entity["action"] = step["action"]
            patch = dict(step["state"])
            if phase in {"HANGAR", "MAINT"}:
                state.update({"speed_kt": 0.0, "alt_ft": 0.0, "vsi_fpm": 0.0,
                              "gear": "UP", "flaps": "UP"})
            elif phase == "DECK":
                _deck(state)
            elif phase in {"APPROACH", "FINAL", "GROOVE"}:
                _approach(state)
            elif phase in {"AIRBORNE", "MARSHAL", "GO_AROUND", "CAS"}:
                _airborne(state, phase)
            state.update(patch)
            payload = dict(step["payload"])
            payload["state"] = dict(state)
            return {
                "event_id": f"demo-{self.demo}-{self._cycle}-{index}",
                "event_time": _utc_now(),
                "source": step["source"],
                "type": step["type"],
                "severity": step["severity"],
                "mission_id": entity["mission_id"],
                "aircraft_id": aircraft_id,
                "pilot_id": entity["pilot_id"],
                "phase": phase,
                "payload": payload,
            }

    def snapshot_entities(self) -> list[dict[str, Any]]:
        with self._lock:
            priority = {
                "FINAL": 0, "APPROACH": 1, "GROOVE": 2, "GO_AROUND": 3,
                "AIRBORNE": 4, "MARSHAL": 5, "DECK": 6, "HANGAR": 7, "MAINT": 8,
            }
            entities = []
            for entity in self._entities.values():
                item = dict(entity)
                item["state"] = dict(entity["state"])
                item["state"]["phase"] = entity["phase"]
                entities.append(item)
            entities.sort(key=lambda item: (
                priority.get(item["phase"], 9), item.get("callsign") or ""
            ))
            return entities

    def set_auto_ops(self, enabled: bool) -> bool:
        with self._lock:
            self.auto_ops = bool(enabled)
            return self.auto_ops

    # Read-only demo: operator commands are rejected by the API.
    def force_waveoff(self, *args: Any, **kwargs: Any) -> None:
        return None

    def force_clearance(self, *args: Any, **kwargs: Any) -> None:
        return None

    def force_to_deck(self, *args: Any, **kwargs: Any) -> None:
        return None

    def force_to_hangar(self, *args: Any, **kwargs: Any) -> None:
        return None

    def force_launch(self, *args: Any, **kwargs: Any) -> bool:
        return False


class ScriptedDemoGenerator:
    """Background event feed for one deterministic demo script."""

    def __init__(self, store: OpsStore, demo: str = "recovery_cycle",
                 rate: float = 2.0, loop: bool = True) -> None:
        if demo not in DEMO_SCRIPTS:
            raise ValueError(f"unknown demo {demo!r}")
        self.store = store
        self.demo = demo
        self.loop = loop
        self.read_only = True
        self.rate = max(0.1, min(20.0, float(rate)))
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._director: ScriptedDemoDirector | None = None

    @property
    def running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def start(self) -> None:
        if self.running:
            return
        self._director = ScriptedDemoDirector(self.demo)
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, name="scripted-demo", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        thread = self._thread
        if thread is not None and thread is not threading.current_thread():
            thread.join(timeout=2.0)
        self._thread = None

    def director(self) -> ScriptedDemoDirector:
        if self._director is None:
            self._director = ScriptedDemoDirector(self.demo)
        return self._director

    def generate(self) -> dict[str, Any]:
        return self.director().next_event()

    def snapshot_entities(self) -> list[dict[str, Any]]:
        return self.director().snapshot_entities()

    def _run(self) -> None:
        while not self._stop.is_set():
            director = self.director()
            if not self.loop and director._index >= len(DEMO_SCRIPTS[self.demo]):
                break
            event = self.generate()
            self.store.ingest(event)
            self._stop.wait(1.0 / self.rate)


def demo_list() -> list[dict[str, str]]:
    return [
        {"id": key, "name": spec["name"], "description": spec["description"],
         "reference": spec["reference"]}
        for key, spec in DEMO_SPECS.items()
    ]
````

## 29. `src/carrier_sim/opsui/console.css`

````css
/* CVN-73 carrier operations console — rebuilt tactical layout. */
:root {
  color-scheme: dark;
  --bg: #05080c;
  --panel: #0a1017;
  --panel2: #0d151e;
  --line: #1b2a36;
  --line2: #273c4c;
  --text: #dbe8f0;
  --text2: #93a9b8;
  --muted: #5f7584;
  --cyan: #5ed7ff;
  --cyan-dim: rgba(94, 215, 255, .14);
  --green: #6dffa6;
  --green-dim: rgba(109, 255, 166, .1);
  --amber: #ffc14d;
  --amber-dim: rgba(255, 193, 77, .12);
  --red: #ff5d5d;
  --red-dim: rgba(255, 93, 93, .12);
  --blue: #6aa8ff;
  --font: system-ui, -apple-system, "Segoe UI", "Microsoft YaHei", sans-serif;
  --mono: "Cascadia Mono", Consolas, "Microsoft YaHei", ui-monospace, monospace;
}
* { box-sizing: border-box; }
html, body { margin: 0; height: 100%; }
body {
  background:
    radial-gradient(1200px 700px at 55% -10%, #0c1a24 0, transparent 60%),
    var(--bg);
  color: var(--text);
  font: 13px/1.4 var(--font);
  -webkit-font-smoothing: antialiased;
}
button, input { font: inherit; color: inherit; }
h1, h2, p { margin: 0; }
b { font-weight: 600; }
.mono { font-family: var(--mono); }

/* ------------------------------------------------------------- command bar */
.cmdbar {
  height: 64px; padding: 0 16px; display: flex; align-items: center; gap: 22px;
  border-bottom: 1px solid var(--line2);
  background: linear-gradient(180deg, #0c1620, #070c12);
  box-shadow: inset 0 1px 0 rgba(255,255,255,.05);
  position: sticky; top: 0; z-index: 20;
}
.brand { display: flex; align-items: center; gap: 12px; min-width: 320px; }
.hull {
  font: 700 22px/1 var(--mono); color: var(--cyan); letter-spacing: -.02em;
  text-shadow: 0 0 18px rgba(94,215,255,.4);
}
.brand h1 { font-size: 15px; font-weight: 650; letter-spacing: .04em; }
.brand p { font: 10px/1.3 var(--mono); color: var(--muted); letter-spacing: .08em; text-transform: uppercase; }
.chips { display: flex; gap: 7px; flex-wrap: wrap; }
.chip {
  padding: 5px 9px; border: 1px solid var(--line2); background: #0a121a;
  font: 10px/1 var(--mono); letter-spacing: .06em; color: var(--text2);
}
.chip.good { color: var(--green); border-color: rgba(109,255,166,.35); }
.chip.warn { color: var(--amber); border-color: rgba(255,193,77,.4); background: var(--amber-dim); }
.chip.crit { color: var(--red); border-color: rgba(255,93,93,.45); background: var(--red-dim); }
.chip.muted { color: var(--muted); }
.clockbox { margin-left: auto; display: flex; align-items: center; gap: 14px; }
.clock { font: 700 16px/1 var(--mono); font-variant-numeric: tabular-nums; }
.live { display: inline-flex; align-items: center; gap: 6px; font: 700 9px/1 var(--mono); color: var(--red); letter-spacing: .18em; }
.live i { width: 6px; height: 6px; border-radius: 50%; background: var(--red); box-shadow: 0 0 8px var(--red); animation: pulse 1.6s infinite; }
@keyframes pulse { 0%,100%{opacity:1} 50%{opacity:.25} }

/* ---------------------------------------------------------------- console */
.console {
  height: calc(100vh - 64px);
  display: grid; gap: 12px; padding: 12px;
  grid-template-columns: 340px minmax(0, 1fr) 420px;
  grid-template-rows: minmax(0, 1fr) 300px;
  grid-template-areas:
    "entities scene right"
    "bottom bottom bottom";
}
.panel {
  background: linear-gradient(180deg, var(--panel2), var(--panel));
  border: 1px solid var(--line);
  border-radius: 3px;
  min-width: 0; min-height: 0;
  display: flex; flex-direction: column;
  box-shadow: inset 0 1px 0 rgba(255,255,255,.035), 0 8px 24px rgba(0,0,0,.25);
}
.panel-head {
  display: flex; align-items: center; justify-content: space-between; gap: 10px;
  padding: 10px 12px; border-bottom: 1px solid var(--line);
  min-height: 44px;
}
.panel-head > div { display: flex; align-items: baseline; gap: 8px; min-width: 0; }
.panel-head h2 {
  margin: 0; font: 700 11px/1 var(--mono); letter-spacing: .14em;
  color: var(--text); text-transform: uppercase;
}
.panel-head .sub, .panel-head .hint {
  font: 9px/1.3 var(--mono); color: var(--muted); letter-spacing: .04em;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.count {
  font: 700 10px/1 var(--mono); color: var(--cyan);
  padding: 2px 5px; border: 1px solid rgba(94,215,255,.35); background: var(--cyan-dim);
}
.right { grid-area: right; display: grid; grid-template-rows: minmax(0, 1.3fr) minmax(0, 1fr); gap: 12px; min-height: 0; }
.entities { grid-area: entities; }
.scene { grid-area: scene; }
.bottom { grid-area: bottom; display: grid; grid-template-columns: 1.15fr 1fr 1.25fr; gap: 12px; min-height: 0; }

/* --------------------------------------------------------------- entities */
.authority {
  display: flex; align-items: center; gap: 10px;
  padding: 9px 12px; border-bottom: 1px solid var(--line);
}
.authority .k { font: 9px/1 var(--mono); color: var(--muted); letter-spacing: .12em; }
.led { width: 8px; height: 8px; border-radius: 50%; background: var(--muted); box-shadow: 0 0 8px transparent; margin-left: auto; }
.authority.control .led { background: var(--green); box-shadow: 0 0 9px var(--green); }
.seg { display: inline-flex; border: 1px solid var(--line2); background: #070c12; }
.seg button {
  appearance: none; border: 0; background: transparent; color: var(--muted);
  padding: 6px 13px; font: 700 10px/1 var(--mono); letter-spacing: .06em; cursor: pointer;
}
.seg button.active { background: var(--cyan-dim); color: var(--cyan); box-shadow: inset 0 -2px 0 var(--cyan); }
.filter { display: flex; gap: 5px; flex-wrap: wrap; padding: 8px 12px; border-bottom: 1px solid var(--line); }
.filter button {
  appearance: none; border: 1px solid var(--line); background: transparent; color: var(--muted);
  padding: 4px 8px; font: 9px/1 var(--mono); cursor: pointer;
}
.filter button.active { color: var(--cyan); border-color: rgba(94,215,255,.4); background: var(--cyan-dim); }
.entity-list { flex: 1; overflow: auto; padding: 6px; display: flex; flex-direction: column; gap: 4px; }
.entity-card {
  position: relative; display: grid; grid-template-columns: 10px minmax(0, 1fr) auto;
  gap: 8px; padding: 8px 9px; cursor: pointer;
  border: 1px solid transparent; background: #080e14;
}
.entity-card:hover { background: #0b151e; border-color: var(--line2); }
.entity-card.selected { background: rgba(94,215,255,.07); border-color: rgba(94,215,255,.55); box-shadow: inset 3px 0 0 var(--cyan); }
.entity-card .dot { width: 7px; height: 7px; border-radius: 50%; margin-top: 4px; background: var(--muted); }
.entity-card[data-tone="approach"] .dot { background: var(--amber); box-shadow: 0 0 7px rgba(255,193,77,.6); }
.entity-card[data-tone="air"] .dot { background: var(--blue); }
.entity-card[data-tone="deck"] .dot { background: var(--green); }
.entity-card[data-tone="maint"] .dot { background: var(--red); }
.entity-card[data-tone="hangar"] .dot { background: #6f8492; }
.entity-card .who { min-width: 0; }
.entity-card .cs { display: flex; align-items: baseline; gap: 7px; }
.entity-card .cs b { font: 700 13px/1 var(--mono); letter-spacing: .03em; }
.entity-card .cs span { font: 9px/1 var(--mono); color: var(--muted); }
.entity-card .meta {
  margin-top: 4px; display: flex; gap: 9px; font: 9px/1 var(--mono); color: var(--text2);
  white-space: nowrap; overflow: hidden;
}
.entity-card .phase { font: 700 9px/1 var(--mono); color: var(--text2); padding: 3px 5px; border: 1px solid var(--line); }
.entity-card.selected .phase { color: var(--cyan); border-color: rgba(94,215,255,.4); }
.entity-card .fuel { grid-column: 2; height: 3px; background: var(--line); margin-top: 2px; }
.entity-card .fuel i { display: block; height: 100%; background: var(--green); opacity: .7; }
.entity-foot {
  display: flex; justify-content: space-between; gap: 10px; padding: 7px 12px;
  border-top: 1px solid var(--line); font: 9px/1 var(--mono); color: var(--muted);
}

/* ------------------------------------------------------------------ scene */
.alert-strip {
  padding: 6px 12px; border-bottom: 1px solid var(--line);
  font: 9px/1.3 var(--mono); color: var(--muted); letter-spacing: .04em;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.alert-strip.warn { color: var(--amber); background: rgba(255,193,77,.05); }
.alert-strip.crit { color: var(--red); background: rgba(255,93,93,.06); }
.viewport { position: relative; flex: 1; min-height: 0; background: #010304; overflow: hidden; }
#scene3d { display: block; width: 100%; height: 100%; cursor: grab; }
#scene3d.dragging { cursor: grabbing; }
.camera-hint {
  position: absolute; right: 10px; bottom: 8px; pointer-events: none;
  font: 8px/1 var(--mono); color: rgba(147,169,184,.5); letter-spacing: .06em;
}
.scene-foot {
  display: grid; grid-template-columns: repeat(4, minmax(0, 1fr));
  border-top: 1px solid var(--line); background: #070c12;
}
.scene-foot > div { padding: 7px 10px; border-right: 1px solid var(--line); min-width: 0; }
.scene-foot > div:last-child { border-right: 0; }
.scene-foot span { display: block; font: 8px/1 var(--mono); color: var(--muted); letter-spacing: .1em; }
.scene-foot b { display: block; margin-top: 4px; font: 700 12px/1 var(--mono); color: var(--text); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.scene-foot b.decision.wave { color: var(--red); }
.scene-foot b.decision.go { color: var(--green); }

/* ------------------------------------------------------------------- data */
.data { grid-area: auto; overflow: hidden; min-height: 0; }
.data-ident {
  display: flex; align-items: center; justify-content: space-between; gap: 10px;
  padding: 9px 12px; border-bottom: 1px solid var(--line);
}
.data-ident b { font: 700 16px/1 var(--mono); letter-spacing: .02em; }
.data-ident span { display: block; margin-top: 4px; font: 9px/1 var(--mono); color: var(--muted); }
.data-ident .phase {
  margin: 0; padding: 5px 7px; border: 1px solid var(--line2);
  font: 700 10px/1 var(--mono); color: var(--cyan);
}
.data-grid {
  display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 1px;
  background: var(--line); border-bottom: 1px solid var(--line);
  flex: 1; overflow: auto; align-content: start;
}
.data-grid > div { background: #080e14; padding: 6px 8px; min-width: 0; }
.data-grid > div.wide { grid-column: 1 / span 2; }
.data-grid span { display: block; font: 8px/1 var(--mono); color: var(--muted); letter-spacing: .08em; }
.data-grid b { display: block; margin-top: 4px; font: 600 12px/1.2 var(--mono); color: var(--text); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.command-row { display: flex; gap: 6px; padding: 9px 10px 4px; }
.command-row .btn { flex: 1; }
.command-note { padding: 0 10px 10px; font: 9px/1.3 var(--mono); color: var(--muted); }

/* ----------------------------------------------------------------- events */
.events { min-height: 0; }
.event-list { flex: 1; overflow: auto; font: 10px/1.3 var(--mono); }
.event-row {
  display: grid; grid-template-columns: 54px 84px minmax(0, 1fr) 52px;
  gap: 7px; align-items: center; padding: 6px 10px;
  border-bottom: 1px solid rgba(27,42,54,.6); cursor: pointer;
}
.event-row:hover { background: rgba(94,215,255,.04); }
.event-row .t { color: var(--muted); font-variant-numeric: tabular-nums; }
.event-row .type { color: var(--text); font-weight: 600; }
.event-row .detail { color: var(--text2); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.event-row .sev { text-align: right; font-size: 8px; font-weight: 700; letter-spacing: .06em; }
.event-row[data-tone="good"] { box-shadow: inset 2px 0 0 var(--green); }
.event-row[data-tone="warning"] { box-shadow: inset 2px 0 0 var(--amber); }
.event-row[data-tone="critical"] { box-shadow: inset 2px 0 0 var(--red); }
.event-row[data-tone="info"] { box-shadow: inset 2px 0 0 var(--blue); }
.sev-good { color: var(--green); }
.sev-warning, .sev-caution { color: var(--amber); }
.sev-critical { color: var(--red); }
.sev-info { color: var(--blue); }
.empty { padding: 14px 12px; color: var(--muted); font: 10px/1.5 var(--mono); }

/* ------------------------------------------------------- launch / recovery */
.ops-panel-body { flex: 1; min-height: 0; display: flex; flex-direction: column; gap: 6px; padding: 8px 10px; overflow: hidden; }
.queues { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px; flex: 1; min-height: 0; }
.queue-col { min-width: 0; min-height: 0; display: flex; flex-direction: column; border: 1px solid var(--line); background: #070c12; }
.queue-col h3 {
  margin: 0; padding: 5px 7px; border-bottom: 1px solid var(--line);
  font: 700 8px/1 var(--mono); letter-spacing: .1em; color: var(--muted);
  display: flex; justify-content: space-between;
}
.queue-col h3 span { color: var(--cyan); }
.queue-list { flex: 1; min-height: 0; overflow: auto; padding: 4px; display: flex; flex-direction: column; gap: 3px; }
.queue-row {
  display: flex; align-items: center; gap: 5px; padding: 4px 5px;
  background: #0a121a; border: 1px solid transparent; font: 9px/1.2 var(--mono);
}
.queue-row:hover { border-color: var(--line2); }
.queue-row .who { min-width: 0; flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.queue-row .who b { color: var(--text); }
.queue-row .who span { color: var(--muted); margin-left: 4px; }
.queue-row .btn { padding: 3px 5px; font-size: 8px; letter-spacing: .02em; }
.queue-row .empty { padding: 4px; font-size: 8px; }
.launch-compact {
  display: grid; grid-template-columns: auto auto minmax(0, 1fr) auto; align-items: center;
  gap: 8px; padding-top: 6px; border-top: 1px solid var(--line);
}
.launch-compact .launch-sliders { gap: 6px; }
.launch-compact .launch-sliders label { font-size: 7px; gap: 2px; }
.launch-compact .launch-readouts { margin-left: 0; gap: 8px; }
.launch-compact .launch-readouts b { font-size: 11px; }
.launch-compact .warn { display: none; }

/* ----------------------------------------------------------------- launch */
.launch-body { padding: 9px 11px; display: flex; flex-direction: column; gap: 8px; flex: 1; overflow: auto; }
.launch-top { display: flex; align-items: center; gap: 12px; }
.launch-readouts { display: flex; gap: 12px; margin-left: auto; }
.launch-readouts div { text-align: right; }
.launch-readouts span { display: block; font: 8px/1 var(--mono); color: var(--muted); }
.launch-readouts b { display: block; margin-top: 3px; font: 700 13px/1 var(--mono); }
.launch-sliders { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 10px; }
.launch-sliders label { display: flex; flex-direction: column; gap: 4px; font: 8px/1 var(--mono); color: var(--muted); }
.launch-sliders output { color: var(--text); font-weight: 600; }
.launch-action { display: flex; align-items: center; gap: 10px; margin-top: auto; }
.launch-action .warn { font: 8px/1.3 var(--mono); color: var(--muted); }
input[type="range"] { width: 100%; height: 14px; appearance: none; background: transparent; cursor: pointer; }
input[type="range"]::-webkit-slider-runnable-track { height: 3px; background: var(--line2); }
input[type="range"]::-webkit-slider-thumb {
  appearance: none; width: 11px; height: 11px; margin-top: -4px;
  background: var(--cyan); border-radius: 0; box-shadow: 0 0 7px rgba(94,215,255,.5);
}
input[type="range"]::-moz-range-track { height: 3px; background: var(--line2); }
input[type="range"]::-moz-range-thumb { width: 11px; height: 11px; border: 0; background: var(--cyan); border-radius: 0; }
.btn {
  appearance: none; border: 1px solid var(--line2); background: #0b141d;
  color: var(--text2); padding: 7px 10px; cursor: pointer;
  font: 700 9px/1 var(--mono); letter-spacing: .08em; text-transform: uppercase;
}
.btn:hover { border-color: rgba(94,215,255,.5); color: var(--cyan); }
.btn.primary { border-color: rgba(94,215,255,.55); background: var(--cyan-dim); color: var(--cyan); }
.btn.danger { border-color: rgba(255,93,93,.5); background: var(--red-dim); color: var(--red); }
.btn:disabled { opacity: .35; cursor: not-allowed; }

/* --------------------------------------------------------------- recovery */
.recovery-body { flex: 1; display: grid; grid-template-columns: 150px minmax(0, 1fr); gap: 1px; background: var(--line); }
.big-stat { background: #080e14; padding: 12px; display: flex; flex-direction: column; gap: 5px; }
.big-stat span { font: 8px/1 var(--mono); color: var(--muted); letter-spacing: .1em; }
.big-stat b { font: 700 32px/1 var(--mono); color: var(--green); letter-spacing: -.03em; }
.big-stat em { font: 9px/1.4 var(--mono); color: var(--muted); font-style: normal; }
.recovery-grid { display: grid; grid-template-rows: 1fr 1fr; gap: 1px; background: var(--line); }
.recovery-grid > div { background: #080e14; padding: 8px 10px; min-width: 0; }
.recovery-grid span { display: block; font: 8px/1 var(--mono); color: var(--muted); letter-spacing: .08em; }
.recovery-grid b { display: block; margin-top: 4px; font: 700 17px/1 var(--mono); }
.recovery-grid em { display: block; margin-top: 4px; font: 8px/1.35 var(--mono); color: var(--muted); font-style: normal; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }

/* --------------------------------------------------------------- pipeline */
.pipeline-body { flex: 1; padding: 8px 10px; display: flex; flex-direction: column; gap: 7px; overflow: auto; }
.pipe-row { display: flex; align-items: baseline; gap: 7px; flex-wrap: wrap; font: 9px/1.2 var(--mono); }
.pipe-row .k { color: var(--muted); letter-spacing: .06em; }
.pipe-row b { color: var(--text2); font-weight: 600; }
.pipe-generator, .pipe-actions { display: flex; align-items: center; gap: 7px; flex-wrap: wrap; }
.pipe-generator label { font: 8px/1 var(--mono); color: var(--muted); display: flex; align-items: center; gap: 4px; }
.pipe-generator input {
  width: 44px; background: #081019; border: 1px solid var(--line2);
  color: var(--text); font: 9px/1 var(--mono); padding: 4px;
}
.pipe-generator span, .pipe-actions span { font: 8px/1.3 var(--mono); color: var(--muted); }
.rule-strip {
  display: flex; gap: 8px; flex-wrap: wrap; padding-top: 6px;
  border-top: 1px solid var(--line); font: 8px/1.3 var(--mono); color: var(--muted);
}
.rule-strip b { color: var(--text2); }

/* ------------------------------------------------------------------ toast */
.toast {
  position: fixed; right: 16px; bottom: 16px; z-index: 100;
  background: #0b141d; border: 1px solid rgba(94,215,255,.45); color: var(--cyan);
  padding: 9px 12px; font: 10px/1 var(--mono); letter-spacing: .04em;
  opacity: 0; transform: translateY(8px); transition: .18s; pointer-events: none;
}
.toast.show { opacity: 1; transform: translateY(0); }

/* -------------------------------------------------------------- responsive */
@media (max-width: 1400px) {
  .console {
    height: auto; min-height: calc(100vh - 64px);
    grid-template-columns: 320px minmax(0, 1fr);
    grid-template-rows: 600px auto 300px;
    grid-template-areas:
      "entities scene"
      "right right"
      "bottom bottom";
  }
  .right { grid-template-columns: 1fr 1fr; grid-template-rows: auto; }
  .bottom { grid-template-columns: 1fr 1fr; }
  .pipeline { grid-column: 1 / span 2; }
}
@media (max-width: 900px) {
  .cmdbar { height: auto; flex-wrap: wrap; padding: 10px 12px; gap: 10px; }
  .brand { min-width: 0; }
  .clockbox { margin-left: 0; }
  .console {
    grid-template-columns: 1fr;
    grid-template-rows: auto;
    grid-template-areas: "scene" "entities" "right" "bottom";
    padding: 8px;
  }
  .scene { min-height: 620px; }
  .entities { min-height: 420px; }
  .right { grid-template-columns: 1fr; }
  .bottom { grid-template-columns: 1fr; }
  .pipeline { grid-column: auto; }
  .data-grid { grid-template-columns: 1fr 1fr; }
}
````

## 30. `src/carrier_sim/opsui/console.js`

````javascript
/* CVN-73 carrier operations console — multi-entity control + true 3D view.
   No dependencies, no build step, works offline. */
(() => {
  "use strict";

  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  const fmt = (n, d = 0) => (Number.isFinite(Number(n)) ? Number(n).toFixed(d) : "—");

  const EVENT_ZH = {
    ARREST: "拦阻着舰", WAVEOFF: "复飞", BOLTER: "逃逸复飞",
    CATAPULT_LAUNCH: "弹射起飞", DECK_FOUL: "甲板冲突",
    MAINT_DISCREPANCY: "维修异常", CAS_BRIEF: "CAS 简报", CRASH: "坠毁",
    CHECK_IN: "报到", BALL_CALL: "球叫", LSO_CALL: "LSO 呼叫", TELEMETRY: "遥测",
    DECK_MOVE: "甲板调度",
  };
  const KEY_TYPES = new Set([
    "ARREST", "WAVEOFF", "BOLTER", "CATAPULT_LAUNCH", "DECK_FOUL",
    "MAINT_DISCREPANCY", "CAS_BRIEF", "CRASH", "DECK_MOVE",
  ]);
  const SEVERITY_ZH = { info: "信息", caution: "注意", warning: "告警", critical: "严重" };
  const TONE_ZH = { good: "正常", warning: "告警", critical: "严重", info: "信息" };
  const PHASE_ZH = {
    LAUNCH: "起飞", AIRBORNE: "任务中", MARSHAL: "待机", APPROACH: "进近",
    GROOVE: "五边", FINAL: "五边末端", "GO_AROUND": "复飞",
    TOUCHDOWN: "着舰", DECK: "甲板", HANGAR: "机库", MAINT: "维修", CAS: "CAS",
  };
  const SOURCE_ZH = {
    CATCC: "空管中心", LSO: "着舰指挥官", DECK: "甲板", MAINT: "机务",
    SIM: "模拟", METOC: "气象", FAC: "前沿空管", JTAC: "联合终端",
    STANAG: "STANAG", API: "接口",
  };
  const REASON_ZH = {
    GLIDESLOPE: "下滑道", LINEUP: "横向对正", "DECK FOUL": "甲板冲突",
    "MISSED WIRES": "未挂索", "HOOK SKIP": "尾钩跳飞", CONTROL: "控制员指令",
    "ELEVATOR MOVING": "升降机运行", FOD: "甲板异物", PERSONNEL: "人员闯入",
    "HYDRAULIC LEAK": "液压泄漏", "RADAR BIT": "雷达自检", ECS: "环控系统",
  };
  const MODE_ZH = { steam: "蒸汽", emals: "电磁" };
  const DECISION_ZH = { GO: "放行", "NO-GO": "禁止" };
  const GRADE_ZH = { OK: "合格", "OK CUT": "合格（切断）" };
  const AC_STATUS_ZH = { MC: "完好", PMC: "部分完好", NMC: "不可用" };
  const MISSION_TYPE_ZH = {
    STRIKE: "打击", CAP: "战斗巡逻", TANKER: "加油", EW: "电子战", SAR: "搜救",
  };
  const MISSION_STATUS_ZH = {
    LAUNCHED: "已起飞", RECOVERING: "回收中", PLANNED: "计划",
    STANDBY: "待命", MAINT: "维修",
  };
  const GEAR_ZH = { DOWN: "放下", UP: "收起" };
  const FLAPS_ZH = { FULL: "全放", HALF: "半放", UP: "收起" };
  const CLEARANCE_ZH = { CLEARED: "已许可", WAVEOFF: "复飞", "—": "—" };
  const DAMAGE_ZH = {
    NONE: "无", "Radar BIT": "雷达自检", ECS: "环控系统",
    "Hydraulic leak": "液压泄漏", "Engine vibration": "发动机振动",
    "ALIS sync": "ALIS 同步",
  };
  const LSO_ZH = { POWER: "加油门", LINEUP: "对正", "ON & ON": "保持", "ROGER BALL": "收到球" };
  const WARNING_ZH = {
    "END SPEED BELOW MINIMUM": "末端速度低于最小值",
    "PEAK G ABOVE LIMIT": "峰值 G 超限",
    "LOW WOD": "甲板风偏低",
  };
  const RULE_ZH = {
    waveoff_detection: "复飞检测", touchdown_dispersion: "着舰散布",
    autograde_lso: "LSO 自动评分", readiness_score: "战备评分",
    danger_close_cas: "CAS 危险距离",
  };
  const FLAG_ZH = {
    CATAPULT_GO: "弹射放行", CATAPULT_NO_GO: "弹射禁止", DANGER_CLOSE: "危险距离",
  };

  function zh(map, value) {
    if (value === null || value === undefined || value === "") return "—";
    return map[value] || value;
  }

  const state = {
    entities: [],
    entityRevs: {},
    selectedId: null,
    filter: "all",
    authority: "observe",
    events: [],
    summary: null,
    pipeline: null,
    missions: [],
    fake: { running: false, rate: 0, demo: null, read_only: true },
    opsMode: "auto",
    lso: {},
    mode: "steam",
    launch: null,
    inputTimer: 0,
    refreshing: false,
    entityTimer: 0,
    statsTimer: 0,
    statsDebounce: 0,
    statsRefreshing: false,
    statsSeq: 0,
    scene: {
      canvas: null, ctx: null, w: 0, h: 0, dpr: 1,
      yaw: 0.0, pitch: 0.08, distance: 1.0,
      dragging: false, moved: 0, lastX: 0, lastY: 0,
      hits: [],
    },
  };

  // ------------------------------------------------------------------ utils
  function esc(value) {
    return String(value ?? "").replace(/[&<>"']/g, (ch) => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
    }[ch]));
  }

  function toast(text) {
    const el = $("#toast");
    if (!el) return;
    el.textContent = text;
    el.classList.add("show");
    clearTimeout(toast._t);
    toast._t = setTimeout(() => el.classList.remove("show"), 2200);
  }

  async function getJSON(path) {
    const response = await fetch(path, { cache: "no-store" });
    if (!response.ok) throw new Error(`${path}: HTTP ${response.status}`);
    return response.json();
  }

  async function postJSON(path, body) {
    const response = await fetch(path, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok || data.ok === false) {
      throw new Error(data.error || `${path}: HTTP ${response.status}`);
    }
    return data;
  }

  function timeOf(iso) {
    if (!iso) return "--:--:--";
    const date = new Date(iso);
    if (Number.isNaN(date.getTime())) return String(iso).slice(11, 19);
    return date.toISOString().slice(11, 19);
  }

  function toneOf(event) {
    if (!event) return "info";
    if (event.severity === "critical" || event.type === "CRASH") return "critical";
    if (event.type === "ARREST") return "good";
    if (event.type === "CATAPULT_LAUNCH") {
      const decision = event.payload && event.payload.decision;
      return decision === "GO" ? "good" : "warning";
    }
    if (event.type === "CAS_BRIEF") {
      return event.payload && event.payload.danger_close ? "warning" : "info";
    }
    if (event.severity === "warning" || event.severity === "caution") return "warning";
    return "info";
  }

  function isKeyEvent(event) {
    if (!event || !KEY_TYPES.has(event.type)) return false;
    if (event.type === "CAS_BRIEF") {
      return Boolean(event.payload && event.payload.danger_close);
    }
    return true;
  }

  function detailOf(event) {
    const p = event.payload || {};
    switch (event.type) {
      case "ARREST":
        return `第 ${p.wire || "?"} 索 · ${zh(GRADE_ZH, p.grade || "OK")} · ${fmt(p.sink_fpm)} 英尺/分`;
      case "WAVEOFF":
      case "BOLTER":
        return `原因：${zh(REASON_ZH, p.reason)}`;
      case "CATAPULT_LAUNCH":
        return `${zh(MODE_ZH, p.mode)} ${p.drive || ""} · ${fmt(p.end_speed_kt, 1)} 节 · ${zh(DECISION_ZH, p.decision)}`;
      case "DECK_FOUL":
        return zh(REASON_ZH, p.reason) || "甲板受阻";
      case "MAINT_DISCREPANCY":
        return zh(REASON_ZH, p.description) || "维修异常";
      case "DECK_MOVE":
        return p.direction === "down" ? "甲板 → 机库" : "机库 → 甲板";
      case "CAS_BRIEF": {
        const distance = p.friendlies && p.friendlies.distance_m;
        return `友军 ${fmt(distance)} 米 · ${p.danger_close ? "危险距离" : "安全"}`;
      }
      default:
        return (p.rule_flags || []).map((flag) => zh(FLAG_ZH, flag)).join(" / ") || "";
    }
  }

  function phaseGroup(phase) {
    if (["FINAL", "APPROACH", "GROOVE", "GO_AROUND"].includes(phase)) return "approach";
    if (["AIRBORNE", "MARSHAL"].includes(phase)) return "airborne";
    if (phase === "HANGAR") return "hangar";
    if (phase === "MAINT") return "maint";
    return "deck";
  }

  function selectedEntity() {
    return state.entities.find((entity) => entity.aircraft_id === state.selectedId) || null;
  }

  function selectedState() {
    const entity = selectedEntity();
    return (entity && entity.state) || {};
  }

  function decisionFor(entity) {
    if (!entity) return { label: "—", wave: false, approach: false };
    const st = entity.state || {};
    const approach = phaseGroup(entity.phase) === "approach";
    const wave = entity.phase === "GO_AROUND"
      || st.clearance === "WAVEOFF"
      || (approach && (Math.abs(Number(st.glideslope_error_deg) || 0) > 0.45
        || Math.abs(Number(st.lineup_m) || 0) > 4));
    const label = wave ? "复飞" : (approach ? "可着舰" : zh(PHASE_ZH, entity.phase));
    return { label, wave, approach };
  }

  // ---------------------------------------------------------------- entities
  function selectEntity(aircraftId) {
    if (!aircraftId) return;
    state.selectedId = aircraftId;
    renderEntities();
    renderSelected();
    drawScene();
  }

  function chooseDefaultEntity() {
    if (state.selectedId && state.entities.some((e) => e.aircraft_id === state.selectedId)) {
      return;
    }
    const priority = ["FINAL", "APPROACH", "GROOVE", "GO_AROUND", "AIRBORNE", "MARSHAL", "DECK", "HANGAR", "MAINT"];
    const rank = (phase) => {
      const idx = priority.indexOf(phase);
      return idx < 0 ? priority.length : idx;
    };
    const sorted = [...state.entities].sort((a, b) => rank(a.phase) - rank(b.phase));
    state.selectedId = sorted.length ? sorted[0].aircraft_id : null;
  }

  function renderEntities() {
    const list = $("#entityList");
    if (!list) return;
    const filter = state.filter;
    const entities = state.entities.filter((entity) => (
      filter === "all" ? true : phaseGroup(entity.phase) === filter
    ));
    $("#entityCount").textContent = String(state.entities.length);
    list.textContent = "";
    if (!entities.length) {
      const empty = document.createElement("div");
      empty.className = "empty";
      empty.textContent = "该筛选下暂无实体";
      list.appendChild(empty);
      renderOpsPanel();
      return;
    }
    for (const entity of entities) {
      const st = entity.state || {};
      const group = phaseGroup(entity.phase);
      const fuel = clamp(Number(st.fuel_pct) || 0, 0, 100);
      const card = document.createElement("div");
      card.className = "entity-card" + (entity.aircraft_id === state.selectedId ? " selected" : "");
      card.dataset.tone = group;
      card.innerHTML = `
        <span class="dot"></span>
        <div class="who">
          <div class="cs"><b>${esc(entity.callsign || "—")}</b><span>${esc(entity.type || "—")}</span></div>
          <div class="meta">
            <span>${esc(entity.aircraft_id || "—")}</span>
            <span>${fmt(st.speed_kt)} kt</span>
            <span>${fmt(st.alt_ft)} ft</span>
          </div>
        </div>
        <span class="phase">${esc(zh(PHASE_ZH, entity.phase))}</span>
        <span class="fuel"><i style="width:${fuel}%"></i></span>`;
      card.addEventListener("click", () => selectEntity(entity.aircraft_id));
      list.appendChild(card);
    }
    renderOpsPanel();
  }

  async function refreshEntities() {
    if (state.refreshing) return;
    state.refreshing = true;
    const revBefore = { ...(state.entityRevs || {}) };
    try {
      const data = await getJSON("/api/ops/entities");
      const previous = new Map(state.entities.map((e) => [e.aircraft_id, e]));
      state.entities = (data.entities || []).map((fresh) => {
        const id = fresh.aircraft_id;
        const sseSeen = (state.entityRevs || {})[id] || 0;
        const sseBefore = revBefore[id] || 0;
        if (sseSeen > sseBefore && previous.has(id)) {
          const prev = previous.get(id);
          return { ...fresh, phase: prev.phase, state: prev.state, action: prev.action };
        }
        return fresh;
      });
      state.opsMode = data.ops_mode || state.opsMode || "auto";
      // Preserve demo/read_only: the entities endpoint only carries them in
      // some shapes, and dropping them flickers the command buttons every poll.
      state.fake = {
        ...state.fake,
        running: Boolean(data.running),
        ...(data.read_only !== undefined ? { read_only: Boolean(data.read_only) } : {}),
        ...(data.demo !== undefined ? { demo: data.demo } : {}),
      };
      chooseDefaultEntity();
      renderEntities();
      renderSelected();
    } catch (err) {
      $("#apiChip").textContent = "API 离线";
      $("#apiChip").className = "chip crit";
    } finally {
      state.refreshing = false;
    }
  }

  // ------------------------------------------------------------- entity data
  function renderSelected() {
    const entity = selectedEntity();
    const st = selectedState();
    const decision = decisionFor(entity);
    const phase = entity ? zh(PHASE_ZH, entity.phase) : "—";

    $("#sceneTrack").textContent = entity
      ? `跟踪 ${entity.callsign} · ${entity.type}` : "未选择实体";
    $("#dataEntity").textContent = entity
      ? `${entity.callsign} · ${entity.aircraft_id}` : "未选择";
    $("#dataType").textContent = entity ? entity.type || "—" : "—";
    $("#dataMission").textContent = entity
      ? `${entity.mission_id || "—"} ${zh(MISSION_TYPE_ZH, entity.mission_type)}`
      : "—";
    $("#dataPhase").textContent = phase;

    const assign = (id, value) => {
      const el = $(id);
      if (el) el.textContent = value;
    };
    assign("#dSpeed", `${fmt(st.speed_kt)} 节`);
    assign("#dAlt", `${fmt(st.alt_ft)} 英尺`);
    assign("#dVsi", `${fmt(st.vsi_fpm)} 英尺/分`);
    assign("#dAoa", `${fmt(st.aoa_deg, 1)}°`);
    assign("#dG", `${fmt(st.g, 1)} G`);
    assign("#dThrottle", `${fmt(st.throttle_pct)}%`);
    assign("#dFuel", `${fmt(st.fuel_pct)}%`);
    assign("#dHeading", `${fmt(st.heading_deg)}°`);
    assign("#dBank", `${fmt(st.bank_deg, 1)}°`);
    assign("#dPitch", `${fmt(st.pitch_deg, 1)}°`);
    assign("#dGear", zh(GEAR_ZH, st.gear));
    assign("#dFlaps", zh(FLAPS_ZH, st.flaps));
    assign("#dLoadout", st.loadout || "—");
    assign("#dDamage", DAMAGE_ZH[st.damage] || st.damage || "—");
    assign("#dClearance", zh(CLEARANCE_ZH, st.clearance));
    assign("#dWire", st.wire ? `${st.wire} 索` : "—");

    const decisionEl = $("#decisionText");
    decisionEl.textContent = decision.label;
    decisionEl.className = "decision " + (decision.wave ? "wave" : "go");
    $("#trackText").textContent = entity ? entity.callsign : "—";
    $("#lsoText").textContent = state.lso[state.selectedId]
      ? zh(LSO_ZH, state.lso[state.selectedId]) : "—";
    $("#clearanceText").textContent = zh(CLEARANCE_ZH, st.clearance);

    const canOperate = Boolean(state.fake.running && !state.fake.read_only);
    const controllable = state.authority === "control" && entity && canOperate;
    const commandApproach = entity
      && ["FINAL", "APPROACH", "GROOVE"].includes(entity.phase);
    const deck = entity && phaseGroup(entity.phase) === "deck";
    const launching = entity && entity.action === "LAUNCH";
    const canMove = entity && ["HANGAR", "MAINT", "DECK"].includes(entity.phase) && !launching;
    const moveEl = $("#cmdMove");
    if (moveEl) {
      moveEl.textContent = launching ? "弹射排队中" : (entity && entity.phase === "DECK" ? "送入机库" : "升到甲板");
      moveEl.disabled = !(controllable && canMove);
    }
    $("#cmdClear").disabled = !(controllable && commandApproach);
    $("#cmdWaveoff").disabled = !(controllable && commandApproach);
    $("#cmdLaunch").disabled = !(controllable && deck && !launching);
    $("#dataAuthority").textContent = state.authority === "control" ? "操作权" : "只读";
    $("#commandNote").textContent = state.authority === "control"
      ? (entity ? "已接管：可对选中实体下发作业指令" : "已接管：请选择实体")
      : "观察模式：只监视，不下发指令";

    const canvas = state.scene.canvas;
    if (canvas && entity) {
      canvas.setAttribute(
        "aria-label",
        `${entity.type} ${entity.callsign}，${phase}，空速 ${fmt(st.speed_kt)} 节，` +
        `高度 ${fmt(st.alt_ft)} 英尺，迎角 ${fmt(st.aoa_deg, 1)} 度，` +
        `过载 ${fmt(st.g, 1)} G，挂载 ${st.loadout || "—"}，判定 ${decision.label}`,
      );
    }
  }

  function setAuthority(mode) {
    state.authority = mode === "control" ? "control" : "observe";
    for (const button of $$("#authoritySeg button")) {
      button.classList.toggle("active", button.dataset.auth === state.authority);
    }
    const box = $(".authority");
    if (box) box.classList.toggle("control", state.authority === "control");
    const chip = $("#authorityChip");
    chip.textContent = state.authority === "control" ? "操作权" : "观察员";
    chip.className = "chip " + (state.authority === "control" ? "good" : "muted");
    renderSelected();
    renderOpsPanel();
  }

  function renderOpsPanel() {
    const mode = state.opsMode === "manual" ? "manual" : "auto";
    for (const button of $$("#opsModeSeg button")) {
      button.classList.toggle("active", button.dataset.opsmode === mode);
    }
    const label = $("#opsModeLabel");
    if (label) label.textContent = mode === "auto" ? "托管 · 自动排序" : "手动 · 操作员排序";
    const deckChip = $("#deckChip");
    if (deckChip) deckChip.textContent = `甲板作业中 · ${mode === "auto" ? "托管" : "手动"}`;

    const hangar = state.entities.filter((e) => ["HANGAR", "MAINT"].includes(e.phase));
    const deck = state.entities.filter((e) => e.phase === "DECK");
    const air = state.entities.filter(
      (e) => ["FINAL", "APPROACH", "GROOVE", "GO_AROUND"].includes(e.phase),
    );
    const setCount = (id, n) => { const el = $(id); if (el) el.textContent = String(n); };
    setCount("#hangarCount", hangar.length);
    setCount("#deckCount", deck.length);
    setCount("#airCount", air.length);
    const can = state.authority === "control" && state.fake.running && !state.fake.read_only;
    for (const button of $$("#opsModeSeg button")) {
      button.disabled = !can;
    }
    const row = (entity, buttons) => {
      const st = entity.state || {};
      const btns = buttons.map(([cmd, text, cls, disabled]) => (
        `<button class="btn ${cls || ""}" data-cmd="${cmd}" data-id="${esc(entity.aircraft_id)}" ${can && !disabled ? "" : "disabled"}>${text}</button>`
      )).join("");
      return `<div class="queue-row">
        <span class="who"><b>${esc(entity.callsign || "—")}</b><span>${esc(zh(PHASE_ZH, entity.phase))} ${fmt(st.fuel_pct)}%</span></span>
        ${btns}</div>`;
    };
    const renderQueue = (id, items, builder, emptyText) => {
      const el = $(id);
      if (!el) return;
      el.innerHTML = items.length ? items.map(builder).join("") : `<div class="empty">${emptyText}</div>`;
    };
    renderQueue("#queueHangar", hangar,
      (e) => row(e, [["to_deck", e.phase === "MAINT" ? "修复升甲板" : "升甲板"]]),
      "机库为空");
    renderQueue("#queueDeck", deck,
      (e) => (e.action === "LAUNCH"
        ? row(e, [["launch", "弹射排队中", "primary", true]])
        : row(e, [["launch", "弹射", "primary"], ["to_hangar", "送机库"]])),
      "甲板无待命机");
    renderQueue("#queueAir", air,
      (e) => (["FINAL", "APPROACH", "GROOVE"].includes(e.phase)
        ? row(e, [["clear", "许可"], ["waveoff", "复飞", "danger"]])
        : row(e, [])),
      "无进近飞机");
    for (const button of $$(".queue-row [data-cmd]")) {
      button.addEventListener("click", () => {
        sendCommand(button.dataset.cmd, button.dataset.id);
      });
    }
  }

  async function sendCommand(action, aircraftId) {
    if (state.authority !== "control") { toast("请先接管控制权"); return; }
    const modeAction = action === "auto" || action === "manual";
    let targetId = aircraftId || "";
    if (!modeAction) {
      const entity = aircraftId
        ? state.entities.find((e) => e.aircraft_id === aircraftId)
        : selectedEntity();
      if (!entity) { toast("请先选择实体"); return; }
      targetId = entity.aircraft_id;
    }
    const labels = {
      waveoff: "已下令复飞", clear: "已确认许可", launch: "已排入弹射",
      to_deck: "已升到甲板", to_hangar: "已送入机库",
      auto: "已切到托管", manual: "已切到手动",
    };
    try {
      const data = await postJSON("/api/ops/command", {
        aircraft_id: targetId,
        action,
        reason: "CONTROL",
      });
      if (data.ops_mode) state.opsMode = data.ops_mode;
      const name = targetId
        ? (state.entities.find((e) => e.aircraft_id === targetId) || {}).callsign
        : "";
      toast(`${name ? name + " · " : ""}${labels[action] || action}`);
      await refreshEntities();
      setTimeout(refreshEntities, 500);
    } catch (err) {
      toast("指令失败：" + err.message);
    }
  }

  // -------------------------------------------------------------- event feed
  function renderEvents() {
    const list = $("#eventList");
    if (!list) return;
    list.textContent = "";
    if (!state.events.length) {
      const empty = document.createElement("div");
      empty.className = "empty";
      empty.textContent = "暂无关键事件";
      list.appendChild(empty);
    }
    for (const event of state.events) {
      const tone = toneOf(event);
      const row = document.createElement("div");
      row.className = "event-row";
      row.dataset.tone = tone;
      row.innerHTML = `
        <span class="t">${esc(timeOf(event.event_time))}</span>
        <span class="type">${esc(zh(EVENT_ZH, event.type))}</span>
        <span class="detail">${esc(event.aircraft_id || "—")} · ${esc(detailOf(event))}</span>
        <span class="sev sev-${esc(tone)}">${esc(zh(SEVERITY_ZH, event.severity || "info"))}</span>`;
      row.addEventListener("click", () => {
        if (event.aircraft_id) selectEntity(event.aircraft_id);
      });
      list.appendChild(row);
    }
    $("#eventCount").textContent = String(state.events.length);
  }

  function setAlert(text, tone) {
    const strip = $("#alertStrip");
    if (!strip) return;
    strip.textContent = text;
    strip.className = "alert-strip" + (tone ? " " + tone : "");
  }

  function addEvent(event) {
    if (!event) return;
    if (event.type === "LSO_CALL" && event.aircraft_id) {
      state.lso[event.aircraft_id] = (event.payload || {}).call || "";
    }
    const entity = state.entities.find((item) => item.aircraft_id === event.aircraft_id);
    if (entity && event.payload && event.payload.state) {
      entity.state = { ...event.payload.state };
      entity.phase = event.payload.state.phase
        || (event.type === "WAVEOFF" || event.type === "BOLTER" ? "GO_AROUND" : event.phase)
        || entity.phase;
      state.entityRevs[event.aircraft_id] = (state.entityRevs[event.aircraft_id] || 0) + 1;
      if (event.type === "WAVEOFF" || event.type === "BOLTER") entity.action = "BALL";
      else if (event.type === "ARREST") entity.action = "CLEAR_DECK";
      else if (event.type === "DECK_MOVE") {
        entity.action = (event.payload && event.payload.direction === "down") ? "HANGAR" : "DECK_READY";
      } else if (event.type === "CATAPULT_LAUNCH") entity.action = "CHECK_IN";
      if (event.aircraft_id === state.selectedId) renderSelected();
      renderEntities();
    }
    if (!isKeyEvent(event)) return;
    state.events.unshift(event);
    if (state.events.length > 40) state.events.pop();
    renderEvents();
    const tone = toneOf(event);
    setAlert(
      `${timeOf(event.event_time)}Z · ${event.aircraft_id || "—"} · ` +
      `${zh(EVENT_ZH, event.type)} · ${detailOf(event)}`,
      tone === "critical" ? "crit" : (tone === "warning" ? "warn" : ""),
    );
    if (event.aircraft_id === state.selectedId) renderSelected();
  }

  // ------------------------------------------------------------------- stats
  function scheduleStatsRefresh() {
    // Debounce handle only: the 2.5 s polling interval lives on
    // state.statsTimer and must not be clobbered here.
    if (state.statsDebounce) return;
    state.statsDebounce = setTimeout(() => {
      state.statsDebounce = 0;
      refreshStats();
    }, 800);
  }

  async function refreshStats() {
    if (state.statsRefreshing) return;
    state.statsRefreshing = true;
    const token = ++state.statsSeq;
    try {
      const [summary, pipeline, missions] = await Promise.all([
        getJSON("/api/ops/summary"),
        getJSON("/api/ops/pipeline"),
        getJSON("/api/ops/missions"),
      ]);
      if (token !== state.statsSeq) return;
      state.summary = summary;
      state.pipeline = pipeline;
      state.missions = missions.missions || [];
      renderStats();
    } catch (_err) {
      /* API chip already reflects connectivity */
    } finally {
      state.statsRefreshing = false;
    }
  }

  function renderStats() {
    const summary = state.summary;
    if (!summary) return;
    const recovery = summary.recovery || {};
    $("#boardingRate").textContent = recovery.passes
      ? `${fmt(recovery.boarding_rate, 1)}%` : "—";
    $("#passCounts").textContent = recovery.passes
      ? `${recovery.passes} 次进近 · 拦阻${recovery.arrest} 复飞${recovery.waveoff} 逃逸${recovery.bolter}`
      : "暂无进近记录";

    const aircraft = state.entities;
    const mc = aircraft.filter((item) => item.status === "MC").length;
    const down = aircraft.filter((item) => item.status && item.status !== "MC");
    $("#mcCount").textContent = aircraft.length ? `${mc}/${aircraft.length}` : "—";
    $("#nmcList").textContent = down.length
      ? down.map((item) => `${item.callsign} ${zh(AC_STATUS_ZH, item.status)}`).join(" · ")
      : "全部可用";

    const active = state.missions.filter(
      (mission) => mission.status === "LAUNCHED" || mission.status === "RECOVERING",
    );
    const listed = active.length ? active : state.missions.slice(0, 2);
    $("#missionCount").textContent = String(active.length);
    $("#missionList").textContent = listed.length
      ? listed.map((mission) => `${mission.mission_id} ${zh(MISSION_TYPE_ZH, mission.type)} ${zh(MISSION_STATUS_ZH, mission.status)}`).join(" · ")
      : "—";

    const db = summary.db || {};
    $("#dbPath").textContent = db.path ? db.path.split(/[\\/]/).slice(-2).join("\\") : "—";
    $("#dbRows").textContent = String(db.events ?? 0);
    $("#dbCats").textContent = String(db.catapult_runs ?? 0);
    const counts = summary.counts || {};
    const severity = counts.by_severity || {};
    $("#pipelineCounts").textContent =
      `${counts.total || 0} 事件 · ` +
      Object.entries(severity).map(([key, value]) => `${zh(SEVERITY_ZH, key)}:${value}`).join(" / ");

    const pipeline = state.pipeline;
    if (pipeline) {
      $("#ruleStrip").innerHTML = (pipeline.rules || [])
        .map((rule) => `<span><b>${esc(zh(RULE_ZH, rule.name))}</b> v${esc(rule.version)} ${rule.enabled ? "启用" : "停用"}</span>`)
        .join("<span>·</span>");
    }

    const fake = state.fake || {};
    $("#fakeState").textContent = fake.running
      ? `运行中 · ${fmt(fake.rate, 1)} 条/秒 · 固定脚本` : "已停止";
    $("#fakeToggle").textContent = fake.running ? "停止演示" : "启动演示";
    const demoSelect = $("#demoSelect");
    if (demoSelect) {
      demoSelect.disabled = Boolean(fake.running);
      if (fake.demo) demoSelect.value = fake.demo;
    }
    $("#sourceChip").textContent = fake.running ? "数据源 演示脚本" : "数据源 API";
    $("#sourceChip").className = "chip " + (fake.running ? "warn" : "muted");
  }

  // ---------------------------------------------------------------- catapult
  function modeValue() {
    return state.mode === "steam"
      ? { pressure_psi: Number($("#drive").value) }
      : { energy_mj: Number($("#drive").value) };
  }

  function formatDrive() {
    const value = Number($("#drive").value);
    if (state.mode === "steam") {
      $("#driveLabel").textContent = "压力";
      $("#driveVal").textContent = `${value.toLocaleString()} PSI`;
    } else {
      $("#driveLabel").textContent = "能量";
      $("#driveVal").textContent = `${value} MJ`;
    }
  }

  function setMode(mode) {
    state.mode = mode;
    for (const button of $$("#modeSeg button")) {
      button.classList.toggle("active", button.dataset.mode === mode);
    }
    const drive = $("#drive");
    if (mode === "steam") {
      drive.min = "3000"; drive.max = "5000"; drive.step = "100"; drive.value = "3800";
    } else {
      drive.min = "50"; drive.max = "120"; drive.step = "1"; drive.value = "80";
    }
    formatDrive();
    scheduleSimulate();
  }

  function scheduleSimulate() {
    clearTimeout(state.inputTimer);
    state.inputTimer = setTimeout(simulateLaunch, 140);
  }

  async function simulateLaunch() {
    try {
      const data = await postJSON("/api/ops/catapult/simulate", {
        mode: state.mode,
        weight_lb: Number($("#weight").value),
        wod_kt: Number($("#wod").value),
        stroke_m: 95,
        ...modeValue(),
      });
      state.launch = data.result;
      renderLaunch(data.result);
    } catch (err) {
      toast("弹射仿真失败：" + err.message);
    }
  }

  function renderLaunch(result) {
    if (!result) return;
    $("#endSpeed").textContent = `${fmt(result.end_speed_kt, 1)} 节`;
    $("#peakG").textContent = `${fmt(result.peak_g, 2)} G`;
    $("#launchText").textContent = zh(DECISION_ZH, result.decision);
    $("#launchText").style.color = result.decision === "GO" ? "var(--green)" : "var(--red)";
    $("#launchWarnings").textContent = result.warnings.length
      ? result.warnings.map((warning) => zh(WARNING_ZH, warning)).join("；")
      : "模型正常";
  }

  async function commitLaunch() {
    const entity = selectedEntity();
    if (!entity) { toast("请先选择实体"); return; }
    try {
      const data = await postJSON("/api/ops/ingest", {
        type: "CATAPULT_LAUNCH",
        source: "SIM",
        severity: "info",
        mission_id: entity.mission_id || "M-2041",
        aircraft_id: entity.aircraft_id,
        pilot_id: entity.pilot_id || "P-019",
        phase: "LAUNCH",
        payload: {
          mode: state.mode,
          weight_lb: Number($("#weight").value),
          wod_kt: Number($("#wod").value),
          stroke_m: 95,
          ...modeValue(),
        },
      });
      toast(`${entity.callsign} · ${zh(EVENT_ZH, data.event.type)} ${zh(DECISION_ZH, data.event.payload.decision)}`);
      await refreshStats();
    } catch (err) {
      toast("接入失败：" + err.message);
    }
  }

  // ------------------------------------------------------------------ 3D math
  const LIGHT = { x: 0.35, y: 0.86, z: 0.36 };
  function vec(x, y, z) { return { x, y, z }; }
  function vsub(a, b) { return vec(a.x - b.x, a.y - b.y, a.z - b.z); }
  function vcross(a, b) {
    return vec(a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x);
  }
  function vdot(a, b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
  function vnorm(a) {
    const len = Math.hypot(a.x, a.y, a.z) || 1;
    return vec(a.x / len, a.y / len, a.z / len);
  }
  function vlerp(a, b, t) { return vec(a.x + (b.x - a.x) * t, a.y + (b.y - a.y) * t, a.z + (b.z - a.z) * t); }

  function cameraBasis(pos, target) {
    const forward = vnorm(vsub(target, pos));
    const right = vnorm(vcross(forward, vec(0, 1, 0)));
    const up = vcross(right, forward);
    return { pos, forward, right, up };
  }

  function projectPoint(point, basis, w, h, fov, warp = 0) {
    const d = vsub(point, basis.pos);
    const cx = vdot(d, basis.right);
    const cy = vdot(d, basis.up);
    const cz = vdot(d, basis.forward);
    if (cz < 1.2) return null;
    const focal = (h / 2) / Math.tan(fov / 2);
    let x = w / 2 + (cx * focal) / cz;
    let y = h / 2 - (cy * focal) / cz;
    if (warp) {
      const nx = (x - w / 2) / (w / 2);
      const ny = (y - h / 2) / (h / 2);
      const k = 1 + warp * (nx * nx + ny * ny);
      x = w / 2 + nx * (w / 2) * k;
      y = h / 2 + ny * (h / 2) * k;
    }
    return { x, y, z: cz };
  }

  function rotateY(point, angle, center) {
    const cos = Math.cos(angle);
    const sin = Math.sin(angle);
    const dx = point.x - center.x;
    const dz = point.z - center.z;
    return vec(center.x + dx * cos + dz * sin, point.y, center.z - dx * sin + dz * cos);
  }

  function entityWorldPosition(entity, asContact = false) {
    const st = (entity && entity.state) || {};
    const id = String((entity && entity.aircraft_id) || "");
    const digits = id.replace(/\D/g, "");
    const n = digits ? parseInt(digits.slice(-5), 10) : 0;
    const phase = entity ? entity.phase : "DECK";
    const group = phaseGroup(phase);
    if (phase === "MARSHAL") {
      return vec(-120 + (n % 4) * 70, 95 + (n % 3) * 25, -300 - (n % 3) * 60);
    }
    if (group === "airborne") {
      return vec(-240 + (n % 5) * 100, 180 + (n % 4) * 35, -420 - (n % 3) * 85);
    }
    if (group === "approach") {
      if (asContact) {
        if (phase === "GO_AROUND") {
          return vec((n % 2 ? 1 : -1) * 45, 24 + (n % 3) * 5, -22 - (n % 3) * 12);
        }
        if (phase === "APPROACH") {
          return vec(-90 + (n % 4) * 50, 34 + (n % 3) * 14, -72 - (n % 4) * 24);
        }
        return vec(-70 + (n % 3) * 45, 24 + (n % 2) * 12, -42 - (n % 3) * 18);
      }
      const lineup = clamp(Number(st.lineup_m) || 0, -10, 10);
      const alt = clamp(Number(st.alt_ft) || 0, 0, 8000);
      if (phase === "GO_AROUND") {
        return vec(lineup * 1.4 + (n % 2 ? 28 : -28), 20 + (n % 3) * 4, 18 + (n % 3) * 6);
      }
      if (phase === "APPROACH") {
        return vec(
          lineup * 1.4 + ((n % 3) - 1) * 8,
          11 + alt * 0.008,
          34 - (n % 4) * 10,
        );
      }
      return vec(lineup * 1.4, 8.5 + alt * 0.008, 2 - (n % 3) * 10);
    }
    if (phase === "MAINT") return vec(24, 6.8, -150);
    return vec(-22 + (n % 5) * 9, 6.8, -90 - (n % 4) * 26);
  }

  function sceneCamera(entity) {
    const st = (entity && entity.state) || {};
    const aircraft = entity ? entityWorldPosition(entity) : vec(0, 8.5, 2);
    const heading = Number(st.heading_deg) || 90;
    const yaw = ((heading - 90) * Math.PI) / 180;
    const camYaw = yaw + state.scene.yaw;
    const dist = 37 * state.scene.distance;
    const height = 7.0 + state.scene.pitch * 26;
    const pos = vec(
      aircraft.x + Math.sin(camYaw) * dist,
      aircraft.y + height,
      aircraft.z + Math.cos(camYaw) * dist,
    );
    const fx = -Math.sin(yaw);
    const fz = -Math.cos(yaw);
    const target = vec(aircraft.x + fx * 56, aircraft.y + 2.0, aircraft.z + fz * 56);
    return { aircraft, camera: pos, target };
  }

  function entityMarkerPosition(entity, index) {
    const group = phaseGroup(entity.phase);
    if (group === "approach") {
      return vec(
        -90 + (index % 5) * 45,
        13 + (index % 3) * 6,
        -120 - (index % 5) * 34,
      );
    }
    if (group === "airborne") {
      return vec(
        -240 + (index % 5) * 100,
        105 + (index % 4) * 22,
        -500 - (index % 3) * 60,
      );
    }
    if (group === "maint") return vec(24, 3, -225);
    return vec(-12 + (index % 6) * 4.5, 2.4, -205 + (index % 4) * 14);
  }

  // ------------------------------------------------ vector aircraft models
  function jetSegments(type, loadout) {
    const t = String(type || "").toUpperCase();
    const isF35 = t.includes("F-35") || t.includes("F35");
    const isEA = t.includes("EA-18") || t.includes("EA18");
    const segs = [];
    const S = (a, b, kind = "air") => segs.push({
      a: vec(a[0], a[1], a[2]), b: vec(b[0], b[1], b[2]), kind,
    });
    const mirror = (a, b, kind = "air") => {
      S(a, b, kind);
      S([-a[0], a[1], a[2]], [-b[0], b[1], b[2]], kind);
    };
    const ring = (cx, cy, cz, rx, ry, kind = "engine") => {
      const points = [];
      for (let i = 0; i < 10; i += 1) {
        const ang = (i / 10) * Math.PI * 2;
        points.push([cx + Math.cos(ang) * rx, cy + Math.sin(ang) * ry, cz]);
      }
      for (let i = 0; i < points.length; i += 1) {
        S(points[i], points[(i + 1) % points.length], kind);
      }
    };
    const missile = (x, y, z, len, kind = "store") => {
      S([x, y, z], [x, y, z + len], kind);
      S([x - 0.18, y, z], [x + 0.18, y, z], kind);
      S([x - 0.18, y, z + len], [x, y, z + len + 0.45], kind);
      S([x + 0.18, y, z + len], [x, y, z + len + 0.45], kind);
      S([x - 0.25, y, z + len - 0.4], [x + 0.25, y, z + len - 0.4], kind);
    };
    const bomb = (x, y, z, kind = "store") => {
      S([x - 0.22, y, z - 0.5], [x + 0.22, y, z - 0.5], kind);
      S([x - 0.22, y, z - 0.5], [x - 0.28, y, z + 1.1], kind);
      S([x + 0.22, y, z - 0.5], [x + 0.28, y, z + 1.1], kind);
      S([x - 0.28, y, z + 1.1], [x + 0.28, y, z + 1.1], kind);
    };
    const pod = (x, y, z0, z1, r, kind = "store") => {
      ring(x, y, z0, r, r, kind);
      ring(x, y, z1, r, r, kind);
      S([x - r, y, z0], [x - r, y, z1], kind);
      S([x + r, y, z0], [x + r, y, z1], kind);
      S([x, y - r, z0], [x, y - r, z1], kind);
      S([x, y + r, z0], [x, y + r, z1], kind);
    };

    if (isF35) {
      // F-35C: single engine, faceted stealth fuselage, larger wing.
      S([0, -0.15, -8.6], [0, 0.2, -8.0], "air");
      S([0, 0.2, -8.0], [0, 0.55, -5.0], "air");
      S([0, 0.55, -5.0], [0, 0.85, -2.2], "air");
      S([0, 0.85, -2.2], [0, 0.65, 4.2], "air");
      S([0, 0.65, 4.2], [0, 0.3, 7.4], "air");
      S([0, 0.3, 7.4], [0, 0.1, 8.2], "engine");
      for (const side of [-1, 1]) {
        S([0, 0.2, -8.0], [side * 0.9, 0.05, -5.6], "panel");
        S([side * 0.9, 0.05, -5.6], [side * 1.5, 0.0, -1.8], "air");
        S([side * 1.5, 0.0, -1.8], [side * 1.15, 0.0, 4.6], "air");
        S([side * 1.15, 0.0, 4.6], [side * 0.75, 0.15, 7.6], "air");
        S([side * 1.5, 0.0, -1.8], [side * 6.5, 0.0, 3.3], "air");
        S([side * 6.5, 0.0, 3.3], [side * 6.5, 0.0, 4.2], "air");
        S([side * 6.5, 0.0, 4.2], [side * 1.6, 0.0, 4.9], "air");
        S([side * 1.6, 0.0, 4.9], [side * 1.5, 0.0, -1.8], "air");
        S([side * 0.8, 0.4, 5.0], [side * 1.7, 0.45, 5.3], "panel");
        S([side * 1.7, 0.45, 5.3], [side * 2.15, 2.1, 7.4], "air");
        S([side * 2.15, 2.1, 7.4], [side * 1.5, 2.1, 7.5], "air");
        S([side * 1.5, 2.1, 7.5], [side * 0.85, 0.45, 6.2], "air");
        S([side * 0.9, 0.2, 6.2], [side * 3.1, 0.2, 8.0], "air");
        S([side * 3.1, 0.2, 8.0], [side * 3.2, 0.2, 8.5], "air");
        S([side * 3.2, 0.2, 8.5], [side * 0.9, 0.2, 7.0], "air");
        S([side * 0.34, 0.9, -4.4], [side * 0.34, 1.05, -2.4], "canopy");
        S([side * 0.34, 1.05, -2.4], [0, 0.9, -1.6], "canopy");
        S([0, 0.55, -5.4], [side * 0.34, 0.9, -4.4], "canopy");
        S([side * 0.8, -0.35, -1.0], [side * 0.8, -0.35, 4.0], "panel");
      }
      ring(0, 0, 8.3, 0.62, 0.5, "engine");
      S([-0.8, -0.35, -1], [0.8, -0.35, -1], "panel");
      S([-0.8, -0.35, 4], [0.8, -0.35, 4], "panel");
      if (loadout && !["—", "-"].includes(loadout)) {
        bomb(0, -0.55, 0.5);
      }
    } else {
      // F/A-18E/F and EA-18G: twin tails, twin engines, LEX.
      S([0, -0.12, -9.7], [0, 0.3, -8.2], "air");
      S([0, 0.3, -8.2], [0, 0.7, -5.4], "air");
      S([0, 0.7, -5.4], [0, 0.95, -3.0], "air");
      S([0, 0.95, -3.0], [0, 0.82, 5.2], "air");
      S([0, 0.82, 5.2], [0, 0.55, 8.2], "air");
      for (const side of [-1, 1]) {
        S([0, 0.3, -8.2], [side * 0.62, 0.1, -7.0], "panel");
        S([side * 0.62, 0.1, -7.0], [side * 0.98, 0.02, -3.2], "air");
        S([side * 0.98, 0.02, -3.2], [side * 0.92, 0.12, 4.8], "air");
        S([side * 0.92, 0.12, 4.8], [side * 0.66, 0.25, 8.0], "air");
        S([side * 0.98, 0.02, -3.2], [side * 0.9, -0.42, 4.0], "air");
        S([side * 0.9, -0.42, 4.0], [side * 0.66, -0.3, 7.9], "air");
        S([side * 0.5, 0.3, -5.6], [side * 2.0, 0.12, -1.4], "air");
        S([side * 2.0, 0.12, -1.4], [side * 3.05, 0.06, 0.2], "air");
        S([side * 2.0, 0.08, -0.8], [side * 6.9, 0.08, 3.2], "air");
        S([side * 6.9, 0.08, 3.2], [side * 6.9, 0.08, 4.2], "air");
        S([side * 6.9, 0.08, 4.2], [side * 2.2, 0.05, 4.6], "air");
        S([side * 2.2, 0.05, 4.6], [side * 2.0, 0.08, -0.8], "air");
        S([side * 1.4, 0.45, 5.8], [side * 2.0, 0.45, 6.0], "air");
        S([side * 2.0, 0.45, 6.0], [side * 2.65, 2.8, 8.2], "air");
        S([side * 2.65, 2.8, 8.2], [side * 3.1, 2.8, 8.3], "air");
        S([side * 3.1, 2.8, 8.3], [side * 2.45, 0.45, 6.3], "air");
        S([side * 2.45, 0.45, 6.3], [side * 1.4, 0.45, 5.8], "air");
        S([side * 1.1, 0.2, 6.8], [side * 3.8, 0.22, 9.0], "air");
        S([side * 3.8, 0.22, 9.0], [side * 3.9, 0.22, 9.6], "air");
        S([side * 3.9, 0.22, 9.6], [side * 1.2, 0.2, 8.0], "air");
        S([side * 0.38, 0.9, -4.4], [side * 0.36, 1.0, -2.4], "canopy");
        S([side * 0.36, 1.0, -2.4], [0, 0.95, -2.1], "canopy");
        S([0, 0.7, -5.4], [side * 0.38, 0.9, -4.4], "canopy");
        S([side * 1.1, -0.2, -0.8], [side * 1.1, 0.35, 2.4], "panel");
        S([side * 1.1, -0.2, 2.4], [side * 1.1, 0.35, 2.4], "panel");
      }
      ring(0.8, 0, 8.4, 0.5, 0.45, "engine");
      ring(-0.8, 0, 8.4, 0.5, 0.45, "engine");
      if (loadout && !["—", "-"].includes(loadout)) {
        if (String(loadout).includes("A2A")) {
          missile(2.8, -0.15, 0.2, 1.6);
          missile(-2.8, -0.15, 0.2, 1.6);
          missile(4.2, -0.15, 0.6, 1.6);
          missile(-4.2, -0.15, 0.6, 1.6);
        }
        if (String(loadout).includes("A2G")) {
          bomb(2.7, -0.45, 0.8);
          bomb(-2.7, -0.45, 0.8);
        }
        pod(0, -0.62, 0.2, 4.2, 0.38, "store");
      }
      if (isEA || String(loadout).toUpperCase().includes("EW")) {
        pod(7.0, 0.05, 2.4, 4.6, 0.32, "store");
        pod(-7.0, 0.05, 2.4, 4.6, 0.32, "store");
        pod(2.35, -0.5, 0.8, 3.2, 0.3, "store");
        pod(-2.35, -0.5, 0.8, 3.2, 0.3, "store");
      }
    }
    return segs;
  }

  function transformSegments(segs, origin, rollDeg, pitchDeg, yawDeg, scale = 1) {
    const rr = (rollDeg * Math.PI) / 180;
    const rp = (pitchDeg * Math.PI) / 180;
    const ry = (yawDeg * Math.PI) / 180;
    const cr = Math.cos(rr); const sr = Math.sin(rr);
    const cp = Math.cos(rp); const sp = Math.sin(rp);
    const cy = Math.cos(ry); const sy = Math.sin(ry);
    const out = [];
    for (const seg of segs) {
      const convert = (p) => {
        let x = p.x * scale * cr - p.y * scale * sr;
        let y = p.x * scale * sr + p.y * scale * cr;
        let z = p.z * scale;
        const y2 = y * cp - z * sp;
        const z2 = y * sp + z * cp;
        y = y2; z = z2;
        const x2 = x * cy + z * sy;
        const z3 = -x * sy + z * cy;
        return vec(origin.x + x2, origin.y + y, origin.z + z3);
      };
      out.push({ a: convert(seg.a), b: convert(seg.b), kind: seg.kind });
    }
    return out;
  }

  const SENSOR_STYLE = {
    air: { color: "rgba(125,255,176,.95)", width: 1.25, glow: 9, alpha: 1 },
    panel: { color: "rgba(80,215,145,.42)", width: 1, glow: 0, alpha: .8 },
    canopy: { color: "rgba(120,235,255,.85)", width: 1, glow: 5, alpha: .95 },
    store: { color: "rgba(255,209,102,.9)", width: 1, glow: 4, alpha: .95 },
    engine: { color: "rgba(255,175,80,.9)", width: 1.2, glow: 6, alpha: .95 },
    grid: { color: "rgba(80,190,255,.26)", width: 1, glow: 0, alpha: 1 },
    deck: { color: "rgba(110,230,255,.58)", width: 1.1, glow: 0, alpha: 1 },
    bright: { color: "rgba(150,255,215,.95)", width: 1.3, glow: 5, alpha: 1 },
  };

  function line3D(ctx, a, b, basis, w, h, fov, style, warp = 0.08) {
    const pa = projectPoint(a, basis, w, h, fov, warp);
    const pb = projectPoint(b, basis, w, h, fov, warp);
    if (!pa || !pb) return;
    ctx.save();
    ctx.globalAlpha = style.alpha ?? 1;
    ctx.strokeStyle = style.color;
    ctx.lineWidth = style.width || 1;
    if (style.glow) {
      ctx.shadowColor = style.color;
      ctx.shadowBlur = style.glow;
    }
    ctx.beginPath();
    ctx.moveTo(pa.x, pa.y);
    ctx.lineTo(pb.x, pb.y);
    ctx.stroke();
    ctx.restore();
  }

  function fill3D(ctx, points, basis, w, h, fov, color) {
    const projected = points.map((p) => projectPoint(p, basis, w, h, fov, 0.08));
    if (projected.some((q) => !q)) return;
    ctx.save();
    ctx.fillStyle = color;
    ctx.beginPath();
    projected.forEach((q, index) => {
      if (index === 0) ctx.moveTo(q.x, q.y); else ctx.lineTo(q.x, q.y);
    });
    ctx.closePath();
    ctx.fill();
    ctx.restore();
  }

  function drawCarrierSolid(ctx, basis, w, h, fov) {
    const deckY = 6;
    const centerZ = -190;
    const deck = [
      vec(-30, deckY, -60), vec(30, deckY, -60), vec(24, deckY, -300),
      vec(0, deckY, -332), vec(-24, deckY, -300),
    ];
    const hull = deck.map((p) => vec(p.x * 0.84, 0.4, p.z));
    const faces = [];
    const addFace = (points, color) => faces.push({ points, color });

    // solid sea (no grid)
    fill3D(ctx, [
      vec(-2200, 0, -12), vec(2200, 0, -12),
      vec(2200, 0, -2400), vec(-2200, 0, -2400),
    ], basis, w, h, fov, "rgba(2,9,12,.96)");

    // deck top + landing area
    addFace(deck, [62, 80, 88]);
    const center = vec(0, deckY + 0.05, centerZ);
    const angle = 0.15;
    const corner = (x, z) => rotateY(vec(x, deckY + 0.06, z), angle, center);
    addFace([corner(-12, -78), corner(12, -78), corner(12, -302), corner(-12, -302)],
      [38, 54, 60]);
    addFace([corner(-9, -120), corner(9, -120), corner(9, -162), corner(-9, -162)],
      [44, 60, 66]);

    // hull sides
    for (let i = 0; i < deck.length; i += 1) {
      const j = (i + 1) % deck.length;
      addFace([deck[i], deck[j], hull[j], hull[i]], [38, 52, 58]);
    }

    // angled deck sides / thickness
    for (let i = 0; i < 4; i += 1) {
      const a = [corner(-12, -78), corner(12, -78), corner(12, -302), corner(-12, -302)][i];
      const b = [corner(-12, -78), corner(12, -78), corner(12, -302), corner(-12, -302)][(i + 1) % 4];
      addFace([a, b, vec(b.x, 5.2, b.z), vec(a.x, 5.2, a.z)], [18, 28, 33]);
    }

    // island / bridge / mast
    const box = (x0, x1, y0, y1, z0, z1, color) => {
      const p = [
        vec(x0, y0, z0), vec(x1, y0, z0), vec(x1, y0, z1), vec(x0, y0, z1),
        vec(x0, y1, z0), vec(x1, y1, z0), vec(x1, y1, z1), vec(x0, y1, z1),
      ];
      addFace([p[4], p[5], p[6], p[7]], color);
      addFace([p[0], p[1], p[5], p[4]], [color[0] * .8, color[1] * .8, color[2] * .8]);
      addFace([p[1], p[2], p[6], p[5]], [color[0] * .65, color[1] * .65, color[2] * .65]);
      addFace([p[2], p[3], p[7], p[6]], [color[0] * .75, color[1] * .75, color[2] * .75]);
      addFace([p[3], p[0], p[4], p[7]], [color[0] * .7, color[1] * .7, color[2] * .7]);
    };
    box(20, 32, deckY, 25, -204, -158, [82, 98, 104]);
    box(21, 31, 25, 31, -196, -165, [98, 114, 120]);
    box(25.5, 26.5, 31, 40, -182.5, -181.5, [135, 150, 155]);
    box(23, 29, 29, 30.2, -190, -182, [115, 130, 135]);

    // elevators
    addFace([
      vec(18, deckY + 0.07, -92), vec(30, deckY + 0.07, -92),
      vec(30, deckY + 0.07, -116), vec(18, deckY + 0.07, -116),
    ], [38, 52, 58]);
    addFace([
      vec(-30, deckY + 0.07, -240), vec(-18, deckY + 0.07, -240),
      vec(-18, deckY + 0.07, -264), vec(-30, deckY + 0.07, -264),
    ], [38, 52, 58]);

    // project, shade, sort, draw
    const projected = [];
    for (const face of faces) {
      const pts = [];
      let ok = true;
      for (const p of face.points) {
        const q = projectPoint(p, basis, w, h, fov, 0.08);
        if (!q) { ok = false; break; }
        pts.push(q);
      }
      if (!ok) continue;
      let depth = 0;
      for (const q of pts) depth += q.z;
      depth /= pts.length;
      const a = face.points[0];
      const b = face.points[1];
      const c = face.points[2];
      const normal = vnorm(vcross(vsub(b, a), vsub(c, a)));
      const lum = 0.52 + 0.48 * Math.abs(vdot(normal, vnorm(LIGHT)));
      const fog = clamp((depth - 160) / 650, 0, 0.55);
      const r = face.color[0] * lum * (1 - fog) + 3 * fog;
      const g = face.color[1] * lum * (1 - fog) + 9 * fog;
      const bl = face.color[2] * lum * (1 - fog) + 13 * fog;
      projected.push({
        pts, depth,
        fill: `rgb(${Math.round(clamp(r, 0, 255))},${Math.round(clamp(g, 0, 255))},${Math.round(clamp(bl, 0, 255))})`,
      });
    }
    projected.sort((a, b) => b.depth - a.depth);
    for (const face of projected) {
      ctx.save();
      ctx.fillStyle = face.fill;
      ctx.strokeStyle = "rgba(120,220,255,.08)";
      ctx.beginPath();
      face.pts.forEach((q, index) => {
        if (index === 0) ctx.moveTo(q.x, q.y); else ctx.lineTo(q.x, q.y);
      });
      ctx.closePath();
      ctx.fill();
      ctx.stroke();
      ctx.restore();
    }
  }

  function drawDeckWire(ctx, basis, w, h, fov) {
    const deckY = 6;
    const centerZ = -190;
    const style = SENSOR_STYLE.deck;
    const faint = { ...style, color: "rgba(94,215,255,.28)" };
    const bright = SENSOR_STYLE.bright;

    // flight deck outline (stern near camera, bow away)
    const deck = [
      vec(-30, deckY, -60), vec(30, deckY, -60), vec(24, deckY, -300),
      vec(0, deckY, -332), vec(-24, deckY, -300),
    ];
    for (let i = 0; i < deck.length; i += 1) {
      line3D(ctx, deck[i], deck[(i + 1) % deck.length], basis, w, h, fov, style);
    }

    // hull sides down to the waterline
    const hull = deck.map((p) => vec(p.x * 0.84, 0.4, p.z));
    for (let i = 0; i < hull.length; i += 1) {
      line3D(ctx, hull[i], hull[(i + 1) % hull.length], basis, w, h, fov, faint);
      line3D(ctx, deck[i], hull[i], basis, w, h, fov, faint);
    }

    // angled landing area
    const center = vec(0, deckY + 0.05, centerZ);
    const angle = 0.15;
    const corner = (x, z) => rotateY(vec(x, deckY + 0.05, z), angle, center);
    const landing = [
      corner(-12, -78), corner(12, -78), corner(12, -302), corner(-12, -302),
    ];
    for (let i = 0; i < landing.length; i += 1) {
      line3D(ctx, landing[i], landing[(i + 1) % landing.length], basis, w, h, fov, bright);
    }
    // landing area centreline dashes
    for (let z = -86; z >= -292; z -= 16) {
      line3D(ctx, corner(-0.5, z), corner(-0.5, z - 8), basis, w, h, fov, bright);
      line3D(ctx, corner(0.5, z), corner(0.5, z - 8), basis, w, h, fov, bright);
    }
    // touchdown box + 3 wires
    const touch = [
      corner(-9, -120), corner(9, -120), corner(9, -162), corner(-9, -162),
    ];
    for (let i = 0; i < 4; i += 1) {
      line3D(ctx, touch[i], touch[(i + 1) % 4], basis, w, h, fov,
        { ...bright, color: "rgba(255,209,102,.9)" });
    }
    for (let i = 0; i < 3; i += 1) {
      const z = -128 - i * 10;
      line3D(ctx, corner(-11, z), corner(11, z), basis, w, h, fov,
        { ...bright, color: "rgba(210,255,235,.95)", width: 1.5 });
    }

    // catapult tracks
    for (const offset of [-4, 4]) {
      const a = corner(offset - 7, -304);
      const b = corner(offset + 5, -176);
      line3D(ctx, a, b, basis, w, h, fov,
        { ...faint, color: "rgba(255,209,102,.34)" });
      for (let t = 0; t < 1; t += 0.14) {
        const p = vlerp(a, b, t);
        line3D(ctx, p, vlerp(a, b, t + 0.05), basis, w, h, fov,
          { ...bright, color: "rgba(255,209,102,.55)" });
      }
    }

    // deck edge lights
    for (let z = -70; z >= -300; z -= 22) {
      for (const side of [-1, 1]) {
        const x = side * 29 * (1 - Math.max(0, (-z - 260) / 70) * 0.2);
        const p = vec(x, deckY + 0.08, z);
        line3D(ctx, p, vec(p.x, p.y, p.z - 1), basis, w, h, fov,
          { color: "rgba(140,255,210,.8)", width: 1.4, glow: 5, alpha: 1 });
      }
    }

    // island + mast on starboard
    const islandBase = [
      vec(20, deckY, -158), vec(32, deckY, -158), vec(32, 25, -158),
      vec(20, 25, -158), vec(20, deckY, -204), vec(32, deckY, -204),
      vec(32, 25, -204), vec(20, 25, -204),
    ];
    const islandEdges = [
      [0, 1], [1, 2], [2, 3], [3, 0],
      [4, 5], [5, 6], [6, 7], [7, 4],
      [0, 4], [1, 5], [2, 6], [3, 7],
    ];
    for (const [a, b] of islandEdges) {
      line3D(ctx, islandBase[a], islandBase[b], basis, w, h, fov, style);
    }
    // mast
    const mastTop = vec(26, 40, -182);
    line3D(ctx, vec(26, 25, -182), mastTop, basis, w, h, fov, bright);
    line3D(ctx, mastTop, vec(20, 31, -182), basis, w, h, fov, faint);
    line3D(ctx, mastTop, vec(32, 31, -182), basis, w, h, fov, faint);
    line3D(ctx, vec(26, 34, -182), vec(26, 35, -170), basis, w, h, fov, faint);

    // elevators
    for (const [x0, z0, x1, z1] of [[18, -92, 30, -92], [-30, -240, -18, -240]]) {
      const e = [
        vec(x0, deckY + 0.06, z0), vec(x1, deckY + 0.06, z0),
        vec(x1, deckY + 0.06, z1), vec(x0, deckY + 0.06, z1),
      ];
      for (let i = 0; i < 4; i += 1) {
        line3D(ctx, e[i], e[(i + 1) % 4], basis, w, h, fov, faint);
      }
    }

    // FLOLS at the port side of the landing area
    const flols = corner(-24, -92);
    for (let i = 0; i < 5; i += 1) {
      const a = vec(flols.x - 0.8, flols.y + 0.6 + i * 0.7, flols.z);
      const b = vec(flols.x + 0.8, flols.y + 0.6 + i * 0.7, flols.z);
      line3D(ctx, a, b, basis, w, h, fov,
        { color: i === 3 ? "rgba(140,255,180,.95)" : "rgba(255,190,80,.85)",
          width: 1.5, glow: 5, alpha: 1 });
    }
    line3D(ctx, flols, vec(flols.x, flols.y + 6, flols.z), basis, w, h, fov, faint);

    // wake / sea interaction behind the stern
    for (let i = 0; i < 5; i += 1) {
      const z = -54 + i * 7;
      line3D(ctx, vec(-25 - i * 2, 0.1, z), vec(-39 - i * 3, 0.1, z - 8), basis, w, h, fov,
        { ...faint, color: "rgba(94,215,255,.18)" });
      line3D(ctx, vec(25 + i * 2, 0.1, z), vec(39 + i * 3, 0.1, z - 8), basis, w, h, fov,
        { ...faint, color: "rgba(94,215,255,.18)" });
    }

    // projected deck label
    const label = projectPoint(vec(0, deckY + 2, -120), basis, w, h, fov, 0.08);
    if (label) {
      ctx.save();
      ctx.fillStyle = "rgba(94,215,255,.45)";
      ctx.font = "10px Courier New, monospace";
      ctx.fillText("CVN-73 · BRC 090", label.x - 46, label.y + 30);
      ctx.restore();
    }
    const islandTag = projectPoint(vec(26, 34, -182), basis, w, h, fov, 0.08);
    if (islandTag) {
      ctx.save();
      ctx.fillStyle = "rgba(0,8,6,.7)";
      ctx.fillRect(islandTag.x - 24, islandTag.y - 22, 64, 26);
      ctx.fillStyle = "rgba(150,255,215,.9)";
      ctx.font = "700 12px Courier New, monospace";
      ctx.fillText("CVN-73", islandTag.x - 20, islandTag.y - 8);
      ctx.fillStyle = "rgba(94,215,255,.5)";
      ctx.font = "8px Courier New, monospace";
      ctx.fillText("CARRIER", islandTag.x - 20, islandTag.y + 2);
      ctx.restore();
    }
  }

  function placeContactLabel(ctx, w, h, x, y, width, height) {
    const rects = state.scene.labelRects || (state.scene.labelRects = []);
    const candidates = [y - 12, y + 2, y - 26, y + 16, y - 40, y + 30, y - 54];
    let chosen = y;
    for (const candidate of candidates) {
      const cy = clamp(candidate, 34, h - 150);
      const rect = { x, y: cy - 9, w: width, h: height };
      const overlap = rects.some((item) => (
        rect.x < item.x + item.w && rect.x + rect.w > item.x
        && rect.y < item.y + item.h && rect.y + rect.h > item.y
      ));
      if (!overlap) {
        rects.push(rect);
        chosen = cy;
        break;
      }
    }
    return chosen;
  }

  function contactWorldPosition(entity, index) {
    const group = phaseGroup(entity.phase);
    if (group === "approach") {
      return vec(
        -85 + (index % 4) * 48,
        28 + (index % 3) * 18,
        -92 - (index % 4) * 46,
      );
    }
    if (group === "airborne") {
      return vec(
        -260 + (index % 5) * 115,
        185 + (index % 4) * 36,
        -520 - (index % 3) * 85,
      );
    }
    if (group === "maint") {
      return vec(22, 6.8, -150);
    }
    return vec(-20 + (index % 5) * 10, 6.8, -88 - (index % 5) * 30);
  }

  function drawContactModel(ctx, other, index, basis, w, h, fov, selectedId) {
    if (other.aircraft_id === selectedId) return;
    const group = phaseGroup(other.phase);
    if (group === "hangar") return;
    const pos = entityWorldPosition(other, true);
    const st = other.state || {};
    const scale = group === "airborne" ? 0.68 : (group === "approach" ? 0.62 : 0.82);
    const yaw = (Number(st.heading_deg) || 90) - 90;
    const model = transformSegments(
      jetSegments(other.type, st.loadout),
      pos,
      Number(st.bank_deg) || 0,
      Number(st.pitch_deg) || 0,
      yaw,
      scale,
    );
    const color = group === "approach" ? "rgba(255,209,102,.72)"
      : group === "maint" ? "rgba(255,93,93,.55)"
        : group === "deck" ? "rgba(109,255,166,.38)"
          : "rgba(94,215,255,.62)";
    for (const seg of model) {
      line3D(ctx, seg.a, seg.b, basis, w, h, fov,
        { color, width: 1, glow: 0, alpha: .85 }, 0.08);
    }
    const center = projectPoint(vec(pos.x, pos.y, pos.z), basis, w, h, fov, 0.08);
    if (!center) return;
    const parts = String(other.callsign || "?").trim().split(/\s+/);
    const short = `${(parts[0] || "?")[0]}${parts[1] || ""}`;
    const label = `${short} · ${String(other.aircraft_id || "").slice(-3)}`;
    ctx.font = "9px Courier New, monospace";
    const labelW = ctx.measureText(label).width + 8;
    const labelX = clamp(center.x + 7, 4, w - labelW - 4);
    const labelY = placeContactLabel(ctx, w, h, labelX, center.y - 4, labelW, 12);
    ctx.save();
    ctx.fillStyle = "rgba(0,8,5,.72)";
    ctx.fillRect(labelX - 3, labelY - 9, labelW, 12);
    ctx.fillStyle = color;
    ctx.fillText(label, labelX, labelY);
    ctx.restore();
    state.scene.hits.push({
      x: center.x, y: center.y,
      r: Math.max(18, labelW / 2 + 8),
      id: other.aircraft_id,
      box: { x0: labelX - 4, y0: labelY - 10, x1: labelX + labelW, y1: labelY + 4 },
    });
  }

  function drawScene() {
    const canvas = state.scene.canvas;
    if (!canvas) return;
    const rect = canvas.getBoundingClientRect();
    const dpr = window.devicePixelRatio || 1;
    const w = Math.max(1, Math.floor(rect.width));
    const h = Math.max(1, Math.floor(rect.height));
    if (canvas.width !== Math.round(w * dpr) || canvas.height !== Math.round(h * dpr)) {
      canvas.width = Math.round(w * dpr);
      canvas.height = Math.round(h * dpr);
    }
    const ctx = canvas.getContext("2d");
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    state.scene.w = w;
    state.scene.h = h;
    state.scene.ctx = ctx;

    const entity = selectedEntity();
    const st = selectedState();
    const decision = decisionFor(entity);
    const { aircraft, camera, target } = sceneCamera(entity);
    const basis = cameraBasis(camera, target);
    const fov = (72 * Math.PI) / 180;
    const alert = decision.wave;

    // pure phosphor black
    ctx.fillStyle = "#000503";
    ctx.fillRect(0, 0, w, h);

    state.scene.hits = [];
    state.scene.labelRects = [];
    // far airborne traffic is drawn before the solid carrier so the hull occludes it
    if (entity) {
      state.entities.forEach((other, index) => {
        if (phaseGroup(other.phase) === "airborne") {
          drawContactModel(ctx, other, index, basis, w, h, fov, entity.aircraft_id);
        }
      });
    }

    drawCarrierSolid(ctx, basis, w, h, fov);
    drawDeckWire(ctx, basis, w, h, fov);

    if (entity && phaseGroup(entity.phase) === "approach") {
      const touchdown = vec(0, 6.2, -142);
      const start = vec(aircraft.x, aircraft.y, aircraft.z);
      for (let i = 0; i < 12; i += 1) {
        const t0 = i / 12;
        const t1 = t0 + 0.045;
        line3D(ctx, vlerp(start, touchdown, t0), vlerp(start, touchdown, t1),
          basis, w, h, fov,
          { color: "rgba(109,255,166,.34)", width: 1, glow: 0, alpha: 1 });
      }
    }

    // horizon line
    line3D(ctx, vec(-1800, 0, -880), vec(1800, 0, -880), basis, w, h, fov,
      { color: "rgba(94,215,255,.24)", width: 1, glow: 0, alpha: 1 });

    if (entity) {
      state.entities.forEach((other, index) => {
        if (phaseGroup(other.phase) !== "airborne") {
          drawContactModel(ctx, other, index, basis, w, h, fov, entity.aircraft_id);
        }
      });
    }

    if (entity && entity.phase !== "HANGAR") {
      const yaw = (Number(st.heading_deg) || 90) - 90;
      const model = transformSegments(
        jetSegments(entity.type, st.loadout),
        aircraft,
        Number(st.bank_deg) || 0,
        Number(st.pitch_deg) || 0,
        yaw,
      );

      const center = projectPoint(aircraft, basis, w, h, fov, 0.08);
      const trailKey = `${entity.aircraft_id}:${state.scene.session || 0}`;
      if (state.scene.trailId !== trailKey) {
        state.scene.trailId = trailKey;
        state.scene.trail = [];
      }
      const trail = state.scene.trail || (state.scene.trail = []);
      if (center) {
        trail.push({ x: center.x, y: center.y });
        if (trail.length > 55) trail.shift();
      }
      ctx.save();
      for (let i = 1; i < trail.length; i += 1) {
        const a = trail[i - 1];
        const b = trail[i];
        const alpha = (i / trail.length) * 0.26;
        ctx.strokeStyle = alert
          ? `rgba(255,93,93,${alpha})` : `rgba(109,255,166,${alpha})`;
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.moveTo(a.x, a.y);
        ctx.lineTo(b.x, b.y);
        ctx.stroke();
      }
      ctx.restore();

      // projected model bounds for the lock box
      let minX = Infinity; let minY = Infinity; let maxX = -Infinity; let maxY = -Infinity;
      for (const seg of model) {
        let style = SENSOR_STYLE[seg.kind] || SENSOR_STYLE.air;
        if (alert && (seg.kind === "air" || seg.kind === "canopy")) {
          style = { ...style, color: "rgba(255,93,93,.95)" };
        }
        line3D(ctx, seg.a, seg.b, basis, w, h, fov, style, 0.08);
        const pa = projectPoint(seg.a, basis, w, h, fov, 0.08);
        const pb = projectPoint(seg.b, basis, w, h, fov, 0.08);
        for (const q of [pa, pb]) {
          if (!q) continue;
          minX = Math.min(minX, q.x); maxX = Math.max(maxX, q.x);
          minY = Math.min(minY, q.y); maxY = Math.max(maxY, q.y);
        }
      }

      // selected aircraft lock frame
      if (Number.isFinite(minX)) {
        const color = alert ? "rgba(255,93,93,.9)" : "rgba(125,255,176,.9)";
        ctx.save();
        ctx.strokeStyle = color;
        ctx.lineWidth = 1.1;
        ctx.shadowColor = color;
        ctx.shadowBlur = 5;
        const pad = 10;
        const x0 = minX - pad; const y0 = minY - pad;
        const x1 = maxX + pad; const y1 = maxY + pad;
        ctx.beginPath();
        ctx.moveTo(x0, y0 + 14); ctx.lineTo(x0, y0); ctx.lineTo(x0 + 14, y0);
        ctx.moveTo(x1 - 14, y0); ctx.lineTo(x1, y0); ctx.lineTo(x1, y0 + 14);
        ctx.moveTo(x0, y1 - 14); ctx.lineTo(x0, y1); ctx.lineTo(x0 + 14, y1);
        ctx.moveTo(x1 - 14, y1); ctx.lineTo(x1, y1); ctx.lineTo(x1, y1 - 14);
        ctx.stroke();
        ctx.shadowBlur = 0;
        ctx.fillStyle = color;
        ctx.font = "9px Courier New, monospace";
        ctx.fillText(`TRACK · ${entity.type || ""} ${entity.callsign || ""}`, x0, y0 - 6);
        ctx.fillText("LOCK", x1 - 24, y0 - 6);
        ctx.restore();
      }

      // afterburner vectors (rotated with the model, single-engine for F-35)
      const throttle = Number(st.throttle_pct) || 0;
      if (throttle > 78) {
        const length = 4 + (throttle - 78) * 0.35;
        const singleEngine = String(entity.type || "").toUpperCase().includes("F-35");
        const sides = singleEngine ? [0] : [-0.8, 0.8];
        const plumes = sides.map((side) => ({
          a: vec(side, 0, 8.6),
          b: vec(side, 0, 8.6 + length),
          kind: "engine",
        }));
        for (const seg of transformSegments(
          plumes, aircraft, Number(st.bank_deg) || 0,
          Number(st.pitch_deg) || 0, yaw,
        )) {
          line3D(ctx, seg.a, seg.b, basis, w, h, fov,
            { color: "rgba(255,175,80,.8)", width: 1.4, glow: 8, alpha: .9 }, 0.08);
        }
      }
    }

    // sensor framing
    ctx.save();
    ctx.strokeStyle = "rgba(94,215,255,.2)";
    ctx.lineWidth = 1;
    const m = 12; const arm = 26;
    ctx.beginPath();
    ctx.moveTo(m, m + arm); ctx.lineTo(m, m); ctx.lineTo(m + arm, m);
    ctx.moveTo(w - m - arm, m); ctx.lineTo(w - m, m); ctx.lineTo(w - m, m + arm);
    ctx.moveTo(m, h - m - arm); ctx.lineTo(m, h - m); ctx.lineTo(m + arm, h - m);
    ctx.moveTo(w - m - arm, h - m); ctx.lineTo(w - m, h - m); ctx.lineTo(w - m, h - m + 0);
    ctx.moveTo(w - m - arm, h - m); ctx.lineTo(w - m, h - m); ctx.lineTo(w - m, h - m - arm);
    ctx.stroke();
    ctx.fillStyle = "rgba(94,215,255,.45)";
    ctx.font = "8px Courier New, monospace";
    ctx.fillText("SENSOR · LST", m + 4, m + 12);
    ctx.textAlign = "right";
    ctx.fillText("FOV 72° · 30 HZ", w - m - 4, m + 12);
    ctx.textAlign = "left";
    ctx.restore();

    drawHud(ctx, w, h, entity, st, decision);
    drawOscilloscope(ctx, w, h, entity, st);

    // CRT scanlines + beam + vignette
    const scan = (performance.now() / 18) % h;
    ctx.fillStyle = "rgba(0,0,0,.16)";
    for (let y = 0; y < h; y += 3) ctx.fillRect(0, y, w, 1);
    const beam = ctx.createLinearGradient(0, scan - 20, 0, scan + 20);
    beam.addColorStop(0, "rgba(109,255,166,0)");
    beam.addColorStop(0.5, "rgba(109,255,166,.05)");
    beam.addColorStop(1, "rgba(109,255,166,0)");
    ctx.fillStyle = beam;
    ctx.fillRect(0, scan - 20, w, 40);
    const vignette = ctx.createRadialGradient(w / 2, h / 2, h * 0.32, w / 2, h / 2, h * 0.86);
    vignette.addColorStop(0, "rgba(0,0,0,0)");
    vignette.addColorStop(1, "rgba(0,0,0,.68)");
    ctx.fillStyle = vignette;
    ctx.fillRect(0, 0, w, h);
  }

  function drawOscilloscope(ctx, w, h, entity, st) {
    const history = state.scene.scopeHistory || (state.scene.scopeHistory = []);
    const lineup = Number(st.lineup_m) || 0;
    const glide = Number(st.glideslope_error_deg) || 0;
    const approach = entity && ["FINAL", "APPROACH", "GROOVE"].includes(entity.phase);
    const scopeKey = approach ? `${entity.aircraft_id}:${state.scene.session || 0}` : null;
    if (state.scene.scopeKey !== scopeKey) {
      state.scene.scopeKey = scopeKey;
      state.scene.scopeLast = null;
      history.length = 0;
    }
    if (approach) {
      const last = state.scene.scopeLast;
      if (!last || last.x !== lineup || last.y !== glide) {
        state.scene.scopeLast = { x: lineup, y: glide };
        history.push({ x: lineup, y: glide });
        if (history.length > 140) history.shift();
      }
    }
    const sw = 236; const sh = 62;
    const sx = w / 2 - sw / 2; const sy = h - 128;
    ctx.save();
    ctx.fillStyle = "rgba(0,10,5,.82)";
    ctx.fillRect(sx, sy, sw, sh);
    ctx.strokeStyle = "rgba(109,255,166,.32)";
    ctx.strokeRect(sx, sy, sw, sh);
    if (history.length > 1) {
      ctx.strokeStyle = "rgba(125,255,176,.9)";
      ctx.shadowColor = "rgba(125,255,176,.8)";
      ctx.shadowBlur = 7;
      ctx.lineWidth = 1.1;
      ctx.beginPath();
      history.forEach((point, index) => {
        const px = sx + clamp((point.x + 6) / 12, 0, 1) * sw;
        const py = sy + sh / 2 - clamp(point.y / 0.7, -1, 1) * (sh / 2 - 6);
        if (index === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
      });
      ctx.stroke();
      ctx.shadowBlur = 0;
    }
    ctx.fillStyle = "rgba(140,200,220,.6)";
    ctx.font = "8px Courier New, monospace";
    ctx.fillText("OSC · GLIDE / LINEUP", sx + 6, sy + 10);
    ctx.fillStyle = "rgba(125,255,176,.9)";
    ctx.fillText(
      `G ${glide >= 0 ? "+" : ""}${glide.toFixed(2)}°  L ${lineup >= 0 ? "+" : ""}${lineup.toFixed(1)} m`,
      sx + 6, sy + sh - 6,
    );
    ctx.restore();
  }


  function drawHeadingTape(ctx, w, heading) {
    const tapeW = Math.min(w * 0.5, 350);
    const x = (w - tapeW) / 2;
    const y = 14;
    ctx.fillStyle = "rgba(2,10,14,.62)";
    ctx.fillRect(x, y, tapeW, 24);
    ctx.strokeStyle = "rgba(94,215,255,.35)";
    ctx.strokeRect(x, y, tapeW, 24);
    ctx.font = "10px Courier New, monospace";
    ctx.textAlign = "center";
    const pxDeg = tapeW / 80;
    for (let delta = -40; delta <= 40; delta += 10) {
      const hdg = (Math.round(heading / 10) * 10 + delta + 360) % 360;
      const px = w / 2 + delta * pxDeg;
      if (px < x + 4 || px > x + tapeW - 4) continue;
      const major = delta % 20 === 0;
      ctx.strokeStyle = "rgba(94,215,255,.5)";
      ctx.beginPath();
      ctx.moveTo(px, y + 1);
      ctx.lineTo(px, y + (major ? 8 : 4));
      ctx.stroke();
      if (major) {
        ctx.fillStyle = "rgba(180,235,255,.85)";
        ctx.fillText(String(hdg).padStart(3, "0"), px, y + 20);
      }
    }
    ctx.fillStyle = "rgba(94,215,255,.95)";
    ctx.beginPath();
    ctx.moveTo(w / 2, y + 24);
    ctx.lineTo(w / 2 - 6, y + 30);
    ctx.lineTo(w / 2 + 6, y + 30);
    ctx.closePath();
    ctx.fill();
    ctx.textAlign = "left";
  }

  function drawTape(ctx, x, y, w, h, value, step, label) {
    const grad = ctx.createLinearGradient(x, y, x + w, y);
    grad.addColorStop(0, "rgba(2,10,14,.66)");
    grad.addColorStop(1, "rgba(2,10,14,.25)");
    ctx.fillStyle = grad;
    ctx.fillRect(x, y, w, h);
    ctx.strokeStyle = "rgba(94,215,255,.22)";
    ctx.strokeRect(x, y, w, h);
    const cy = y + h / 2;
    const base = Math.round(value / step) * step;
    ctx.textAlign = "center";
    ctx.font = "9px Courier New, monospace";
    for (let i = -2; i <= 2; i += 1) {
      if (i === 0) continue;
      const py = cy - i * (h / 5);
      ctx.strokeStyle = "rgba(94,215,255,.28)";
      ctx.beginPath();
      ctx.moveTo(x + 3, py);
      ctx.lineTo(x + w - 7, py);
      ctx.stroke();
      ctx.fillStyle = "rgba(170,225,245,.6)";
      ctx.fillText(String(base + i * step), x + w / 2, py - 3);
    }
    ctx.fillStyle = "rgba(140,200,220,.6)";
    ctx.fillText(label, x + w / 2, y + 13);
    ctx.fillStyle = "rgba(2,12,16,.97)";
    ctx.fillRect(x + 2, cy - 15, w - 4, 30);
    ctx.strokeStyle = "rgba(94,215,255,.9)";
    ctx.strokeRect(x + 2, cy - 15, w - 4, 30);
    ctx.fillStyle = "rgba(210,245,255,1)";
    ctx.font = "700 18px Courier New, monospace";
    ctx.fillText(String(Math.round(value)), x + w / 2, cy + 6);
    ctx.textAlign = "left";
  }

  function drawBar(ctx, x, y, w, value, label) {
    ctx.font = "9px Courier New, monospace";
    ctx.fillStyle = "rgba(170,225,245,.65)";
    ctx.fillText(`${label} ${Math.round(value)}%`, x, y - 4);
    ctx.fillStyle = "rgba(94,215,255,.12)";
    ctx.fillRect(x, y, w, 6);
    ctx.fillStyle = "rgba(94,215,255,.68)";
    ctx.fillRect(x, y, w * clamp(value / 100, 0, 1), 6);
    ctx.strokeStyle = "rgba(94,215,255,.28)";
    ctx.strokeRect(x, y, w, 6);
  }

  function drawHud(ctx, w, h, entity, st, decision) {
    if (!entity) {
      ctx.fillStyle = "rgba(140,200,220,.6)";
      ctx.font = "13px Courier New, monospace";
      ctx.textAlign = "center";
      ctx.fillText("选择左侧实体以接入三维态势", w / 2, h / 2);
      ctx.textAlign = "left";
      return;
    }
    const heading = Number(st.heading_deg) || 0;
    const speed = Number(st.speed_kt) || 0;
    const alt = Number(st.alt_ft) || 0;
    const pitch = Number(st.pitch_deg) || 0;
    const bank = Number(st.bank_deg) || 0;
    const throttle = Number(st.throttle_pct) || 0;
    const fuel = Number(st.fuel_pct) || 0;
    const aoa = Number(st.aoa_deg) || 0;
    const g = Number(st.g) || 0;

    drawHeadingTape(ctx, w, heading);

    const panelY = 52;
    ctx.fillStyle = "rgba(2,10,14,.55)";
    ctx.fillRect(14, panelY, 270, 64);
    ctx.strokeStyle = "rgba(94,215,255,.22)";
    ctx.strokeRect(14, panelY, 270, 64);
    ctx.fillStyle = "rgba(210,245,255,.95)";
    ctx.font = "700 15px Courier New, monospace";
    ctx.fillText(`${entity.type || "—"} · ${entity.callsign || "—"}`, 22, panelY + 21);
    ctx.fillStyle = "rgba(140,200,220,.7)";
    ctx.font = "10px Courier New, monospace";
    ctx.fillText(
      `${entity.mission_id || "—"} ${zh(MISSION_TYPE_ZH, entity.mission_type)} · ${zh(PHASE_ZH, entity.phase)}`,
      22, panelY + 38,
    );
    ctx.fillStyle = "rgba(140,200,220,.5)";
    ctx.font = "9px Courier New, monospace";
    ctx.fillText(
      `升降 ${fmt(st.vsi_fpm)} 英尺/分 · 挂载 ${st.loadout || "—"}`,
      22, panelY + 54,
    );

    const dColor = decision.wave ? "rgba(255,93,93,.98)" : "rgba(109,255,166,.95)";
    const bw = Math.min(170, w * 0.28);
    const bx = w - bw - 16;
    ctx.fillStyle = "rgba(2,10,14,.6)";
    ctx.fillRect(bx, panelY, bw, 44);
    ctx.strokeStyle = dColor;
    ctx.lineWidth = 1.5;
    ctx.strokeRect(bx, panelY, bw, 44);
    ctx.fillStyle = dColor;
    ctx.font = "700 20px Courier New, monospace";
    ctx.textAlign = "center";
    ctx.fillText(decision.label, bx + bw / 2, panelY + 29);
    ctx.textAlign = "left";

    const tapeTop = 132;
    const tapeH = Math.max(150, Math.min(h - 330, 380));
    drawTape(ctx, 16, tapeTop, 72, tapeH, speed, 20, "空速 KT");
    drawTape(ctx, w - 88, tapeTop, 72, tapeH, alt, 200, "高度 FT");

    const cx = w / 2;

    drawBar(ctx, 16, h - 118, 128, throttle, "油门");
    drawBar(ctx, 16, h - 92, 128, fuel, "燃油");

    const boxW = 148; const boxH = 26;
    [["迎角", `${fmt(aoa, 1)}°`], ["过载", `${fmt(g, 1)} G`]].forEach(
      ([label, value], index) => {
        const bx2 = w - boxW - 16;
        const by = h - 118 + index * 32;
        ctx.fillStyle = "rgba(2,10,14,.55)";
        ctx.fillRect(bx2, by, boxW, boxH);
        ctx.strokeStyle = "rgba(94,215,255,.25)";
        ctx.strokeRect(bx2, by, boxW, boxH);
        ctx.fillStyle = "rgba(190,235,250,.85)";
        ctx.font = "11px Courier New, monospace";
        ctx.fillText(`${label}  ${value}`, bx2 + 12, by + 18);
      },
    );

    ctx.textAlign = "center";
    ctx.font = "10px Courier New, monospace";
    ctx.fillStyle = "rgba(140,200,220,.6)";
    ctx.fillText(
      `俯仰 ${fmt(pitch, 1)}° · 坡度 ${fmt(bank, 1)}° · 航向 ${fmt(heading)}°`,
      cx, h - 54,
    );
    ctx.fillStyle = "rgba(255,193,77,.85)";
    const lso = state.lso[entity.aircraft_id];
    ctx.fillText(lso ? `LSO：${zh(LSO_ZH, lso)}` : "LSO：—", cx, h - 34);
    ctx.textAlign = "left";
  }

  // ------------------------------------------------------------------- boot
  function bindScene(canvas) {
    state.scene.canvas = canvas;
    canvas.addEventListener("pointerdown", (event) => {
      state.scene.dragging = true;
      state.scene.moved = 0;
      state.scene.lastX = event.clientX;
      state.scene.lastY = event.clientY;
      canvas.classList.add("dragging");
      canvas.setPointerCapture(event.pointerId);
    });
    canvas.addEventListener("pointermove", (event) => {
      if (!state.scene.dragging) return;
      const dx = event.clientX - state.scene.lastX;
      const dy = event.clientY - state.scene.lastY;
      state.scene.moved += Math.abs(dx) + Math.abs(dy);
      state.scene.yaw = clamp(state.scene.yaw - dx * 0.005, -0.9, 0.9);
      state.scene.pitch = clamp(state.scene.pitch + dy * 0.003, -0.2, 0.45);
      state.scene.lastX = event.clientX;
      state.scene.lastY = event.clientY;
    });
    canvas.addEventListener("pointerup", (event) => {
      state.scene.dragging = false;
      canvas.classList.remove("dragging");
      if (state.scene.moved < 5) {
        const rect = canvas.getBoundingClientRect();
        const x = event.clientX - rect.left;
        const y = event.clientY - rect.top;
        const hit = state.scene.hits.find((item) => {
          if (Math.hypot(item.x - x, item.y - y) <= item.r) return true;
          const b = item.box;
          return Boolean(b && x >= b.x0 && x <= b.x1 && y >= b.y0 && y <= b.y1);
        });
        if (hit) selectEntity(hit.id);
      }
    });
    canvas.addEventListener("wheel", (event) => {
      event.preventDefault();
      state.scene.distance = clamp(state.scene.distance + event.deltaY * 0.0008, 0.55, 2.4);
    }, { passive: false });
  }

  function clockTick() {
    const now = new Date();
    $("#clock").textContent =
      `${String(now.getUTCHours()).padStart(2, "0")}:` +
      `${String(now.getUTCMinutes()).padStart(2, "0")}:` +
      `${String(now.getUTCSeconds()).padStart(2, "0")}Z`;
  }

  async function toggleFake() {
    const button = $("#fakeToggle");
    button.disabled = true;
    try {
      const action = state.fake.running ? "stop" : "start";
      const data = await postJSON("/api/ops/fake", {
        action,
        rate: Number($("#fakeRate").value) || 2,
        demo: ($("#demoSelect") && $("#demoSelect").value) || "recovery_cycle",
      });
      state.fake = data.fake;
      state.scene.session = (state.scene.session || 0) + 1;
      await refreshEntities();
      await refreshStats();
      toast(action === "start" ? "固定演示已启动" : "固定演示已停止");
    } catch (err) {
      toast("演示：" + err.message);
    } finally {
      button.disabled = false;
    }
  }

  async function ingestSample(type) {
    const entity = selectedEntity();
    if (!entity) { toast("请先选择实体"); return; }
    const st = selectedState();
    const event = type === "WAVEOFF"
      ? {
        type: "WAVEOFF", source: "LSO", severity: "warning", phase: "FINAL",
        aircraft_id: entity.aircraft_id, mission_id: entity.mission_id,
        pilot_id: entity.pilot_id || "P-019", payload: { reason: "LINEUP" },
      }
      : {
        type: "BALL_CALL", source: "SIM", severity: "info", phase: "GROOVE",
        aircraft_id: entity.aircraft_id, mission_id: entity.mission_id,
        pilot_id: entity.pilot_id || "P-019",
        payload: {
          glideslope_error_deg: st.glideslope_error_deg || 0,
          lineup_m: st.lineup_m || 0,
          sink_fpm: Math.abs(st.vsi_fpm || 700),
          state: { ...st },
        },
      };
    try {
      await postJSON("/api/ops/ingest", event);
    } catch (err) {
      toast("接入失败：" + err.message);
    }
  }

  async function refreshKeyEvents() {
    try {
      const history = await getJSON("/api/ops/events?key_only=1&limit=80");
      const merged = new Map();
      for (const event of [...(history.events || []), ...state.events]) {
        if (event && event.event_id && isKeyEvent(event)) merged.set(event.event_id, event);
      }
      state.events = [...merged.values()]
        .sort((a, b) => String(b.event_time || "").localeCompare(String(a.event_time || "")))
        .slice(0, 40);
      renderEvents();
    } catch (_err) {
      /* keep existing feed if refresh fails */
    }
  }

  function connect() {
    const source = new EventSource("/api/ops/stream");
    source.onopen = () => {
      $("#sseState").textContent = "已连接";
      $("#sseState").style.color = "var(--green)";
      $("#apiChip").textContent = "API 在线";
      $("#apiChip").className = "chip good";
      refreshKeyEvents();
    };
    source.onerror = () => {
      $("#sseState").textContent = "重连中";
      $("#sseState").style.color = "var(--amber)";
      $("#apiChip").textContent = "API 重试";
      $("#apiChip").className = "chip warn";
    };
    source.onmessage = (message) => {
      try {
        const frame = JSON.parse(message.data);
        if (frame.type === "ops_meta") {
          state.summary = frame.summary;
          state.pipeline = frame.pipeline;
          if (frame.fake) {
            state.fake = { ...state.fake, ...frame.fake };
          }
          renderStats();
        } else if (frame.type === "ops_event") {
          addEvent(frame.event);
          scheduleStatsRefresh();
        }
      } catch (_err) {
        /* ignore malformed frames */
      }
    };
  }

  async function boot() {
    clockTick();
    setInterval(clockTick, 1000);

    const canvas = $("#scene3d");
    bindScene(canvas);

    for (const button of $$("#authoritySeg button")) {
      button.addEventListener("click", () => setAuthority(button.dataset.auth));
    }
    for (const button of $$("#entityFilter button")) {
      button.addEventListener("click", () => {
        state.filter = button.dataset.filter;
        for (const item of $$("#entityFilter button")) {
          item.classList.toggle("active", item === button);
        }
        renderEntities();
      });
    }
    for (const button of $$("#modeSeg button")) {
      button.addEventListener("click", () => setMode(button.dataset.mode));
    }
    for (const button of $$("#opsModeSeg button")) {
      button.addEventListener("click", () => sendCommand(button.dataset.opsmode));
    }
    $("#cmdMove").addEventListener("click", () => {
      const entity = selectedEntity();
      if (!entity) { toast("请先选择实体"); return; }
      sendCommand(entity.phase === "DECK" ? "to_hangar" : "to_deck", entity.aircraft_id);
    });
    $("#weight").addEventListener("input", () => {
      $("#weightVal").textContent = `${Number($("#weight").value).toLocaleString()} 磅`;
      scheduleSimulate();
    });
    $("#wod").addEventListener("input", () => {
      $("#wodVal").textContent = `${Number($("#wod").value)} 节`;
      scheduleSimulate();
    });
    $("#drive").addEventListener("input", () => {
      formatDrive();
      scheduleSimulate();
    });
    $("#cmdClear").addEventListener("click", () => sendCommand("clear"));
    $("#cmdWaveoff").addEventListener("click", () => sendCommand("waveoff"));
    $("#cmdLaunch").addEventListener("click", () => sendCommand("launch"));
    $("#commitLaunch").addEventListener("click", commitLaunch);
    $("#fakeToggle").addEventListener("click", toggleFake);
    $("#ingestBall").addEventListener("click", () => ingestSample("BALL_CALL"));
    $("#ingestWaveoff").addEventListener("click", () => ingestSample("WAVEOFF"));

    setAuthority("observe");
    setMode("steam");

    try {
      const [entities, summary, pipeline, missions, history] = await Promise.all([
        getJSON("/api/ops/entities"),
        getJSON("/api/ops/summary"),
        getJSON("/api/ops/pipeline"),
        getJSON("/api/ops/missions"),
        getJSON("/api/ops/events?key_only=1&limit=80"),
      ]);
      state.entities = entities.entities || [];
      state.opsMode = entities.ops_mode || "auto";
      state.fake = {
        running: Boolean(entities.running),
        rate: state.fake.rate || 0,
        demo: entities.demo || null,
        read_only: entities.read_only !== undefined ? Boolean(entities.read_only) : true,
      };
      state.summary = summary;
      state.pipeline = pipeline;
      state.missions = missions.missions || [];
      state.events = (history.events || []).filter(isKeyEvent).slice(0, 40);
      chooseDefaultEntity();
      renderEntities();
      renderSelected();
      renderStats();
      renderEvents();
      if (state.events.length) {
        const latest = state.events[0];
        const tone = toneOf(latest);
        setAlert(
          `${timeOf(latest.event_time)}Z · ${latest.aircraft_id || "—"} · ` +
          `${zh(EVENT_ZH, latest.type)} · ${detailOf(latest)}`,
          tone === "critical" ? "crit" : (tone === "warning" ? "warn" : ""),
        );
      }
      $("#apiChip").textContent = "API 在线";
      $("#apiChip").className = "chip good";
    } catch (err) {
      $("#apiChip").textContent = "API 离线";
      $("#apiChip").className = "chip crit";
    }

    connect();

    state.entityTimer = setInterval(() => {
      refreshEntities();
    }, 1000);
    state.statsTimer = setInterval(refreshStats, 2500);

    const loop = (timestamp) => {
      if (!loop.last || timestamp - loop.last >= 33) {
        loop.last = timestamp;
        drawScene();
      }
      requestAnimationFrame(loop);
    };
    requestAnimationFrame(loop);
    window.addEventListener("resize", drawScene);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
})();
````

## 31. `src/carrier_sim/opsui/index.html`

````html
<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>CVN-73 · 舰载机作业控制台</title>
<link rel="stylesheet" href="/ops/console.css?v=20261210n">
</head>
<body>
<header class="cmdbar">
  <div class="brand">
    <span class="hull">CVN-73</span>
    <div>
      <h1>舰载机作业控制台</h1>
      <p>CASE I · 弹射 / 回收 · 多实体控制</p>
    </div>
  </div>
  <div class="chips">
    <span class="chip" id="apiChip">API 连接中</span>
    <span class="chip" id="authorityChip">观察员</span>
    <span class="chip muted" id="deckChip">甲板作业中</span>
    <span class="chip muted" id="sourceChip">数据源 模拟</span>
  </div>
  <div class="clockbox">
    <span class="clock" id="clock">--:--:--Z</span>
    <span class="live"><i></i>实时</span>
  </div>
</header>

<main class="console">
  <section class="panel entities">
    <header class="panel-head">
      <div><h2>飞行实体</h2><span class="count" id="entityCount">0</span></div>
      <span class="hint">点击选择，HUD/数据随之切换</span>
    </header>

    <div class="authority">
      <span class="k">控制权</span>
      <div class="seg" id="authoritySeg">
        <button data-auth="observe" class="active">观察</button>
        <button data-auth="control">接管</button>
      </div>
      <span class="led" id="authorityLed"></span>
    </div>

    <div class="filter" id="entityFilter">
      <button data-filter="all" class="active">全部</button>
      <button data-filter="approach">进近</button>
      <button data-filter="airborne">空中</button>
      <button data-filter="deck">甲板</button>
      <button data-filter="hangar">机库</button>
      <button data-filter="maint">维修</button>
    </div>

    <div class="entity-list" id="entityList"></div>

    <footer class="entity-foot">
      <span>橙色：进近/复飞</span><span>青色：选中实体</span>
    </footer>
  </section>

  <section class="panel scene">
    <header class="panel-head">
      <div><h2>三维态势</h2><span class="sub" id="sceneTrack">未选择实体</span></div>
      <span class="hint">拖拽旋转 · 滚轮缩放 · 点击空中目标切换</span>
    </header>
    <div class="alert-strip" id="alertStrip">等待关键事件</div>
    <div class="viewport" id="viewport">
      <canvas id="scene3d" aria-label="三维舰载机态势"></canvas>
      <div class="camera-hint">LMB 拖拽旋转 · 滚轮缩放</div>
    </div>
    <div class="scene-foot">
      <div><span>判定</span><b id="decisionText" class="decision">—</b></div>
      <div><span>跟踪</span><b id="trackText">—</b></div>
      <div><span>LSO</span><b id="lsoText">—</b></div>
      <div><span>许可</span><b id="clearanceText">—</b></div>
    </div>
  </section>

  <div class="right">
    <section class="panel data">
      <header class="panel-head">
        <div><h2>实体数据</h2><span class="sub" id="dataEntity">未选择</span></div>
        <span class="hint" id="dataAuthority">只读</span>
      </header>
      <div class="data-ident">
        <div>
          <b id="dataType">—</b>
          <span id="dataMission">—</span>
        </div>
        <span class="phase" id="dataPhase">—</span>
      </div>
      <div class="data-grid">
        <div><span>空速</span><b id="dSpeed">—</b></div>
        <div><span>高度</span><b id="dAlt">—</b></div>
        <div><span>升降率</span><b id="dVsi">—</b></div>
        <div><span>迎角</span><b id="dAoa">—</b></div>
        <div><span>过载</span><b id="dG">—</b></div>
        <div><span>油门</span><b id="dThrottle">—</b></div>
        <div><span>燃油</span><b id="dFuel">—</b></div>
        <div><span>航向</span><b id="dHeading">—</b></div>
        <div><span>坡度</span><b id="dBank">—</b></div>
        <div><span>俯仰</span><b id="dPitch">—</b></div>
        <div><span>起落架</span><b id="dGear">—</b></div>
        <div><span>襟翼</span><b id="dFlaps">—</b></div>
        <div class="wide"><span>挂载</span><b id="dLoadout">—</b></div>
        <div><span>损伤</span><b id="dDamage">—</b></div>
        <div><span>许可</span><b id="dClearance">—</b></div>
        <div><span>拦阻索</span><b id="dWire">—</b></div>
      </div>
      <div class="command-row">
        <button class="btn" id="cmdMove" disabled>升到甲板</button>
        <button class="btn" id="cmdLaunch" disabled>立即弹射</button>
        <button class="btn" id="cmdClear" disabled>许可着舰</button>
        <button class="btn danger" id="cmdWaveoff" disabled>下令复飞</button>
      </div>
      <div class="command-note" id="commandNote">观察模式：只监视，不下发指令</div>
    </section>

    <section class="panel events">
      <header class="panel-head">
        <div><h2>关键事件</h2><span class="count" id="eventCount">0</span></div>
        <span class="hint">仅可执行事件</span>
      </header>
      <div class="event-list" id="eventList"></div>
    </section>
  </div>

  <div class="bottom">
    <section class="panel launch ops-panel">
      <header class="panel-head">
        <div><h2>起降管理</h2><span class="sub" id="opsModeLabel">托管 · 自动排序</span></div>
        <div class="seg" id="opsModeSeg">
          <button data-opsmode="auto" class="active">托管</button>
          <button data-opsmode="manual">手动</button>
        </div>
      </header>
      <div class="ops-panel-body">
        <div class="queues">
          <div class="queue-col">
            <h3>机库 <span id="hangarCount">0</span></h3>
            <div class="queue-list" id="queueHangar"></div>
          </div>
          <div class="queue-col">
            <h3>甲板待命 <span id="deckCount">0</span></h3>
            <div class="queue-list" id="queueDeck"></div>
          </div>
          <div class="queue-col">
            <h3>进近 / 回收 <span id="airCount">0</span></h3>
            <div class="queue-list" id="queueAir"></div>
          </div>
        </div>
        <div class="launch-compact">
          <div class="seg" id="modeSeg">
            <button data-mode="steam" class="active">蒸汽</button>
            <button data-mode="emals">电磁</button>
          </div>
          <div class="launch-readouts">
            <div><span>末端</span><b id="endSpeed">—</b></div>
            <div><span>峰值</span><b id="peakG">—</b></div>
            <div><span>判定</span><b id="launchText">—</b></div>
          </div>
          <div class="launch-sliders">
            <label>重量 <output id="weightVal">46,000 磅</output>
              <input id="weight" type="range" min="40000" max="56000" step="500" value="46000">
            </label>
            <label>甲板风 <output id="wodVal">27 节</output>
              <input id="wod" type="range" min="10" max="40" step="1" value="27">
            </label>
            <label><span id="driveLabel">压力</span> <output id="driveVal">3,800 PSI</output>
              <input id="drive" type="range" min="3000" max="5000" step="100" value="3800">
            </label>
          </div>
          <button class="btn primary" id="commitLaunch">提交弹射事件</button>
          <span class="warn" id="launchWarnings">模型未运行</span>
        </div>
      </div>
    </section>

    <section class="panel recovery">
      <header class="panel-head"><h2>回收 / 战备</h2><span class="sub">SQLite 聚合</span></header>
      <div class="recovery-body">
        <div class="big-stat">
          <span>着舰成功率</span>
          <b id="boardingRate">—</b>
          <em id="passCounts">暂无进近</em>
        </div>
        <div class="recovery-grid">
          <div><span>战备</span><b id="mcCount">—</b><em id="nmcList">—</em></div>
          <div><span>活动任务</span><b id="missionCount">—</b><em id="missionList">—</em></div>
        </div>
      </div>
    </section>

    <section class="panel pipeline">
      <header class="panel-head"><h2>数据总线</h2><span class="sub">接入 → 规则 → SQLite</span></header>
      <div class="pipeline-body">
        <div class="pipe-row">
          <span class="k">API</span><b class="mono">/api/ops</b>
          <span class="k">数据库</span><b class="mono" id="dbPath">—</b>
        </div>
        <div class="pipe-row">
          <span class="k">事件</span><b id="dbRows">0</b>
          <span class="k">弹射</span><b id="dbCats">0</b>
          <span class="k">SSE</span><b id="sseState">连接中</b>
        </div>
        <div class="pipe-generator">
          <select id="demoSelect" aria-label="演示脚本">
            <option value="recovery_cycle">演示1 · 常规弹射回收</option>
            <option value="waveoff_bolter">演示2 · 复飞与逃逸复飞</option>
            <option value="deck_emergency">演示3 · 甲板异常与弹射中止</option>
          </select>
          <button class="btn" id="fakeToggle">启动演示</button>
          <label>速率 <input id="fakeRate" type="number" min="0.2" max="10" step="0.2" value="2"></label>
          <span id="fakeState">已停止</span>
        </div>
        <div class="pipe-actions">
          <button class="btn" id="ingestBall">球叫</button>
          <button class="btn" id="ingestWaveoff">复飞</button>
          <span id="pipelineCounts">—</span>
        </div>
        <div class="rule-strip" id="ruleStrip"></div>
      </div>
    </section>
  </div>
</main>

<div class="toast" id="toast"></div>
<script src="/ops/console.js?v=20261210n" defer></script>
</body>
</html>
````

## 32. `src/carrier_sim/scenario.py`

````python
"""Scenario files: named command timelines for the demo and CUCS layers.

A scenario is a small JSON document::

    {
      "name": "nominal_landing",
      "description": "...",
      "initial": "final",
      "duration_s": 130.0,
      "steps": [{"at": 0.0, "command": "REQUEST_LANDING", "params": {}}]
    }
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping

from .messages import INITIAL_STATES, CommandType


class ScenarioError(ValueError):
    """A scenario file could not be found, parsed or validated."""


@dataclass(frozen=True)
class ScenarioStep:
    """One scheduled command."""

    at: float
    command: CommandType
    params: Mapping[str, Any]


@dataclass(frozen=True)
class Scenario:
    """A validated scenario description."""

    name: str
    description: str
    initial: str
    duration_s: float
    steps: tuple[ScenarioStep, ...]

    def pending_at(self, sim_time: float) -> bool:
        """Return True if at least one step is due at ``sim_time``."""

        return any(step.at <= sim_time for step in self.steps)


def _project_scenarios_dir() -> Path:
    # scenario.py -> carrier_sim -> src -> project root
    return Path(__file__).resolve().parents[2] / "scenarios"


def _with_json_suffix(path: Path) -> Path:
    return path if path.suffix else path.with_suffix(".json")


def _resolve_path(
    name_or_path: str,
    scenario_dir: Path | None,
) -> Path:
    raw = Path(name_or_path)

    # 1. An explicit existing file (with or without .json appended).
    direct = _with_json_suffix(raw)
    if direct.is_file():
        return direct

    # 2. Search well-known scenario directories by file name.
    search_dirs: list[Path] = []
    if scenario_dir is not None:
        search_dirs.append(Path(scenario_dir))
    search_dirs.append(_project_scenarios_dir())
    search_dirs.append(Path.cwd() / "scenarios")

    target = _with_json_suffix(Path(raw.name))
    for directory in search_dirs:
        candidate = directory / target
        if candidate.is_file():
            return candidate

    raise ScenarioError(f"scenario not found: {name_or_path!r}")


def _require_number(value: Any, field: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ScenarioError(f"scenario field {field!r} must be a number")
    number = float(value)
    if not math.isfinite(number):
        raise ScenarioError(f"scenario field {field!r} must be finite")
    return number


def _parse_scenario(raw: Any, source: Path) -> Scenario:
    if not isinstance(raw, Mapping):
        raise ScenarioError(f"{source}: top-level JSON value must be an object")

    name = raw.get("name")
    if not isinstance(name, str) or not name.strip():
        raise ScenarioError(f"{source}: 'name' must be a non-empty string")

    description = raw.get("description", "")
    if not isinstance(description, str):
        raise ScenarioError(f"{source}: 'description' must be a string")

    initial = raw.get("initial")
    if not isinstance(initial, str) or initial not in INITIAL_STATES:
        allowed = ", ".join(sorted(INITIAL_STATES))
        raise ScenarioError(
            f"{source}: 'initial' must be one of [{allowed}], got {initial!r}"
        )

    if "duration_s" not in raw:
        raise ScenarioError(f"{source}: missing 'duration_s'")
    duration_s = _require_number(raw["duration_s"], "duration_s")
    if duration_s <= 0:
        raise ScenarioError(f"{source}: 'duration_s' must be positive")

    raw_steps = raw.get("steps", [])
    if not isinstance(raw_steps, list):
        raise ScenarioError(f"{source}: 'steps' must be a list")

    steps: list[ScenarioStep] = []
    previous_at = 0.0
    for index, item in enumerate(raw_steps):
        if not isinstance(item, Mapping):
            raise ScenarioError(f"{source}: step {index} must be an object")
        if "at" not in item:
            raise ScenarioError(f"{source}: step {index} is missing 'at'")
        at = _require_number(item["at"], f"steps[{index}].at")
        if at < 0:
            raise ScenarioError(f"{source}: step {index} 'at' must be >= 0")
        if at < previous_at:
            raise ScenarioError(f"{source}: steps must be sorted by 'at'")
        previous_at = at

        command_name = item.get("command")
        try:
            command = CommandType(command_name)
        except (ValueError, TypeError) as exc:
            raise ScenarioError(
                f"{source}: step {index} has an unknown command {command_name!r}"
            ) from exc

        params = item.get("params", {})
        if params is None:
            params = {}
        if not isinstance(params, Mapping):
            raise ScenarioError(f"{source}: step {index} 'params' must be an object")

        steps.append(ScenarioStep(at=at, command=command, params=dict(params)))

    return Scenario(
        name=name,
        description=description,
        initial=str(initial),
        duration_s=duration_s,
        steps=tuple(steps),
    )


def load_scenario(
    name_or_path: str,
    scenario_dir: Path | None = None,
) -> Scenario:
    """Load and validate a scenario by name or path."""

    path = _resolve_path(name_or_path, scenario_dir)
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise ScenarioError(f"cannot read scenario {path}: {exc}") from exc

    try:
        raw = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ScenarioError(f"{path}: invalid JSON: {exc}") from exc

    return _parse_scenario(raw, path)
````

## 33. `src/carrier_sim/stanag/__init__.py`

````python
"""STANAG-inspired envelope, JSON codec and internal-model adapter.

This package implements a deliberately simplified STANAG 4586-inspired
subset (header + compact JSON envelope, three message types).  It is not a
full or certified STANAG 4586 implementation.
"""

from __future__ import annotations

from .adapter import AdapterError, StanagAdapter
from .codec import ProtocolError, decode, encode
from .constants import (
    DEFAULT_CUCS_ID,
    DEFAULT_VEHICLE_ID,
    DEFAULT_VSM_ID,
    MAX_DATAGRAM_BYTES,
    PROTOCOL_VERSION,
    MessageId,
)
from .messages import StanagHeader, StanagMessage

__all__ = [
    "AdapterError",
    "DEFAULT_CUCS_ID",
    "DEFAULT_VEHICLE_ID",
    "DEFAULT_VSM_ID",
    "MAX_DATAGRAM_BYTES",
    "MessageId",
    "PROTOCOL_VERSION",
    "ProtocolError",
    "StanagAdapter",
    "StanagHeader",
    "StanagMessage",
    "decode",
    "encode",
]
````

## 34. `src/carrier_sim/stanag/adapter.py`

````python
"""Adapter between the STANAG envelope and the internal message model.

The adapter owns the envelope identity (CUCS/VSM/vehicle ids) and converts
internal :mod:`carrier_sim.messages` objects to and from
:class:`carrier_sim.stanag.messages.StanagMessage`.  Command parameters are
validated semantically here, both on the way out and on the way in.
"""

from __future__ import annotations

import math
import time
from dataclasses import replace
from typing import Any, Mapping

from carrier_sim.messages import (
    INITIAL_STATES,
    Command,
    CommandAck,
    CommandType,
    MessageError,
    StateReport,
    ack_from_dict,
    ack_to_dict,
    command_from_dict,
    command_to_dict,
    state_from_dict,
    state_to_dict,
)

from .constants import (
    DEFAULT_CUCS_ID,
    DEFAULT_VEHICLE_ID,
    DEFAULT_VSM_ID,
    MessageId,
)
from .messages import StanagHeader, StanagMessage

_ID_MAX = 65535

_NO_PARAM_COMMANDS = frozenset(
    {
        CommandType.TAKEOFF,
        CommandType.APPROACH,
        CommandType.REQUEST_LANDING,
        CommandType.GO_AROUND,
        CommandType.CHECK_IN,
        CommandType.ENTER_PATTERN,
    }
)


class AdapterError(MessageError):
    """A message cannot be converted to or from the internal model."""


# ---------------------------------------------------------------------------
# Scalar validation
# ---------------------------------------------------------------------------

def _check_id(value: Any, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise AdapterError(f"{name} must be an integer")
    if not (0 <= value <= _ID_MAX):
        raise AdapterError(f"{name} must be in [0, {_ID_MAX}], got {value}")
    return value


def _check_sequence(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise AdapterError("sequence must be an integer")
    if value < 0:
        raise AdapterError("sequence must be >= 0")
    return value


def _check_timestamp(value: Any) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise AdapterError("timestamp must be a number")
    number = float(value)
    if not math.isfinite(number):
        raise AdapterError("timestamp must be finite")
    if number < 0:
        raise AdapterError("timestamp must be >= 0")
    return number


def _resolve_timestamp(timestamp: float | None) -> float:
    return time.time() if timestamp is None else _check_timestamp(timestamp)


# ---------------------------------------------------------------------------
# Command semantic validation
# ---------------------------------------------------------------------------

def _keys_text(keys: Any) -> str:
    return ", ".join(sorted(repr(key) for key in keys))


def _check_exact_params(command: Command, expected: set[str]) -> None:
    actual = set(command.params)
    extra = actual - expected
    missing = expected - actual
    if extra:
        raise AdapterError(
            f"{command.type.value}: unexpected parameter(s) {_keys_text(extra)}"
        )
    if missing:
        raise AdapterError(
            f"{command.type.value}: missing parameter(s) {_keys_text(missing)}"
        )


def _check_number_param(
    command: Command, name: str, low: float, high: float
) -> None:
    value = command.params[name]
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise AdapterError(
            f"{command.type.value}: parameter {name!r} must be a number"
        )
    number = float(value)
    if not math.isfinite(number):
        raise AdapterError(
            f"{command.type.value}: parameter {name!r} must be finite"
        )
    if not (low <= number <= high):
        raise AdapterError(
            f"{command.type.value}: parameter {name!r} must be in "
            f"[{low}, {high}], got {number}"
        )


def _validate_command(command: Any) -> None:
    """Validate a command and its parameters, raising :class:`AdapterError`."""
    if not isinstance(command, Command):
        raise AdapterError("expected a Command instance")
    if not isinstance(command.type, CommandType):
        raise AdapterError(f"unknown command type {command.type!r}")
    params = command.params
    if not isinstance(params, Mapping):
        raise AdapterError(f"{command.type.value}: params must be an object")

    command_type = command.type
    if command_type in _NO_PARAM_COMMANDS:
        if params:
            raise AdapterError(
                f"{command_type.value} takes no parameters "
                f"(got {_keys_text(params)})"
            )
    elif command_type is CommandType.SET_SPEED:
        _check_exact_params(command, {"airspeed"})
        _check_number_param(command, "airspeed", 30.0, 200.0)
    elif command_type is CommandType.SET_HEADING:
        _check_exact_params(command, {"heading_deg"})
        _check_number_param(command, "heading_deg", 0.0, 360.0)
    elif command_type is CommandType.SET_ALTITUDE:
        _check_exact_params(command, {"altitude"})
        _check_number_param(command, "altitude", 0.0, 5000.0)
    elif command_type is CommandType.NAV_TO:
        _check_exact_params(command, {"x", "y"})
        _check_number_param(command, "x", -200000.0, 200000.0)
        _check_number_param(command, "y", -200000.0, 200000.0)
    elif command_type is CommandType.RESET:
        _check_exact_params(command, {"initial"})
        initial = params["initial"]
        if not isinstance(initial, str) or initial not in INITIAL_STATES:
            raise AdapterError(
                f"RESET: parameter 'initial' must be one of "
                f"{sorted(INITIAL_STATES)}, got {initial!r}"
            )
    else:  # pragma: no cover - every CommandType member is handled above
        raise AdapterError(f"unsupported command {command_type.value}")


# ---------------------------------------------------------------------------
# Adapter
# ---------------------------------------------------------------------------

class StanagAdapter:
    """Build and parse envelopes for one CUCS/VSM/vehicle identity."""

    def __init__(
        self,
        cucs_id: int = DEFAULT_CUCS_ID,
        vsm_id: int = DEFAULT_VSM_ID,
        vehicle_id: int = DEFAULT_VEHICLE_ID,
    ) -> None:
        self.cucs_id = _check_id(cucs_id, "cucs_id")
        self.vsm_id = _check_id(vsm_id, "vsm_id")
        self.vehicle_id = _check_id(vehicle_id, "vehicle_id")

    # -- helpers -----------------------------------------------------------

    def _make_message(
        self,
        message_id: MessageId,
        sequence: int,
        timestamp: float | None,
        payload: Mapping[str, Any],
    ) -> StanagMessage:
        header = StanagHeader(
            cucs_id=self.cucs_id,
            vsm_id=self.vsm_id,
            vehicle_id=self.vehicle_id,
            message_id=int(message_id),
            sequence=_check_sequence(sequence),
            timestamp=_resolve_timestamp(timestamp),
        )
        return StanagMessage(header=header, payload=dict(payload))

    @staticmethod
    def _require_id(message: Any, expected: MessageId) -> None:
        if not isinstance(message, StanagMessage):
            raise AdapterError(
                f"expected a StanagMessage, got {type(message).__name__}"
            )
        actual = message.header.message_id
        if actual != int(expected):
            raise AdapterError(
                f"expected message_id {int(expected)} ({expected.name}), "
                f"got {actual!r}"
            )

    def _require_identity(self, message: StanagMessage) -> None:
        """Ensure the envelope belongs to this CUCS/VSM/vehicle identity."""
        header = message.header
        for field, expected in (
            ("cucs_id", self.cucs_id),
            ("vsm_id", self.vsm_id),
            ("vehicle_id", self.vehicle_id),
        ):
            actual = getattr(header, field)
            if actual != expected:
                raise AdapterError(
                    f"header {field} mismatch: expected {expected}, got {actual!r}"
                )

    # -- commands ----------------------------------------------------------

    def make_command(
        self,
        command: Command,
        sequence: int,
        timestamp: float | None = None,
    ) -> StanagMessage:
        """Wrap a validated command in a ``MISSION_COMMAND`` envelope."""
        _validate_command(command)
        seq = _check_sequence(sequence)
        ts = _resolve_timestamp(timestamp)
        payload = command_to_dict(command)
        payload["sequence"] = seq
        payload["issued_at"] = ts
        return self._make_message(MessageId.MISSION_COMMAND, seq, ts, payload)

    def parse_command(self, message: StanagMessage) -> Command:
        """Validate and extract a command, taking sequence/issued_at from the header."""
        self._require_id(message, MessageId.MISSION_COMMAND)
        self._require_identity(message)
        try:
            command = command_from_dict(message.payload)
        except MessageError as exc:
            raise AdapterError(f"invalid command payload: {exc}") from exc
        _validate_command(command)
        return replace(
            command,
            sequence=message.header.sequence,
            issued_at=message.header.timestamp,
        )

    # -- acknowledgements --------------------------------------------------

    def make_ack(
        self,
        ack: CommandAck,
        sequence: int,
        timestamp: float | None = None,
    ) -> StanagMessage:
        """Wrap an acknowledgement in a ``COMMAND_ACK`` envelope."""
        if not isinstance(ack, CommandAck):
            raise AdapterError("expected a CommandAck instance")
        return self._make_message(
            MessageId.COMMAND_ACK, sequence, timestamp, ack_to_dict(ack)
        )

    def parse_ack(self, message: StanagMessage) -> CommandAck:
        """Validate and extract an acknowledgement."""
        self._require_id(message, MessageId.COMMAND_ACK)
        self._require_identity(message)
        try:
            return ack_from_dict(message.payload)
        except MessageError as exc:
            raise AdapterError(f"invalid ack payload: {exc}") from exc

    # -- telemetry ---------------------------------------------------------

    def make_state(
        self,
        report: StateReport,
        sequence: int,
        timestamp: float | None = None,
    ) -> StanagMessage:
        """Wrap a state report in a ``VEHICLE_STATE`` envelope."""
        if not isinstance(report, StateReport):
            raise AdapterError("expected a StateReport instance")
        return self._make_message(
            MessageId.VEHICLE_STATE, sequence, timestamp, state_to_dict(report)
        )

    def parse_state(self, message: StanagMessage) -> StateReport:
        """Validate and extract a state report (events included)."""
        self._require_id(message, MessageId.VEHICLE_STATE)
        self._require_identity(message)
        try:
            return state_from_dict(message.payload)
        except MessageError as exc:
            raise AdapterError(f"invalid state payload: {exc}") from exc
````

## 35. `src/carrier_sim/stanag/codec.py`

````python
"""JSON/UTF-8 codec for the STANAG-inspired envelope.

One datagram is exactly one compact UTF-8 JSON object.  The subset is
deliberately simplified and does not claim full STANAG 4586 conformance.
"""

from __future__ import annotations

import json
from typing import Any, Union

from carrier_sim.messages import MessageError

from .constants import MAX_DATAGRAM_BYTES, MessageId
from .messages import StanagMessage


class ProtocolError(MessageError):
    """A datagram cannot be encoded or decoded as a valid envelope."""


_BytesLike = Union[bytes, bytearray, memoryview]


def encode(message: StanagMessage) -> bytes:
    """Serialise *message* to compact UTF-8 JSON bytes.

    Raises:
        ProtocolError: if *message* is not a :class:`StanagMessage`, its
            payload is not JSON-serialisable, or the encoded datagram is
            larger than :data:`MAX_DATAGRAM_BYTES`.
    """
    if not isinstance(message, StanagMessage):
        raise ProtocolError("encode() expects a StanagMessage")
    try:
        text = json.dumps(
            message.to_dict(),
            ensure_ascii=False,
            separators=(",", ":"),
            sort_keys=False,
        )
    except (TypeError, ValueError) as exc:
        raise ProtocolError(f"message payload is not JSON-serialisable: {exc}") from exc
    data = text.encode("utf-8")
    if len(data) > MAX_DATAGRAM_BYTES:
        raise ProtocolError(
            f"encoded datagram is {len(data)} bytes which exceeds "
            f"MAX_DATAGRAM_BYTES ({MAX_DATAGRAM_BYTES})"
        )
    return data


def decode(data: _BytesLike) -> StanagMessage:
    """Parse one datagram into a validated :class:`StanagMessage`.

    Raises:
        ProtocolError: if *data* is not bytes-like, is not valid UTF-8, is
            not valid JSON, is not a JSON object, carries an invalid or
            missing header field, or names an unknown ``message_id``.
    """
    if not isinstance(data, (bytes, bytearray, memoryview)):
        raise ProtocolError(
            f"datagram must be bytes-like, got {type(data).__name__}"
        )
    try:
        text = bytes(data).decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ProtocolError(f"datagram is not valid UTF-8: {exc}") from exc
    try:
        obj: Any = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ProtocolError(f"datagram is not valid JSON: {exc}") from exc
    if not isinstance(obj, dict):
        raise ProtocolError("datagram root must be a JSON object")
    try:
        message = StanagMessage.from_dict(obj)
    except MessageError as exc:
        raise ProtocolError(f"invalid envelope: {exc}") from exc
    try:
        MessageId(message.header.message_id)
    except ValueError as exc:
        raise ProtocolError(
            f"unknown message_id {message.header.message_id}"
        ) from exc
    return message
````

## 36. `src/carrier_sim/stanag/constants.py`

````python
"""Constants for the STANAG-inspired wire format.

This is a deliberately small, JSON-based subset inspired by STANAG 4586.  It
is *not* a complete STANAG 4586 implementation: only three message types and a
single compact JSON envelope are supported.
"""

from __future__ import annotations

from enum import IntEnum

PROTOCOL_VERSION = "0.1"
DEFAULT_CUCS_ID = 1
DEFAULT_VSM_ID = 1
DEFAULT_VEHICLE_ID = 101
MAX_DATAGRAM_BYTES = 60_000


class MessageId(IntEnum):
    """Message identifiers carried in the envelope header."""

    MISSION_COMMAND = 200
    COMMAND_ACK = 201
    VEHICLE_STATE = 300
````

## 37. `src/carrier_sim/stanag/messages.py`

````python
"""STANAG-inspired envelope header and message objects.

The internal payload dataclasses live in :mod:`carrier_sim.messages`; this
module only adds the wire-level header and outer envelope.  Both objects are
immutable and validate every field strictly, raising
:class:`carrier_sim.messages.MessageError` on any violation.

The wire format is a simplified STANAG 4586-inspired subset, not a claim of
full standard conformance.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Mapping

from carrier_sim.messages import MessageError

from .constants import PROTOCOL_VERSION

_ID_MIN = 0
_ID_MAX = 65535


# ---------------------------------------------------------------------------
# Field validators (all raise MessageError with a "header:" context)
# ---------------------------------------------------------------------------

def _require_field(data: Mapping[str, Any], key: str) -> Any:
    if key not in data:
        raise MessageError(f"header: missing field {key!r}")
    return data[key]


def _check_int(value: Any, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise MessageError(f"header: field {name!r} must be an integer")
    if not (_ID_MIN <= value <= _ID_MAX):
        raise MessageError(
            f"header: field {name!r} must be in [{_ID_MIN}, {_ID_MAX}], got {value}"
        )
    return value


def _check_sequence(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise MessageError("header: field 'sequence' must be an integer")
    if value < 0:
        raise MessageError("header: field 'sequence' must be >= 0")
    return value


def _check_timestamp(value: Any) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise MessageError("header: field 'timestamp' must be a number")
    number = float(value)
    if not math.isfinite(number):
        raise MessageError("header: field 'timestamp' must be finite")
    if number < 0:
        raise MessageError("header: field 'timestamp' must be >= 0")
    return number


def _check_version(value: Any) -> str:
    if not isinstance(value, str) or not value:
        raise MessageError("header: field 'version' must be a non-empty string")
    return value


# ---------------------------------------------------------------------------
# Wire objects
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class StanagHeader:
    """Fixed protocol header wrapped around every wire payload."""

    cucs_id: int
    vsm_id: int
    vehicle_id: int
    message_id: int
    sequence: int
    timestamp: float
    version: str = PROTOCOL_VERSION

    def __post_init__(self) -> None:
        _check_int(self.cucs_id, "cucs_id")
        _check_int(self.vsm_id, "vsm_id")
        _check_int(self.vehicle_id, "vehicle_id")
        _check_int(self.message_id, "message_id")
        _check_sequence(self.sequence)
        _check_timestamp(self.timestamp)
        _check_version(self.version)

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-ready mapping of the header fields."""
        return {
            "version": self.version,
            "cucs_id": self.cucs_id,
            "vsm_id": self.vsm_id,
            "vehicle_id": self.vehicle_id,
            "message_id": self.message_id,
            "sequence": self.sequence,
            "timestamp": self.timestamp,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "StanagHeader":
        """Validate *data* and build a header; missing ``version`` defaults."""
        if not isinstance(data, Mapping):
            raise MessageError("header: must be an object")
        version = data["version"] if "version" in data else PROTOCOL_VERSION
        return cls(
            cucs_id=_check_int(_require_field(data, "cucs_id"), "cucs_id"),
            vsm_id=_check_int(_require_field(data, "vsm_id"), "vsm_id"),
            vehicle_id=_check_int(_require_field(data, "vehicle_id"), "vehicle_id"),
            message_id=_check_int(_require_field(data, "message_id"), "message_id"),
            sequence=_check_sequence(_require_field(data, "sequence")),
            timestamp=_check_timestamp(_require_field(data, "timestamp")),
            version=_check_version(version),
        )


@dataclass(frozen=True)
class StanagMessage:
    """A validated header plus an opaque JSON-object payload."""

    header: StanagHeader
    payload: Mapping[str, Any]

    def __post_init__(self) -> None:
        if not isinstance(self.header, StanagHeader):
            raise MessageError("envelope: field 'header' must be a StanagHeader")
        if not isinstance(self.payload, Mapping):
            raise MessageError("envelope: field 'payload' must be an object")

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-ready ``{"header": ..., "payload": ...}`` mapping."""
        return {"header": self.header.to_dict(), "payload": dict(self.payload)}

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "StanagMessage":
        """Validate an envelope mapping and build the message."""
        if not isinstance(data, Mapping):
            raise MessageError("envelope: must be an object")
        if "header" not in data:
            raise MessageError("envelope: missing field 'header'")
        if "payload" not in data:
            raise MessageError("envelope: missing field 'payload'")
        payload = data["payload"]
        if not isinstance(payload, Mapping):
            raise MessageError("envelope: field 'payload' must be an object")
        return cls(header=StanagHeader.from_dict(data["header"]), payload=dict(payload))
````

## 38. `src/carrier_sim/transport.py`

````python
"""Async endpoints used to exchange encoded STANAG datagrams.

Two implementations are provided:

* :class:`InMemoryEndpoint` -- an ``asyncio.Queue`` backed pair, handy for
  tests and for running the VSM and CUCS inside one process.
* :class:`UdpEndpoint` -- a one-datagram-per-message UDP endpoint built on
  ``asyncio.DatagramProtocol``.

Both satisfy the small :class:`Endpoint` protocol consumed by
``vsm.VsmService`` and ``cucs.CucsClient``.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Optional, Protocol, Tuple

logger = logging.getLogger(__name__)

Addr = Tuple[str, int]


class Endpoint(Protocol):
    """Minimal duplex byte-datagram endpoint."""

    async def send(self, data: bytes) -> None:
        """Send one datagram to the peer."""

    async def recv(self) -> bytes:
        """Await and return the next datagram from the peer."""

    async def close(self) -> None:
        """Release resources; further I/O raises :class:`ConnectionError`."""


class InMemoryEndpoint:
    """An in-process endpoint that delivers datagrams to its linked peer."""

    def __init__(self) -> None:
        self._queue: asyncio.Queue[Optional[bytes]] = asyncio.Queue()
        self._peer: "Optional[InMemoryEndpoint]" = None
        self._closed = False

    @property
    def closed(self) -> bool:
        return self._closed

    async def send(self, data: bytes) -> None:
        if self._closed:
            raise ConnectionError("cannot send on a closed endpoint")
        peer = self._peer
        if peer is None or peer._closed:
            raise ConnectionError("peer endpoint is not available")
        if not isinstance(data, (bytes, bytearray)):
            raise TypeError("send() expects bytes-like data")
        peer._queue.put_nowait(bytes(data))

    async def recv(self) -> bytes:
        if self._closed:
            raise ConnectionError("endpoint is closed")
        item = await self._queue.get()
        if item is None:  # close sentinel
            raise ConnectionError("endpoint is closed")
        return item

    async def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        # Wake a blocked receiver so it observes the close.
        self._queue.put_nowait(None)


def make_in_memory_pair() -> tuple[InMemoryEndpoint, InMemoryEndpoint]:
    """Return two endpoints wired to each other."""

    left = InMemoryEndpoint()
    right = InMemoryEndpoint()
    left._peer = right
    right._peer = left
    return left, right


class UdpEndpoint(asyncio.DatagramProtocol):
    """UDP endpoint where one datagram carries exactly one message."""

    def __init__(self, default_remote: Addr | None = None) -> None:
        self._default_remote = default_remote
        self._last_sender: Addr | None = None
        self._transport: asyncio.DatagramTransport | None = None
        self._queue: asyncio.Queue[Optional[bytes]] = asyncio.Queue()
        self._closed = False

    # -- asyncio.DatagramProtocol -----------------------------------------
    def connection_made(self, transport: asyncio.BaseTransport) -> None:
        self._transport = transport  # type: ignore[assignment]

    def datagram_received(self, data: bytes, addr: tuple[str, int]) -> None:
        self._last_sender = (addr[0], addr[1])
        if not self._closed:
            self._queue.put_nowait(bytes(data))

    def error_received(self, exc: Exception) -> None:
        # On Windows an ICMP port-unreachable surfaces here as
        # ConnectionRefusedError; it is normal for one-way UDP and harmless.
        if isinstance(exc, ConnectionRefusedError):
            logger.debug("ignoring UDP connection refused: %s", exc)
            return
        logger.debug("UDP socket error: %s", exc)

    def connection_lost(self, exc: Exception | None) -> None:
        self._closed = True
        self._transport = None
        self._queue.put_nowait(None)
        if exc is not None:
            logger.debug("UDP connection lost: %s", exc)

    # -- endpoint API ------------------------------------------------------
    @property
    def local_addr(self) -> Addr:
        transport = self._transport
        if transport is None:
            return ("0.0.0.0", 0)
        sockname = transport.get_extra_info("sockname")
        if not sockname:
            return ("0.0.0.0", 0)
        return (str(sockname[0]), int(sockname[1]))

    async def send(self, data: bytes) -> None:
        if self._closed or self._transport is None:
            raise ConnectionError("UDP endpoint is closed")
        if not isinstance(data, (bytes, bytearray)):
            raise TypeError("send() expects bytes-like data")
        remote = self._default_remote or self._last_sender
        if remote is None:
            # A listening server has no peer until the first datagram arrives;
            # there is nowhere to send yet, so drop instead of raising (which
            # would otherwise tear down the VSM loop before a client connects).
            logger.debug("dropping datagram: no peer address known yet")
            return
        self._transport.sendto(bytes(data), remote)

    async def recv(self) -> bytes:
        while True:
            item = await self._queue.get()
            if item is None:
                raise ConnectionError("UDP endpoint is closed")
            return item

    async def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        transport = self._transport
        if transport is not None:
            transport.close()
        self._queue.put_nowait(None)


async def open_udp_endpoint(
    host: str,
    port: int = 0,
    remote: Addr | None = None,
) -> UdpEndpoint:
    """Bind a UDP endpoint on ``host:port`` and optionally set a peer."""

    loop = asyncio.get_running_loop()
    _, protocol = await loop.create_datagram_endpoint(
        lambda: UdpEndpoint(default_remote=remote),
        local_addr=(host, port),
    )
    if not isinstance(protocol, UdpEndpoint):  # pragma: no cover - defensive
        raise RuntimeError("unexpected datagram protocol type")
    return protocol
````

## 39. `src/carrier_sim/vsm.py`

````python
"""Vehicle Specific Module: STANAG decoding, command dispatch and telemetry.

The VSM receives encoded mission commands, forwards them to a
:class:`~carrier_sim.bridge.Bridge` and periodically publishes vehicle-state
telemetry.  It is transport-agnostic; :meth:`VsmService.run` is the only part
that touches an :class:`~carrier_sim.transport.Endpoint`.
"""

from __future__ import annotations

import asyncio
import dataclasses
import logging
from collections.abc import Mapping

from .bridge import Bridge
from .config import SimConfig
from .messages import (
    CommandAck,
    CommandType,
    Event,
    MessageError,
    StateReport,
)
from .stanag.adapter import AdapterError, StanagAdapter
from .stanag.codec import ProtocolError, decode, encode
from .stanag.constants import (
    DEFAULT_CUCS_ID,
    DEFAULT_VEHICLE_ID,
    DEFAULT_VSM_ID,
    MessageId,
)
from .transport import Endpoint

logger = logging.getLogger(__name__)


class VsmService:
    """A single-vehicle VSM built on top of :class:`Bridge`."""

    def __init__(
        self,
        config: SimConfig = SimConfig(),
        vehicle_id: int = DEFAULT_VEHICLE_ID,
        cucs_id: int = DEFAULT_CUCS_ID,
        vsm_id: int = DEFAULT_VSM_ID,
    ) -> None:
        self.config = config
        self.vehicle_id = vehicle_id
        self.bridge = Bridge(config)
        self.adapter = StanagAdapter(
            cucs_id=cucs_id, vsm_id=vsm_id, vehicle_id=vehicle_id
        )

        self._sequence = 0
        self._last_command_sequence = -1
        self._next_telemetry = 0.0
        self._pending_events: list[Event] = []

    # -- helpers -----------------------------------------------------------
    def _next_sequence(self) -> int:
        self._sequence += 1
        return self._sequence

    def _reject(self, sequence: int, message: object, exc: Exception) -> list[bytes]:
        """Build a single ``accepted=False`` ack for a bad command."""

        name = None
        payload = getattr(message, "payload", None)
        if isinstance(payload, Mapping):
            name = payload.get("command")
        try:
            command_type = CommandType(name) if name is not None else None
        except ValueError:
            command_type = None
        if command_type is None:
            return []
        ack = CommandAck(
            sequence=sequence,
            command=command_type,
            accepted=False,
            reason=f"rejected: {exc}",
        )
        try:
            encoded = encode(self.adapter.make_ack(ack, self._next_sequence()))
        except (AdapterError, MessageError) as encode_exc:  # pragma: no cover
            logger.warning("could not encode rejection ack: %s", encode_exc)
            return []
        return [encoded]

    # -- command handling --------------------------------------------------
    def handle_datagram(self, data: bytes) -> list[bytes]:
        """Process one inbound datagram; return zero or more reply datagrams."""

        try:
            message = decode(data)
        except ProtocolError as exc:
            logger.debug("dropping undecodable datagram: %s", exc)
            return []

        if message.header.message_id != int(MessageId.MISSION_COMMAND):
            logger.debug(
                "ignoring unexpected message id %s", message.header.message_id
            )
            return []

        header = message.header
        if (
            header.cucs_id != self.adapter.cucs_id
            or header.vsm_id != self.adapter.vsm_id
            or header.vehicle_id != self.adapter.vehicle_id
        ):
            logger.debug("ignoring command addressed to another identity")
            return []

        sequence = header.sequence
        if sequence <= self._last_command_sequence:
            logger.debug(
                "dropping duplicate/out-of-order command sequence %s", sequence
            )
            return []
        self._last_command_sequence = sequence

        try:
            command = self.adapter.parse_command(message)
        except (AdapterError, MessageError) as exc:
            logger.debug("rejecting command: %s", exc)
            return self._reject(sequence, message, exc)

        ack = self.bridge.handle_command(command)
        return [encode(self.adapter.make_ack(ack, self._next_sequence()))]

    # -- telemetry ---------------------------------------------------------
    def advance(self, real_dt: float) -> list[bytes]:
        """Advance the bridge and return any due telemetry datagrams."""

        report = self.bridge.advance(real_dt)
        self._pending_events.extend(report.events)

        datagrams: list[bytes] = []
        first = True
        interval = self.config.telemetry_interval
        # A large time_scale can jump several telemetry periods at once; emit
        # one message per period to keep the schedule in sim time.
        while report.sim_time >= self._next_telemetry:
            if first:
                events = tuple(self._pending_events)
                self._pending_events.clear()
                first = False
            else:
                events = ()
            state = dataclasses.replace(report, events=events)
            datagrams.append(
                encode(self.adapter.make_state(state, self._next_sequence()))
            )
            self._next_telemetry += interval
        return datagrams

    # -- live loop ---------------------------------------------------------
    async def run(
        self,
        endpoint: Endpoint,
        duration_s: float | None = None,
        tick: float = 0.05,
    ) -> StateReport:
        """Pump inbound commands and publish telemetry until ``duration_s``."""

        async def pump() -> None:
            while True:
                try:
                    data = await endpoint.recv()
                except (ConnectionError, OSError):
                    return
                for reply in self.handle_datagram(data):
                    try:
                        await endpoint.send(reply)
                    except (ConnectionError, OSError):
                        return

        pump_task = asyncio.ensure_future(pump())
        endpoint_down = False
        try:
            while True:
                await asyncio.sleep(tick)
                for datagram in self.advance(tick):
                    try:
                        await endpoint.send(datagram)
                    except (ConnectionError, OSError):
                        logger.debug("endpoint closed while sending telemetry")
                        endpoint_down = True
                        break
                    # Let the receiver drain; a fast time_scale produces bursts.
                    await asyncio.sleep(0)
                if endpoint_down:
                    break
                if (
                    duration_s is not None
                    and self.bridge.state.sim_time >= duration_s
                ):
                    break
        finally:
            pump_task.cancel()
            try:
                await pump_task
            except (asyncio.CancelledError, ConnectionError):
                pass
            except Exception:  # pragma: no cover - defensive
                logger.debug("pump task ended with an error", exc_info=True)
        return self.bridge.state


__all__ = ["VsmService"]
````

## 40. `src/carrier_sim/web.py`

````python
"""Local real-time dashboard backend (stdlib HTTP + Server-Sent Events).

The server owns one simulation run at a time, drives a :class:`Bridge` on a
background thread and streams snapshots, events, acks and STANAG-style
protocol frames to browser clients.  It performs no network I/O beyond the
loopback HTTP server and adds no third-party dependencies.

This is a demo/visualisation surface for a simplified research model, not an
operational or certified system.
"""

from __future__ import annotations

import dataclasses
import json
import logging
import queue
import sys
import threading
import math
import time
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlsplit

from .bridge import Bridge
from .config import SimConfig
from .demo import classify_outcome, run_demo
from .messages import (
    Command,
    CommandAck,
    Event,
    EventType,
    Mode,
    StateReport,
    ack_to_dict,
    event_to_dict,
    state_to_dict,
)
from .ops import OpsStore, simulate_catapult
from .ops_demos import DEMO_SCRIPTS, ScriptedDemoGenerator, demo_list
from .scenario import Scenario, ScenarioError, load_scenario
from .stanag.adapter import StanagAdapter

logger = logging.getLogger(__name__)

_PACKAGE_DIR = Path(__file__).resolve().parent
_WEBUI_DIR = _PACKAGE_DIR / "webui"
_OPSUI_DIR = _PACKAGE_DIR / "opsui"
_SCENARIO_DIR = _PACKAGE_DIR.parents[1] / "scenarios"
_DEFAULT_OPS_DB = _PACKAGE_DIR.parents[1] / "data" / "ops.db"

_ASSETS: dict[str, tuple[str, str]] = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/index.html": ("index.html", "text/html; charset=utf-8"),
    "/style.css": ("style.css", "text/css; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
}

_OPS_ASSETS: dict[str, tuple[str, str]] = {
    "/ops": ("index.html", "text/html; charset=utf-8"),
    "/ops/": ("index.html", "text/html; charset=utf-8"),
    "/ops/index.html": ("index.html", "text/html; charset=utf-8"),
    "/ops/console.css": ("console.css", "text/css; charset=utf-8"),
    "/ops/console.js": ("console.js", "text/javascript; charset=utf-8"),
}

_MAX_BODY_BYTES = 8192
_MIN_TIME_SCALE = 1.0
_MAX_TIME_SCALE = 100.0
_SSE_PING_S = 15.0
_MAX_DONE_EVENTS = 200
_WALL_TICK_S = 0.05


class WebError(ValueError):
    """Invalid dashboard request."""


@dataclasses.dataclass(frozen=True)
class _ScenarioInfo:
    name: str
    description: str
    initial: str
    duration_s: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "initial": self.initial,
            "duration_s": self.duration_s,
        }


class _SseClient:
    """One browser connection; bounded queue so a slow tab cannot grow memory."""

    def __init__(self) -> None:
        self.queue: queue.Queue[dict[str, Any] | None] = queue.Queue(maxsize=256)

    def put(self, frame: dict[str, Any] | None) -> None:
        try:
            self.queue.put_nowait(frame)
        except queue.Full:
            try:
                self.queue.get_nowait()
            except queue.Empty:
                pass
            try:
                self.queue.put_nowait(frame)
            except queue.Full:  # pragma: no cover - extreme scheduling
                pass


def discover_scenarios(scenario_dir: Path | None = None) -> dict[str, Scenario]:
    """Load every built-in scenario file, keyed by its declared name."""

    directory = Path(scenario_dir) if scenario_dir is not None else _SCENARIO_DIR
    scenarios: dict[str, Scenario] = {}
    if not directory.is_dir():
        return scenarios
    for path in sorted(directory.glob("*.json")):
        try:
            scenario = load_scenario(str(path))
        except ScenarioError as exc:
            logger.warning("skipping invalid scenario %s: %s", path, exc)
            continue
        scenarios[scenario.name] = scenario
    return scenarios


class DashboardApp:
    """Simulation runner + SSE hub shared by all HTTP handlers."""

    def __init__(
        self,
        scenario_name: str = "case1_pattern",
        time_scale: float = 20.0,
        scenario_dir: Path | None = None,
        webui_dir: Path | None = None,
        opsui_dir: Path | None = None,
        ops_db_path: str | Path | None = None,
    ) -> None:
        self.scenarios = discover_scenarios(scenario_dir)
        if not self.scenarios:
            raise WebError("no scenarios found")
        if scenario_name not in self.scenarios:
            raise WebError(f"unknown scenario {scenario_name!r}")
        self._validate_time_scale(time_scale)

        self.webui_dir = Path(webui_dir) if webui_dir is not None else _WEBUI_DIR
        self.opsui_dir = Path(opsui_dir) if opsui_dir is not None else _OPSUI_DIR
        self.ops_db_path = str(ops_db_path) if ops_db_path is not None else str(_DEFAULT_OPS_DB)
        self._lock = threading.RLock()
        self._clients: set[_SseClient] = set()
        self._adapter = StanagAdapter()

        self._ops_store: OpsStore | None = None
        self._ops_lock = threading.Lock()
        self._fake_lock = threading.RLock()
        self._fake: ScriptedDemoGenerator | None = None
        self._ops_clients: set[_SseClient] = set()

        self._scenario_name = scenario_name
        self._time_scale = float(time_scale)
        self._status = "idle"
        self._outcome: str | None = None
        self._latest: dict[str, Any] | None = None
        self._phase: str | None = None
        self._seq = 0

        self._thread: threading.Thread | None = None
        self._stop = threading.Event()
        self._resume = threading.Event()
        self._resume.set()
        self._shutdown = threading.Event()

    # -- public state --------------------------------------------------------
    def scenario_infos(self) -> list[dict[str, Any]]:
        return [
            _ScenarioInfo(s.name, s.description, s.initial, s.duration_s).to_dict()
            for s in sorted(self.scenarios.values(), key=lambda s: s.name)
        ]

    def run_info(self) -> dict[str, Any]:
        with self._lock:
            sim_time = 0.0
            if self._latest is not None:
                sim_time = float(self._latest["state"]["sim_time"])
            return {
                "scenario": self._scenario_name,
                "time_scale": self._time_scale,
                "status": self._status,
                "outcome": self._outcome,
                "sim_time": sim_time,
            }

    def meta_frame(self) -> dict[str, Any]:
        return {
            "type": "meta",
            "run": self.run_info(),
            "scenarios": self.scenario_infos(),
        }

    def latest_frame(self) -> dict[str, Any]:
        with self._lock:
            return self._latest if self._latest is not None else {"type": "idle"}

    # -- operations data ----------------------------------------------------
    def ops(self) -> OpsStore:
        """Lazily open the SQLite event store (keeps old tests file-free)."""
        with self._ops_lock:
            if self._ops_store is None:
                store = OpsStore(self.ops_db_path)
                store.subscribe(self._on_ops_event)
                self._ops_store = store
            return self._ops_store

    def ops_meta_frame(self) -> dict[str, Any]:
        store = self.ops()
        return {
            "type": "ops_meta",
            "summary": store.summary(),
            "pipeline": store.pipeline_health(),
            "fake": self.fake_status(),
        }

    def fake_status(self) -> dict[str, Any]:
        with self._fake_lock:
            fake = self._fake
            return {
                "running": bool(fake and fake.running),
                "rate": round(fake.rate, 2) if fake else 0.0,
                "demo": getattr(fake, "demo", None) if fake else None,
                "read_only": bool(getattr(fake, "read_only", True)) if fake else False,
            }

    def ops_demos(self) -> dict[str, Any]:
        active = getattr(self._fake, "demo", None) if self._fake else None
        return {"demos": demo_list(), "active": active}

    def start_fake(self, rate: float = 2.0, seed: int = 7,
                   demo: str = "recovery_cycle") -> dict[str, Any]:
        if isinstance(rate, bool) or not isinstance(rate, (int, float)):
            raise WebError("rate must be a number")
        if not math.isfinite(float(rate)):
            raise WebError("rate must be finite")
        rate = max(0.1, min(20.0, float(rate)))
        if isinstance(seed, bool):
            raise WebError("seed must be an integer")
        if isinstance(seed, float) and not math.isfinite(seed):
            raise WebError("seed must be an integer")
        try:
            seed_int = int(seed)
        except (TypeError, ValueError, OverflowError) as exc:
            raise WebError("seed must be an integer") from exc
        demo = str(demo or "recovery_cycle")
        if demo not in DEMO_SCRIPTS:
            raise WebError(f"unknown demo {demo!r}")
        with self._fake_lock:
            self.stop_fake()
            # Fixed scripted demos: no random event selection. The old random
            # FakeEventGenerator remains in ops.py for legacy tests only.
            fake = ScriptedDemoGenerator(self.ops(), demo=demo, rate=rate)
            self._fake = fake
            fake.start()
            return self.fake_status()

    def stop_fake(self) -> dict[str, Any]:
        with self._fake_lock:
            fake = self._fake
            if fake is not None:
                fake.stop()
                self._fake = None
            return self.fake_status()

    def ingest_ops_event(self, raw: dict[str, Any]) -> dict[str, Any]:
        return self.ops().ingest(raw)

    def ops_entities(self) -> dict[str, Any]:
        fake = self._fake
        if fake is not None and fake.running:
            director = fake.director()
            return {
                "running": True,
                "ops_mode": "auto" if director.auto_ops else "manual",
                "demo": getattr(fake, "demo", None),
                "read_only": bool(getattr(director, "supports_commands", True)) is False,
                "entities": fake.snapshot_entities(),
            }
        store = self.ops()
        latest = store.latest_aircraft_states()
        entities: list[dict[str, Any]] = []
        for ac in store.aircraft():
            state = dict(latest.get(ac["aircraft_id"], {}))
            entities.append({
                "aircraft_id": ac["aircraft_id"],
                "callsign": state.get("callsign") or "—",
                "type": ac.get("type"),
                "squadron": ac.get("squadron"),
                "mission_id": ac.get("next_mission") or "—",
                "mission_type": state.get("mission_type"),
                "phase": state.get("phase") or "DECK",
                "action": state.get("action") or "",
                "status": ac.get("status"),
                "retries": 0,
                "due_in": 0.0,
                "state": state,
            })
        return {"running": False, "ops_mode": "auto", "entities": entities}

    def ops_command(
        self, aircraft_id: str, action: str, reason: str = "CONTROL"
    ) -> dict[str, Any]:
        if action not in {"auto", "manual"} and (
            not isinstance(aircraft_id, str) or not aircraft_id
        ):
            raise WebError("aircraft_id is required")
        fake = self._fake
        if fake is None or not fake.running:
            raise WebError("fake feed is not running")
        director = fake.director()
        if not getattr(director, "supports_commands", True):
            raise WebError("scripted demo is read-only; restart a demo to change scenario")
        if action in {"auto", "manual"}:
            enabled = director.set_auto_ops(action == "auto")
            return {"ops_mode": "auto" if enabled else "manual"}
        if action == "waveoff":
            event = director.force_waveoff(aircraft_id, reason)
        elif action == "clear":
            event = director.force_clearance(aircraft_id)
        elif action == "to_deck":
            event = director.force_to_deck(aircraft_id, reason)
        elif action == "to_hangar":
            event = director.force_to_hangar(aircraft_id, reason)
        elif action == "launch":
            if not director.force_launch(aircraft_id):
                raise WebError("aircraft is not ready on deck")
            return {"queued": True, "aircraft_id": aircraft_id}
        else:
            raise WebError(
                "action must be auto|manual|waveoff|clear|to_deck|to_hangar|launch"
            )
        if event is None:
            raise WebError("aircraft is not in a valid phase for this command")
        return {"event": self.ops().ingest(event)}

    def _on_ops_event(self, event: dict[str, Any]) -> None:
        frame = {"type": "ops_event", "event": event}
        with self._lock:
            clients = list(self._ops_clients)
        for client in clients:
            client.put(frame)

    def add_ops_client(self) -> _SseClient:
        client = _SseClient()
        with self._lock:
            self._ops_clients.add(client)
        return client

    def remove_ops_client(self, client: _SseClient) -> None:
        with self._lock:
            self._ops_clients.discard(client)

    def replay(self, scenario_name: str, upto: float | None = None) -> dict[str, Any]:
        """Deterministically replay a scenario and return its full history.

        Used by the ``?static=1`` dashboard mode (offline capture / screenshots)
        and handy for debugging a run without a live connection.
        """

        if scenario_name not in self.scenarios:
            raise WebError(f"unknown scenario {scenario_name!r}")
        if upto is not None and (
            isinstance(upto, bool) or not isinstance(upto, (int, float)) or upto <= 0
        ):
            raise WebError("upto must be a positive number of simulated seconds")

        scenario = self.scenarios[scenario_name]
        result = run_demo(
            dataclasses.replace(SimConfig(), time_scale=1.0), scenario
        )
        selected = [
            report
            for report in result.reports
            if upto is None or report.sim_time <= float(upto)
        ]
        if not selected:
            raise WebError("upto is before the simulation starts")

        reports = [
            {
                "state": self._state_payload(report),
                "events": [event_to_dict(event) for event in report.events],
            }
            for report in selected
        ]
        truncated = selected[-1].sim_time < result.final_state.sim_time - 1e-9
        acks = result.acks
        if upto is not None:
            cutoff = selected[-1].sim_time
            acks = [
                ack
                for ack in acks
                if 1 <= ack.sequence <= len(scenario.steps)
                and scenario.steps[ack.sequence - 1].at <= cutoff
            ]
        return {
            "type": "replay",
            "scenario": _ScenarioInfo(
                scenario.name,
                scenario.description,
                scenario.initial,
                scenario.duration_s,
            ).to_dict(),
            "scenarios": self.scenario_infos(),
            "outcome": None if truncated else result.outcome,
            "reports": reports,
            "acks": [{"ack": ack_to_dict(ack)} for ack in acks],
        }

    def is_shutdown(self) -> bool:
        return self._shutdown.is_set()

    # -- lifecycle -----------------------------------------------------------
    def start(self, scenario_name: str | None = None, time_scale: float | None = None) -> None:
        name = scenario_name if scenario_name is not None else self._scenario_name
        scale = time_scale if time_scale is not None else self._time_scale
        if name not in self.scenarios:
            raise WebError(f"unknown scenario {name!r}")
        self._validate_time_scale(scale)

        self._stop_current()
        scenario = self.scenarios[name]
        config = dataclasses.replace(SimConfig(), time_scale=float(scale))

        self._stop = threading.Event()
        self._resume = threading.Event()
        self._resume.set()
        with self._lock:
            self._scenario_name = name
            self._time_scale = float(scale)
            self._status = "running"
            self._outcome = None
            self._latest = None
            self._phase = None
            self._seq = 0
        self._broadcast(self.meta_frame())

        self._thread = threading.Thread(
            target=self._run_loop,
            args=(scenario, config, self._stop, self._resume),
            name=f"carrier-sim-{name}",
            daemon=True,
        )
        self._thread.start()

    def pause(self) -> None:
        with self._lock:
            if self._status != "running":
                return
            self._resume.clear()
            self._status = "paused"
        self._broadcast(self.meta_frame())

    def resume(self) -> None:
        with self._lock:
            if self._status != "paused":
                return
            self._status = "running"
        self._resume.set()
        self._broadcast(self.meta_frame())

    def stop(self) -> None:
        self._stop.set()
        self._resume.set()
        thread = self._thread
        if thread is not None and thread is not threading.current_thread():
            thread.join(timeout=3.0)
        with self._lock:
            if self._status in ("running", "paused"):
                self._status = "idle"
        self._broadcast(self.meta_frame())

    def restart(self) -> None:
        self.start(self._scenario_name, self._time_scale)

    def shutdown(self) -> None:
        self._shutdown.set()
        self.stop()
        self.stop_fake()
        with self._lock:
            clients = list(self._clients)
            ops_clients = list(self._ops_clients)
        for client in clients + ops_clients:
            client.put(None)
        with self._ops_lock:
            if self._ops_store is not None:
                self._ops_store.close()
                self._ops_store = None

    def _stop_current(self) -> None:
        self.stop()

    def _validate_time_scale(self, value: float) -> None:
        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not (_MIN_TIME_SCALE <= float(value) <= _MAX_TIME_SCALE)
        ):
            raise WebError(
                f"time_scale must be a number in [{_MIN_TIME_SCALE}, {_MAX_TIME_SCALE}]"
            )

    # -- SSE clients ---------------------------------------------------------
    def add_client(self) -> _SseClient:
        client = _SseClient()
        with self._lock:
            self._clients.add(client)
        return client

    def remove_client(self, client: _SseClient) -> None:
        with self._lock:
            self._clients.discard(client)

    def _broadcast(self, frame: dict[str, Any]) -> None:
        with self._lock:
            clients = list(self._clients)
        for client in clients:
            client.put(frame)

    # -- run loop ------------------------------------------------------------
    def _next_seq(self) -> int:
        with self._lock:
            self._seq += 1
            return self._seq

    def _run_loop(
        self,
        scenario: Scenario,
        config: SimConfig,
        stop: threading.Event,
        resume: threading.Event,
    ) -> None:
        try:
            bridge = Bridge(config)
            state = bridge.reset(scenario.initial)
            events: list[Event] = list(state.events)
            for event in state.events:
                self._emit_event(event)
            self._emit_snapshot(state)
            step_index = self._dispatch_due(0, bridge, scenario, state.sim_time)

            tick = min(_WALL_TICK_S, config.telemetry_interval / config.time_scale)
            next_telemetry = state.sim_time + config.telemetry_interval

            while (
                not stop.is_set()
                and state.sim_time < scenario.duration_s
                and state.mode is not Mode.CRASH
            ):
                if not resume.is_set():
                    # Paused: do not advance, just park until resumed or stopped.
                    resume.wait(timeout=0.1)
                    continue
                # Pace the run to wall-clock time.  Event.wait() returns
                # immediately while the event is set, so it cannot double as
                # the tick sleep.
                if stop.wait(timeout=tick):
                    break
                state = bridge.advance(tick)
                events.extend(state.events)
                for event in state.events:
                    self._emit_event(event)
                if state.mode is not Mode.CRASH:
                    step_index = self._dispatch_due(
                        step_index, bridge, scenario, state.sim_time
                    )
                if state.sim_time >= next_telemetry:
                    self._emit_snapshot(state)
                    while next_telemetry <= state.sim_time:
                        next_telemetry += config.telemetry_interval

            if stop.is_set():
                with self._lock:
                    self._status = "idle"
                    self._outcome = None
                self._broadcast(self.meta_frame())
                return

            tail = bridge.flush()
            if tail.events:
                events.extend(tail.events)
                for event in tail.events:
                    self._emit_event(event)
            state = dataclasses.replace(tail, events=())

            outcome = classify_outcome(events)
            self._emit_snapshot(state)
            with self._lock:
                self._status = "done"
                self._outcome = outcome
            self._broadcast(
                {
                    "type": "done",
                    "outcome": outcome,
                    "state": self._state_payload(state),
                    "events": [
                        event_to_dict(event)
                        for event in events[-_MAX_DONE_EVENTS:]
                    ],
                }
            )
            self._broadcast(self.meta_frame())
        except Exception as exc:  # pragma: no cover - defensive boundary
            logger.exception("dashboard run failed")
            with self._lock:
                self._status = "error"
                self._outcome = "ERROR"
            self._broadcast(
                {"type": "done", "outcome": "ERROR", "error": str(exc)}
            )
            self._broadcast(self.meta_frame())

    def _dispatch_due(
        self,
        step_index: int,
        bridge: Bridge,
        scenario: Scenario,
        sim_time: float,
    ) -> int:
        while step_index < len(scenario.steps):
            step = scenario.steps[step_index]
            if step.at > sim_time:
                break
            command = Command(
                type=step.command,
                params=dict(step.params),
                sequence=step_index + 1,
                issued_at=time.time(),
            )
            ack = bridge.handle_command(command)
            self._emit_ack(ack, command, sim_time)
            step_index += 1
        return step_index

    # -- frames --------------------------------------------------------------
    def _state_payload(self, state: StateReport) -> dict[str, Any]:
        payload = state_to_dict(dataclasses.replace(state, events=()))
        return payload

    def _emit_snapshot(self, state: StateReport) -> None:
        frame = {
            "type": "snapshot",
            "seq": self._next_seq(),
            "state": self._state_payload(state),
            "phase": self._phase,
        }
        with self._lock:
            self._latest = frame
        self._broadcast(frame)

        try:
            message = self._adapter.make_state(
                dataclasses.replace(state, events=()),
                sequence=frame["seq"],
                timestamp=time.time(),
            )
        except Exception:  # pragma: no cover - adapter is validated elsewhere
            return
        self._broadcast(
            {
                "type": "protocol",
                "direction": "vsm->cucs",
                "message_id": message.header.message_id,
                "sequence": message.header.sequence,
                "payload": dict(message.payload),
            }
        )

    def _emit_event(self, event: Event) -> None:
        frame: dict[str, Any] = {
            "type": "event",
            "seq": self._next_seq(),
            "event": event_to_dict(event),
        }
        if event.type is EventType.PATTERN_PHASE:
            self._phase = event.detail
            frame["phase"] = self._phase
        self._broadcast(frame)

    def _emit_ack(
        self, ack: CommandAck, command: Command, sim_time: float
    ) -> None:
        seq = self._next_seq()
        self._broadcast(
            {
                "type": "ack",
                "seq": seq,
                "sim_time": sim_time,
                "ack": ack_to_dict(ack),
            }
        )
        try:
            command_message = self._adapter.make_command(
                command,
                sequence=command.sequence,
                timestamp=time.time(),
            )
            ack_message = self._adapter.make_ack(
                ack, sequence=seq, timestamp=time.time()
            )
        except Exception:  # pragma: no cover - validated adapter
            return
        self._broadcast(
            {
                "type": "protocol",
                "direction": "cucs->vsm",
                "message_id": command_message.header.message_id,
                "sequence": command_message.header.sequence,
                "payload": dict(command_message.payload),
            }
        )
        self._broadcast(
            {
                "type": "protocol",
                "direction": "vsm->cucs",
                "message_id": ack_message.header.message_id,
                "sequence": ack_message.header.sequence,
                "payload": dict(ack_message.payload),
            }
        )


class _DashboardHandler(BaseHTTPRequestHandler):
    """HTTP + SSE handler; subclasses carry an ``app`` attribute."""

    app: DashboardApp
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt: str, *args: Any) -> None:  # noqa: A003
        logger.debug("dashboard http: " + fmt, *args)

    # -- helpers -------------------------------------------------------------
    def _send_bytes(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _send_json(self, status: int, payload: dict[str, Any]) -> None:
        body = json.dumps(payload, separators=(",", ":"), ensure_ascii=False)
        self._send_bytes(status, body.encode("utf-8"), "application/json; charset=utf-8")

    def _read_json(self) -> dict[str, Any] | None:
        try:
            length = int(self.headers.get("Content-Length", "0") or 0)
        except ValueError:
            self._send_json(400, {"ok": False, "error": "invalid content length"})
            return None
        if length < 0:
            self._send_json(400, {"ok": False, "error": "invalid content length"})
            return None
        if length > _MAX_BODY_BYTES:
            self._send_json(413, {"ok": False, "error": "request body too large"})
            return None
        raw = self.rfile.read(length) if length else b"{}"
        try:
            payload = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            self._send_json(400, {"ok": False, "error": "invalid JSON body"})
            return None
        if not isinstance(payload, dict):
            self._send_json(400, {"ok": False, "error": "body must be a JSON object"})
            return None
        return payload

    # -- routes --------------------------------------------------------------
    def do_GET(self) -> None:  # noqa: N802
        path = urlsplit(self.path).path
        if path == "/events":
            self._serve_sse()
            return
        if path in _ASSETS:
            self._serve_asset(path)
            return
        if path in _OPS_ASSETS:
            self._serve_ops_asset(path)
            return
        if path == "/api/ops/stream":
            self._serve_ops_sse()
            return
        if path == "/api/ops/demos":
            self._send_json(200, {"ok": True, **self.app.ops_demos()})
            return
        if path == "/api/ops/summary":
            self._send_json(200, self.app.ops().summary())
            return
        if path == "/api/ops/entities":
            self._send_json(200, {"ok": True, **self.app.ops_entities()})
            return
        if path == "/api/ops/events":
            query = parse_qs(urlsplit(self.path).query)
            try:
                limit = int((query.get("limit") or ["50"])[0])
            except ValueError:
                limit = 50
            events = self.app.ops().events(
                limit=limit,
                type_=(query.get("type") or [None])[0],
                source=(query.get("source") or [None])[0],
                key_only=(query.get("key_only") or ["0"])[0] in {"1", "true", "yes"},
            )
            self._send_json(200, {"ok": True, "events": events})
            return
        if path == "/api/ops/aircraft":
            self._send_json(200, {"ok": True, "aircraft": self.app.ops().aircraft()})
            return
        if path == "/api/ops/pilots":
            self._send_json(200, {"ok": True, "pilots": self.app.ops().pilots()})
            return
        if path == "/api/ops/missions":
            self._send_json(200, {"ok": True, "missions": self.app.ops().missions()})
            return
        if path == "/api/ops/catapult":
            query = parse_qs(urlsplit(self.path).query)
            try:
                limit = int((query.get("limit") or ["20"])[0])
            except ValueError:
                limit = 20
            self._send_json(
                200, {"ok": True, "runs": self.app.ops().catapult_runs(limit)}
            )
            return
        if path == "/api/ops/pipeline":
            self._send_json(200, {"ok": True, **self.app.ops().pipeline_health()})
            return
        if path == "/api/meta":
            self._send_json(200, self.app.meta_frame())
            return
        if path == "/api/latest":
            self._send_json(200, self.app.latest_frame())
            return
        if path == "/api/replay":
            query = parse_qs(urlsplit(self.path).query)
            name = (query.get("scenario") or [self.app.run_info()["scenario"]])[0]
            raw_upto = (query.get("upto") or [None])[0]
            upto: float | None = None
            if raw_upto is not None:
                try:
                    upto = float(raw_upto)
                except ValueError:
                    self._send_json(400, {"ok": False, "error": "upto must be a number"})
                    return
            try:
                self._send_json(200, self.app.replay(name, upto))
            except WebError as exc:
                self._send_json(400, {"ok": False, "error": str(exc)})
            return
        if path == "/favicon.ico":
            self.send_response(HTTPStatus.NO_CONTENT)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        self._send_json(404, {"ok": False, "error": "not found"})

    def do_POST(self) -> None:  # noqa: N802
        path = urlsplit(self.path).path
        allowed = {
            "/api/run",
            "/api/control",
            "/api/ops/ingest",
            "/api/ops/fake",
            "/api/ops/catapult/simulate",
            "/api/ops/command",
        }
        if path not in allowed:
            self._send_json(404, {"ok": False, "error": "not found"})
            return
        payload = self._read_json()
        if payload is None:
            return

        if path == "/api/ops/ingest":
            try:
                event = self.app.ingest_ops_event(payload)
            except ValueError as exc:
                self._send_json(400, {"ok": False, "error": str(exc)})
                return
            self._send_json(HTTPStatus.ACCEPTED, {"ok": True, "event": event})
            return

        if path == "/api/ops/command":
            try:
                result = self.app.ops_command(
                    str(payload.get("aircraft_id") or ""),
                    str(payload.get("action") or ""),
                    str(payload.get("reason") or "CONTROL"),
                )
            except (WebError, ValueError) as exc:
                self._send_json(400, {"ok": False, "error": str(exc)})
                return
            self._send_json(200, {"ok": True, **result})
            return

        if path == "/api/ops/fake":
            action = payload.get("action", "start")
            try:
                if action == "start":
                    status = self.app.start_fake(
                        rate=payload.get("rate", 2.0),
                        seed=payload.get("seed", 7),
                        demo=payload.get("demo", "recovery_cycle"),
                    )
                elif action == "stop":
                    status = self.app.stop_fake()
                else:
                    raise WebError("action must be start|stop")
            except (WebError, TypeError, ValueError) as exc:
                self._send_json(400, {"ok": False, "error": str(exc)})
                return
            self._send_json(200, {"ok": True, "fake": status})
            return

        if path == "/api/ops/catapult/simulate":
            try:
                result = simulate_catapult(
                    str(payload.get("mode", "steam")),
                    payload.get("weight_lb", 46000),
                    payload.get("wod_kt", 25),
                    pressure_psi=payload.get("pressure_psi", 3800),
                    energy_mj=payload.get("energy_mj", 80),
                    stroke_m=payload.get("stroke_m", 95),
                )
            except (TypeError, ValueError) as exc:
                self._send_json(400, {"ok": False, "error": str(exc)})
                return
            self._send_json(200, {"ok": True, "result": result})
            return

        if path == "/api/run":
            name = payload.get("scenario")
            scale = payload.get("time_scale", self.app.run_info()["time_scale"])
            if not isinstance(name, str):
                self._send_json(400, {"ok": False, "error": "scenario must be a string"})
                return
            try:
                self.app.start(name, scale)  # type: ignore[arg-type]
            except WebError as exc:
                self._send_json(400, {"ok": False, "error": str(exc)})
                return
            self._send_json(HTTPStatus.ACCEPTED, {"ok": True})
            return

        action = payload.get("action")
        try:
            if action == "pause":
                self.app.pause()
            elif action == "resume":
                self.app.resume()
            elif action == "stop":
                self.app.stop()
            elif action == "restart":
                self.app.restart()
            else:
                raise WebError("action must be pause|resume|stop|restart")
        except WebError as exc:
            self._send_json(400, {"ok": False, "error": str(exc)})
            return
        self._send_json(200, {"ok": True, "status": self.app.run_info()["status"]})

    # -- assets / SSE --------------------------------------------------------
    def _serve_asset(self, path: str) -> None:
        filename, content_type = _ASSETS[path]
        target = (self.app.webui_dir / filename).resolve()
        try:
            target.relative_to(self.app.webui_dir.resolve())
        except ValueError:  # pragma: no cover - fixed asset table
            self._send_json(404, {"ok": False, "error": "not found"})
            return
        try:
            body = target.read_bytes()
        except OSError:
            self._send_json(404, {"ok": False, "error": "asset missing"})
            return
        self._send_bytes(200, body, content_type)

    def _serve_ops_asset(self, path: str) -> None:
        filename, content_type = _OPS_ASSETS[path]
        target = (self.app.opsui_dir / filename).resolve()
        try:
            target.relative_to(self.app.opsui_dir.resolve())
        except ValueError:  # pragma: no cover - fixed asset table
            self._send_json(404, {"ok": False, "error": "not found"})
            return
        try:
            body = target.read_bytes()
        except OSError:
            self._send_json(404, {"ok": False, "error": "asset missing"})
            return
        self._send_bytes(200, body, content_type)

    def _serve_ops_sse(self) -> None:
        client = self.app.add_ops_client()
        try:
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream; charset=utf-8")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Connection", "keep-alive")
            self.send_header("X-Accel-Buffering", "no")
            self.end_headers()
            self._write_sse(self.app.ops_meta_frame())
            while not self.app.is_shutdown():
                try:
                    frame = client.queue.get(timeout=_SSE_PING_S)
                except queue.Empty:
                    self.wfile.write(b": ping\n\n")
                    self.wfile.flush()
                    continue
                if frame is None:
                    break
                self._write_sse(frame)
        except (BrokenPipeError, ConnectionResetError, TimeoutError, OSError):
            pass
        finally:
            self.app.remove_ops_client(client)
            self.close_connection = True

    def _serve_sse(self) -> None:
        client = self.app.add_client()
        try:
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream; charset=utf-8")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Connection", "keep-alive")
            self.send_header("X-Accel-Buffering", "no")
            self.end_headers()
            self._write_sse(self.app.meta_frame())
            while not self.app.is_shutdown():
                try:
                    frame = client.queue.get(timeout=_SSE_PING_S)
                except queue.Empty:
                    self.wfile.write(b": ping\n\n")
                    self.wfile.flush()
                    continue
                if frame is None:
                    break
                self._write_sse(frame)
        except (BrokenPipeError, ConnectionResetError, TimeoutError, OSError):
            pass
        finally:
            self.app.remove_client(client)
            self.close_connection = True

    def _write_sse(self, frame: dict[str, Any]) -> None:
        data = json.dumps(frame, separators=(",", ":"), ensure_ascii=False)
        self.wfile.write(("data: " + data + "\n\n").encode("utf-8"))
        self.wfile.flush()


class DashboardHTTPServer(ThreadingHTTPServer):
    """Threaded server that tolerates clients dropping SSE/keep-alive sockets."""

    daemon_threads = True
    allow_reuse_address = True

    def handle_error(self, request: Any, client_address: Any) -> None:
        exc = sys.exc_info()[1]
        if isinstance(exc, (ConnectionError, TimeoutError)):
            logger.debug("client disconnected: %s", exc)
            return
        super().handle_error(request, client_address)


def create_server(
    host: str = "127.0.0.1",
    port: int = 8080,
    scenario: str = "case1_pattern",
    time_scale: float = 20.0,
    scenario_dir: Path | None = None,
    webui_dir: Path | None = None,
    opsui_dir: Path | None = None,
    ops_db_path: str | Path | None = None,
) -> tuple[DashboardHTTPServer, DashboardApp]:
    """Create (but do not serve) the dashboard HTTP server."""

    app = DashboardApp(
        scenario_name=scenario,
        time_scale=time_scale,
        scenario_dir=scenario_dir,
        webui_dir=webui_dir,
        opsui_dir=opsui_dir,
        ops_db_path=ops_db_path,
    )
    handler = type("DashboardHandler", (_DashboardHandler,), {"app": app})
    httpd = DashboardHTTPServer((host, port), handler)
    return httpd, app


def serve(
    host: str = "127.0.0.1",
    port: int = 8080,
    scenario: str = "case1_pattern",
    time_scale: float = 20.0,
    ops_db_path: str | Path | None = None,
) -> None:
    """Serve the dashboard until interrupted; starts ``scenario`` immediately."""

    httpd, app = create_server(host, port, scenario, time_scale, ops_db_path=ops_db_path)
    host, port = httpd.server_address[:2]
    print(f"dashboard: http://{host}:{port}", flush=True)
    try:
        app.start()
        httpd.serve_forever(poll_interval=0.2)
    except KeyboardInterrupt:
        print("dashboard: stopping", flush=True)
    finally:
        app.shutdown()
        httpd.server_close()


__all__ = [
    "DashboardApp",
    "WebError",
    "create_server",
    "discover_scenarios",
    "serve",
]
````

## 41. `src/carrier_sim/webui/app.js`

````javascript
/* Carrier Recovery dashboard — vanilla JS, no dependencies.
   Visual language: Apple light dashboard + black immersive stage; Liquid Glass
   only on navigation/controls/HUD. Charts follow the validated dataviz palette. */
(() => {
  "use strict";

  const NS = 1852;
  const DECK_ALT = 20;
  const AIM_X = 30;
  const GLIDE_DEG = 3.5;
  const FT_PER_M = 3.28084;
  const KT_PER_MPS = 1.94384;
  const FPM_PER_MPS = 196.85;
  const MAX_HISTORY = 3000;
  const MAX_EVENTS = 200;
  const MAX_PROTOCOL = 200;
  const PARAMS = new URLSearchParams(window.location.search);
  const STATIC_MODE = PARAMS.get("static") === "1";
  const DEBUG = PARAMS.get("debug") === "1";

  const $ = (id) => document.getElementById(id);
  const els = {
    scenario: $("scenario"),
    speed: $("speed"),
    run: $("run"),
    pause: $("pause"),
    statusDot: $("status-dot"),
    statusText: $("status-text"),
    stageTitle: $("stage-title"),
    stageDesc: $("stage-desc"),
    topdown: $("topdown"),
    tooltip: $("stage-tooltip"),
    hudAlt: $("hud-alt"),
    hudGs: $("hud-gs"),
    hudSink: $("hud-sink"),
    hudClr: $("hud-clr"),
    hudClearance: $("hud-clearance"),
    phaseLabel: $("phase-label"),
    simClock: $("sim-clock"),
    outcomePill: $("outcome-pill"),
    statAlt: $("stat-alt"),
    statAltNote: $("stat-alt-note"),
    statSpeed: $("stat-speed"),
    statSpeedNote: $("stat-speed-note"),
    statSink: $("stat-sink"),
    statSinkNote: $("stat-sink-note"),
    statClearanceCard: $("stat-clearance-card"),
    statClrIcon: $("stat-clr-icon"),
    statClr: $("stat-clr"),
    statDeck: $("stat-deck"),
    statMode: $("stat-mode"),
    events: $("events"),
    eventCount: $("event-count"),
    protocol: $("protocol"),
    profile: $("profile"),
    sink: $("sink"),
  };

  const state = {
    scenarios: [],
    run: { scenario: null, time_scale: 20, status: "idle", outcome: null, sim_time: 0 },
    current: null,
    history: [],
    bounds: null,
    phase: null,
    outcome: null,
    speed: 20,
    status: "idle",
    topMap: null,
    profileMap: null,
    sinkMap: null,
    chartTip: null,
  };

  const T = {};
  function readTokens() {
    const cs = getComputedStyle(document.documentElement);
    const get = (name) => cs.getPropertyValue(name).trim();
    T.grid = get("--chart-grid");
    T.axis = get("--chart-axis");
    T.muted = get("--chart-muted");
    T.series = get("--series-1");
    T.series2 = get("--series-2");
    T.good = get("--good");
    T.warning = get("--warning");
    T.critical = get("--critical");
    T.stageSeries = get("--stage-series-1");
    T.stageGrid = get("--stage-grid");
    T.stageMuted = get("--stage-muted");
    T.ink = get("--ink");
    T.ink3 = get("--ink-3");
  }

  // ------------------------------------------------------------------ utils

  const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
  const rad = (deg) => (deg * Math.PI) / 180;

  function fmtInt(value) {
    return Number.isFinite(value) ? Math.round(value).toLocaleString("en-US") : "—";
  }
  function fmt1(value) {
    return Number.isFinite(value) ? value.toFixed(1) : "—";
  }
  function clock(t) {
    if (!Number.isFinite(t)) return "T+00:00";
    const s = Math.max(0, Math.floor(t));
    const mm = String(Math.floor(s / 60)).padStart(2, "0");
    const ss = String(s % 60).padStart(2, "0");
    return `T+${mm}:${ss}`;
  }
  function humanEvent(name) {
    return String(name || "").replace(/_/g, " ");
  }

  function clearanceMeta(clearance, deck) {
    if (deck === "BUSY") return { tone: "warning", label: "Deck busy", icon: "!" };
    switch (clearance) {
      case "GRANTED": return { tone: "good", label: "Cleared", icon: "✓" };
      case "DENIED": return { tone: "critical", label: "Denied", icon: "✕" };
      case "REQUESTED": return { tone: "warning", label: "Requested", icon: "…" };
      default: return { tone: "none", label: "None", icon: "–" };
    }
  }

  function eventTone(type) {
    switch (type) {
      case "TOUCHDOWN_ARRESTED":
      case "CLEARANCE_GRANTED":
      case "ROLLOUT_COMPLETE":
      case "CATAPULT_LAUNCH":
        return "good";
      case "WAVEOFF":
      case "BOLTER":
      case "GO_AROUND_INITIATED":
      case "CLEARANCE_DENIED":
      case "CHECK_IN":
        return "warning";
      case "CRASH":
        return "critical";
      case "LSO_CALL":
      case "PATTERN_PHASE":
        return "info";
      default:
        return "neutral";
    }
  }

  function outcomeMeta(outcome) {
    switch (outcome) {
      case "ARRESTED": return { label: "Arrested", tone: "good", title: "Arrested" };
      case "GO_AROUND": return { label: "Go-around", tone: "warning", title: "Go-around" };
      case "BOLTER": return { label: "Bolter", tone: "warning", title: "Bolter" };
      case "WAVEOFF": return { label: "Wave-off", tone: "warning", title: "Wave-off" };
      case "TAKEOFF": return { label: "Airborne", tone: "good", title: "Airborne" };
      case "CRASH": return { label: "Crash", tone: "critical", title: "Crash" };
      case "TIMEOUT": return { label: "Timeout", tone: "warning", title: "Timeout" };
      case "ERROR": return { label: "Error", tone: "critical", title: "Error" };
      default: return null;
    }
  }

  function setText(el, value) {
    if (el) el.textContent = value;
  }

  // ----------------------------------------------------------------- canvas

  function fitCanvas(canvas) {
    const dpr = window.devicePixelRatio || 1;
    const rect = canvas.getBoundingClientRect();
    const w = Math.max(1, Math.floor(rect.width));
    const h = Math.max(1, Math.floor(rect.height));
    if (canvas.width !== Math.round(w * dpr) || canvas.height !== Math.round(h * dpr)) {
      canvas.width = Math.round(w * dpr);
      canvas.height = Math.round(h * dpr);
    }
    const ctx = canvas.getContext("2d");
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    return { ctx, w, h };
  }

  function extendBounds(pts) {
    if (!state.bounds) {
      state.bounds = { minX: -0.7 * NS, maxX: 0.7 * NS, minY: -0.9 * NS, maxY: 0.9 * NS };
    }
    const b = state.bounds;
    for (const p of pts) {
      b.minX = Math.min(b.minX, p.x);
      b.maxX = Math.max(b.maxX, p.x);
      b.minY = Math.min(b.minY, p.y);
      b.maxY = Math.max(b.maxY, p.y);
    }
    const minSpan = 1.6 * NS;
    if (b.maxX - b.minX < minSpan) {
      const mid = (b.minX + b.maxX) / 2;
      b.minX = mid - minSpan / 2;
      b.maxX = mid + minSpan / 2;
    }
    if (b.maxY - b.minY < minSpan) {
      const mid = (b.minY + b.maxY) / 2;
      b.minY = mid - minSpan / 2;
      b.maxY = mid + minSpan / 2;
    }
  }

  function niceCeil(value) {
    if (!Number.isFinite(value) || value <= 0) return 1;
    const exp = Math.pow(10, Math.floor(Math.log10(value)));
    const f = value / exp;
    const nice = f <= 1 ? 1 : f <= 2 ? 2 : f <= 2.5 ? 2.5 : f <= 5 ? 5 : 10;
    return nice * exp;
  }

  function drawEmpty(ctx, w, h, text) {
    ctx.fillStyle = T.muted;
    ctx.font = "12px system-ui, sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(text, w / 2, h / 2);
  }

  // ------------------------------------------------------------- top-down

  function drawTopdown() {
    const { ctx, w, h } = fitCanvas(els.topdown);
    ctx.clearRect(0, 0, w, h);
    ctx.fillStyle = "#000";
    ctx.fillRect(0, 0, w, h);

    extendBounds(state.history);

    const b = state.bounds;
    const pad = 30;
    const spanX = b.maxX - b.minX;
    const spanY = b.maxY - b.minY;
    const scale = Math.min((w - pad * 2) / spanX, (h - pad * 2) / spanY);
    const offX = (w - spanX * scale) / 2;
    const offY = (h - spanY * scale) / 2;
    const tx = (x) => offX + (x - b.minX) * scale;
    const ty = (y) => offY + (b.maxY - y) * scale;
    state.topMap = { scale, tx, ty };

    // range rings around the carrier, every 1 NM
    ctx.save();
    ctx.strokeStyle = "rgba(255,255,255,0.09)";
    ctx.fillStyle = T.stageMuted;
    ctx.lineWidth = 1;
    ctx.font = "10px ui-monospace, monospace";
    const maxWorld = Math.max(spanX / 2, spanY / 2);
    const rings = Math.min(5, Math.floor(maxWorld / NS) + 1);
    for (let i = 1; i <= rings; i += 1) {
      const r = i * NS * scale;
      ctx.beginPath();
      ctx.arc(tx(0), ty(0), r, 0, Math.PI * 2);
      ctx.stroke();
      ctx.fillText(`${i} NM`, tx(0) + r * 0.72, ty(0) - r * 0.72);
    }
    ctx.restore();

    // BRC axis
    ctx.save();
    ctx.strokeStyle = "rgba(255,255,255,0.10)";
    ctx.setLineDash([6, 8]);
    ctx.beginPath();
    ctx.moveTo(tx(b.minX), ty(0));
    ctx.lineTo(tx(b.maxX), ty(0));
    ctx.stroke();
    ctx.setLineDash([]);
    ctx.fillStyle = T.stageMuted;
    ctx.font = "10px ui-monospace, monospace";
    ctx.fillText("BRC 090", tx(b.minX) + 8, ty(0) - 8);
    ctx.restore();

    // carrier deck: 200 m along +x, 28 m wide
    const deck = { x0: -100, x1: 100, half: 14 };
    ctx.save();
    ctx.fillStyle = "rgba(255,255,255,0.07)";
    ctx.strokeStyle = "rgba(255,255,255,0.35)";
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.rect(tx(deck.x0), ty(deck.half), (deck.x1 - deck.x0) * scale, deck.half * 2 * scale);
    ctx.fill();
    ctx.stroke();

    // touchdown zone
    ctx.fillStyle = "rgba(57,135,229,0.18)";
    ctx.strokeStyle = "rgba(57,135,229,0.55)";
    ctx.beginPath();
    ctx.rect(tx(0), ty(deck.half), 60 * scale, deck.half * 2 * scale);
    ctx.fill();
    ctx.stroke();

    // arresting wires
    ctx.strokeStyle = "rgba(250,178,25,0.75)";
    ctx.fillStyle = T.stageMuted;
    ctx.font = "9px ui-monospace, monospace";
    [10, 30, 50].forEach((wx, index) => {
      ctx.beginPath();
      ctx.moveTo(tx(wx), ty(deck.half));
      ctx.lineTo(tx(wx), ty(-deck.half));
      ctx.stroke();
      ctx.fillText(String(index + 1), tx(wx) - 2, ty(-deck.half) + 12);
    });

    // centreline
    ctx.strokeStyle = "rgba(255,255,255,0.35)";
    ctx.setLineDash([4, 5]);
    ctx.beginPath();
    ctx.moveTo(tx(-140), ty(0));
    ctx.lineTo(tx(140), ty(0));
    ctx.stroke();
    ctx.setLineDash([]);
    ctx.fillStyle = "rgba(255,255,255,0.6)";
    ctx.font = "10px ui-monospace, monospace";
    ctx.fillText("CVN · BRC 090", tx(deck.x0), ty(-deck.half) - 8);
    ctx.restore();

    // trail
    const pts = state.history;
    if (pts.length > 1) {
      ctx.save();
      ctx.strokeStyle = T.stageSeries;
      ctx.globalAlpha = 0.9;
      ctx.lineWidth = 2;
      ctx.lineJoin = "round";
      ctx.lineCap = "round";
      ctx.beginPath();
      const stride = Math.max(1, Math.floor(pts.length / 1600));
      for (let i = 0; i < pts.length; i += stride) {
        const p = pts[i];
        const px = tx(p.x);
        const py = ty(p.y);
        if (i === 0) ctx.moveTo(px, py);
        else ctx.lineTo(px, py);
      }
      const last = pts[pts.length - 1];
      ctx.lineTo(tx(last.x), ty(last.y));
      ctx.stroke();
      ctx.restore();
    }

    // aircraft
    const cur = state.current;
    if (cur) {
      const px = tx(cur.x);
      const py = ty(cur.y);
      const heading = Number.isFinite(cur.heading_deg) ? cur.heading_deg : 90;
      const angle = Math.atan2(-Math.cos(rad(heading)), Math.sin(rad(heading)));
      ctx.save();
      ctx.translate(px, py);
      ctx.beginPath();
      ctx.arc(0, 0, 12, 0, Math.PI * 2);
      ctx.fillStyle = "rgba(57,135,229,0.16)";
      ctx.fill();
      ctx.rotate(angle);
      ctx.fillStyle = "#ffffff";
      ctx.strokeStyle = T.stageSeries;
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(12, 0);
      ctx.lineTo(-7, 7);
      ctx.lineTo(-3.5, 0);
      ctx.lineTo(-7, -7);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();
      ctx.restore();
    } else {
      ctx.fillStyle = T.stageMuted;
      ctx.font = "12px system-ui, sans-serif";
      ctx.textAlign = "center";
      ctx.fillText("Select a scenario and press Run", w / 2, h / 2 + 40);
      ctx.textAlign = "left";
    }

    drawFlols(ctx, w, h, cur);

    // canvas summary for assistive tech
    if (cur) {
      els.topdown.setAttribute(
        "aria-label",
        `俯视航迹：阶段 ${state.phase || cur.mode}，x ${Math.round(cur.x)} 米，` +
        `y ${Math.round(cur.y)} 米，高度 ${fmtInt(cur.altitude * FT_PER_M)} 英尺，` +
        `航向 ${Math.round(cur.heading_deg)} 度。`
      );
    }

    state.topMap.pick = (localX, localY) => {
      if (!state.history.length) return null;
      let best = null;
      let bestD = 22 * 22;
      for (const p of state.history) {
        const dx = tx(p.x) - localX;
        const dy = ty(p.y) - localY;
        const d = dx * dx + dy * dy;
        if (d < bestD) {
          bestD = d;
          best = p;
        }
      }
      if (!best) return null;
      return `T+${Math.round(best.t)}s · ${Math.round(best.altitude * FT_PER_M)} ft · ` +
             `${Math.round(best.ground_speed * KT_PER_MPS)} kt · ${best.phase || best.mode}`;
    };
  }

  function drawFlols(ctx, w, h, cur) {
    const boxW = 118;
    const boxH = 84;
    const x0 = w - boxW - 16;
    const y0 = 16;
    ctx.save();
    ctx.fillStyle = "rgba(8,8,10,0.55)";
    ctx.strokeStyle = "rgba(255,255,255,0.14)";
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.roundRect(x0, y0, boxW, boxH, 8);
    ctx.fill();
    ctx.stroke();

    ctx.fillStyle = "rgba(255,255,255,0.56)";
    ctx.font = "9px ui-monospace, monospace";
    ctx.fillText("FLOLS (SIM)", x0 + 10, y0 + 14);

    const cx = x0 + boxW / 2;
    const cy = y0 + 50;
    // datum lights
    ctx.fillStyle = "rgba(12,163,12,0.9)";
    for (let i = -2; i <= 2; i += 1) {
      ctx.beginPath();
      ctx.arc(cx + i * 14, cy, 2.4, 0, Math.PI * 2);
      ctx.fill();
    }
    // ball: altitude error vs the 3.5 degree path
    let offset = 0;
    if (cur) {
      const desired = cur.x <= AIM_X
        ? DECK_ALT + Math.tan(rad(GLIDE_DEG)) * (AIM_X - cur.x)
        : DECK_ALT;
      offset = clamp((cur.altitude - desired) / 20, -1, 1);
    }
    const ballY = cy - offset * 24;
    ctx.fillStyle = "#fab219";
    ctx.shadowColor = "rgba(250,178,25,0.8)";
    ctx.shadowBlur = 10;
    ctx.beginPath();
    ctx.arc(cx, ballY, 4, 0, Math.PI * 2);
    ctx.fill();
    ctx.shadowBlur = 0;
    ctx.strokeStyle = "rgba(255,255,255,0.12)";
    ctx.beginPath();
    ctx.moveTo(cx - 34, cy);
    ctx.lineTo(cx + 34, cy);
    ctx.stroke();
    ctx.restore();
  }

  // ---------------------------------------------------------------- charts

  function chartFrame(canvas) {
    const { ctx, w, h } = fitCanvas(canvas);
    ctx.clearRect(0, 0, w, h);
    ctx.fillStyle = "#ffffff";
    ctx.fillRect(0, 0, w, h);
    return { ctx, w, h };
  }

  function drawProfile() {
    const { ctx, w, h } = chartFrame(els.profile);
    const pad = { l: 46, r: 18, t: 18, b: 42 };
    const plot = {
      x: pad.l,
      y: pad.t,
      w: Math.max(10, w - pad.l - pad.r),
      h: Math.max(10, h - pad.t - pad.b),
    };
    const right = plot.x + plot.w;
    const bottom = plot.y + plot.h;

    const data = state.history.filter(
      (p) => (p.mode === "APPROACH" || p.mode === "LANDING") && p.distNm >= -0.02 && p.distNm <= 8
    );
    if (data.length < 2) {
      drawEmpty(ctx, w, h, "No approach data yet");
      state.profileMap = null;
      return;
    }

    const maxDist = Math.max(0.6, Math.min(8, Math.max(...data.map((p) => p.distNm))));
    const glideMaxFt = Math.tan(rad(GLIDE_DEG)) * maxDist * NS * FT_PER_M;
    const yMax = niceCeil(Math.max(200, glideMaxFt * 1.15, ...data.map((p) => p.altAglFt)) * 1.08);

    const xOf = (d) => right - (d / maxDist) * plot.w;
    const yOf = (ft) => bottom - (ft / yMax) * plot.h;

    // grid + axes
    ctx.save();
    ctx.strokeStyle = T.grid;
    ctx.lineWidth = 1;
    ctx.font = "11px ui-monospace, monospace";
    ctx.fillStyle = T.muted;
    for (let i = 0; i <= 4; i += 1) {
      const d = (maxDist * i) / 4;
      const x = xOf(d);
      ctx.beginPath();
      ctx.moveTo(x, plot.y);
      ctx.lineTo(x, bottom);
      ctx.stroke();
      ctx.textAlign = "center";
      ctx.fillText(d === 0 ? "TD" : `${d.toFixed(2)}`, x, bottom + 18);
    }
    ctx.textAlign = "right";
    for (let i = 0; i <= 4; i += 1) {
      const v = (yMax * i) / 4;
      const y = yOf(v);
      ctx.beginPath();
      ctx.moveTo(plot.x, y);
      ctx.lineTo(right, y);
      ctx.stroke();
      ctx.fillText(`${Math.round(v).toLocaleString("en-US")}`, plot.x - 8, y + 3);
    }
    ctx.textAlign = "left";
    ctx.fillStyle = T.muted;
    ctx.fillText("ft AGL", 4, plot.y + 10);
    ctx.textAlign = "center";
    ctx.fillText("NM to touchdown", plot.x + plot.w / 2, h - 6);
    ctx.textAlign = "left";
    ctx.restore();

    // 3.5 degree reference
    ctx.save();
    ctx.strokeStyle = T.axis;
    ctx.lineWidth = 1.25;
    ctx.beginPath();
    ctx.moveTo(xOf(0), yOf(0));
    ctx.lineTo(xOf(maxDist), yOf(glideMaxFt));
    ctx.stroke();
    ctx.fillStyle = T.muted;
    ctx.font = "11px system-ui, sans-serif";
    ctx.fillText("3.5°", xOf(maxDist * 0.82) + 4, yOf(glideMaxFt * 0.82) - 6);
    ctx.restore();

    // actual path
    ctx.save();
    ctx.strokeStyle = T.series;
    ctx.lineWidth = 2;
    ctx.lineJoin = "round";
    ctx.beginPath();
    data.forEach((p, i) => {
      const px = xOf(clamp(p.distNm, 0, maxDist));
      const py = yOf(clamp(p.altAglFt, 0, yMax));
      if (i === 0) ctx.moveTo(px, py);
      else ctx.lineTo(px, py);
    });
    ctx.stroke();

    const last = data[data.length - 1];
    ctx.fillStyle = "#ffffff";
    ctx.strokeStyle = T.series;
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.arc(xOf(clamp(last.distNm, 0, maxDist)), yOf(clamp(last.altAglFt, 0, yMax)), 4, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
    ctx.restore();

    state.profileMap = {
      pick(px, py) {
        let best = null;
        let bestD = 18 * 18;
        for (const p of data) {
          const dx = xOf(clamp(p.distNm, 0, maxDist)) - px;
          const dy = yOf(clamp(p.altAglFt, 0, yMax)) - py;
          const d = dx * dx + dy * dy;
          if (d < bestD) {
            bestD = d;
            best = p;
          }
        }
        if (!best) return null;
        return `${best.distNm.toFixed(2)} NM · ${Math.round(best.altAglFt)} ft AGL · ` +
               `sink ${best.sink.toFixed(2)} m/s`;
      },
    };
  }

  function drawSink() {
    const { ctx, w, h } = chartFrame(els.sink);
    const pad = { l: 46, r: 18, t: 18, b: 36 };
    const plot = {
      x: pad.l,
      y: pad.t,
      w: Math.max(10, w - pad.l - pad.r),
      h: Math.max(10, h - pad.t - pad.b),
    };
    const right = plot.x + plot.w;
    const bottom = plot.y + plot.h;

    const all = state.history.filter((p) => Number.isFinite(p.sink));
    if (all.length < 2) {
      drawEmpty(ctx, w, h, "No telemetry yet");
      state.sinkMap = null;
      return;
    }
    const tEnd = all[all.length - 1].t;
    const tStart = Math.max(all[0].t, tEnd - 60);
    const data = all.filter((p) => p.t >= tStart);
    const yMax = Math.max(6, niceCeil(Math.max(...data.map((p) => Math.abs(p.sink))) * 1.2));
    const xOf = (t) => plot.x + ((t - tStart) / Math.max(1, tEnd - tStart)) * plot.w;
    const yOf = (v) => bottom - (clamp(v, 0, yMax) / yMax) * plot.h;

    ctx.save();
    ctx.strokeStyle = T.grid;
    ctx.lineWidth = 1;
    ctx.font = "11px ui-monospace, monospace";
    ctx.fillStyle = T.muted;
    for (let i = 0; i <= 4; i += 1) {
      const t = tStart + ((tEnd - tStart) * i) / 4;
      const x = xOf(t);
      ctx.beginPath();
      ctx.moveTo(x, plot.y);
      ctx.lineTo(x, bottom);
      ctx.stroke();
      ctx.textAlign = "center";
      ctx.fillText(`${Math.round(t)}s`, x, bottom + 18);
    }
    ctx.textAlign = "right";
    for (let i = 0; i <= 4; i += 1) {
      const v = (yMax * i) / 4;
      const y = yOf(v);
      ctx.beginPath();
      ctx.moveTo(plot.x, y);
      ctx.lineTo(right, y);
      ctx.stroke();
      ctx.fillText(v.toFixed(1), plot.x - 8, y + 3);
    }
    ctx.textAlign = "left";
    ctx.fillStyle = T.muted;
    ctx.fillText("m/s", 4, plot.y + 10);
    ctx.restore();

    // touchdown limit
    ctx.save();
    ctx.strokeStyle = T.critical;
    ctx.lineWidth = 1.25;
    ctx.setLineDash([5, 5]);
    ctx.beginPath();
    ctx.moveTo(plot.x, yOf(4.5));
    ctx.lineTo(right, yOf(4.5));
    ctx.stroke();
    ctx.setLineDash([]);
    ctx.fillStyle = T.critical;
    ctx.font = "11px system-ui, sans-serif";
    ctx.fillText("4.5 m/s limit", plot.x + 6, yOf(4.5) - 6);
    ctx.restore();

    // series
    ctx.save();
    ctx.strokeStyle = T.series2;
    ctx.lineWidth = 2;
    ctx.lineJoin = "round";
    ctx.beginPath();
    data.forEach((p, i) => {
      const px = xOf(p.t);
      const py = yOf(Math.max(0, p.sink));
      if (i === 0) ctx.moveTo(px, py);
      else ctx.lineTo(px, py);
    });
    ctx.stroke();
    const last = data[data.length - 1];
    ctx.fillStyle = "#ffffff";
    ctx.strokeStyle = T.series2;
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.arc(xOf(last.t), yOf(Math.max(0, last.sink)), 4, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
    ctx.restore();

    state.sinkMap = {
      pick(px, py) {
        let best = null;
        let bestD = 18 * 18;
        for (const p of data) {
          const dx = xOf(p.t) - px;
          const dy = yOf(Math.max(0, p.sink)) - py;
          const d = dx * dx + dy * dy;
          if (d < bestD) {
            bestD = d;
            best = p;
          }
        }
        if (!best) return null;
        return `t=${Math.round(best.t)}s · sink ${best.sink.toFixed(2)} m/s · ` +
               `${Math.round(best.altitude * FT_PER_M)} ft MSL`;
      },
    };
  }

  // --------------------------------------------------------------- tables

  function fillTable(details, rows) {
    if (!details) return;
    const tbody = details.querySelector("tbody");
    if (!tbody) return;
    tbody.textContent = "";
    for (const row of rows) {
      const tr = document.createElement("tr");
      for (const cell of row) {
        const td = document.createElement("td");
        td.textContent = cell;
        tr.appendChild(td);
      }
      tbody.appendChild(tr);
    }
  }

  function renderTables() {
    const approach = state.history.filter(
      (p) => (p.mode === "APPROACH" || p.mode === "LANDING") && p.distNm >= -0.02
    );
    fillTable(
      $("gs-table"),
      approach.slice(-20).reverse().map((p) => [
        Math.round(p.t),
        p.distNm.toFixed(2),
        Math.round(p.altAglFt),
        p.sink.toFixed(2),
      ])
    );
    fillTable(
      $("sink-table"),
      state.history.slice(-20).reverse().map((p) => [
        Math.round(p.t),
        p.sink.toFixed(2),
        Math.round(p.altitude * FT_PER_M),
      ])
    );
  }

  // --------------------------------------------------------------- render

  function renderStats() {
    const cur = state.current;
    if (!cur) return;
    const altFt = cur.altitude * FT_PER_M;
    const speedKt = cur.airspeed * KT_PER_MPS;
    const sinkFpm = cur.sink_rate * FPM_PER_MPS;

    setText(els.hudAlt, `${fmtInt(altFt)} ft`);
    setText(els.hudGs, `${fmtInt(cur.ground_speed * KT_PER_MPS)} kt`);
    setText(els.hudSink, `${fmtInt(sinkFpm)} fpm`);
    setText(els.hudClr, clearanceMeta(cur.clearance, cur.deck_state).label);

    setText(els.statAlt, fmtInt(altFt));
    setText(els.statAltNote, `AGL ${fmtInt((cur.altitude - DECK_ALT) * FT_PER_M)} ft`);
    setText(els.statSpeed, fmtInt(speedKt));
    setText(els.statSpeedNote, `GS ${fmtInt(cur.ground_speed * KT_PER_MPS)} kt`);
    setText(els.statSink, fmtInt(sinkFpm));
    setText(els.statSinkNote, `${cur.sink_rate.toFixed(2)} m/s`);

    const meta = clearanceMeta(cur.clearance, cur.deck_state);
    const hud = els.hudClearance;
    hud.dataset.state = meta.tone;
    els.statClearanceCard.dataset.state = meta.tone;
    setText(els.statClrIcon, meta.icon);
    setText(els.statClr, meta.label);
    setText(els.statDeck, `Deck ${cur.deck_state === "BUSY" ? "busy" : "clear"}`);
    setText(els.statMode, humanEvent(cur.mode));

    setText(els.phaseLabel, `PHASE ${state.phase || humanEvent(cur.mode)}`);
    setText(els.simClock, clock(cur.sim_time));
  }

  function renderStageTitle() {
    const outcome = state.outcome ? outcomeMeta(state.outcome) : null;
    setText(els.stageTitle, outcome ? outcome.title : "Recovery");
    const pill = els.outcomePill;
    if (outcome) {
      pill.hidden = false;
      pill.textContent = outcome.label.toUpperCase();
      pill.dataset.state = outcome.tone;
    } else {
      pill.hidden = true;
    }
  }

  function renderAll() {
    try {
      renderStats();
      renderStageTitle();
      drawTopdown();
      drawProfile();
      drawSink();
      renderTables();
    } catch (err) {
      state.lastError = String((err && err.stack) || err);
      debugLog("RENDER ERROR: " + state.lastError);
      throw err;
    }
  }

  function debugLog(text) {
    if (!DEBUG) return;
    const el = $("debug");
    if (el) el.textContent += (el.textContent ? "\n" : "") + text;
  }

  // ---------------------------------------------------------- live frames

  function resetRunView() {
    state.history = [];
    state.bounds = null;
    state.phase = null;
    state.outcome = null;
    state.current = null;
    els.events.textContent = "";
    els.protocol.textContent = "";
    setText(els.eventCount, "0");
  }

  function pushSnapshot(s, phase) {
    const item = {
      t: s.sim_time,
      x: s.x,
      y: s.y,
      altitude: s.altitude,
      altAgl: Math.max(0, s.altitude - DECK_ALT),
      altAglFt: Math.max(0, s.altitude - DECK_ALT) * FT_PER_M,
      airspeed: s.airspeed,
      ground_speed: s.ground_speed,
      sink: s.sink_rate,
      sink_rate: s.sink_rate,
      heading: s.heading_deg,
      mode: s.mode,
      phase: phase || state.phase,
      clearance: s.clearance,
      deck: s.deck_state,
      deck_state: s.deck_state,
      sim_time: s.sim_time,
      distNm: (AIM_X - s.x) / NS,
    };
    const last = state.history[state.history.length - 1];
    if (last && item.t < last.t - 1) resetRunView();
    if (!last || item.t !== last.t) {
      state.history.push(item);
      if (state.history.length > MAX_HISTORY) state.history.shift();
    }
    state.current = item;
    if (phase) state.phase = phase;
  }

  function addEvent(event) {
    if (event.event === "PATTERN_PHASE" && event.detail) {
      state.phase = event.detail;
    }
    const item = document.createElement("li");
    item.dataset.tone = eventTone(event.event);
    const time = document.createElement("span");
    time.className = "ev-time";
    time.textContent = clock(event.sim_time);
    const body = document.createElement("span");
    const type = document.createElement("span");
    type.className = "ev-type";
    type.textContent = humanEvent(event.event);
    body.appendChild(type);
    if (event.detail) {
      const detail = document.createElement("span");
      detail.className = "ev-detail";
      detail.textContent = event.detail;
      body.appendChild(detail);
    }
    item.appendChild(time);
    item.appendChild(body);
    els.events.prepend(item);
    while (els.events.children.length > MAX_EVENTS) {
      els.events.removeChild(els.events.lastChild);
    }
    setText(els.eventCount, String(els.events.children.length));
  }

  function addProtocol(frame) {
    const line = document.createElement("div");
    line.className = "stream-line";
    const dir = document.createElement("span");
    dir.className = "dir" + (frame.direction === "vsm->cucs" ? " down" : "");
    dir.textContent = frame.direction === "vsm->cucs" ? "VSM → CUCS" : "CUCS → VSM";
    const payload = document.createElement("span");
    payload.className = "payload";
    const head = `#${frame.sequence} · M${frame.message_id} · `;
    let body = "";
    try {
      body = JSON.stringify(frame.payload);
    } catch (err) {
      body = "{}";
    }
    payload.textContent = head + body;
    line.appendChild(dir);
    line.appendChild(payload);
    const atBottom =
      els.protocol.scrollTop + els.protocol.clientHeight >= els.protocol.scrollHeight - 24;
    els.protocol.appendChild(line);
    while (els.protocol.children.length > MAX_PROTOCOL) {
      els.protocol.removeChild(els.protocol.firstChild);
    }
    if (atBottom) els.protocol.scrollTop = els.protocol.scrollHeight;
  }

  function setStatus(status, outcome) {
    state.run.status = status;
    state.status = status;
    const dot = els.statusDot;
    dot.dataset.state = status === "running" ? "running"
      : status === "paused" ? "paused"
      : status === "done" ? "done"
      : status === "error" ? "error"
      : "idle";
    let text = status;
    if (status === "done" && outcome) text = `done · ${outcome}`;
    setText(els.statusText, text);
    els.pause.textContent = status === "paused" ? "Resume" : "Pause";
    els.pause.setAttribute("aria-pressed", status === "paused" ? "true" : "false");
    els.pause.disabled = !(status === "running" || status === "paused");
  }

  function updateScenarioOptions(list, selected) {
    if (!Array.isArray(list)) return;
    state.scenarios = list;
    if (!els.scenario.options.length || els.scenario.options.length !== list.length) {
      els.scenario.textContent = "";
      for (const scenario of list) {
        const option = document.createElement("option");
        option.value = scenario.name;
        option.textContent = scenario.name;
        els.scenario.appendChild(option);
      }
    }
    if (selected) els.scenario.value = selected;
    const info = list.find((s) => s.name === els.scenario.value);
    if (info && info.description) setText(els.stageDesc, info.description);
  }

  function updateSpeedButtons(scale) {
    const rounded = [1, 5, 20].reduce((best, v) =>
      Math.abs(v - scale) < Math.abs(best - scale) ? v : best, 20);
    state.speed = rounded;
    for (const btn of els.speed.querySelectorAll("button")) {
      const active = Number(btn.dataset.speed) === rounded;
      btn.classList.toggle("active", active);
      btn.setAttribute("aria-pressed", active ? "true" : "false");
    }
  }

  function handleFrame(frame) {
    if (!frame || typeof frame !== "object") return;
    switch (frame.type) {
      case "meta": {
        const run = frame.run || {};
        state.run = { ...state.run, ...run };
        if (Array.isArray(frame.scenarios)) updateScenarioOptions(frame.scenarios, run.scenario);
        updateSpeedButtons(Number(run.time_scale) || state.speed);
        if (run.outcome) state.outcome = run.outcome;
        setStatus(run.status || "idle", run.outcome || null);
        if (run.status === "running" && (!state.current || Number(run.sim_time) < (state.current.t || 0) - 1)) {
          // a new run started
          resetRunView();
        }
        break;
      }
      case "snapshot": {
        const s = frame.state;
        if (!s) break;
        pushSnapshot(s, frame.phase);
        if (state.run.status !== "running") setStatus("running", null);
        renderAll();
        break;
      }
      case "event":
        if (frame.event) addEvent(frame.event);
        if (frame.phase) {
          state.phase = frame.phase;
          setText(els.phaseLabel, `PHASE ${state.phase}`);
        }
        break;
      case "ack":
        break;
      case "protocol":
        addProtocol(frame);
        break;
      case "done": {
        state.outcome = frame.outcome || "TIMEOUT";
        if (frame.state) pushSnapshot(frame.state, state.phase);
        if (Array.isArray(frame.events)) {
          // The event frames were already streamed; only use them if we missed them.
          if (els.events.children.length === 0) frame.events.forEach(addEvent);
        }
        setStatus("done", state.outcome);
        renderAll();
        break;
      }
      case "idle":
        setStatus("idle", null);
        break;
      default:
        break;
    }
  }

  // ---------------------------------------------------------------- hover

  function ensureChartTip() {
    if (state.chartTip) return state.chartTip;
    const tip = document.createElement("div");
    tip.className = "chart-tip";
    tip.hidden = true;
    document.body.appendChild(tip);
    state.chartTip = tip;
    return tip;
  }

  function showTip(clientX, clientY, text) {
    const tip = ensureChartTip();
    tip.textContent = text;
    tip.hidden = false;
    tip.style.left = `${clientX + 14}px`;
    tip.style.top = `${clientY + 14}px`;
  }

  function hideTip() {
    if (state.chartTip) state.chartTip.hidden = true;
  }

  function attachHover(canvas, getMap) {
    canvas.addEventListener("pointermove", (event) => {
      const rect = canvas.getBoundingClientRect();
      const map = getMap();
      if (!map || !map.pick) {
        hideTip();
        return;
      }
      const text = map.pick(event.clientX - rect.left, event.clientY - rect.top);
      if (text) showTip(event.clientX, event.clientY, text);
      else hideTip();
    });
    canvas.addEventListener("pointerleave", hideTip);
  }

  // ------------------------------------------------------------- controls

  async function postJson(path, body) {
    try {
      const response = await fetch(path, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      return await response.json().catch(() => ({}));
    } catch (err) {
      return { ok: false, error: String(err) };
    }
  }

  async function startRun() {
    const scenario = els.scenario.value;
    if (!scenario) return;
    if (STATIC_MODE) {
      // Static pages have no SSE connection: start the live dashboard with
      // the selected scenario instead of posting into a stream we cannot hear.
      const target = new URL("/", window.location.origin);
      target.searchParams.set("scenario", scenario);
      target.searchParams.set("time_scale", String(state.speed));
      window.location.href = target.toString();
      return;
    }
    resetRunView();
    state.outcome = null;
    renderAll();
    await postJson("/api/run", { scenario, time_scale: state.speed });
  }

  async function togglePause() {
    const action = state.run.status === "paused" ? "resume" : "pause";
    await postJson("/api/control", { action });
  }

  function wireControls() {
    els.run.addEventListener("click", startRun);
    els.pause.addEventListener("click", togglePause);
    els.scenario.addEventListener("change", () => {
      const info = state.scenarios.find((s) => s.name === els.scenario.value);
      if (info && info.description) setText(els.stageDesc, info.description);
    });
    els.speed.addEventListener("click", (event) => {
      const btn = event.target.closest("button[data-speed]");
      if (!btn) return;
      state.speed = Number(btn.dataset.speed);
      updateSpeedButtons(state.speed);
      if (STATIC_MODE) return;
      const scenario = els.scenario.value;
      if (scenario) postJson("/api/run", { scenario, time_scale: state.speed });
    });
    for (const btn of document.querySelectorAll("[data-toggle]")) {
      btn.addEventListener("click", () => {
        const details = document.getElementById(btn.dataset.toggle);
        if (!details) return;
        details.open = !details.open;
        btn.setAttribute("aria-expanded", details.open ? "true" : "false");
        btn.textContent = details.open ? "Hide table" : "Table";
      });
    }
    attachHover(els.topdown, () => state.topMap);
    attachHover(els.profile, () => state.profileMap);
    attachHover(els.sink, () => state.sinkMap);
  }

  // ------------------------------------------------------------------ boot

  async function fetchInitial() {
    try {
      const meta = await (await fetch("/api/meta", { cache: "no-store" })).json();
      handleFrame(meta);
    } catch (err) {
      /* SSE will retry */
    }
    try {
      const latest = await (await fetch("/api/latest", { cache: "no-store" })).json();
      if (latest && latest.type === "snapshot" && !state.current) {
        pushSnapshot(latest.state, latest.phase);
        renderAll();
      }
    } catch (err) {
      /* ignore */
    }
  }

  function connect() {
    if (typeof EventSource === "undefined") {
      setStatus("error", null);
      setText(els.statusText, "SSE unsupported");
      return;
    }
    const source = new EventSource("/events");
    source.onmessage = (event) => {
      try {
        handleFrame(JSON.parse(event.data));
      } catch (err) {
        /* ignore malformed frames */
      }
    };
    source.onopen = () => {
      fetchInitial();
    };
    source.onerror = () => {
      const dot = els.statusDot;
      dot.dataset.state = "paused";
      setText(els.statusText, "reconnecting…");
    };
  }

  async function loadReplay() {
    const scenario = PARAMS.get("scenario") || "case1_pattern";
    const at = PARAMS.get("at");
    const query = new URLSearchParams({ scenario });
    if (at) query.set("upto", at);
    try {
      const response = await fetch(`/api/replay?${query.toString()}`, { cache: "no-store" });
      const data = await response.json();
      if (!data || data.type !== "replay") return;

      resetRunView();
      if (Array.isArray(data.scenarios)) {
        updateScenarioOptions(data.scenarios, scenario);
      }
      if (data.scenario && data.scenario.description) {
        setText(els.stageDesc, data.scenario.description);
      }

      for (const entry of data.reports || []) {
        for (const event of entry.events || []) addEvent(event);
        pushSnapshot(entry.state, state.phase);
      }
      (data.reports || []).forEach((entry, index) => {
        if (index % 8 === 0) {
          addProtocol({
            direction: "vsm->cucs",
            message_id: 300,
            sequence: index + 1,
            payload: entry.state,
          });
        }
      });
      for (const item of data.acks || []) {
        addProtocol({
          direction: "vsm->cucs",
          message_id: 201,
          sequence: item.ack.sequence,
          payload: item.ack,
        });
      }

      state.outcome = data.outcome || null;
      debugLog(
        `replay reports=${(data.reports || []).length} history=${state.history.length} ` +
        `current=${state.current ? Math.round(state.current.t) : "null"} ` +
        `phase=${state.phase} outcome=${state.outcome}`
      );
      updateSpeedButtons(20);
      els.pause.disabled = true;
      if (state.outcome) {
        setStatus("done", state.outcome);
      } else {
        state.status = "idle";
        els.statusDot.dataset.state = "done";
        setText(els.statusText, `replay · ${clock(state.current ? state.current.t : 0)}`);
      }
      renderAll();
    } catch (err) {
      /* the empty stage remains usable */
    }
  }

  function boot() {
    readTokens();
    if (DEBUG) {
      const el = $("debug");
      if (el) el.hidden = false;
      window.addEventListener("error", (event) => {
        debugLog(`JS ERROR: ${event.message} @ ${event.filename}:${event.lineno}`);
      });
      window.addEventListener("unhandledrejection", (event) => {
        debugLog(`JS REJECTION: ${event.reason}`);
      });
    }
    wireControls();
    const resize = () => renderAll();
    window.addEventListener("resize", resize);
    if (typeof ResizeObserver !== "undefined") {
      const observer = new ResizeObserver(resize);
      observer.observe(els.topdown.parentElement);
      observer.observe($("profile").parentElement);
      observer.observe($("sink").parentElement);
    }
    if (STATIC_MODE) {
      (async () => {
        await fetchInitial();
        await loadReplay();
      })();
    } else {
      fetchInitial();
      connect();
      const requested = PARAMS.get("scenario");
      if (requested) {
        const scale = Number(PARAMS.get("time_scale"));
        postJson("/api/run", {
          scenario: requested,
          time_scale: Number.isFinite(scale) && scale > 0 ? scale : state.speed,
        });
      }
    }
    renderAll();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
})();
````

## 42. `src/carrier_sim/webui/index.html`

````html
<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta name="color-scheme" content="light">
  <title>Carrier Recovery — CASE I</title>
  <link rel="stylesheet" href="/style.css">
</head>
<body>
  <a class="skip-link" href="#dashboard">跳到数据面板</a>

  <header class="topbar glass" role="banner">
    <div class="brand">
      <span class="brand-mark" aria-hidden="true"></span>
      <span class="brand-name">Carrier Recovery</span>
      <span class="brand-sub">CASE I</span>
    </div>

    <nav class="controls" aria-label="仿真控制">
      <label class="select-wrap">
        <span class="sr-only">场景</span>
        <select id="scenario" aria-label="场景"></select>
      </label>

      <div class="segmented" id="speed" role="group" aria-label="仿真速度">
        <button type="button" data-speed="1" aria-pressed="false">1&times;</button>
        <button type="button" data-speed="5" aria-pressed="false">5&times;</button>
        <button type="button" data-speed="20" aria-pressed="true" class="active">20&times;</button>
      </div>

      <button type="button" id="run" class="btn btn-primary">Run</button>
      <button type="button" id="pause" class="btn btn-ghost" aria-pressed="false">Pause</button>
    </nav>

    <p class="status" role="status" aria-live="polite">
      <span class="status-dot" id="status-dot" data-state="idle" aria-hidden="true"></span>
      <span id="status-text">idle</span>
    </p>
  </header>

  <main>
    <section class="stage" aria-labelledby="stage-title">
      <div class="stage-inner">
        <div class="stage-copy">
          <p class="eyebrow">Left-hand pattern &middot; BRC 090 &middot; simplified</p>
          <h1 id="stage-title">Recovery</h1>
          <p class="stage-desc" id="stage-desc">
            Initial &rarr; break &rarr; downwind &rarr; final turn &rarr; groove.
            LSO calls, landing clearance and the 3/4 NM wave-off gate are simulated.
          </p>
        </div>

        <div class="stage-view">
          <canvas id="topdown" role="img"
                  aria-label="航母本地坐标俯视图：斜角甲板、拦阻索、CASE I 航迹与飞机位置"></canvas>

          <div class="hud" aria-label="实时飞行数据">
            <div class="hud-chip glass">
              <span class="hud-label">ALT</span><span class="hud-value" id="hud-alt">&mdash;</span>
            </div>
            <div class="hud-chip glass">
              <span class="hud-label">GS</span><span class="hud-value" id="hud-gs">&mdash;</span>
            </div>
            <div class="hud-chip glass">
              <span class="hud-label">SINK</span><span class="hud-value" id="hud-sink">&mdash;</span>
            </div>
            <div class="hud-chip glass hud-clearance" id="hud-clearance" data-state="none">
              <span class="hud-label">CLR</span><span class="hud-value" id="hud-clr">&mdash;</span>
            </div>
          </div>

          <p class="stage-tooltip" id="stage-tooltip" hidden></p>

          <div class="stage-foot">
            <span class="phase-pill" id="phase-label">PHASE &mdash;</span>
            <span class="sim-clock" id="sim-clock">T+00:00</span>
            <span class="outcome-pill" id="outcome-pill" data-state="none" hidden></span>
          </div>
        </div>
      </div>
    </section>

    <section class="dashboard" id="dashboard" aria-label="遥测面板">
      <div class="stat-row">
        <article class="card stat">
          <p class="stat-label">Altitude</p>
          <p class="stat-value" id="stat-alt">&mdash;</p>
          <p class="stat-meta"><span id="stat-alt-unit">ft MSL</span><span id="stat-alt-note"></span></p>
        </article>
        <article class="card stat">
          <p class="stat-label">Airspeed</p>
          <p class="stat-value" id="stat-speed">&mdash;</p>
          <p class="stat-meta"><span>kt</span><span id="stat-speed-note"></span></p>
        </article>
        <article class="card stat">
          <p class="stat-label">Sink rate</p>
          <p class="stat-value" id="stat-sink">&mdash;</p>
          <p class="stat-meta"><span>ft/min</span><span id="stat-sink-note"></span></p>
        </article>
        <article class="card stat stat-state" id="stat-clearance-card" data-state="none">
          <p class="stat-label">Clearance</p>
          <p class="stat-value stat-state-value">
            <span class="state-icon" id="stat-clr-icon" aria-hidden="true"></span>
            <span id="stat-clr">None</span>
          </p>
          <p class="stat-meta"><span id="stat-deck">Deck &mdash;</span><span id="stat-mode"></span></p>
        </article>
      </div>

      <div class="panel-grid">
        <article class="card panel panel-wide">
          <header class="panel-head">
            <h2>Glideslope</h2>
            <button type="button" class="link-btn" data-toggle="gs-table" aria-expanded="false">Table</button>
          </header>
          <p class="panel-sub">Altitude above deck versus distance to touchdown &middot; 3.5&deg; reference</p>
          <div class="chart-wrap"><canvas id="profile" role="img" aria-label="下滑道侧剖面图"></canvas></div>
          <details class="data-details" id="gs-table">
            <summary>数据表</summary>
            <div class="table-scroll">
              <table>
                <thead><tr><th>t (s)</th><th>Dist (NM)</th><th>Alt AGL (ft)</th><th>Sink (m/s)</th></tr></thead>
                <tbody></tbody>
              </table>
            </div>
          </details>
        </article>

        <article class="card panel panel-side">
          <header class="panel-head">
            <h2>Events</h2>
            <span class="caption" id="event-count">0</span>
          </header>
          <ol class="event-list" id="events" aria-live="polite"></ol>
        </article>

        <article class="card panel">
          <header class="panel-head">
            <h2>Sink rate</h2>
            <button type="button" class="link-btn" data-toggle="sink-table" aria-expanded="false">Table</button>
          </header>
          <p class="panel-sub">Last 60 s &middot; touchdown limit 4.5 m/s</p>
          <div class="chart-wrap chart-wrap-sm"><canvas id="sink" role="img" aria-label="下沉率时间序列"></canvas></div>
          <details class="data-details" id="sink-table">
            <summary>数据表</summary>
            <div class="table-scroll">
              <table>
                <thead><tr><th>t (s)</th><th>Sink (m/s)</th><th>Alt (ft MSL)</th></tr></thead>
                <tbody></tbody>
              </table>
            </div>
          </details>
        </article>

        <article class="card panel panel-side panel-stream">
          <header class="panel-head">
            <h2>STANAG stream</h2>
            <span class="caption">simplified subset</span>
          </header>
          <div class="stream" id="protocol" aria-live="off"></div>
        </article>
      </div>

      <footer class="disclaimer">
        Simplified research demo &mdash; not operational, not certified, and not a
        reproduction of real US Navy carrier operations.
      </footer>
    </section>
  </main>

  <pre id="debug" hidden></pre>
  <script src="/app.js" defer></script>
</body>
</html>
````

## 43. `src/carrier_sim/webui/style.css`

````css
/* Carrier Recovery — Apple-inspired dashboard.
   Light page, black immersive stage, Liquid-Glass chrome only. */

:root {
  color-scheme: light;
  --page: #f5f5f7;
  --card: #ffffff;
  --ink: #1d1d1f;
  --ink-2: rgba(0, 0, 0, 0.8);
  --ink-3: rgba(0, 0, 0, 0.56);
  --blue: #0071e3;
  --link: #0066cc;
  --link-dark: #2997ff;
  --black: #000000;
  --dark-surface: #1d1d1f;
  --dark-elev: #272729;
  --hairline: rgba(0, 0, 0, 0.10);
  --hairline-dark: rgba(255, 255, 255, 0.14);
  --radius: 8px;
  --radius-lg: 12px;
  --shadow-float: 3px 5px 30px rgba(0, 0, 0, 0.22);

  /* dataviz light palette, validated against #ffffff */
  --series-1: #2a78d6;
  --series-2: #eb6834;
  --good: #0ca30c;
  --warning: #fab219;
  --serious: #ec835a;
  --critical: #d03b3b;
  --chart-grid: #e1e0d9;
  --chart-axis: #c3c2b7;
  --chart-muted: #898781;

  /* dark stage, validated against #000000 */
  --stage-series-1: #3987e5;
  --stage-series-2: #d95926;
  --stage-grid: #2c2c2a;
  --stage-muted: #898781;

  --font: system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
  --mono: ui-monospace, "SF Mono", "Cascadia Mono", Consolas, "Liberation Mono", monospace;
}

* { box-sizing: border-box; }

html { scroll-behavior: smooth; }

body {
  margin: 0;
  background: var(--page);
  color: var(--ink);
  font-family: var(--font);
  font-size: 17px;
  line-height: 1.47;
  letter-spacing: -0.374px;
  -webkit-font-smoothing: antialiased;
  text-rendering: optimizeLegibility;
}

h1, h2, p, ol, ul { margin: 0; }
button, select { font: inherit; }

.sr-only {
  position: absolute;
  width: 1px; height: 1px;
  padding: 0; margin: -1px;
  overflow: hidden;
  clip: rect(0, 0, 0, 0);
  white-space: nowrap;
  border: 0;
}

.skip-link {
  position: absolute;
  left: 16px; top: -48px;
  z-index: 100;
  padding: 10px 16px;
  border-radius: var(--radius);
  background: var(--blue);
  color: #fff;
  text-decoration: none;
  transition: top 160ms ease;
}
.skip-link:focus { top: 12px; }

:focus-visible {
  outline: 2px solid var(--blue);
  outline-offset: 2px;
}

/* ---------------------------------------------------------------- top bar */

.topbar {
  position: sticky;
  top: 0;
  z-index: 30;
  display: flex;
  align-items: center;
  gap: 24px;
  min-height: 56px;
  padding: 8px 24px;
  background: rgba(0, 0, 0, 0.62);
  color: #fff;
  border-bottom: 1px solid var(--hairline-dark);
  -webkit-backdrop-filter: saturate(180%) blur(20px);
  backdrop-filter: saturate(180%) blur(20px);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.10);
}

.brand {
  display: flex;
  align-items: baseline;
  gap: 10px;
  white-space: nowrap;
}
.brand-mark {
  align-self: center;
  width: 12px; height: 12px;
  background: linear-gradient(135deg, #ffffff 0 48%, rgba(255,255,255,.35) 49% 100%);
  transform: rotate(45deg);
  border-radius: 2px;
}
.brand-name {
  font-size: 17px;
  font-weight: 600;
  letter-spacing: -0.374px;
}
.brand-sub {
  font-size: 11px;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: rgba(255, 255, 255, 0.56);
}

.controls {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-left: auto;
  flex-wrap: wrap;
}

.select-wrap { position: relative; }
.select-wrap::after {
  content: "";
  position: absolute;
  right: 12px; top: 50%;
  width: 6px; height: 6px;
  border-right: 1.5px solid rgba(255,255,255,.72);
  border-bottom: 1.5px solid rgba(255,255,255,.72);
  transform: translateY(-70%) rotate(45deg);
  pointer-events: none;
}
#scenario {
  appearance: none;
  height: 36px;
  padding: 0 34px 0 14px;
  border-radius: 980px;
  border: 1px solid rgba(255, 255, 255, 0.18);
  background: rgba(255, 255, 255, 0.10);
  color: #fff;
  font-size: 13px;
  letter-spacing: -0.12px;
  cursor: pointer;
}
#scenario option { color: #1d1d1f; background: #fff; }

.segmented {
  display: inline-flex;
  gap: 2px;
  padding: 2px;
  border-radius: 980px;
  border: 1px solid rgba(255, 255, 255, 0.16);
  background: rgba(255, 255, 255, 0.09);
}
.segmented button {
  min-width: 40px;
  height: 30px;
  padding: 0 10px;
  border: 0;
  border-radius: 980px;
  background: transparent;
  color: rgba(255, 255, 255, 0.72);
  font-size: 12px;
  font-variant-numeric: tabular-nums;
  cursor: pointer;
  transition: background 160ms ease, color 160ms ease;
}
.segmented button:hover { color: #fff; }
.segmented button.active {
  background: #fff;
  color: #1d1d1f;
  font-weight: 600;
}

.btn {
  height: 34px;
  padding: 0 16px;
  border-radius: var(--radius);
  font-size: 14px;
  letter-spacing: -0.224px;
  cursor: pointer;
  transition: background 160ms ease, transform 120ms ease;
}
.btn:active { transform: scale(0.97); }
.btn:disabled, #scenario:disabled, .segmented button:disabled {
  opacity: 0.45;
  cursor: not-allowed;
  transform: none;
}
.btn-primary {
  border: 1px solid transparent;
  background: var(--blue);
  color: #fff;
}
.btn-primary:hover { background: #0077ed; }
.btn-ghost {
  border: 1px solid rgba(255, 255, 255, 0.22);
  background: transparent;
  color: #fff;
}
.btn-ghost:hover { background: rgba(255, 255, 255, 0.10); }
.btn-ghost[aria-pressed="true"] {
  background: #fff;
  color: #1d1d1f;
  border-color: #fff;
}

.status {
  display: flex;
  align-items: center;
  gap: 8px;
  min-width: 120px;
  font-size: 12px;
  color: rgba(255, 255, 255, 0.72);
  font-variant-numeric: tabular-nums;
}
.status-dot {
  width: 8px; height: 8px;
  border-radius: 50%;
  background: #6f6f6f;
  box-shadow: 0 0 0 3px rgba(255, 255, 255, 0.06);
}
.status-dot[data-state="running"] { background: var(--good); }
.status-dot[data-state="paused"] { background: var(--warning); }
.status-dot[data-state="done"] { background: var(--stage-series-1); }
.status-dot[data-state="error"] { background: var(--critical); }

/* ------------------------------------------------------------------ stage */

.stage {
  position: relative;
  background: var(--black);
  color: #fff;
  padding: 48px 24px 40px;
}
.stage-inner {
  max-width: 1280px;
  margin: 0 auto;
}
.stage-copy { max-width: 780px; }
.eyebrow {
  font-size: 12px;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: rgba(255, 255, 255, 0.56);
}
.stage h1 {
  margin: 10px 0 12px;
  font-size: clamp(40px, 5.4vw, 56px);
  line-height: 1.07;
  font-weight: 600;
  letter-spacing: -0.28px;
}
.stage-desc {
  max-width: 620px;
  font-size: 17px;
  line-height: 1.47;
  color: rgba(255, 255, 255, 0.72);
  letter-spacing: -0.374px;
}

.stage-view {
  position: relative;
  margin-top: 28px;
  border-radius: var(--radius-lg);
  overflow: hidden;
  background: var(--black);
  box-shadow: inset 0 0 0 1px rgba(255, 255, 255, 0.08);
}
#topdown {
  display: block;
  width: 100%;
  height: 460px;
  touch-action: none;
}

.hud {
  position: absolute;
  left: 18px;
  bottom: 18px;
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  max-width: calc(100% - 36px);
}
.glass {
  background: rgba(10, 10, 12, 0.46);
  -webkit-backdrop-filter: saturate(180%) blur(20px);
  backdrop-filter: saturate(180%) blur(20px);
}
.hud-chip {
  display: flex;
  align-items: baseline;
  gap: 8px;
  padding: 8px 14px;
  border-radius: 980px;
  border: 1px solid rgba(255, 255, 255, 0.16);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.16);
  font-variant-numeric: tabular-nums;
}
.hud-label {
  font-size: 10px;
  letter-spacing: 0.08em;
  color: rgba(255, 255, 255, 0.56);
}
.hud-value {
  font-size: 15px;
  font-weight: 600;
  letter-spacing: -0.224px;
  color: #fff;
}
.hud-clearance[data-state="good"] { border-color: rgba(12, 163, 12, 0.55); }
.hud-clearance[data-state="critical"] { border-color: rgba(208, 59, 59, 0.6); }
.hud-clearance[data-state="warning"] { border-color: rgba(250, 178, 25, 0.55); }

.stage-tooltip {
  position: absolute;
  z-index: 5;
  padding: 8px 10px;
  border-radius: var(--radius);
  background: rgba(29, 29, 31, 0.94);
  border: 1px solid rgba(255, 255, 255, 0.16);
  color: #fff;
  font-size: 12px;
  line-height: 1.4;
  font-variant-numeric: tabular-nums;
  pointer-events: none;
  box-shadow: var(--shadow-float);
  white-space: nowrap;
}

.stage-foot {
  position: absolute;
  right: 18px;
  bottom: 18px;
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 12px;
  color: rgba(255, 255, 255, 0.56);
  font-variant-numeric: tabular-nums;
}
.phase-pill {
  padding: 6px 12px;
  border-radius: 980px;
  border: 1px solid rgba(255, 255, 255, 0.14);
  background: rgba(0, 0, 0, 0.42);
  color: rgba(255, 255, 255, 0.8);
  font-size: 11px;
  letter-spacing: 0.06em;
}
.sim-clock { min-width: 72px; text-align: right; }
.outcome-pill {
  padding: 6px 12px;
  border-radius: 980px;
  font-weight: 600;
  font-size: 11px;
  letter-spacing: 0.06em;
  border: 1px solid transparent;
}
.outcome-pill[data-state="good"] {
  color: #0ca30c;
  background: rgba(12, 163, 12, 0.14);
  border-color: rgba(12, 163, 12, 0.4);
}
.outcome-pill[data-state="critical"] {
  color: #ff6961;
  background: rgba(208, 59, 59, 0.16);
  border-color: rgba(208, 59, 59, 0.45);
}
.outcome-pill[data-state="warning"] {
  color: var(--warning);
  background: rgba(250, 178, 25, 0.12);
  border-color: rgba(250, 178, 25, 0.4);
}

/* -------------------------------------------------------------- dashboard */

.dashboard {
  max-width: 1280px;
  margin: 0 auto;
  padding: 32px 24px 64px;
}

.stat-row {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 16px;
}
.card {
  background: var(--card);
  border-radius: var(--radius-lg);
  padding: 20px;
}
.stat-label {
  font-size: 12px;
  letter-spacing: 0.04em;
  text-transform: uppercase;
  color: var(--ink-3);
}
.stat-value {
  margin-top: 6px;
  font-size: clamp(32px, 3.4vw, 46px);
  line-height: 1.08;
  font-weight: 600;
  letter-spacing: -0.02em;
  font-variant-numeric: proportional-nums;
}
.stat-meta {
  display: flex;
  justify-content: space-between;
  gap: 8px;
  margin-top: 8px;
  font-size: 12px;
  color: var(--ink-3);
}
.stat-note { color: var(--chart-muted); }

.stat-state .stat-state-value {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: clamp(24px, 2.4vw, 32px);
}
.state-icon {
  display: inline-grid;
  place-items: center;
  width: 28px; height: 28px;
  border-radius: 50%;
  font-size: 16px;
  font-weight: 700;
  color: #fff;
  background: #8d8d8d;
  flex: none;
}
.stat-state[data-state="good"] .state-icon { background: var(--good); }
.stat-state[data-state="warning"] .state-icon { background: var(--warning); color: #1d1d1f; }
.stat-state[data-state="critical"] .state-icon { background: var(--critical); }
.stat-state[data-state="serious"] .state-icon { background: var(--serious); }

.panel-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 16px;
  margin-top: 16px;
}
.panel { display: flex; flex-direction: column; gap: 8px; }
.panel-wide { grid-column: span 2; }
.panel-side { grid-column: span 1; }
.panel-stream { grid-column: span 2; }

.panel-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 12px;
}
.panel-head h2 {
  font-size: 21px;
  line-height: 1.19;
  font-weight: 600;
  letter-spacing: 0.231px;
}
.panel-sub {
  font-size: 13px;
  color: var(--ink-3);
  letter-spacing: -0.12px;
}
.caption {
  font-size: 12px;
  color: var(--ink-3);
  letter-spacing: -0.12px;
}
.link-btn {
  padding: 2px 0;
  border: 0;
  background: none;
  color: var(--link);
  font-size: 13px;
  letter-spacing: -0.12px;
  cursor: pointer;
}
.link-btn:hover { text-decoration: underline; }

.chart-wrap {
  position: relative;
  height: 260px;
  margin-top: 4px;
}
.chart-wrap-sm { height: 210px; }
.chart-wrap canvas { display: block; width: 100%; height: 100%; }

.data-details { border-top: 1px solid var(--hairline); padding-top: 8px; }
.data-details summary {
  cursor: pointer;
  color: var(--link);
  font-size: 13px;
  list-style: none;
}
.data-details summary::-webkit-details-marker { display: none; }
.data-details summary::after {
  content: "＋";
  margin-left: 6px;
  color: var(--chart-muted);
}
.data-details[open] summary::after { content: "−"; }
.table-scroll { max-height: 220px; overflow: auto; margin-top: 8px; }
.data-details table {
  width: 100%;
  border-collapse: collapse;
  font-size: 12px;
  font-variant-numeric: tabular-nums;
}
.data-details th, .data-details td {
  padding: 6px 8px;
  text-align: right;
  border-bottom: 1px solid var(--hairline);
  white-space: nowrap;
}
.data-details th:first-child, .data-details td:first-child { text-align: left; }
.data-details th {
  position: sticky;
  top: 0;
  background: var(--card);
  color: var(--ink-3);
  font-weight: 600;
}

/* events */

.event-list {
  list-style: none;
  padding: 0;
  margin: 4px 0 0;
  min-height: 120px;
  max-height: 330px;
  overflow: auto;
}
.event-list li {
  display: grid;
  grid-template-columns: 64px 1fr;
  gap: 10px;
  padding: 8px 0;
  border-bottom: 1px solid var(--hairline);
  font-size: 13px;
  letter-spacing: -0.12px;
}
.event-list .ev-time {
  color: var(--chart-muted);
  font-variant-numeric: tabular-nums;
}
.event-list .ev-type {
  display: block;
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.04em;
  text-transform: uppercase;
  color: var(--ink-2);
}
.event-list .ev-detail {
  display: block;
  color: var(--ink-3);
  font-size: 12px;
  word-break: break-word;
}
.event-list li[data-tone="good"] .ev-type { color: var(--good); }
.event-list li[data-tone="warning"] .ev-type { color: #8a6100; }
.event-list li[data-tone="critical"] .ev-type { color: var(--critical); }
.event-list li[data-tone="info"] .ev-type { color: var(--link); }

/* protocol stream */

.stream {
  margin-top: 4px;
  height: 330px;
  overflow: auto;
  padding: 10px 12px;
  border-radius: var(--radius);
  background: #f5f5f7;
  font-family: var(--mono);
  font-size: 11.5px;
  line-height: 1.5;
  color: var(--ink-2);
}
.stream-line {
  display: grid;
  grid-template-columns: 92px 1fr;
  gap: 10px;
  padding: 3px 0;
  border-bottom: 1px solid rgba(0, 0, 0, 0.05);
}
.stream-line .dir {
  font-weight: 600;
  color: var(--link);
}
.stream-line .dir.down { color: var(--series-2); }
.stream-line .payload {
  overflow-wrap: anywhere;
  color: var(--ink-3);
}
.stream-empty { color: var(--chart-muted); padding: 8px 0; }

.chart-tip {
  position: fixed;
  z-index: 80;
  padding: 7px 10px;
  border-radius: var(--radius);
  background: rgba(29, 29, 31, 0.95);
  border: 1px solid rgba(255, 255, 255, 0.14);
  color: #fff;
  font-size: 12px;
  line-height: 1.4;
  font-variant-numeric: tabular-nums;
  pointer-events: none;
  box-shadow: var(--shadow-float);
  white-space: nowrap;
}

.disclaimer {
  margin-top: 28px;
  font-size: 12px;
  line-height: 1.5;
  color: var(--chart-muted);
  text-align: center;
}

/* -------------------------------------------------------------- responsive */

@media (max-width: 1024px) {
  .topbar { gap: 16px; }
  .brand-sub { display: none; }
  .stat-row { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .panel-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .panel-wide, .panel-stream { grid-column: span 2; }
  .panel-side { grid-column: span 1; }
}

@media (max-width: 834px) {
  .topbar {
    flex-wrap: wrap;
    padding: 10px 16px;
  }
  .controls { width: 100%; margin-left: 0; }
  .status { margin-left: auto; }
  .stage { padding: 40px 16px 32px; }
  #topdown { height: 380px; }
  .hud { top: 14px; bottom: auto; left: 14px; }
  .stage-foot { right: 14px; bottom: 14px; }
  .dashboard { padding: 24px 16px 48px; }
  .panel-grid { grid-template-columns: 1fr; }
  .panel-wide, .panel-side, .panel-stream { grid-column: auto; }
}

@media (max-width: 640px) {
  body { font-size: 16px; }
  .stat-row { grid-template-columns: 1fr; }
  #topdown { height: 320px; }
  .brand-name { font-size: 15px; }
  .controls { gap: 8px; }
  #scenario { max-width: 170px; }
  .stage-desc { font-size: 15px; }
  .event-list li { grid-template-columns: 56px 1fr; }
  .stream { height: 260px; }
}

/* --------------------------------------------------- accessibility fallbacks */

@supports not ((backdrop-filter: blur(1px)) or (-webkit-backdrop-filter: blur(1px))) {
  .topbar { background: #000000; }
  .hud-chip { background: #1d1d1f; }
}

@media (prefers-reduced-transparency: reduce) {
  .topbar, .hud-chip, .glass {
    background: #1d1d1f !important;
    -webkit-backdrop-filter: none !important;
    backdrop-filter: none !important;
  }
}

@media (prefers-contrast: more) {
  .topbar { background: #000; }
  .card { box-shadow: inset 0 0 0 1px var(--ink); }
  .hud-chip { background: #000; border-color: #fff; }
  .stream { background: #fff; box-shadow: inset 0 0 0 1px var(--ink); }
}

@media (prefers-reduced-motion: reduce) {
  html { scroll-behavior: auto; }
  *, *::before, *::after {
    transition-duration: 0.001ms !important;
    animation-duration: 0.001ms !important;
  }
}

#debug {
  position: fixed;
  right: 12px;
  bottom: 12px;
  z-index: 200;
  max-width: min(640px, 90vw);
  max-height: 40vh;
  overflow: auto;
  margin: 0;
  padding: 12px;
  border-radius: 8px;
  background: rgba(29, 29, 31, 0.96);
  color: #fff;
  font: 11px/1.45 var(--mono);
  white-space: pre-wrap;
}

@media (forced-colors: active) {
  .status-dot { border: 1px solid CanvasText; }
  .hud-chip, .topbar { border: 1px solid CanvasText; }
}
````

## 44. `tests/test_bridge.py`

````python
"""Unit tests for the in-process Bridge.

A lightweight fake flight model is injected everywhere so these tests do not
depend on the real ``flight`` layer.
"""

from __future__ import annotations

import pytest

from carrier_sim.bridge import Bridge
from carrier_sim.config import SimConfig
from carrier_sim.messages import (
    Clearance,
    Command,
    CommandAck,
    CommandType,
    DeckState,
    Event,
    EventType,
    Mode,
    StateReport,
)


class FakeFlightModel:
    """Minimal :class:`FlightModel` implementation for bridge tests."""

    def __init__(self) -> None:
        self.sim_time = 0.0
        self.mode = Mode.APPROACH
        self.events: list[Event] = []
        self.reset_calls: list[str] = []
        self.commands: list[Command] = []
        self.chunks: list[float] = []

    def reset(self, initial: str = "final") -> None:
        self.reset_calls.append(initial)
        self.sim_time = 0.0
        self.mode = Mode.APPROACH
        self.events = [Event(EventType.RESET, "", 0.0)]

    def apply_command(self, command: Command) -> CommandAck:
        self.commands.append(command)
        return CommandAck(
            sequence=command.sequence,
            command=command.type,
            accepted=True,
            reason="ok",
        )

    def step(self, dt: float) -> None:
        self.sim_time += dt
        self.chunks.append(dt)
        self.events.append(
            Event(EventType.GO_AROUND_INITIATED, "", self.sim_time)
        )

    def snapshot(self) -> StateReport:
        report = StateReport(
            sim_time=self.sim_time,
            mode=self.mode,
            x=0.0,
            y=0.0,
            altitude=0.0,
            airspeed=0.0,
            ground_speed=0.0,
            sink_rate=0.0,
            heading_deg=0.0,
            flight_path_deg=0.0,
            throttle=0.0,
            gear_down=False,
            flaps_deg=0.0,
            deck_state=DeckState.CLEAR,
            clearance=Clearance.NONE,
            events=tuple(self.events),
        )
        self.events = []
        return report


def _bridge(**config_kwargs: float) -> tuple[Bridge, FakeFlightModel]:
    config = SimConfig(**config_kwargs)
    model = FakeFlightModel()
    return Bridge(config, model), model


def test_injected_model_is_used_and_initialised() -> None:
    # Arrange / Act
    bridge, model = _bridge()

    # Assert
    assert model.reset_calls == ["final"]
    assert isinstance(bridge.state, StateReport)
    assert bridge.state.sim_time == 0.0


def test_reset_returns_events_and_caches_clean_state() -> None:
    # Arrange
    bridge, model = _bridge()

    # Act
    report = bridge.reset("deck")

    # Assert
    assert model.reset_calls[-1] == "deck"
    assert report.events and report.events[0].type is EventType.RESET
    assert bridge.state.events == ()
    assert bridge.state.sim_time == 0.0


def test_handle_command_plumbing() -> None:
    # Arrange
    bridge, model = _bridge()
    command = Command(
        type=CommandType.SET_SPEED,
        params={"airspeed": 70.0},
        sequence=3,
        issued_at=12.0,
    )

    # Act
    ack = bridge.handle_command(command)

    # Assert
    assert isinstance(ack, CommandAck)
    assert ack.accepted is True
    assert ack.sequence == 3
    assert ack.command is CommandType.SET_SPEED
    assert model.commands == [command]


def test_advance_scales_sim_time() -> None:
    # Arrange: 10 simulated seconds per real second, dt = 0.05 s.
    bridge, model = _bridge(time_scale=10.0)

    # Act
    report = bridge.advance(0.1)

    # Assert: 0.1 real -> 1.0 sim seconds, in 0.05 s chunks.
    assert report.sim_time == pytest.approx(1.0)
    assert sum(model.chunks) == pytest.approx(1.0)
    assert len(model.chunks) == 20
    assert report.sim_time == bridge.state.sim_time


def test_advance_chunks_are_capped_and_last_may_be_short() -> None:
    # Arrange
    bridge, model = _bridge(time_scale=1.0, dt=0.1)

    # Act
    bridge.advance(0.25)

    # Assert
    assert model.chunks == pytest.approx([0.1, 0.1, 0.05])


def test_advance_merges_and_drains_events() -> None:
    # Arrange
    bridge, _ = _bridge(time_scale=1.0, dt=0.1)

    # Act
    first = bridge.advance(0.3)
    cached_after_first = bridge.state
    second = bridge.advance(0.2)

    # Assert
    assert len(first.events) == 3  # one per chunk
    assert cached_after_first.events == ()  # cached state never carries events
    assert len(second.events) == 2  # only newly observed events
    assert second.events[0].sim_time > first.events[-1].sim_time


def test_advance_zero_dt_is_a_noop() -> None:
    # Arrange
    bridge, model = _bridge()

    # Act
    report = bridge.advance(0.0)

    # Assert
    assert model.chunks == []
    assert report.events == ()
    assert report.sim_time == 0.0


def test_advance_rejects_negative_dt() -> None:
    # Arrange
    bridge, _ = _bridge()

    # Act / Assert
    with pytest.raises(ValueError):
        bridge.advance(-0.1)


def test_state_reflects_latest_advance() -> None:
    # Arrange
    bridge, _ = _bridge(time_scale=2.0, dt=0.05)

    # Act
    report = bridge.advance(0.5)

    # Assert
    assert bridge.state.sim_time == pytest.approx(report.sim_time)
    assert bridge.state.mode is report.mode
````

## 45. `tests/test_carrier.py`

````python
"""Tests for the CarrierOps deck / clearance state machine."""

from __future__ import annotations

import math

import pytest

from carrier_sim.config import NM, SimConfig
from carrier_sim.flight.carrier import CarrierOps
from carrier_sim.messages import Clearance, DeckState


@pytest.fixture()
def config() -> SimConfig:
    return SimConfig(time_scale=1.0)


@pytest.fixture()
def ops(config: SimConfig) -> CarrierOps:
    return CarrierOps(config)


def test_initial_state(ops: CarrierOps) -> None:
    assert ops.deck_state is DeckState.CLEAR
    assert ops.clearance is Clearance.NONE


def test_state_setters(ops: CarrierOps) -> None:
    ops.set_busy()
    assert ops.deck_state is DeckState.BUSY
    ops.set_clear()
    assert ops.deck_state is DeckState.CLEAR
    ops.clear_clearance()
    assert ops.clearance is Clearance.NONE


def test_reset(ops: CarrierOps) -> None:
    ops.set_busy()
    ops.evaluate_request(range_m=100.0, lateral_m=0.0, heading_deg=90.0)
    assert ops.deck_state is DeckState.BUSY
    ops.reset()
    assert ops.deck_state is DeckState.CLEAR
    assert ops.clearance is Clearance.NONE


def test_grant_in_range(ops: CarrierOps) -> None:
    result, reason = ops.evaluate_request(
        range_m=3.0 * NM, lateral_m=0.0, heading_deg=90.0
    )
    assert result is Clearance.GRANTED
    assert reason == "cleared"
    assert ops.clearance is Clearance.GRANTED


def test_grant_at_range_limit(ops: CarrierOps) -> None:
    limit = ops.config.clearance_max_range_nm * NM
    result, _ = ops.evaluate_request(range_m=limit, lateral_m=0.0, heading_deg=90.0)
    assert result is Clearance.GRANTED


def test_deny_out_of_range(ops: CarrierOps) -> None:
    result, reason = ops.evaluate_request(
        range_m=8.0 * NM, lateral_m=0.0, heading_deg=90.0
    )
    assert result is Clearance.DENIED
    assert reason == "out of range"
    assert ops.clearance is Clearance.DENIED


def test_deny_lateral_offset(ops: CarrierOps) -> None:
    result, reason = ops.evaluate_request(
        range_m=2.0 * NM, lateral_m=60.0, heading_deg=90.0
    )
    assert result is Clearance.DENIED
    assert reason == "lateral offset"


def test_deny_negative_lateral_offset(ops: CarrierOps) -> None:
    result, reason = ops.evaluate_request(
        range_m=2.0 * NM, lateral_m=-60.0, heading_deg=90.0
    )
    assert result is Clearance.DENIED
    assert reason == "lateral offset"


def test_deny_heading_error(ops: CarrierOps) -> None:
    result, reason = ops.evaluate_request(
        range_m=2.0 * NM, lateral_m=0.0, heading_deg=115.0
    )
    assert result is Clearance.DENIED
    assert reason == "heading error"


def test_heading_wraps(ops: CarrierOps) -> None:
    # 450 deg == 90 deg, so this is lined up.
    result, _ = ops.evaluate_request(
        range_m=2.0 * NM, lateral_m=0.0, heading_deg=450.0
    )
    assert result is Clearance.GRANTED
    # 270 deg is 180 deg away from 90 -> rejected.
    result, reason = ops.evaluate_request(
        range_m=2.0 * NM, lateral_m=0.0, heading_deg=270.0
    )
    assert result is Clearance.DENIED
    assert reason == "heading error"


def test_deny_deck_busy(ops: CarrierOps) -> None:
    ops.set_busy()
    result, reason = ops.evaluate_request(
        range_m=2.0 * NM, lateral_m=0.0, heading_deg=90.0
    )
    assert result is Clearance.DENIED
    assert reason == "deck busy"


def test_denial_order_range_first(ops: CarrierOps) -> None:
    # Out of range checks first, even with bad lateral/heading.
    ops.set_busy()
    result, reason = ops.evaluate_request(
        range_m=9.0 * NM, lateral_m=100.0, heading_deg=10.0
    )
    assert result is Clearance.DENIED
    assert reason == "out of range"


def test_evaluate_updates_clearance(ops: CarrierOps) -> None:
    ops.evaluate_request(range_m=2.0 * NM, lateral_m=0.0, heading_deg=90.0)
    assert ops.clearance is Clearance.GRANTED
    ops.evaluate_request(range_m=20.0 * NM, lateral_m=0.0, heading_deg=90.0)
    assert ops.clearance is Clearance.DENIED


def test_invalid_inputs(ops: CarrierOps) -> None:
    with pytest.raises(ValueError):
        ops.evaluate_request(range_m=math.nan, lateral_m=0.0, heading_deg=90.0)
    with pytest.raises(ValueError):
        ops.evaluate_request(range_m=100.0, lateral_m=0.0, heading_deg=math.inf)
    with pytest.raises(ValueError):
        ops.evaluate_request(  # type: ignore[arg-type]
            range_m="far", lateral_m=0.0, heading_deg=90.0
        )
````

## 46. `tests/test_e2e.py`

````python
"""End-to-end tests: VSM + CUCS over in-memory and UDP transports.

These exercise the real ``DryRunFlightModel`` and the STANAG codec/adapter via
the services, so they are intentionally an integration layer rather than unit
tests.
"""

from __future__ import annotations

import asyncio
import contextlib
import dataclasses
import json
import time

import pytest

from carrier_sim.config import SimConfig
from carrier_sim.cucs import CucsResult, CucsClient
from carrier_sim.messages import Command, CommandType, EventType
from carrier_sim.scenario import ScenarioError, load_scenario
from carrier_sim.stanag.adapter import StanagAdapter
from carrier_sim.stanag.codec import decode, encode
from carrier_sim.stanag.constants import MessageId
from carrier_sim.stanag.messages import StanagHeader, StanagMessage
from carrier_sim.transport import make_in_memory_pair, open_udp_endpoint
from carrier_sim.vsm import VsmService

FAST = SimConfig(time_scale=500.0, telemetry_hz=20.0)


def _run_pair(config: SimConfig, scenario, timeout_s: float = 10.0) -> CucsResult:
    """Run a VSM and a CUCS against an in-memory endpoint pair."""

    async def main() -> CucsResult:
        vsm_endpoint, client_endpoint = make_in_memory_pair()
        service = VsmService(config)
        client = CucsClient(client_endpoint, config, scenario)

        vsm_task = asyncio.create_task(
            service.run(vsm_endpoint, duration_s=scenario.duration_s)
        )
        try:
            return await asyncio.wait_for(client.run(timeout_s=timeout_s), timeout_s)
        finally:
            vsm_task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await vsm_task

    return asyncio.run(main())


# ---------------------------------------------------------------------------
# Scenario loading
# ---------------------------------------------------------------------------

def test_load_builtin_scenario() -> None:
    scenario = load_scenario("nominal_landing")

    assert scenario.name == "nominal_landing"
    assert scenario.initial == "final"
    assert scenario.duration_s == pytest.approx(130.0)
    assert [step.command for step in scenario.steps] == [
        CommandType.REQUEST_LANDING,
        CommandType.SET_SPEED,
    ]
    assert all(step.at >= 0 for step in scenario.steps)
    assert scenario.pending_at(0.0)


def test_load_scenario_by_path(tmp_path) -> None:
    path = tmp_path / "custom.json"
    path.write_text(
        json.dumps(
            {
                "name": "custom",
                "description": "test",
                "initial": "airborne",
                "duration_s": 5.0,
                "steps": [{"at": 1.0, "command": "APPROACH", "params": {}}],
            }
        ),
        encoding="utf-8",
    )

    scenario = load_scenario(str(path))

    assert scenario.name == "custom"
    assert scenario.initial == "airborne"
    assert scenario.steps[0].command is CommandType.APPROACH


def test_unknown_scenario_raises() -> None:
    with pytest.raises(ScenarioError):
        load_scenario("scenario_that_does_not_exist")


@pytest.mark.parametrize(
    "payload",
    [
        {"name": "bad", "initial": "space", "duration_s": 1.0, "steps": []},
        {"name": "bad", "initial": "final", "duration_s": -1.0, "steps": []},
        {
            "name": "bad",
            "initial": "final",
            "duration_s": 10.0,
            "steps": [{"at": 5.0, "command": "REQUEST_LANDING", "params": {}},
                      {"at": 1.0, "command": "REQUEST_LANDING", "params": {}}],
        },
        {
            "name": "bad",
            "initial": "final",
            "duration_s": 10.0,
            "steps": [{"at": 0.0, "command": "TELEPORT", "params": {}}],
        },
    ],
)
def test_invalid_scenarios_raise(tmp_path, payload) -> None:
    path = tmp_path / "bad.json"
    path.write_text(json.dumps(payload), encoding="utf-8")

    with pytest.raises(ScenarioError):
        load_scenario(str(path))


# ---------------------------------------------------------------------------
# In-memory end-to-end
# ---------------------------------------------------------------------------

def test_nominal_landing_in_memory() -> None:
    scenario = load_scenario("nominal_landing")

    result = _run_pair(FAST, scenario)

    assert result.acks, "expected at least one command acknowledgement"
    assert any(ack.accepted for ack in result.acks)
    assert result.reports, "expected telemetry state reports"

    events = [event for report in result.reports for event in report.events]
    assert any(
        event.type is EventType.TOUCHDOWN_ARRESTED for event in events
    ), "the arrested landing event should appear in telemetry"
    assert result.reports[-1].sim_time >= scenario.duration_s


def test_case1_pattern_in_memory() -> None:
    scenario = load_scenario("case1_pattern")

    started = time.perf_counter()
    result = _run_pair(FAST, scenario)
    elapsed = time.perf_counter() - started
    assert elapsed < 3.0, f"CASE I e2e took {elapsed:.2f}s"

    assert any(ack.accepted for ack in result.acks)
    events = [event for report in result.reports for event in report.events]
    phases = [
        event.detail for event in events if event.type is EventType.PATTERN_PHASE
    ]
    assert phases == ["INITIAL", "BREAK", "DOWNWIND", "FINAL_TURN", "GROOVE"]
    assert any(event.type is EventType.LSO_CALL for event in events)
    assert any(event.type is EventType.TOUCHDOWN_ARRESTED for event in events)
    assert result.reports[-1].sim_time >= scenario.duration_s


# ---------------------------------------------------------------------------
# UDP loopback smoke test
# ---------------------------------------------------------------------------

def test_udp_loopback_smoke() -> None:
    # Short duration + gentle time scale keeps the datagram volume low enough
    # that UDP loopback is reliable on Windows.
    scenario = dataclasses.replace(load_scenario("nominal_landing"), duration_s=20.0)
    config = SimConfig(time_scale=50.0, telemetry_hz=2.0)

    async def main() -> CucsResult:
        vsm_endpoint = await open_udp_endpoint("127.0.0.1", 0)
        port = vsm_endpoint.local_addr[1]
        client_endpoint = await open_udp_endpoint(
            "127.0.0.1", 0, remote=("127.0.0.1", port)
        )
        service = VsmService(config)
        client = CucsClient(client_endpoint, config, scenario)

        vsm_task = asyncio.create_task(
            service.run(vsm_endpoint, duration_s=scenario.duration_s)
        )
        try:
            return await client.run(timeout_s=8.0)
        finally:
            vsm_task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await vsm_task
            await client_endpoint.close()
            await vsm_endpoint.close()

    result = asyncio.run(asyncio.wait_for(main(), 10.0))

    assert result.acks, "UDP round-trip should deliver an ack"
    assert result.reports, "UDP round-trip should deliver telemetry"


# ---------------------------------------------------------------------------
# VSM datagram handling details
# ---------------------------------------------------------------------------

def _make_command_message(
    adapter: StanagAdapter,
    command: Command,
    sequence: int,
) -> bytes:
    return encode(adapter.make_command(command, sequence=sequence))


def test_duplicate_and_out_of_order_sequences_dropped() -> None:
    service = VsmService(FAST)
    adapter = service.adapter
    command = Command(type=CommandType.REQUEST_LANDING, params={}, sequence=7)
    datagram = _make_command_message(adapter, command, sequence=7)

    first = service.handle_datagram(datagram)
    duplicate = service.handle_datagram(datagram)

    stale = service.handle_datagram(
        _make_command_message(adapter, command, sequence=3)
    )

    assert len(first) == 1
    assert duplicate == []
    assert stale == []
    ack_message = decode(first[0])
    assert ack_message.header.message_id == int(MessageId.COMMAND_ACK)


def test_malformed_and_unexpected_datagrams_ignored() -> None:
    service = VsmService(FAST)

    assert service.handle_datagram(b"definitely not json") == []
    assert service.handle_datagram(b"{}") == []
    assert service.handle_datagram(encode(service.adapter.make_state(
        service.bridge.state, 1
    ))) == []


def test_semantically_invalid_command_is_rejected_with_ack() -> None:
    service = VsmService(FAST)
    header = StanagHeader(
        cucs_id=1,
        vsm_id=1,
        vehicle_id=101,
        message_id=int(MessageId.MISSION_COMMAND),
        sequence=3,
        timestamp=time.time(),
    )
    message = StanagMessage(
        header=header,
        payload={
            "command": "SET_SPEED",
            "params": {"airspeed": 9999.0},
            "sequence": 3,
            "issued_at": 0.0,
        },
    )

    replies = service.handle_datagram(encode(message))

    assert len(replies) == 1
    ack_message = decode(replies[0])
    assert ack_message.header.message_id == int(MessageId.COMMAND_ACK)
    ack = service.adapter.parse_ack(ack_message)
    assert ack.accepted is False
    assert ack.reason.startswith("rejected:")


def test_telemetry_emitted_per_period_and_events_only_on_first() -> None:
    config = SimConfig(time_scale=1.0, telemetry_hz=2.0, dt=0.05)
    service = VsmService(config)
    adapter = service.adapter

    # Land request is accepted at t=0 and produces a CLEARANCE_GRANTED event.
    service.handle_datagram(
        _make_command_message(
            adapter,
            Command(type=CommandType.REQUEST_LANDING, params={}, sequence=1),
            sequence=1,
        )
    )

    datagrams = service.advance(1.0)  # sim_time 1.0 -> periods 0.0, 0.5, 1.0

    assert len(datagrams) == 3
    states = [adapter.parse_state(decode(d)) for d in datagrams]
    assert all(state.sim_time == pytest.approx(1.0) for state in states)
    assert any(
        event.type is EventType.CLEARANCE_GRANTED for event in states[0].events
    )
    assert all(state.events == () for state in states[1:])
````

## 47. `tests/test_flight.py`

````python
"""Tests for the dry-run flight model and the FlightGear text codec."""

from __future__ import annotations

import math
from dataclasses import replace

import pytest

from carrier_sim.config import NM, SimConfig
from carrier_sim.flight import (
    DryRunFlightModel,
    FGControls,
    FGState,
    FlightGearModel,
    FlightModel,
    format_control_line,
    format_state_line,
    parse_control_line,
    parse_state_line,
)
from carrier_sim.messages import (
    Clearance,
    Command,
    CommandType,
    DeckState,
    EventType,
    Mode,
)

CFG = SimConfig(time_scale=1.0)
DT = 0.05


def cmd(command_type: CommandType, params: dict | None = None, seq: int = 1) -> Command:
    return Command(type=command_type, params=params or {}, sequence=seq)


def advance(
    model: DryRunFlightModel, seconds: float
) -> tuple[list, object]:
    """Step ``seconds`` at ``DT``; return (all events, last report)."""
    events = []
    report = None
    for _ in range(int(round(seconds / DT))):
        model.step(DT)
        report = model.snapshot()
        events.extend(report.events)
    return events, report


def fresh(initial: str = "final") -> DryRunFlightModel:
    """A model reset to ``initial`` with the construction RESET event drained."""
    model = DryRunFlightModel(CFG)
    model.reset(initial)
    model.snapshot()
    return model


# ---------------------------------------------------------------------------
# reset
# ---------------------------------------------------------------------------

def test_final_reset_values() -> None:
    model = DryRunFlightModel(CFG)
    report = model.snapshot()
    assert report.mode is Mode.APPROACH
    assert report.x == pytest.approx(-3.0 * NM)
    assert report.altitude == pytest.approx(361.6, abs=5.0)
    assert report.airspeed == pytest.approx(CFG.approach_airspeed)
    assert report.ground_speed == pytest.approx(
        CFG.approach_airspeed - CFG.wind_over_deck
    )
    assert report.heading_deg == pytest.approx(90.0)
    assert report.flight_path_deg == pytest.approx(-CFG.glideslope_deg)
    assert report.gear_down is True
    assert report.flaps_deg == pytest.approx(30.0)
    assert report.throttle == pytest.approx(0.45)
    assert report.events and report.events[0].type is EventType.RESET


def test_deck_reset_values() -> None:
    report = fresh("deck").snapshot()
    assert report.mode is Mode.GROUND
    assert report.x == pytest.approx(-80.0)
    assert report.altitude == pytest.approx(CFG.deck_altitude)
    assert report.airspeed == 0.0
    assert report.ground_speed == 0.0
    assert report.heading_deg == pytest.approx(90.0)
    assert report.gear_down is True
    assert report.flaps_deg == 0.0


def test_airborne_reset_values() -> None:
    report = fresh("airborne").snapshot()
    assert report.mode is Mode.CRUISE
    assert report.x == pytest.approx(-8.0 * NM)
    assert report.altitude == pytest.approx(600.0)
    assert report.airspeed == pytest.approx(80.0)
    assert report.ground_speed == pytest.approx(68.0)
    assert report.gear_down is False


def test_unknown_initial_raises() -> None:
    model = DryRunFlightModel(CFG)
    with pytest.raises(ValueError):
        model.reset("moon")


def test_snapshot_drains_events() -> None:
    model = DryRunFlightModel(CFG)
    first = model.snapshot()
    assert [e.type for e in first.events] == [EventType.RESET]
    second = model.snapshot()
    assert second.events == ()


def test_implements_flight_model_protocol() -> None:
    assert isinstance(DryRunFlightModel(CFG), FlightModel)


# ---------------------------------------------------------------------------
# approach / clearance / touchdown
# ---------------------------------------------------------------------------

def test_request_landing_granted() -> None:
    model = fresh()
    ack = model.apply_command(cmd(CommandType.REQUEST_LANDING, seq=7))
    assert ack.accepted is True
    assert ack.reason == "cleared"
    assert ack.sequence == 7
    assert ack.command is CommandType.REQUEST_LANDING
    report = model.snapshot()
    assert model.carrier.clearance is Clearance.GRANTED
    assert report.mode is Mode.LANDING
    assert [e.type for e in report.events] == [EventType.CLEARANCE_GRANTED]


def test_second_request_already_cleared() -> None:
    model = fresh()
    model.apply_command(cmd(CommandType.REQUEST_LANDING, seq=1))
    model.snapshot()
    ack = model.apply_command(cmd(CommandType.REQUEST_LANDING, seq=2))
    assert ack.accepted is True
    assert ack.reason == "already cleared"
    assert model.snapshot().events == ()


def test_airborne_request_denied() -> None:
    model = fresh("airborne")
    ack = model.apply_command(cmd(CommandType.REQUEST_LANDING))
    assert ack.accepted is True
    assert ack.reason == "out of range"
    report = model.snapshot()
    assert model.carrier.clearance is Clearance.DENIED
    assert report.mode is Mode.CRUISE
    assert [e.type for e in report.events] == [EventType.CLEARANCE_DENIED]
    assert report.events[0].detail == "out of range"


def test_request_landing_on_deck_rejected() -> None:
    model = fresh("deck")
    ack = model.apply_command(cmd(CommandType.REQUEST_LANDING))
    assert ack.accepted is False
    assert ack.reason


def test_approach_sink_after_capture() -> None:
    model = fresh()
    model.apply_command(cmd(CommandType.REQUEST_LANDING))
    _, report = advance(model, 5.0)
    assert 3.0 <= report.sink_rate <= 3.6
    assert report.mode is Mode.LANDING


def test_nominal_landing_is_arrested() -> None:
    model = fresh()
    model.apply_command(cmd(CommandType.REQUEST_LANDING))
    model.apply_command(cmd(CommandType.SET_SPEED, {"airspeed": 65.0}, seq=2))
    events, report = advance(model, 130.0)

    arrests = [e for e in events if e.type is EventType.TOUCHDOWN_ARRESTED]
    assert len(arrests) == 1
    assert arrests[0].detail == "wire-2"
    assert 100.0 <= arrests[0].sim_time <= 112.0
    assert not [e for e in events if e.type is EventType.BOLTER]
    assert report.mode in (Mode.ROLLOUT, Mode.GROUND)
    assert report.altitude == pytest.approx(CFG.deck_altitude, abs=1.0)
    # The arrested aircraft must stop on the angled deck, not roll off the bow.
    assert CFG.touchdown_zone[0] <= report.x <= CFG.deck_x_max


def test_arrest_sets_deck_busy() -> None:
    model = fresh()
    model.apply_command(cmd(CommandType.REQUEST_LANDING))
    _, report = advance(model, 107.0)
    assert report.mode is Mode.ROLLOUT
    assert report.deck_state is DeckState.BUSY
    assert report.clearance is Clearance.NONE
    assert report.altitude == pytest.approx(CFG.deck_altitude)


def test_without_clearance_touchdown_bolters() -> None:
    model = fresh()
    events, report = advance(model, 130.0)
    bolters = [e for e in events if e.type is EventType.BOLTER]
    assert len(bolters) == 1
    assert bolters[0].detail == "no clearance"
    assert not [e for e in events if e.type is EventType.TOUCHDOWN_ARRESTED]
    assert report.mode is Mode.GO_AROUND
    assert report.deck_state is DeckState.CLEAR


def test_go_around_climbs() -> None:
    model = fresh()
    model.apply_command(cmd(CommandType.REQUEST_LANDING))
    _, before = advance(model, 50.0)
    ack = model.apply_command(cmd(CommandType.GO_AROUND, seq=2))
    assert ack.accepted is True
    report = model.snapshot()
    assert report.mode is Mode.GO_AROUND
    assert [e.type for e in report.events] == [EventType.GO_AROUND_INITIATED]
    assert model.carrier.clearance is Clearance.NONE
    assert model.carrier.deck_state is DeckState.CLEAR
    _, after = advance(model, 20.0)
    assert after.altitude > before.altitude + 20.0


def test_hard_landing_crashes() -> None:
    model = fresh()
    model.apply_command(cmd(CommandType.REQUEST_LANDING))
    model.snapshot()
    model._x = 30.0
    model._y = 0.0
    model._altitude = CFG.deck_altitude + 0.01
    model._flight_path = -20.0
    model.step(DT)
    report = model.snapshot()
    assert report.mode is Mode.CRASH
    assert [e.type for e in report.events] == [EventType.CRASH]
    assert report.events[0].detail == "hard landing"


def test_sea_crash() -> None:
    model = fresh("airborne")
    model._altitude = -1.0
    model.step(DT)
    report = model.snapshot()
    assert report.mode is Mode.CRASH
    assert report.events[0].type is EventType.CRASH
    assert report.events[0].detail == "sea"


# ---------------------------------------------------------------------------
# takeoff
# ---------------------------------------------------------------------------

def test_takeoff_gets_airborne() -> None:
    model = fresh("deck")
    ack = model.apply_command(cmd(CommandType.TAKEOFF))
    assert ack.accepted is True
    report = model.snapshot()
    assert report.mode is Mode.TAKEOFF
    assert [e.type for e in report.events] == [EventType.CATAPULT_LAUNCH]
    assert report.events[0].detail == "catapult"

    _, report = advance(model, 20.0)
    assert report.mode in (Mode.CLIMB, Mode.CRUISE)
    assert report.altitude > CFG.deck_altitude + 30.0
    assert report.deck_state is DeckState.CLEAR
    assert report.gear_down is False  # retracted above 60 m


def test_takeoff_rejected_when_airborne() -> None:
    model = fresh("airborne")
    ack = model.apply_command(cmd(CommandType.TAKEOFF))
    assert ack.accepted is False
    assert ack.reason


# ---------------------------------------------------------------------------
# command handling / ack semantics
# ---------------------------------------------------------------------------

def test_airborne_commands_accepted() -> None:
    model = fresh("airborne")
    cases = [
        (CommandType.SET_SPEED, {"airspeed": 90.0}),
        (CommandType.SET_HEADING, {"heading_deg": 45.0}),
        (CommandType.SET_ALTITUDE, {"altitude": 500.0}),
        (CommandType.NAV_TO, {"x": 1000.0, "y": 2000.0}),
        (CommandType.APPROACH, {}),
    ]
    for index, (command_type, params) in enumerate(cases, start=1):
        ack = model.apply_command(cmd(command_type, params, seq=index))
        assert ack.accepted is True, (command_type, ack)
        assert ack.sequence == index


def test_deck_commands_rejected() -> None:
    model = fresh("deck")
    cases = [
        (CommandType.SET_SPEED, {"airspeed": 90.0}),
        (CommandType.SET_HEADING, {"heading_deg": 45.0}),
        (CommandType.SET_ALTITUDE, {"altitude": 500.0}),
        (CommandType.NAV_TO, {"x": 0.0, "y": 0.0}),
        (CommandType.GO_AROUND, {}),
        (CommandType.APPROACH, {}),
    ]
    for command_type, params in cases:
        ack = model.apply_command(cmd(command_type, params))
        assert ack.accepted is False, command_type
        assert ack.reason


def test_invalid_command_params_rejected() -> None:
    model = fresh("airborne")
    bad_cases = [
        (CommandType.SET_SPEED, {"airspeed": "fast"}),
        (CommandType.SET_SPEED, {}),
        (CommandType.SET_SPEED, {"airspeed": True}),
        (CommandType.SET_HEADING, {"heading_deg": None}),
        (CommandType.SET_ALTITUDE, {}),
        (CommandType.NAV_TO, {"x": 1.0}),
        (CommandType.NAV_TO, {"x": "a", "y": "b"}),
    ]
    for command_type, params in bad_cases:
        ack = model.apply_command(cmd(command_type, params))
        assert ack.accepted is False, (command_type, params)
        assert ack.reason


def test_unknown_initial_on_reset_raises() -> None:
    model = fresh("airborne")
    with pytest.raises(ValueError):
        model.apply_command(cmd(CommandType.RESET, {"initial": "moon"}))


def test_reset_command_changes_mode() -> None:
    model = fresh("airborne")
    ack = model.apply_command(cmd(CommandType.RESET, {"initial": "deck"}, seq=3))
    assert ack.accepted is True
    assert model.snapshot().mode is Mode.GROUND


def test_unknown_command_type_rejected() -> None:
    model = fresh("airborne")
    weird = Command(type="BOGUS", params={}, sequence=9)  # type: ignore[arg-type]
    ack = model.apply_command(weird)
    assert ack.accepted is False
    assert ack.reason == "unknown command"


def test_crash_rejects_everything_but_reset() -> None:
    model = fresh("airborne")
    model._altitude = -1.0
    model.step(DT)
    model.snapshot()
    assert model.snapshot().mode is Mode.CRASH
    rejected = model.apply_command(cmd(CommandType.SET_SPEED, {"airspeed": 50.0}))
    assert rejected.accepted is False
    assert rejected.reason
    accepted = model.apply_command(cmd(CommandType.RESET, {"initial": "deck"}))
    assert accepted.accepted is True
    assert model.snapshot().mode is Mode.GROUND


def test_approach_keeps_landing_mode() -> None:
    model = fresh()
    model.apply_command(cmd(CommandType.REQUEST_LANDING))
    model.snapshot()
    ack = model.apply_command(cmd(CommandType.APPROACH, seq=2))
    assert ack.accepted is True
    assert model.snapshot().mode is Mode.LANDING


def test_nav_to_turns_heading() -> None:
    model = fresh("airborne")
    model.apply_command(cmd(CommandType.NAV_TO, {"x": 0.0, "y": 1000.0}))
    _, report = advance(model, 3.0)
    # Target is north of the aircraft: heading decreases from 90.
    assert 80.0 < report.heading_deg < 90.0


def test_set_speed_override_and_reapproach() -> None:
    model = fresh()
    model.apply_command(cmd(CommandType.SET_SPEED, {"airspeed": 55.0}, seq=1))
    _, report = advance(model, 10.0)
    assert report.airspeed == pytest.approx(55.0, abs=1.0)
    model.apply_command(cmd(CommandType.APPROACH, seq=2))
    _, report = advance(model, 10.0)
    assert report.airspeed == pytest.approx(CFG.approach_airspeed, abs=1.0)


def test_step_rejects_bad_dt() -> None:
    model = fresh()
    with pytest.raises(ValueError):
        model.step(0.0)
    with pytest.raises(ValueError):
        model.step(-1.0)


# ---------------------------------------------------------------------------
# FlightGear text codec
# ---------------------------------------------------------------------------

def _sample_state() -> FGState:
    return FGState(
        altitude_ft=1000.0,
        latitude_deg=10.5,
        longitude_deg=-20.25,
        airspeed_kt=150.0,
        vertical_speed_fpm=-500.0,
        heading_deg=95.0,
        pitch_deg=2.0,
        roll_deg=-1.0,
        gear_down=True,
        flaps_deg=15.0,
        throttle=0.7,
    )


def test_fg_state_roundtrip() -> None:
    state = _sample_state()
    line = format_state_line(state)
    assert len(line.split()) == 11
    parsed = parse_state_line("  " + line + "  \n")
    assert parsed == state


def test_fg_state_unit_properties() -> None:
    state = _sample_state()
    assert state.altitude_m == pytest.approx(304.8)
    assert state.airspeed_mps == pytest.approx(150.0 * 0.514444)
    assert state.sink_rate_mps == pytest.approx(500.0 * 0.00508)


def test_fg_state_bad_lines() -> None:
    with pytest.raises(ValueError):
        parse_state_line("1 2 3")
    with pytest.raises(ValueError):
        parse_state_line("4 0 0 0 0 0 0 0 2 0 0")
    with pytest.raises(ValueError):
        parse_state_line("x 0 0 0 0 0 0 0 0 0 0")


def test_fg_gear_flag_roundtrip() -> None:
    state = _sample_state()
    down = parse_state_line(format_state_line(state))
    assert down.gear_down is True
    up_state = replace(state, gear_down=False)
    up = parse_state_line(format_state_line(up_state))
    assert up.gear_down is False


def test_fg_control_roundtrip() -> None:
    controls = FGControls(
        throttle=0.8,
        elevator=0.1,
        aileron=-0.05,
        rudder=0.02,
        gear_down=True,
        flaps_deg=20.0,
    )
    data = format_control_line(controls)
    assert isinstance(data, bytes)
    assert data.endswith(b"\n")
    assert data.decode("ascii").strip().count(" ") == 5
    assert parse_control_line(data.decode("ascii")) == controls


def test_fg_control_bad_line() -> None:
    with pytest.raises(ValueError):
        parse_control_line("0.5 0.0 0.0")
    with pytest.raises(ValueError):
        parse_control_line("0.5 0.0 0.0 0.0 2 10")


def test_fg_model_update_and_snapshot() -> None:
    model = FlightGearModel(CFG)
    model.snapshot()  # drain RESET
    state = FGState(
        altitude_ft=656.0,
        latitude_deg=0.0,
        longitude_deg=0.0,
        airspeed_kt=150.0,
        vertical_speed_fpm=-500.0,
        heading_deg=90.0,
        pitch_deg=3.0,
        roll_deg=0.0,
        gear_down=True,
        flaps_deg=30.0,
        throttle=0.45,
    )
    model.update_state(state)
    report = model.snapshot()
    assert report.altitude == pytest.approx(state.altitude_m)
    assert report.sink_rate == pytest.approx(state.sink_rate_mps)
    assert report.airspeed == pytest.approx(state.airspeed_mps)
    assert report.x == pytest.approx(0.0)
    assert report.y == pytest.approx(0.0)
    assert report.mode is Mode.APPROACH


def test_fg_model_local_offset_east() -> None:
    model = FlightGearModel(CFG)
    # 0.01 deg of longitude at the equator ~= 1111.9 m east.
    state = replace(_sample_state(), latitude_deg=0.0, longitude_deg=0.01)
    model.update_state(state)
    report = model.snapshot()
    assert report.x == pytest.approx(math.radians(0.01) * 6371000.0, rel=1e-3)
    assert report.y == pytest.approx(0.0, abs=1e-3)


def test_fg_model_request_landing_granted() -> None:
    model = FlightGearModel(CFG)
    model.snapshot()
    state = replace(_sample_state(), latitude_deg=0.0, longitude_deg=0.0)
    model.update_state(state)
    ack = model.apply_command(cmd(CommandType.REQUEST_LANDING))
    assert ack.accepted is True
    assert ack.reason == "cleared"
    report = model.snapshot()
    assert report.mode is Mode.LANDING
    assert report.clearance is Clearance.GRANTED
    assert report.deck_state is DeckState.BUSY


def test_fg_model_request_landing_denied_far() -> None:
    model = FlightGearModel(CFG)
    model.reset("airborne")
    model.snapshot()
    ack = model.apply_command(cmd(CommandType.REQUEST_LANDING))
    assert ack.accepted is True
    assert ack.reason == "out of range"
    report = model.snapshot()
    assert report.clearance is Clearance.DENIED
    assert [e.type for e in report.events] == [EventType.CLEARANCE_DENIED]


def test_fg_model_reset_none_initial_defaults_to_final() -> None:
    model = FlightGearModel(CFG)
    model.reset("deck")
    ack = model.apply_command(cmd(CommandType.RESET, {"initial": None}))
    assert ack.accepted is True
    assert model.snapshot().mode is Mode.APPROACH


def test_fg_model_go_around_and_step() -> None:
    model = FlightGearModel(CFG)
    model.snapshot()
    model.apply_command(cmd(CommandType.APPROACH))
    assert model.snapshot().mode is Mode.APPROACH
    ack = model.apply_command(cmd(CommandType.GO_AROUND, seq=2))
    assert ack.accepted is True
    report = model.snapshot()
    assert report.mode is Mode.GO_AROUND
    assert [e.type for e in report.events] == [EventType.GO_AROUND_INITIATED]
    model.step(0.5)
    assert model.snapshot().sim_time == pytest.approx(0.5)
    with pytest.raises(ValueError):
        model.step(-0.1)


def test_unsupported_guidance_is_rejected_instead_of_silently_ignored() -> None:
    model = fresh("final")
    assert model.apply_command(cmd(CommandType.SET_HEADING, {"heading_deg": 0})).accepted is False
    assert model.apply_command(cmd(CommandType.SET_ALTITUDE, {"altitude": 500})).accepted is False
    assert model.apply_command(cmd(CommandType.NAV_TO, {"x": 1000, "y": 1000})).accepted is False
    assert model.apply_command(cmd(CommandType.SET_SPEED, {"airspeed": 70})).accepted is True

    deck = fresh("deck")
    assert deck.apply_command(cmd(CommandType.TAKEOFF)).accepted
    advance(deck, 5.0)
    assert deck.mode is Mode.CLIMB
    assert deck.apply_command(cmd(CommandType.SET_SPEED, {"airspeed": 140})).accepted is False
    assert deck.apply_command(cmd(CommandType.SET_ALTITUDE, {"altitude": 1000})).accepted is False
    assert deck.apply_command(cmd(CommandType.NAV_TO, {"x": 100, "y": 100})).accepted is False
    assert deck.apply_command(cmd(CommandType.SET_HEADING, {"heading_deg": 180})).accepted is True


def test_go_around_retracts_gear_and_flaps() -> None:
    model = fresh("final")
    assert model.apply_command(cmd(CommandType.REQUEST_LANDING)).accepted
    advance(model, 5.0)
    assert model.apply_command(cmd(CommandType.GO_AROUND)).accepted
    _, report = advance(model, 90.0)
    assert report.mode is Mode.CRUISE
    assert report.gear_down is False
    assert report.flaps_deg == pytest.approx(0.0)


def test_deck_busy_at_touchdown_forces_bolter() -> None:
    model = fresh("final")
    assert model.apply_command(cmd(CommandType.REQUEST_LANDING)).accepted
    model.carrier.set_busy()
    events, _ = advance(model, 120.0)
    types = [event.type for event in events]
    assert EventType.BOLTER in types
    assert EventType.TOUCHDOWN_ARRESTED not in types


def test_takeoff_after_arrest_uses_catapult_start_and_end_speed() -> None:
    model = fresh("final")
    assert model.apply_command(cmd(CommandType.REQUEST_LANDING)).accepted
    advance(model, 120.0)
    assert model.mode is Mode.GROUND
    assert model.apply_command(cmd(CommandType.TAKEOFF)).accepted
    _, report = advance(model, 5.0)
    assert report.mode is Mode.CLIMB
    assert report.airspeed >= CFG.catapult_end_speed - 1e-6
````

## 48. `tests/test_ops.py`

````python
"""Tests for the SQLite ops store, rules, catapult model and ops web API."""

from __future__ import annotations

import collections
import contextlib
import http.client
import json
import random
import socket
import threading
import time
from pathlib import Path
from typing import Iterator

import pytest

from carrier_sim.ops import (
    FakeEventGenerator,
    OpsStore,
    RULE_VERSION,
    SortieDirector,
    simulate_catapult,
)
from carrier_sim.ops_demos import DEMO_SCRIPTS, ScriptedDemoDirector
from carrier_sim.web import create_server


# --------------------------------------------------------------- model tests
def test_steam_default_is_go() -> None:
    result = simulate_catapult("steam", 46000, 27, pressure_psi=3800)
    assert result["decision"] == "GO"
    assert result["warnings"] == []
    assert 130.0 < result["end_speed_kt"] < 200.0
    assert 1.0 < result["peak_g"] < result["max_g"]
    assert result["drive"] == "3800 PSI"
    assert result["stroke_m"] == 95.0


def test_emals_uses_energy_drive() -> None:
    result = simulate_catapult("EMALS", 46000, 27, energy_mj=80)
    assert result["mode"] == "emals"
    assert result["drive"] == "80 MJ"
    assert result["decision"] == "GO"
    assert result["end_speed_kt"] == pytest.approx(150.4, abs=0.2)


def test_low_pressure_and_low_wod_are_no_go() -> None:
    result = simulate_catapult("steam", 56000, 10, pressure_psi=3000)
    assert result["decision"] == "NO-GO"
    assert "END SPEED BELOW MINIMUM" in result["warnings"]
    assert "LOW WOD" in result["warnings"]


def test_excessive_peak_g_is_no_go() -> None:
    result = simulate_catapult("steam", 40000, 40, pressure_psi=5000)
    assert result["decision"] == "NO-GO"
    assert "PEAK G ABOVE LIMIT" in result["warnings"]
    assert result["peak_g"] > result["max_g"]


def test_model_clamps_hostile_inputs() -> None:
    result = simulate_catapult("steam", "not-a-number", None, pressure_psi="?", energy_mj=[])
    assert isinstance(result["end_speed_kt"], float)
    assert isinstance(result["peak_g"], float)
    assert 2000.0 <= result["weight_lb"] <= 80000.0

    big = simulate_catapult("steam", 1e9, 1e9, pressure_psi=1e9)
    assert 20000.0 <= big["weight_lb"] <= 80000.0
    assert 0.0 <= big["wod_kt"] <= 45.0


# --------------------------------------------------------------- store tests
@pytest.fixture()
def store(tmp_path: Path) -> Iterator[OpsStore]:
    db = OpsStore(tmp_path / "ops.db")
    try:
        yield db
    finally:
        db.close()


def test_store_seeds_reference_data(store: OpsStore, tmp_path: Path) -> None:
    assert (tmp_path / "ops.db").exists()
    assert len(store.aircraft()) == 10
    assert len(store.pilots()) == 8
    assert len(store.missions()) == 6
    assert {rule["name"] for rule in store.rules()} >= {
        "waveoff_detection", "autograde_lso", "danger_close_cas",
    }
    summary = store.summary()
    assert summary["db"]["events"] == 0
    assert summary["db"]["catapult_runs"] == 0
    assert summary["rule_pack"] == RULE_VERSION


def test_ingest_escalates_waveoff_and_is_idempotent(store: OpsStore) -> None:
    raw = {
        "event_id": "evt-test-waveoff",
        "type": "waveoff",
        "source": "lso",
        "mission_id": "M-2041",
        "aircraft_id": "FA18-112",
        "pilot_id": "P-019",
        "phase": "final",
        "payload": {"reason": "LINEUP"},
    }
    event = store.ingest(raw)
    assert event["type"] == "WAVEOFF"
    assert event["source"] == "LSO"
    assert event["severity"] == "warning"
    assert event["duplicate"] is False

    again = store.ingest(raw)
    assert again["duplicate"] is True

    rows = store.events()
    assert len(rows) == 1
    assert rows[0]["payload"]["reason"] == "LINEUP"
    assert store.summary()["counts"]["by_severity"] == {"warning": 1}


def test_arrest_grade_and_recovery_aggregate(store: OpsStore) -> None:
    ok = store.ingest({
        "type": "ARREST", "phase": "TOUCHDOWN",
        "payload": {"wire": 3, "sink_fpm": 700},
    })
    assert ok["payload"]["grade"] == "OK"
    cut = store.ingest({
        "type": "ARREST", "phase": "TOUCHDOWN",
        "payload": {"wire": 4, "sink_fpm": 900},
    })
    assert cut["payload"]["grade"] == "OK CUT"

    store.ingest({"type": "WAVEOFF", "payload": {"reason": "LINEUP"}})
    store.ingest({"type": "BOLTER", "payload": {"reason": "MISSED WIRES"}})
    recovery = store.summary()["recovery"]
    assert recovery == {
        "passes": 4, "arrest": 2, "waveoff": 1, "bolter": 1, "boarding_rate": 50.0,
    }


def test_catapult_event_records_run(store: OpsStore) -> None:
    event = store.ingest({
        "type": "CATAPULT_LAUNCH",
        "mission_id": "M-2041",
        "aircraft_id": "FA18-112",
        "payload": {
            "mode": "steam", "weight_lb": 46000, "wod_kt": 27,
            "pressure_psi": 3800, "stroke_m": 95,
        },
    })
    payload = event["payload"]
    assert payload["decision"] == "GO"
    assert payload["rule_flags"] == ["CATAPULT_GO"]
    assert event["severity"] == "info"

    runs = store.catapult_runs()
    assert len(runs) == 1
    assert runs[0]["run_id"] == event["event_id"]
    assert runs[0]["end_speed_kt"] == payload["end_speed_kt"]
    assert store.summary()["db"]["catapult_runs"] == 1


def test_cas_danger_close_rule(store: OpsStore) -> None:
    close = store.ingest({
        "type": "CAS_BRIEF", "source": "FAC",
        "payload": {"target": "TECHNICAL", "friendlies": {"distance_m": 220}},
    })
    assert close["payload"]["danger_close"] is True
    assert close["severity"] == "warning"
    assert "DANGER_CLOSE" in close["payload"]["rule_flags"]

    safe = store.ingest({
        "type": "CAS_BRIEF", "source": "FAC",
        "payload": {"target": "TECHNICAL", "friendlies": {"distance_m": 800}},
    })
    assert "danger_close" not in safe["payload"]
    assert safe["severity"] == "info"


def test_events_filter_and_limit(store: OpsStore) -> None:
    for index in range(5):
        store.ingest({
            "event_id": f"evt-{index}", "type": "BALL_CALL",
            "source": "SIM", "payload": {"glideslope_error_deg": index / 10},
        })
    store.ingest({"event_id": "evt-wo", "type": "WAVEOFF", "payload": {}})
    assert len(store.events(limit=3)) == 3
    assert [row["type"] for row in store.events(type_="WAVEOFF")] == ["WAVEOFF"]
    assert len(store.events(source="SIM", limit=10)) == 5


def test_ingest_rejects_non_objects(store: OpsStore) -> None:
    with pytest.raises(ValueError):
        store.ingest(["not", "an", "event"])  # type: ignore[arg-type]


def test_subscriber_receives_processed_event(store: OpsStore) -> None:
    seen: list[dict] = []
    store.subscribe(seen.append)
    store.ingest({"type": "WAVEOFF", "payload": {"reason": "GLIDESLOPE"}})
    assert len(seen) == 1
    assert seen[0]["severity"] == "warning"
    assert seen[0]["payload"]["reason"] == "GLIDESLOPE"


def test_fake_generator_writes_mixed_events(store: OpsStore) -> None:
    processed: list[dict] = []
    fake = FakeEventGenerator(store, seed=3, rate=20.0, on_event=processed.append)
    fake.start()
    try:
        deadline = time.monotonic() + 5.0
        while time.monotonic() < deadline and len(store.events(limit=50)) < 5:
            time.sleep(0.02)
    finally:
        fake.stop()
    assert fake.running is False
    rows = store.events(limit=50)
    assert len(rows) >= 5
    assert len(processed) >= 5
    valid = {
        "CATAPULT_LAUNCH", "CHECK_IN", "BALL_CALL", "LSO_CALL", "WAVEOFF",
        "BOLTER", "ARREST", "CAS_BRIEF", "DECK_FOUL", "MAINT_DISCREPANCY",
        "TELEMETRY", "DECK_MOVE",
    }
    assert {row["type"] for row in rows} <= valid
    assert all(row["source"] in {"SIM", "FAC", "DECK", "MAINT", "LSO"} for row in rows)


def test_sortie_director_complete_coherent_cycles(tmp_path: Path) -> None:
    store = OpsStore(tmp_path / "ops.db")
    now = [0.0]
    director = SortieDirector(store, random.Random(5), clock=lambda: now[0])
    events: list[dict] = []
    try:
        for _ in range(500):
            now[0] += 1.0
            events.append(director.next_event())
    finally:
        store.close()

    lifecycle = collections.defaultdict(list)
    for event in events:
        if event["type"] != "TELEMETRY":
            lifecycle[event["aircraft_id"]].append(event)

    assert len(lifecycle) >= 5
    completed = 0
    for sequence in lifecycle.values():
        types = [event["type"] for event in sequence]
        assert "CATAPULT_LAUNCH" in types
        for index, type_ in enumerate(types):
            if type_ in {"WAVEOFF", "BOLTER"}:
                # A go-around must be followed by a new approach, never a launch.
                following = types[index + 1:]
                next_meaningful = next(
                    (item for item in following if item not in {"TELEMETRY"}), None
                )
                if index + 1 < len(types):
                    assert next_meaningful == "BALL_CALL", (types, index)
            if type_ == "CATAPULT_LAUNCH":
                if "WAVEOFF" in types[:index] or "BOLTER" in types[:index]:
                    last_go = max(
                        (i for i, t in enumerate(types[:index]) if t in {"WAVEOFF", "BOLTER"}),
                        default=-1,
                    )
                    last_arrest = max(
                        (i for i, t in enumerate(types[:index]) if t == "ARREST"),
                        default=-1,
                    )
                    assert last_arrest > last_go, types
        if "ARREST" in types and types.index("CATAPULT_LAUNCH") < types.index("ARREST"):
            completed += 1
    assert completed >= 3

    telemetry = [event for event in events if event["type"] == "TELEMETRY"]
    assert telemetry
    state = telemetry[0]["payload"]["state"]
    for key in (
        "aircraft_type", "callsign", "speed_kt", "alt_ft", "vsi_fpm",
        "aoa_deg", "g", "throttle_pct", "fuel_pct", "heading_deg",
        "bank_deg", "pitch_deg", "glideslope_error_deg", "lineup_m",
        "gear", "flaps", "loadout", "damage", "clearance",
    ):
        assert key in state


# ------------------------------------------------------------------ web tests
def _request(
    port: int, method: str, path: str, body: dict | bytes | None = None
) -> tuple[int, dict[str, str], bytes]:
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        payload: bytes | None
        if isinstance(body, bytes):
            payload = body
        elif body is None:
            payload = None
        else:
            payload = json.dumps(body).encode("utf-8")
        conn.request(method, path, body=payload, headers={"Content-Type": "application/json"})
        response = conn.getresponse()
        return response.status, dict(response.getheaders()), response.read()
    finally:
        conn.close()


def _json(data: bytes) -> dict:
    return json.loads(data.decode("utf-8"))


@contextlib.contextmanager
def running_ops_dashboard() -> Iterator[tuple[int, object]]:
    httpd, app = create_server(
        "127.0.0.1", 0, "case1_pattern", 20.0, ops_db_path=":memory:"
    )
    port = httpd.server_address[1]
    thread = threading.Thread(
        target=httpd.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True
    )
    thread.start()
    try:
        yield port, app
    finally:
        app.shutdown()
        httpd.shutdown()
        thread.join(timeout=3.0)
        httpd.server_close()


def _wait_for(predicate, timeout: float = 5.0, interval: float = 0.02):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        value = predicate()
        if value:
            return value
        time.sleep(interval)
    return predicate()


def test_ops_console_assets_are_served() -> None:
    with running_ops_dashboard() as (port, _app):
        status, headers, body = _request(port, "GET", "/ops")
        assert status == 200
        assert "text/html" in headers["Content-Type"]
        text = body.decode("utf-8")
        assert "舰载机作业控制台" in text
        assert "https://" not in text

        status, headers, body = _request(port, "GET", "/ops/console.js")
        assert status == 200
        assert "javascript" in headers["Content-Type"]
        assert b"EventSource" in body
        assert b"/api/ops/stream" in body

        status, headers, _ = _request(port, "GET", "/ops/console.css")
        assert status == 200
        assert "css" in headers["Content-Type"]


def test_sortie_director_snapshot_and_commands(tmp_path: Path) -> None:
    store = OpsStore(tmp_path / "ops.db")
    now = [0.0]
    director = SortieDirector(store, random.Random(5), clock=lambda: now[0])
    try:
        snapshot = director.snapshot_entities()
        assert len(snapshot) == 10
        assert {"aircraft_id", "callsign", "phase", "state"} <= set(snapshot[0])
        assert snapshot[0]["state"]["phase"] == snapshot[0]["phase"]

        approach = None
        for _ in range(240):
            now[0] += 1.0
            director.next_event()
            snapshot = director.snapshot_entities()
            approach = next(
                (item for item in snapshot
                 if item["phase"] in {"FINAL", "APPROACH", "GROOVE"}),
                None,
            )
            if approach:
                break
        assert approach is not None

        cleared = director.force_clearance(approach["aircraft_id"])
        assert cleared is not None
        assert cleared["type"] == "LSO_CALL"
        assert cleared["payload"]["call"] == "ROGER BALL"

        waveoff = director.force_waveoff(approach["aircraft_id"], "CONTROL")
        assert waveoff is not None
        assert waveoff["type"] == "WAVEOFF"
        updated = director.snapshot_entities()
        target = next(
            item for item in updated if item["aircraft_id"] == approach["aircraft_id"]
        )
        assert target["phase"] == "GO_AROUND"
        assert target["state"]["clearance"] == "WAVEOFF"

        deck = next((item for item in updated if item["phase"] == "DECK"), None)
        if deck:
            assert director.force_launch(deck["aircraft_id"]) is True
        assert director.force_launch(approach["aircraft_id"]) is False
    finally:
        store.close()


def test_ops_entities_endpoint_without_feed() -> None:
    with running_ops_dashboard() as (port, _app):
        status, _, body = _request(port, "GET", "/api/ops/entities")
        assert status == 200
        data = _json(body)
        assert data["running"] is False
        assert len(data["entities"]) == 10
        assert {"aircraft_id", "callsign", "phase", "state"} <= set(data["entities"][0])


def test_sortie_director_hangar_queue_auto_and_manual(tmp_path: Path) -> None:
    store = OpsStore(tmp_path / "ops.db")
    now = [0.0]
    director = SortieDirector(store, random.Random(5), clock=lambda: now[0])
    try:
        initial = director.snapshot_entities()
        assert any(item["phase"] == "HANGAR" for item in initial)

        events: list[dict] = []
        for _ in range(160):
            now[0] += 1.0
            events.append(director.next_event())
        assert any(e["type"] == "DECK_MOVE" and e["payload"]["direction"] == "up"
                   for e in events if e.get("type") != "TELEMETRY")
        assert any(e["type"] == "CATAPULT_LAUNCH" for e in events)
        launches = [i for i, e in enumerate(events)
                    if e.get("type") == "CATAPULT_LAUNCH"]
        assert all(b - a >= 3 for a, b in zip(launches, launches[1:]))

        assert director.set_auto_ops(False) is False
        snapshot = director.snapshot_entities()
        hangar = next(item for item in snapshot if item["phase"] == "HANGAR")
        for _ in range(30):
            now[0] += 1.0
            director.next_event()
        still = next(item for item in director.snapshot_entities()
                     if item["aircraft_id"] == hangar["aircraft_id"])
        assert still["phase"] == "HANGAR"

        up = director.force_to_deck(hangar["aircraft_id"])
        assert up is not None and up["type"] == "DECK_MOVE"
        assert up["payload"]["direction"] == "up"
        after = next(item for item in director.snapshot_entities()
                     if item["aircraft_id"] == hangar["aircraft_id"])
        assert after["phase"] == "DECK"

        down = director.force_to_hangar(hangar["aircraft_id"])
        assert down is not None and down["payload"]["direction"] == "down"
        after = next(item for item in director.snapshot_entities()
                     if item["aircraft_id"] == hangar["aircraft_id"])
        assert after["phase"] == "HANGAR"

        director.set_auto_ops(True)
        assert director.auto_ops is True
    finally:
        store.close()


def test_ops_command_requires_running_feed() -> None:
    with running_ops_dashboard() as (port, _app):
        status, _, body = _request(
            port, "POST", "/api/ops/command",
            {"aircraft_id": "FA18-112", "action": "waveoff"},
        )
        assert status == 400
        assert _json(body)["ok"] is False


def test_ops_summary_and_reference_tables() -> None:
    with running_ops_dashboard() as (port, _app):
        status, _, body = _request(port, "GET", "/api/ops/summary")
        assert status == 200
        summary = _json(body)
        assert summary["db"]["path"] == ":memory:"
        assert summary["counts"]["total"] == 0
        assert summary["rule_pack"] == RULE_VERSION

        status, _, body = _request(port, "GET", "/api/ops/aircraft")
        assert status == 200
        assert len(_json(body)["aircraft"]) == 10

        status, _, body = _request(port, "GET", "/api/ops/pilots")
        assert len(_json(body)["pilots"]) == 8

        status, _, body = _request(port, "GET", "/api/ops/missions")
        assert len(_json(body)["missions"]) == 6

        status, _, body = _request(port, "GET", "/api/ops/pipeline")
        assert status == 200
        pipeline = _json(body)
        assert pipeline["ok"] is True
        assert pipeline["tables"]["aircraft"] == 10
        assert len(pipeline["rules"]) == 5


def test_ops_ingest_is_persisted_and_deduplicated() -> None:
    with running_ops_dashboard() as (port, _app):
        raw = {
            "event_id": "evt-api-1",
            "type": "WAVEOFF",
            "source": "LSO",
            "aircraft_id": "FA18-112",
            "mission_id": "M-2041",
            "phase": "FINAL",
            "payload": {"reason": "GLIDESLOPE"},
        }
        status, _, body = _request(port, "POST", "/api/ops/ingest", raw)
        assert status == 202
        event = _json(body)["event"]
        assert event["severity"] == "warning"
        assert event["payload"]["reason"] == "GLIDESLOPE"

        duplicate = _request(port, "POST", "/api/ops/ingest", raw)
        assert duplicate[0] == 202
        assert _json(duplicate[2])["event"]["duplicate"] is True

        status, _, body = _request(port, "GET", "/api/ops/events?limit=10")
        assert status == 200
        events = _json(body)["events"]
        assert len(events) == 1
        assert events[0]["event_id"] == "evt-api-1"

        status, _, body = _request(port, "GET", "/api/ops/summary")
        assert _json(body)["counts"]["total"] == 1

        bad = _request(port, "POST", "/api/ops/ingest", b"[1,2,3]")
        assert bad[0] == 400


def test_ops_catapult_simulate_endpoint() -> None:
    with running_ops_dashboard() as (port, _app):
        status, _, body = _request(port, "POST", "/api/ops/catapult/simulate", {
            "mode": "steam", "weight_lb": 46000, "wod_kt": 27, "pressure_psi": 3800,
        })
        assert status == 200
        result = _json(body)["result"]
        assert result["decision"] == "GO"

        status, _, body = _request(port, "POST", "/api/ops/catapult/simulate", {
            "mode": "emals", "weight_lb": 46000, "wod_kt": 27, "energy_mj": 80,
        })
        assert _json(body)["result"]["drive"] == "80 MJ"

        status, _, body = _request(port, "POST", "/api/ops/catapult/simulate", {
            "mode": "steam", "weight_lb": 56000, "wod_kt": 10, "pressure_psi": 3000,
        })
        assert _json(body)["result"]["decision"] == "NO-GO"

        for bad_mode in ("banana", None, 123):
            status, _, body = _request(port, "POST", "/api/ops/catapult/simulate", {
                "mode": bad_mode, "weight_lb": 46000, "wod_kt": 27,
            })
            assert status == 400
            assert "error" in _json(body)


def test_catapult_unknown_mode_rejected() -> None:
    for bad_mode in ("hydraulic", "", None):
        with pytest.raises(ValueError):
            simulate_catapult(bad_mode, 46000, 27)  # type: ignore[arg-type]


def test_ops_fake_generator_start_stop() -> None:
    with running_ops_dashboard() as (port, _app):
        status, _, body = _request(port, "POST", "/api/ops/fake",
                                   {"action": "start", "rate": 20, "seed": 5})
        assert status == 200
        assert _json(body)["fake"]["running"] is True

        def _at_least_two() -> int | None:
            total = _json(_request(port, "GET", "/api/ops/summary")[2])["counts"]["total"]
            return total if total >= 2 else None

        total = _wait_for(_at_least_two, timeout=5.0)
        assert total and total >= 2

        status, _, body = _request(port, "POST", "/api/ops/fake", {"action": "stop"})
        assert status == 200
        assert _json(body)["fake"]["running"] is False

        bad = _request(port, "POST", "/api/ops/fake", {"action": "explode"})
        assert bad[0] == 400


def test_ops_stream_does_not_duplicate_fake_events() -> None:
    with running_ops_dashboard() as (port, _app):
        sock = socket.create_connection(("127.0.0.1", port), timeout=6.0)
        try:
            sock.sendall(
                b"GET /api/ops/stream HTTP/1.1\r\nHost: 127.0.0.1\r\n"
                b"Accept: text/event-stream\r\n\r\n"
            )
            buffer = b""
            frames: list[dict] = []
            headers_done = False
            deadline = time.monotonic() + 3.0
            while time.monotonic() < deadline and not headers_done:
                buffer += sock.recv(8192)
                if b"\r\n\r\n" in buffer:
                    _, buffer = buffer.split(b"\r\n\r\n", 1)
                    headers_done = True
            assert headers_done

            assert _request(
                port, "POST", "/api/ops/fake", {"action": "start", "rate": 10, "seed": 9}
            )[0] == 200

            sock.settimeout(0.3)
            deadline = time.monotonic() + 1.8
            while time.monotonic() < deadline:
                try:
                    buffer += sock.recv(8192)
                except socket.timeout:
                    continue
                while b"\n\n" in buffer:
                    part, buffer = buffer.split(b"\n\n", 1)
                    for line in part.split(b"\n"):
                        if line.startswith(b"data: "):
                            frames.append(json.loads(line[6:].decode("utf-8")))
            assert _request(port, "POST", "/api/ops/fake", {"action": "stop"})[0] == 200

            events = [
                frame["event"] for frame in frames if frame.get("type") == "ops_event"
            ]
            assert len(events) >= 2
            ids = [event["event_id"] for event in events]
            assert len(ids) == len(set(ids))
        finally:
            sock.close()


def test_ops_stream_emits_meta_and_ingested_event() -> None:
    with running_ops_dashboard() as (port, _app):
        sock = socket.create_connection(("127.0.0.1", port), timeout=6.0)
        try:
            sock.sendall(
                b"GET /api/ops/stream HTTP/1.1\r\nHost: 127.0.0.1\r\n"
                b"Accept: text/event-stream\r\n\r\n"
            )
            buffer = b""
            frames: list[dict] = []
            headers_done = False
            deadline = time.monotonic() + 6.0
            posted = False
            while time.monotonic() < deadline:
                chunk = sock.recv(8192)
                if not chunk:
                    break
                buffer += chunk
                if not headers_done and b"\r\n\r\n" in buffer:
                    header_blob, buffer = buffer.split(b"\r\n\r\n", 1)
                    assert b"200" in header_blob.split(b"\r\n")[0]
                    assert b"text/event-stream" in header_blob
                    headers_done = True
                if not headers_done:
                    continue
                while b"\n\n" in buffer:
                    part, buffer = buffer.split(b"\n\n", 1)
                    for line in part.split(b"\n"):
                        if line.startswith(b"data: "):
                            frames.append(json.loads(line[6:].decode("utf-8")))
                types = [frame.get("type") for frame in frames]
                if "ops_meta" in types and not posted:
                    status, _, _ = _request(port, "POST", "/api/ops/ingest", {
                        "type": "WAVEOFF", "payload": {"reason": "LINEUP"},
                    })
                    assert status == 202
                    posted = True
                if "ops_meta" in types and "ops_event" in types:
                    break
            types = [frame.get("type") for frame in frames]
            assert "ops_meta" in types
            assert "ops_event" in types
            meta = next(frame for frame in frames if frame["type"] == "ops_meta")
            assert meta["summary"]["db"]["path"] == ":memory:"
            assert meta["pipeline"]["rule_pack"] == RULE_VERSION
        finally:
            sock.close()


def test_director_seed_actions_are_handled_and_forced_launches_are_spaced(
    tmp_path: Path,
) -> None:
    store = OpsStore(tmp_path / "ops.db")
    now = [0.0]
    director = SortieDirector(store, random.Random(5), clock=lambda: now[0])
    try:
        initial = director.snapshot_entities()
        assert all(item.get("action") != "BALL_CALL" for item in initial)

        director.set_auto_ops(False)
        deck = [item for item in director.snapshot_entities()
                if item["phase"] == "DECK"]
        for item in director.snapshot_entities():
            if len(deck) >= 2:
                break
            if item["phase"] in {"HANGAR", "MAINT"}:
                director.force_to_deck(item["aircraft_id"])
                deck = [d for d in director.snapshot_entities()
                        if d["phase"] == "DECK"]
        assert len(deck) >= 2
        assert director.force_launch(deck[0]["aircraft_id"]) is True
        assert director.force_launch(deck[1]["aircraft_id"]) is True
        now[0] += 1.0
        events = [director.next_event() for _ in range(3)]
        launches = [event for event in events
                    if event.get("type") == "CATAPULT_LAUNCH"]
        assert len(launches) == 1

        snap = director.snapshot_entities()
        queued = [item for item in snap if item.get("action") == "LAUNCH"]
        if queued:
            assert director.force_to_hangar(queued[0]["aircraft_id"]) is None
    finally:
        store.close()


def test_ops_entities_without_feed_keeps_last_known_phase() -> None:
    with running_ops_dashboard() as (port, _app):
        raw = {
            "event_id": "evt-phase-1",
            "type": "CHECK_IN",
            "source": "SIM",
            "aircraft_id": "FA18-112",
            "mission_id": "M-2041",
            "phase": "AIRBORNE",
            "payload": {"state": {"phase": "AIRBORNE", "callsign": "VIPER 11"}},
        }
        assert _request(port, "POST", "/api/ops/ingest", raw)[0] == 202
        status, _, body = _request(port, "GET", "/api/ops/entities")
        assert status == 200
        entity = next(e for e in _json(body)["entities"]
                      if e["aircraft_id"] == "FA18-112")
        assert entity["phase"] == "AIRBORNE"


def test_events_key_only_filters_non_key_events() -> None:
    with running_ops_dashboard() as (port, _app):
        waveoff = {
            "event_id": "evt-key-1",
            "type": "WAVEOFF",
            "source": "LSO",
            "aircraft_id": "FA18-112",
            "payload": {"reason": "LINEUP"},
        }
        check_in = {
            "event_id": "evt-key-2",
            "type": "CHECK_IN",
            "source": "SIM",
            "aircraft_id": "FA18-112",
            "payload": {},
        }
        assert _request(port, "POST", "/api/ops/ingest", waveoff)[0] == 202
        assert _request(port, "POST", "/api/ops/ingest", check_in)[0] == 202

        status, _, body = _request(port, "GET", "/api/ops/events?key_only=1")
        assert status == 200
        types = [event["type"] for event in _json(body)["events"]]
        assert types == ["WAVEOFF"]

        status, _, body = _request(port, "GET", "/api/ops/events")
        types = {event["type"] for event in _json(body)["events"]}
        assert {"WAVEOFF", "CHECK_IN"} <= types


def test_scripted_demos_are_deterministic_and_cover_public_events() -> None:
    expected = {
        "recovery_cycle": {"DECK_MOVE", "CATAPULT_LAUNCH", "ARREST"},
        "waveoff_bolter": {"WAVEOFF", "BOLTER", "ARREST"},
        "deck_emergency": {
            "DECK_FOUL", "CATAPULT_LAUNCH", "MAINT_DISCREPANCY", "CAS_BRIEF",
        },
    }
    for demo, required in expected.items():
        first = ScriptedDemoDirector(demo)
        second = ScriptedDemoDirector(demo)
        count = len(DEMO_SCRIPTS[demo])
        one = [first.next_event() for _ in range(count)]
        two = [second.next_event() for _ in range(count)]
        assert [e["type"] for e in one] == [e["type"] for e in two]
        assert [e["aircraft_id"] for e in one] == [e["aircraft_id"] for e in two]
        assert required <= {e["type"] for e in one}


def test_ops_demo_api_lists_three_demos_and_starts_selected_demo() -> None:
    with running_ops_dashboard() as (port, _app):
        status, _, body = _request(port, "GET", "/api/ops/demos")
        assert status == 200
        demos = _json(body)["demos"]
        assert len(demos) == 3
        assert {item["id"] for item in demos} == set(DEMO_SCRIPTS)

        status, _, body = _request(
            port, "POST", "/api/ops/fake",
            {"action": "start", "rate": 20, "demo": "waveoff_bolter"},
        )
        assert status == 200
        assert _json(body)["fake"]["demo"] == "waveoff_bolter"
        status, _, body = _request(port, "GET", "/api/ops/entities")
        assert status == 200
        assert _json(body)["demo"] == "waveoff_bolter"
        assert _json(body)["read_only"] is True
        assert _request(port, "POST", "/api/ops/fake", {"action": "stop"})[0] == 200


def test_ops_entities_ignores_newest_state_less_event() -> None:
    with running_ops_dashboard() as (port, _app):
        first = {
            "event_id": "evt-state-1",
            "type": "CHECK_IN",
            "source": "SIM",
            "aircraft_id": "FA18-112",
            "payload": {"state": {"phase": "AIRBORNE", "callsign": "VIPER 11"}},
        }
        second = {
            "event_id": "evt-state-2",
            "type": "WAVEOFF",
            "source": "LSO",
            "aircraft_id": "FA18-112",
            "payload": {"reason": "LINEUP"},
        }
        assert _request(port, "POST", "/api/ops/ingest", first)[0] == 202
        assert _request(port, "POST", "/api/ops/ingest", second)[0] == 202
        status, _, body = _request(port, "GET", "/api/ops/entities")
        assert status == 200
        entity = next(e for e in _json(body)["entities"]
                      if e["aircraft_id"] == "FA18-112")
        assert entity["phase"] == "AIRBORNE"
        assert entity["callsign"] == "VIPER 11"
````

## 49. `tests/test_pattern.py`

````python
"""Tests for the CASE I pattern state machine and the LSO groove procedure."""

from __future__ import annotations

import math
from dataclasses import replace

import pytest

from carrier_sim.config import NM, SimConfig
from carrier_sim.demo import classify_outcome
from carrier_sim.flight import (
    CaseIPattern,
    DryRunFlightModel,
    PatternPhase,
    classify_lso_call,
)
from carrier_sim.messages import (
    INITIAL_STATES,
    Clearance,
    Command,
    CommandType,
    DeckState,
    EventType,
    Mode,
)
from carrier_sim.stanag import AdapterError, StanagAdapter

CFG = SimConfig(time_scale=1.0)
DT = 0.05


def cmd(
    command_type: CommandType, params: dict | None = None, seq: int = 1
) -> Command:
    return Command(type=command_type, params=params or {}, sequence=seq)


def fresh(initial: str = "initial") -> DryRunFlightModel:
    """A model reset to ``initial`` with the construction RESET event drained."""
    model = DryRunFlightModel(CFG)
    model.reset(initial)
    model.snapshot()
    return model


def run_until(
    model: DryRunFlightModel,
    max_seconds: float,
    stop_on: tuple[EventType, ...] = (),
) -> tuple[list, list]:
    """Step at ``DT``; return (events, reports), stopping on a terminal event."""
    events: list = []
    reports: list = []
    for _ in range(int(round(max_seconds / DT))):
        model.step(DT)
        report = model.snapshot()
        reports.append(report)
        events.extend(report.events)
        if any(event.type in stop_on for event in report.events):
            break
        if report.mode is Mode.CRASH:
            break
    return events, reports


# ---------------------------------------------------------------------------
# message model additions
# ---------------------------------------------------------------------------

def test_new_enum_members_exist() -> None:
    assert "initial" in INITIAL_STATES
    assert CommandType.CHECK_IN.value == "CHECK_IN"
    assert CommandType.ENTER_PATTERN.value == "ENTER_PATTERN"
    assert Mode.PATTERN.value == "PATTERN"
    for member in ("CHECK_IN", "PATTERN_PHASE", "LSO_CALL", "WAVEOFF"):
        assert hasattr(EventType, member)


# ---------------------------------------------------------------------------
# config
# ---------------------------------------------------------------------------

def test_config_defaults_and_glideslope_geometry() -> None:
    config = SimConfig()
    expected = config.deck_altitude + math.tan(
        math.radians(config.glideslope_deg)
    ) * config.pattern_abm_nm * NM
    assert config.pattern_final_altitude == pytest.approx(expected, abs=1.0)
    assert config.pattern_final_altitude < config.pattern_downwind_altitude
    assert config.pattern_downwind_altitude < config.pattern_initial_altitude
    assert 0 < config.lso_gate_nm < config.pattern_abm_nm


@pytest.mark.parametrize(
    "kwargs",
    [
        {"pattern_initial_range_nm": 0.0},
        {"pattern_final_speed": -1.0},
        {"pattern_break_turn_rate_deg_s": 0.0},
        {"pattern_final_altitude": 300.0},
        {"pattern_downwind_altitude": 400.0},
        {"lso_gate_nm": 0.0},
        {"lso_gate_nm": 2.0},
        {"lso_call_interval": 0.0},
        {"lso_glideslope_tolerance_m": 0.0},
        {"pattern_final_altitude": 100.0},
    ],
)
def test_config_rejects_invalid_pattern_values(kwargs: dict) -> None:
    with pytest.raises(ValueError):
        replace(SimConfig(), **kwargs)


# ---------------------------------------------------------------------------
# reset / initial state
# ---------------------------------------------------------------------------

def test_initial_reset_values() -> None:
    report = fresh("initial").snapshot()
    assert report.mode is Mode.CRUISE
    assert report.x == pytest.approx(-CFG.pattern_initial_range_nm * NM)
    assert report.y == pytest.approx(0.0)
    assert report.altitude == pytest.approx(CFG.pattern_initial_altitude)
    assert report.airspeed == pytest.approx(180.0)
    assert report.ground_speed == pytest.approx(168.0)
    assert report.heading_deg == pytest.approx(90.0)
    assert report.gear_down is False
    assert report.flaps_deg == pytest.approx(0.0)
    assert report.throttle == pytest.approx(0.55)


# ---------------------------------------------------------------------------
# CaseIPattern unit behaviour
# ---------------------------------------------------------------------------

def test_pattern_starts_initial_target() -> None:
    pattern = CaseIPattern(CFG)
    assert pattern.phase is PatternPhase.INITIAL
    target = pattern.update(
        x=-2.5 * NM, y=0.0, heading_deg=90.0, altitude=244.0,
        airspeed=180.0, sim_time=0.0,
    )
    assert target.heading_deg == pytest.approx(90.0)
    assert target.altitude == pytest.approx(CFG.pattern_initial_altitude)
    assert target.airspeed == pytest.approx(CFG.pattern_initial_speed)
    assert target.turn_rate_deg_s is None
    assert pattern.on_phase_change() is None


def test_pattern_transitions_in_order() -> None:
    pattern = CaseIPattern(CFG)

    # INITIAL -> BREAK when x reaches the stern.
    target = pattern.update(
        x=-0.05 * NM + 1.0, y=0.0, heading_deg=90.0, altitude=244.0,
        airspeed=180.0, sim_time=0.0,
    )
    assert pattern.phase is PatternPhase.BREAK
    assert pattern.on_phase_change() is PatternPhase.BREAK
    assert pattern.on_phase_change() is None
    assert target.heading_deg == pytest.approx(270.0)
    assert target.turn_rate_deg_s == pytest.approx(CFG.pattern_break_turn_rate_deg_s)
    assert target.turn_direction == -1
    assert target.altitude == pytest.approx(CFG.pattern_downwind_altitude)
    assert target.airspeed == pytest.approx(CFG.pattern_break_speed)

    # BREAK -> DOWNWIND once the heading is close to 270.
    target = pattern.update(
        x=-100.0, y=800.0, heading_deg=265.0, altitude=203.0,
        airspeed=120.0, sim_time=10.0,
    )
    assert pattern.phase is PatternPhase.DOWNWIND
    assert pattern.on_phase_change() is PatternPhase.DOWNWIND
    assert pattern.on_phase_change() is None
    cross_track = max(
        -15.0, min(15.0, 0.05 * (CFG.pattern_abm_nm * NM - 800.0))
    )
    assert target.heading_deg == pytest.approx(270.0 + cross_track, abs=0.01)
    assert target.altitude == pytest.approx(CFG.pattern_downwind_altitude)
    assert target.airspeed == pytest.approx(CFG.pattern_downwind_speed)
    assert target.turn_rate_deg_s is None

    # DOWNWIND -> FINAL_TURN at the abeam distance.
    target = pattern.update(
        x=-CFG.pattern_abm_nm * NM - 1.0, y=1400.0, heading_deg=270.0,
        altitude=203.0, airspeed=70.0, sim_time=60.0,
    )
    assert pattern.phase is PatternPhase.FINAL_TURN
    assert pattern.on_phase_change() is PatternPhase.FINAL_TURN
    assert target.heading_deg == pytest.approx(90.0)
    assert target.turn_rate_deg_s == pytest.approx(CFG.pattern_final_turn_rate_deg_s)
    assert target.turn_direction == -1
    assert target.altitude == pytest.approx(CFG.pattern_final_altitude)
    assert target.airspeed == pytest.approx(CFG.pattern_final_speed)

    # FINAL_TURN -> GROOVE when lined up (almost fully rolled out) and inside
    # 0.7 NM.  The hand-off requires <= 5 deg of heading error so the normal
    # localizer can establish the aircraft before the 3/4 NM gate.
    target = pattern.update(
        x=-1.3 * NM, y=100.0, heading_deg=88.0,
        altitude=CFG.pattern_final_altitude, airspeed=65.0, sim_time=100.0,
    )
    assert pattern.phase is PatternPhase.GROOVE
    assert pattern.on_phase_change() is PatternPhase.GROOVE
    assert pattern.on_phase_change() is None
    assert target.heading_deg is None
    assert target.turn_rate_deg_s is None


def test_pattern_reset_returns_to_initial() -> None:
    pattern = CaseIPattern(CFG)
    pattern.update(
        x=0.0, y=0.0, heading_deg=90.0, altitude=244.0,
        airspeed=180.0, sim_time=0.0,
    )
    assert pattern.phase is PatternPhase.BREAK
    pattern.on_phase_change()
    pattern.reset()
    assert pattern.phase is PatternPhase.INITIAL
    assert pattern.on_phase_change() is None


# ---------------------------------------------------------------------------
# integration: ENTER_PATTERN / CHECK_IN commands
# ---------------------------------------------------------------------------

def test_enter_pattern_starts_initial_phase() -> None:
    model = fresh("airborne")
    ack = model.apply_command(cmd(CommandType.ENTER_PATTERN))
    assert ack.accepted is True
    report = model.snapshot()
    assert report.mode is Mode.PATTERN
    assert report.gear_down is False
    assert report.flaps_deg == pytest.approx(0.0)
    assert report.throttle == pytest.approx(0.7)
    phases = [e.detail for e in report.events if e.type is EventType.PATTERN_PHASE]
    assert phases == ["INITIAL"]


def test_enter_pattern_rejected_on_deck() -> None:
    model = fresh("deck")
    ack = model.apply_command(cmd(CommandType.ENTER_PATTERN))
    assert ack.accepted is False
    assert ack.reason


def test_check_in_reports_cleared_when_deck_clear() -> None:
    model = fresh("airborne")
    ack = model.apply_command(cmd(CommandType.CHECK_IN))
    assert ack.accepted is True
    events = model.snapshot().events
    assert [e.type for e in events] == [EventType.CHECK_IN]
    assert events[0].detail == "cleared approach"


def test_check_in_with_deck_busy_holds() -> None:
    model = fresh("airborne")
    model.carrier.set_busy()
    ack = model.apply_command(cmd(CommandType.CHECK_IN))
    assert ack.accepted is True
    events = model.snapshot().events
    assert events[0].type is EventType.CHECK_IN
    assert events[0].detail.startswith("hold")


def test_check_in_rejected_on_deck() -> None:
    model = fresh("deck")
    ack = model.apply_command(cmd(CommandType.CHECK_IN))
    assert ack.accepted is False
    assert ack.reason


# ---------------------------------------------------------------------------
# full CASE I run
# ---------------------------------------------------------------------------

def test_full_case1_pattern_run_is_arrested() -> None:
    model = fresh("initial")
    assert model.apply_command(cmd(CommandType.CHECK_IN, seq=1)).accepted
    assert model.apply_command(cmd(CommandType.ENTER_PATTERN, seq=2)).accepted

    events, reports = run_until(
        model, max_seconds=220.0, stop_on=(EventType.TOUCHDOWN_ARRESTED,)
    )

    phases = [
        event.detail for event in events if event.type is EventType.PATTERN_PHASE
    ]
    assert phases == ["INITIAL", "BREAK", "DOWNWIND", "FINAL_TURN", "GROOVE"]

    arrests = [e for e in events if e.type is EventType.TOUCHDOWN_ARRESTED]
    assert len(arrests) == 1
    assert not [e for e in events if e.type is EventType.WAVEOFF]
    assert any(e.type is EventType.LSO_CALL for e in events)
    assert any(
        e.type is EventType.CLEARANCE_GRANTED and "LSO" in e.detail for e in events
    )
    assert reports[-1].mode in (Mode.ROLLOUT, Mode.GROUND)
    assert reports[-1].x <= CFG.deck_x_max, "the arrest must stop on the deck"

    # Heading / vertical-profile checks: downwind near 270, groove near 90,
    # the break never turns through 180, and the groove hand-off is on-glide.
    downwind_heading = None
    groove_heading = None
    groove_entry = None
    current_phase = None
    break_headings: list = []
    downwind_alts: list = []
    for report in reports:
        for event in report.events:
            if event.type is not EventType.PATTERN_PHASE:
                continue
            current_phase = event.detail
            if event.detail == "DOWNWIND" and downwind_heading is None:
                downwind_heading = report.heading_deg
            if event.detail == "GROOVE" and groove_entry is None:
                groove_entry = report
                groove_heading = report.heading_deg
        if current_phase == "BREAK":
            break_headings.append(report.heading_deg)
        if current_phase == "DOWNWIND":
            downwind_alts.append(report.altitude)

    assert downwind_heading is not None
    assert abs((downwind_heading - 270.0 + 180.0) % 360.0 - 180.0) <= 20.0
    assert groove_heading is not None
    assert abs((groove_heading - 90.0 + 180.0) % 360.0 - 180.0) <= 25.0

    # Contract: the break turns *left* from 090 through 000 towards 270 and
    # never passes through 180 (which would be a right turn).
    assert break_headings
    assert all(not (165.0 < heading < 195.0) for heading in break_headings), (
        "break turned through 180 deg",
        [(h) for h in break_headings if 165.0 < h < 195.0],
    )

    # Vertical profile: the downwind leg is actually flown near its 203 m
    # schedule, and the aircraft reaches the groove close to the glideslope
    # (not ~30 m high while the groove guidance dives to capture).
    assert downwind_alts
    assert all(
        abs(alt - CFG.pattern_downwind_altitude) <= 10.0 for alt in downwind_alts
    ), (min(downwind_alts), max(downwind_alts))
    assert groove_entry is not None
    alt_des_at_handoff = CFG.deck_altitude + math.tan(
        math.radians(CFG.glideslope_deg)
    ) * (CFG.touchdown_aim_x - groove_entry.x)
    assert abs(groove_entry.altitude - alt_des_at_handoff) <= 15.0, (
        groove_entry.altitude,
        alt_des_at_handoff,
    )


def test_full_case1_run_has_no_position_jumps() -> None:
    model = fresh("initial")
    model.apply_command(cmd(CommandType.CHECK_IN, seq=1))
    model.apply_command(cmd(CommandType.ENTER_PATTERN, seq=2))
    model.step(DT)
    previous = model.snapshot()

    for _ in range(int(round(200.0 / DT))):
        model.step(DT)
        report = model.snapshot()
        step_m = math.hypot(report.x - previous.x, report.y - previous.y)
        speed = max(report.ground_speed, previous.ground_speed)
        assert step_m <= speed * DT + 5.0, (
            previous.sim_time,
            report.sim_time,
            step_m,
            speed,
        )
        previous = report
        if report.mode in (Mode.ROLLOUT, Mode.GROUND, Mode.CRASH):
            break


def test_request_landing_on_downwind_is_not_established() -> None:
    model = fresh("initial")
    model.apply_command(cmd(CommandType.ENTER_PATTERN))
    # Advance until the downwind phase (arrival time depends on the geometry).
    for _ in range(int(round(180.0 / DT))):
        model.step(DT)
        model.snapshot()
        if model._pattern is not None and model._pattern.phase is PatternPhase.DOWNWIND:
            break
    assert model._pattern is not None
    assert model._pattern.phase is PatternPhase.DOWNWIND

    ack = model.apply_command(cmd(CommandType.REQUEST_LANDING, seq=5))
    assert ack.accepted is True
    assert ack.reason == "not established"
    assert model.carrier.clearance is Clearance.DENIED
    events = model.snapshot().events
    denied = [e for e in events if e.type is EventType.CLEARANCE_DENIED]
    assert len(denied) == 1
    assert denied[0].detail == "not established"


def test_gate_waveoff_on_injected_altitude_offset() -> None:
    model = fresh("initial")
    model.apply_command(cmd(CommandType.ENTER_PATTERN))
    # Step until the groove hand-off (the 3/4 NM gate is a few seconds later).
    for _ in range(int(round(240.0 / DT))):
        model.step(DT)
        model.snapshot()
        if model._pattern is not None and model._pattern.phase is PatternPhase.GROOVE:
            break
    # We must be established in the groove with the clearance granted.
    assert model._pattern is not None
    assert model._pattern.phase is PatternPhase.GROOVE
    assert model.carrier.clearance is Clearance.GRANTED
    assert model.snapshot().mode is Mode.LANDING

    # Test-only large altitude offset: the 3/4 NM gate must wave it off.
    model._altitude += 120.0
    wave_events, _ = run_until(model, 30.0, stop_on=(EventType.WAVEOFF,))
    waveoffs = [e for e in wave_events if e.type is EventType.WAVEOFF]
    assert waveoffs, "expected a gate wave-off"
    assert waveoffs[0].detail == "gate"
    assert classify_outcome(wave_events) == "WAVEOFF"
    assert model.snapshot().mode in (Mode.GO_AROUND, Mode.CRUISE)
    assert model.carrier.clearance is Clearance.NONE
    assert model.carrier.deck_state is DeckState.CLEAR


# ---------------------------------------------------------------------------
# LSO call classification
# ---------------------------------------------------------------------------

def test_lso_call_classification() -> None:
    def classify(altitude: float, alt_des: float, y: float, airspeed: float) -> str:
        return classify_lso_call(
            altitude=altitude, alt_des=alt_des, y=y,
            airspeed=airspeed, config=CFG,
        )

    assert classify(100.0, 80.0, 0.0, 65.0) == "high"
    assert classify(60.0, 80.0, 0.0, 65.0) == "low"
    assert classify(80.0, 80.0, 20.0, 65.0) == "lineup left"
    assert classify(80.0, 80.0, -20.0, 65.0) == "lineup right"
    assert classify(80.0, 80.0, 0.0, 75.0) == "power"
    assert classify(80.0, 80.0, 0.0, 65.0) == "roger ball"


# ---------------------------------------------------------------------------
# adapter validation
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "command_type", [CommandType.CHECK_IN, CommandType.ENTER_PATTERN]
)
def test_adapter_accepts_new_empty_commands(command_type: CommandType) -> None:
    adapter = StanagAdapter()
    message = adapter.make_command(
        Command(command_type, {}), sequence=3, timestamp=1.0
    )
    parsed = adapter.parse_command(message)
    assert parsed.type is command_type
    assert parsed.params == {}
    assert parsed.sequence == 3


@pytest.mark.parametrize(
    "command_type", [CommandType.CHECK_IN, CommandType.ENTER_PATTERN]
)
def test_adapter_rejects_extra_params_on_new_commands(command_type: CommandType) -> None:
    adapter = StanagAdapter()
    with pytest.raises(AdapterError):
        adapter.make_command(
            Command(command_type, {"extra": 1}), sequence=1, timestamp=1.0
        )


# ---------------------------------------------------------------------------
# groove hand-off edge cases (contract 152-153) and regression guards
# ---------------------------------------------------------------------------

def test_groove_deck_foul_waves_off() -> None:
    """Contract 152-153: a BUSY deck at the groove must wave off 'deck foul'."""
    model = fresh("initial")
    assert model.apply_command(cmd(CommandType.ENTER_PATTERN)).accepted

    # Advance to the final turn, then make the deck foul before hand-off.
    for _ in range(int(round(200.0 / DT))):
        model.step(DT)
        if (
            model._pattern is not None
            and model._pattern.phase is PatternPhase.FINAL_TURN
        ):
            break
    assert model._pattern is not None
    assert model._pattern.phase is PatternPhase.FINAL_TURN
    model.carrier.set_busy()

    events, _ = run_until(model, 120.0, stop_on=(EventType.WAVEOFF,))
    waveoffs = [e for e in events if e.type is EventType.WAVEOFF]
    assert waveoffs, "expected a deck-foul wave-off at the groove"
    assert waveoffs[0].detail == "deck foul"
    assert model.snapshot().mode in (Mode.GO_AROUND, Mode.CRUISE)
    assert model.carrier.clearance is Clearance.NONE
    assert model.carrier.deck_state is DeckState.CLEAR
    assert model._pattern is None


def test_final_turn_does_not_hang_when_geometry_infeasible() -> None:
    """A break radius too large for the final turn to recover must not circle
    the pattern forever: a bounded wave-off is required."""
    cfg = replace(CFG, pattern_final_turn_rate_deg_s=30.0)
    model = DryRunFlightModel(cfg)
    model.reset("initial")
    model.snapshot()
    assert model.apply_command(cmd(CommandType.ENTER_PATTERN)).accepted

    events, _ = run_until(
        model,
        400.0,
        stop_on=(
            EventType.WAVEOFF,
            EventType.TOUCHDOWN_ARRESTED,
            EventType.BOLTER,
        ),
    )
    waveoffs = [e for e in events if e.type is EventType.WAVEOFF]
    assert waveoffs, "an infeasible final-turn geometry must abort, not loop"
    assert waveoffs[0].detail == "pattern"
    assert model.snapshot().mode in (Mode.GO_AROUND, Mode.CRUISE)
    assert model._pattern is None


def test_gate_uses_fixed_lineup_limit_not_config_tolerance() -> None:
    """Loosening the LSO call tolerance must not loosen the 8 m gate."""
    cfg = replace(CFG, lso_lineup_tolerance_m=30.0)
    model = DryRunFlightModel(cfg)
    model.reset("initial")
    model.snapshot()
    assert model.apply_command(cmd(CommandType.ENTER_PATTERN)).accepted
    for _ in range(int(round(240.0 / DT))):
        model.step(DT)
        model.snapshot()
        if model._pattern is not None and model._pattern.phase is PatternPhase.GROOVE:
            break

    assert model._pattern is not None
    assert model._pattern.phase is PatternPhase.GROOVE
    assert model.snapshot().mode is Mode.LANDING

    # Place the aircraft at the gate with a 20 m offset: inside the loosened
    # 30 m LSO call tolerance but outside the fixed 8 m contract gate.
    model._x = cfg.touchdown_aim_x - cfg.lso_gate_nm * NM + 5.0
    model._y = 20.0
    model._altitude = model._glide_altitude(model._x)
    model.step(DT)

    events = model.snapshot().events
    waveoffs = [e for e in events if e.type is EventType.WAVEOFF]
    assert waveoffs and waveoffs[0].detail == "gate"
    assert model.snapshot().mode in (Mode.GO_AROUND, Mode.CRUISE)


@pytest.mark.parametrize(
    "command_type, params",
    [
        (CommandType.SET_SPEED, {"airspeed": 150.0}),
        (CommandType.SET_HEADING, {"heading_deg": 10.0}),
        (CommandType.SET_ALTITUDE, {"altitude": 260.0}),
        (CommandType.NAV_TO, {"x": -1000.0, "y": 0.0}),
    ],
)
def test_manual_guidance_rejected_in_pattern(
    command_type: CommandType, params: dict
) -> None:
    """The pattern guidance owns the trajectory; manual commands must not be
    accepted-then-ignored while mode is PATTERN."""
    model = fresh("initial")
    assert model.apply_command(cmd(CommandType.ENTER_PATTERN)).accepted
    ack = model.apply_command(cmd(command_type, params, seq=2))
    assert ack.accepted is False
    assert ack.reason


def test_enter_pattern_clears_stale_clearance() -> None:
    model = fresh("final")
    model.carrier.grant_clearance()
    assert model.carrier.clearance is Clearance.GRANTED
    ack = model.apply_command(cmd(CommandType.ENTER_PATTERN))
    assert ack.accepted is True
    assert model.carrier.clearance is Clearance.NONE


def test_lso_power_call_uses_fixed_65_reference() -> None:
    cfg = replace(CFG, approach_airspeed=70.0)
    # |63 - 65| = 2 <= tol 4 -> "roger ball" under the fixed contract
    # reference, even though the configurable approach_airspeed=70 would call
    # it "power".
    assert (
        classify_lso_call(
            altitude=80.0, alt_des=80.0, y=0.0, airspeed=63.0, config=cfg
        )
        == "roger ball"
    )
    assert (
        classify_lso_call(
            altitude=80.0, alt_des=80.0, y=0.0, airspeed=60.0, config=cfg
        )
        == "power"
    )
````

## 50. `tests/test_stanag.py`

````python
"""Tests for the STANAG-inspired envelope, codec and adapter layer."""

from __future__ import annotations

import itertools
import json
import math
import time

import pytest

from carrier_sim.messages import (
    Clearance,
    Command,
    CommandAck,
    CommandType,
    DeckState,
    Event,
    EventType,
    MessageError,
    Mode,
    StateReport,
    ack_to_dict,
    state_to_dict,
)
from carrier_sim.stanag import (
    DEFAULT_CUCS_ID,
    DEFAULT_VEHICLE_ID,
    DEFAULT_VSM_ID,
    MAX_DATAGRAM_BYTES,
    PROTOCOL_VERSION,
    AdapterError,
    MessageId,
    ProtocolError,
    StanagAdapter,
    StanagHeader,
    StanagMessage,
    decode,
    encode,
)

HEADER_FIELDS = (
    "cucs_id",
    "vsm_id",
    "vehicle_id",
    "message_id",
    "sequence",
    "timestamp",
)


def make_header(**overrides) -> StanagHeader:
    values = {
        "cucs_id": DEFAULT_CUCS_ID,
        "vsm_id": DEFAULT_VSM_ID,
        "vehicle_id": DEFAULT_VEHICLE_ID,
        "message_id": int(MessageId.MISSION_COMMAND),
        "sequence": 7,
        "timestamp": 1765000000.25,
    }
    values.update(overrides)
    return StanagHeader(**values)


def make_message(payload=None, **header_overrides) -> StanagMessage:
    body = {} if payload is None else payload
    return StanagMessage(make_header(**header_overrides), body)


def make_report(**overrides) -> StateReport:
    values = {
        "sim_time": 98.5,
        "mode": Mode.LANDING,
        "x": -120.0,
        "y": 2.5,
        "altitude": 361.6,
        "airspeed": 65.0,
        "ground_speed": 53.0,
        "sink_rate": 3.24,
        "heading_deg": 90.0,
        "flight_path_deg": -3.5,
        "throttle": 0.45,
        "gear_down": True,
        "flaps_deg": 30.0,
        "deck_state": DeckState.CLEAR,
        "clearance": Clearance.GRANTED,
        "events": (
            Event(EventType.CLEARANCE_GRANTED, "cleared", 0.0),
            Event(EventType.TOUCHDOWN_ARRESTED, "wire-2", 98.5),
        ),
    }
    values.update(overrides)
    return StateReport(**values)


@pytest.fixture()
def adapter() -> StanagAdapter:
    return StanagAdapter()


# ---------------------------------------------------------------------------
# constants
# ---------------------------------------------------------------------------

def test_constants_and_message_ids() -> None:
    assert PROTOCOL_VERSION == "0.1"
    assert DEFAULT_CUCS_ID == 1
    assert DEFAULT_VSM_ID == 1
    assert DEFAULT_VEHICLE_ID == 101
    assert MAX_DATAGRAM_BYTES == 60_000
    assert [int(member) for member in MessageId] == [200, 201, 300]


def test_error_hierarchy() -> None:
    assert issubclass(ProtocolError, MessageError)
    assert issubclass(AdapterError, MessageError)


# ---------------------------------------------------------------------------
# envelope objects
# ---------------------------------------------------------------------------

def test_header_round_trip() -> None:
    header = make_header()
    assert StanagHeader.from_dict(header.to_dict()) == header
    assert header.version == PROTOCOL_VERSION
    assert header.to_dict()["version"] == PROTOCOL_VERSION


def test_header_version_defaults_when_missing() -> None:
    data = make_header().to_dict()
    del data["version"]
    assert StanagHeader.from_dict(data).version == PROTOCOL_VERSION


BAD_HEADER_VALUES = [
    ("cucs_id", -1),
    ("cucs_id", 65536),
    ("cucs_id", True),
    ("cucs_id", 1.0),
    ("cucs_id", "1"),
    ("vsm_id", -1),
    ("vsm_id", 70000),
    ("vsm_id", False),
    ("vehicle_id", -5),
    ("vehicle_id", 65536),
    ("vehicle_id", None),
    ("message_id", -1),
    ("message_id", 65536),
    ("message_id", 200.0),
    ("message_id", True),
    ("sequence", -1),
    ("sequence", True),
    ("sequence", 1.5),
    ("sequence", "7"),
    ("timestamp", -0.5),
    ("timestamp", math.nan),
    ("timestamp", math.inf),
    ("timestamp", True),
    ("timestamp", "now"),
    ("timestamp", None),
    ("version", 1),
    ("version", ""),
    ("version", None),
]


@pytest.mark.parametrize("field, value", BAD_HEADER_VALUES)
def test_header_rejects_invalid_fields(field: str, value) -> None:
    with pytest.raises(MessageError):
        make_header(**{field: value})
    data = make_header().to_dict()
    data[field] = value
    with pytest.raises(MessageError):
        StanagHeader.from_dict(data)


@pytest.mark.parametrize("field", HEADER_FIELDS)
def test_header_from_dict_rejects_missing_field(field: str) -> None:
    data = make_header().to_dict()
    del data[field]
    with pytest.raises(MessageError, match="missing field"):
        StanagHeader.from_dict(data)


@pytest.mark.parametrize("value", [None, [], "header", 3])
def test_header_from_dict_requires_object(value) -> None:
    with pytest.raises(MessageError):
        StanagHeader.from_dict(value)


def test_message_round_trip() -> None:
    message = make_message(
        {"command": "TAKEOFF", "params": {}, "sequence": 7, "issued_at": 1.5}
    )
    assert StanagMessage.from_dict(message.to_dict()) == message
    assert message.to_dict()["payload"] == message.payload
    assert message.to_dict()["header"] == message.header.to_dict()


@pytest.mark.parametrize("root", [None, [], ["header"], "x", 1])
def test_message_from_dict_requires_object(root) -> None:
    with pytest.raises(MessageError):
        StanagMessage.from_dict(root)


@pytest.mark.parametrize(
    "envelope",
    [
        {},
        {"payload": {}},
        {"header": make_header().to_dict()},
        {"header": make_header().to_dict(), "payload": [1, 2]},
        {"header": make_header().to_dict(), "payload": None},
        {"header": "bad", "payload": {}},
    ],
)
def test_message_from_dict_rejects_invalid_envelopes(envelope) -> None:
    with pytest.raises(MessageError):
        StanagMessage.from_dict(envelope)


def test_message_constructor_rejects_bad_values() -> None:
    with pytest.raises(MessageError):
        StanagMessage(header="bad", payload={})
    with pytest.raises(MessageError):
        StanagMessage(header=make_header(), payload=["x"])


# ---------------------------------------------------------------------------
# codec
# ---------------------------------------------------------------------------

def test_codec_round_trip_with_unicode() -> None:
    payload = {"note": "détail ✓ 漢字", "nested": {"list": [1, 2, {"k": "v"}]}}
    message = make_message(payload)
    data = encode(message)
    assert isinstance(data, bytes)
    assert b", " not in data  # compact separators
    assert "détail".encode("utf-8") in data  # ensure_ascii=False
    assert decode(data) == message
    assert decode(bytearray(data)) == message
    assert decode(memoryview(data)) == message


@pytest.mark.parametrize("value", ["text", 123, None, [1], {"a": 1}])
def test_decode_rejects_non_bytes_like(value) -> None:
    with pytest.raises(ProtocolError):
        decode(value)


def test_decode_rejects_invalid_utf8() -> None:
    with pytest.raises(ProtocolError):
        decode(b"\xff\xfe\x00")


@pytest.mark.parametrize("data", [b"", b"{", b"null", b"[]", b"42", b'"text"'])
def test_decode_rejects_bad_json_or_root(data: bytes) -> None:
    with pytest.raises(ProtocolError):
        decode(data)


def test_decode_rejects_missing_header() -> None:
    with pytest.raises(ProtocolError):
        decode(b'{"payload":{}}')


def test_decode_rejects_invalid_header_fields() -> None:
    data = make_message().to_dict()
    data["header"]["sequence"] = -1
    with pytest.raises(ProtocolError):
        decode(json.dumps(data).encode("utf-8"))


@pytest.mark.parametrize("message_id", [1, 202, 999, 12345])
def test_decode_rejects_unknown_message_id(message_id: int) -> None:
    bad = make_message({"x": 1}, message_id=message_id)
    with pytest.raises(ProtocolError, match="unknown message_id"):
        decode(encode(bad))


def test_encode_rejects_non_message() -> None:
    with pytest.raises(ProtocolError):
        encode({"header": {}})


def test_encode_rejects_unserialisable_payload() -> None:
    with pytest.raises(ProtocolError):
        encode(make_message({"bad": object()}))


def test_max_datagram_size_boundary() -> None:
    base = encode(make_message({"blob": ""}))
    room = MAX_DATAGRAM_BYTES - len(base)
    exact = encode(make_message({"blob": "x" * room}))
    assert len(exact) == MAX_DATAGRAM_BYTES
    assert decode(exact).payload["blob"] == "x" * room
    with pytest.raises(ProtocolError, match="MAX_DATAGRAM_BYTES"):
        encode(make_message({"blob": "x" * (room + 1)}))


# ---------------------------------------------------------------------------
# adapter: identity and envelope
# ---------------------------------------------------------------------------

def test_adapter_default_ids(adapter: StanagAdapter) -> None:
    assert adapter.cucs_id == DEFAULT_CUCS_ID
    assert adapter.vsm_id == DEFAULT_VSM_ID
    assert adapter.vehicle_id == DEFAULT_VEHICLE_ID


def test_adapter_custom_ids_used_in_header() -> None:
    adapter = StanagAdapter(cucs_id=2, vsm_id=3, vehicle_id=404)
    message = adapter.make_command(
        Command(CommandType.TAKEOFF, {}), sequence=1, timestamp=2.0
    )
    assert isinstance(message.header, StanagHeader)
    assert (message.header.cucs_id, message.header.vsm_id, message.header.vehicle_id) == (
        2,
        3,
        404,
    )
    assert message.header.version == PROTOCOL_VERSION
    assert message.header.message_id == int(MessageId.MISSION_COMMAND)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"cucs_id": -1},
        {"cucs_id": 65536},
        {"cucs_id": 1.0},
        {"vsm_id": True},
        {"vsm_id": "1"},
        {"vehicle_id": 70000},
    ],
)
def test_adapter_rejects_invalid_ids(kwargs) -> None:
    with pytest.raises(AdapterError):
        StanagAdapter(**kwargs)


@pytest.mark.parametrize("sequence", [-1, True, 1.5, "1", None])
def test_make_command_rejects_bad_sequence(adapter: StanagAdapter, sequence) -> None:
    with pytest.raises(AdapterError):
        adapter.make_command(Command(CommandType.TAKEOFF, {}), sequence=sequence)


@pytest.mark.parametrize("timestamp", [-1.0, math.nan, math.inf, True, "now"])
def test_make_command_rejects_bad_timestamp(adapter: StanagAdapter, timestamp) -> None:
    with pytest.raises(AdapterError):
        adapter.make_command(
            Command(CommandType.TAKEOFF, {}), sequence=1, timestamp=timestamp
        )


def test_make_uses_time_when_timestamp_is_none(adapter: StanagAdapter) -> None:
    before = time.time()
    message = adapter.make_command(Command(CommandType.TAKEOFF, {}), sequence=1)
    after = time.time()
    assert before - 1.0 <= message.header.timestamp <= after + 1.0
    ack = adapter.make_ack(
        CommandAck(sequence=1, command=CommandType.TAKEOFF, accepted=True, reason="ok"),
        sequence=2,
    )
    assert before - 1.0 <= ack.header.timestamp <= after + 1.0


def test_make_sets_message_ids(adapter: StanagAdapter) -> None:
    command = adapter.make_command(
        Command(CommandType.TAKEOFF, {}), sequence=1, timestamp=5.0
    )
    ack = adapter.make_ack(
        CommandAck(sequence=1, command=CommandType.TAKEOFF, accepted=True, reason="ok"),
        sequence=2,
        timestamp=5.0,
    )
    state = adapter.make_state(make_report(), sequence=3, timestamp=5.0)
    assert command.header.message_id == int(MessageId.MISSION_COMMAND)
    assert ack.header.message_id == int(MessageId.COMMAND_ACK)
    assert state.header.message_id == int(MessageId.VEHICLE_STATE)
    assert (command.header.sequence, ack.header.sequence, state.header.sequence) == (
        1,
        2,
        3,
    )


# ---------------------------------------------------------------------------
# adapter: commands
# ---------------------------------------------------------------------------

VALID_COMMANDS = [
    (CommandType.TAKEOFF, {}),
    (CommandType.APPROACH, {}),
    (CommandType.REQUEST_LANDING, {}),
    (CommandType.GO_AROUND, {}),
    (CommandType.SET_SPEED, {"airspeed": 30}),
    (CommandType.SET_SPEED, {"airspeed": 200}),
    (CommandType.SET_SPEED, {"airspeed": 120.5}),
    (CommandType.SET_HEADING, {"heading_deg": 0}),
    (CommandType.SET_HEADING, {"heading_deg": 360}),
    (CommandType.SET_HEADING, {"heading_deg": 271.25}),
    (CommandType.SET_ALTITUDE, {"altitude": 0}),
    (CommandType.SET_ALTITUDE, {"altitude": 5000}),
    (CommandType.SET_ALTITUDE, {"altitude": 305.5}),
    (CommandType.NAV_TO, {"x": 0, "y": 0}),
    (CommandType.NAV_TO, {"x": -200000, "y": 200000}),
    (CommandType.NAV_TO, {"x": 12345.5, "y": -6789.25}),
    (CommandType.RESET, {"initial": "deck"}),
    (CommandType.RESET, {"initial": "final"}),
    (CommandType.RESET, {"initial": "airborne"}),
    (CommandType.RESET, {"initial": "initial"}),
    (CommandType.CHECK_IN, {}),
    (CommandType.ENTER_PATTERN, {}),
]


@pytest.mark.parametrize("command_type, params", VALID_COMMANDS)
def test_command_round_trip(
    adapter: StanagAdapter, command_type: CommandType, params: dict
) -> None:
    message = adapter.make_command(
        Command(command_type, params), sequence=11, timestamp=42.5
    )
    assert message.header.message_id == int(MessageId.MISSION_COMMAND)
    assert message.header.sequence == 11
    assert message.header.timestamp == 42.5
    parsed = adapter.parse_command(message)
    assert parsed.type is command_type
    assert parsed.params == params
    assert parsed.sequence == 11
    assert parsed.issued_at == 42.5
    # ... and again through the wire codec.
    assert adapter.parse_command(decode(encode(message))) == parsed


def test_make_command_payload_and_sequence_override(adapter: StanagAdapter) -> None:
    command = Command(
        CommandType.RESET, {"initial": "deck"}, sequence=99, issued_at=1.0
    )
    message = adapter.make_command(command, sequence=7, timestamp=12.5)
    assert message.payload["command"] == "RESET"
    assert message.payload["params"] == {"initial": "deck"}
    assert message.payload["sequence"] == 7
    assert message.payload["issued_at"] == 12.5
    parsed = adapter.parse_command(message)
    assert parsed.sequence == 7
    assert parsed.issued_at == 12.5


INVALID_COMMANDS = [
    (CommandType.TAKEOFF, {"airspeed": 100}),
    (CommandType.APPROACH, {"x": 1}),
    (CommandType.REQUEST_LANDING, {"reason": "x"}),
    (CommandType.GO_AROUND, {"speed": 75}),
    (CommandType.SET_SPEED, {}),
    (CommandType.SET_SPEED, {"airspeed": 100, "extra": 1}),
    (CommandType.SET_SPEED, {"airspeed": 100, "heading_deg": 90}),
    (CommandType.SET_SPEED, {"airspeed": 29.9}),
    (CommandType.SET_SPEED, {"airspeed": 200.1}),
    (CommandType.SET_SPEED, {"airspeed": True}),
    (CommandType.SET_SPEED, {"airspeed": "100"}),
    (CommandType.SET_SPEED, {"airspeed": None}),
    (CommandType.SET_SPEED, {"airspeed": math.nan}),
    (CommandType.SET_SPEED, {"airspeed": math.inf}),
    (CommandType.SET_HEADING, {}),
    (CommandType.SET_HEADING, {"heading_deg": -0.1}),
    (CommandType.SET_HEADING, {"heading_deg": 360.5}),
    (CommandType.SET_HEADING, {"heading_deg": False}),
    (CommandType.SET_ALTITUDE, {}),
    (CommandType.SET_ALTITUDE, {"altitude": -1}),
    (CommandType.SET_ALTITUDE, {"altitude": 5000.5}),
    (CommandType.SET_ALTITUDE, {"altitude": "high"}),
    (CommandType.NAV_TO, {"x": 0}),
    (CommandType.NAV_TO, {"y": 0}),
    (CommandType.NAV_TO, {"x": 0, "y": 0, "z": 0}),
    (CommandType.NAV_TO, {"x": -200000.5, "y": 0}),
    (CommandType.NAV_TO, {"x": 0, "y": 200000.5}),
    (CommandType.NAV_TO, {"x": math.nan, "y": 0}),
    (CommandType.NAV_TO, {"x": 0, "y": True}),
    (CommandType.RESET, {}),
    (CommandType.RESET, {"initial": "space"}),
    (CommandType.RESET, {"initial": 1}),
    (CommandType.RESET, {"initial": "deck", "extra": 1}),
    (CommandType.CHECK_IN, {"x": 1}),
    (CommandType.ENTER_PATTERN, {"reason": "x"}),
]


@pytest.mark.parametrize("command_type, params", INVALID_COMMANDS)
def test_make_command_rejects_semantic_errors(
    adapter: StanagAdapter, command_type: CommandType, params: dict
) -> None:
    with pytest.raises(AdapterError):
        adapter.make_command(Command(command_type, params), sequence=1, timestamp=1.0)


@pytest.mark.parametrize("command_type, params", INVALID_COMMANDS)
def test_parse_command_rejects_semantic_errors(
    adapter: StanagAdapter, command_type: CommandType, params: dict
) -> None:
    payload = {
        "command": command_type.value,
        "params": dict(params),
        "sequence": 1,
        "issued_at": 0.0,
    }
    message = make_message(payload, message_id=int(MessageId.MISSION_COMMAND))
    with pytest.raises(AdapterError):
        adapter.parse_command(message)


def test_command_validation_rejects_bad_objects(adapter: StanagAdapter) -> None:
    with pytest.raises(AdapterError):
        adapter.make_command("TAKEOFF", sequence=1)
    with pytest.raises(AdapterError):
        adapter.make_command(Command("TAKEOFF", {}), sequence=1)
    with pytest.raises(AdapterError):
        adapter.make_command(Command(CommandType.TAKEOFF, [("a", 1)]), sequence=1)


@pytest.mark.parametrize(
    "payload",
    [
        {"command": "WARP", "params": {}},
        {"command": 5, "params": {}},
        {"params": {}, "sequence": 1},
        {"command": "TAKEOFF", "params": {}, "sequence": -1},
        {"command": "SET_SPEED", "params": {"airspeed": 100.0}, "issued_at": "soon"},
    ],
)
def test_parse_command_rejects_invalid_payload(adapter: StanagAdapter, payload) -> None:
    message = make_message(payload, message_id=int(MessageId.MISSION_COMMAND))
    with pytest.raises(AdapterError):
        adapter.parse_command(message)


# ---------------------------------------------------------------------------
# adapter: acks and states
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "ack",
    [
        CommandAck(sequence=5, command=CommandType.SET_SPEED, accepted=True, reason="ok"),
        CommandAck(
            sequence=0,
            command=CommandType.RESET,
            accepted=False,
            reason="aircraft on deck",
        ),
    ],
)
def test_ack_round_trip(adapter: StanagAdapter, ack: CommandAck) -> None:
    message = adapter.make_ack(ack, sequence=21, timestamp=10.0)
    assert message.header.message_id == int(MessageId.COMMAND_ACK)
    assert message.header.sequence == 21
    assert message.payload == ack_to_dict(ack)
    assert adapter.parse_ack(message) == ack
    assert adapter.parse_ack(decode(encode(message))) == ack


@pytest.mark.parametrize(
    "payload",
    [
        {"command": "WARP", "sequence": 1, "accepted": True},
        {"command": "TAKEOFF", "accepted": True},
        {"command": "TAKEOFF", "sequence": 1, "accepted": "yes"},
        {"command": "TAKEOFF", "sequence": -1, "accepted": True},
    ],
)
def test_parse_ack_rejects_invalid_payload(adapter: StanagAdapter, payload) -> None:
    message = make_message(payload, message_id=int(MessageId.COMMAND_ACK))
    with pytest.raises(AdapterError):
        adapter.parse_ack(message)


def test_make_ack_and_state_reject_bad_objects(adapter: StanagAdapter) -> None:
    with pytest.raises(AdapterError):
        adapter.make_ack({"sequence": 1}, sequence=1)
    with pytest.raises(AdapterError):
        adapter.make_state({"mode": "LANDING"}, sequence=1)


@pytest.mark.parametrize("mode", list(Mode))
def test_state_round_trip_every_mode(adapter: StanagAdapter, mode: Mode) -> None:
    report = make_report(mode=mode)
    message = adapter.make_state(report, sequence=4, timestamp=8.0)
    assert message.header.message_id == int(MessageId.VEHICLE_STATE)
    assert message.payload == state_to_dict(report)
    assert adapter.parse_state(message) == report
    assert adapter.parse_state(decode(encode(message))) == report


@pytest.mark.parametrize(
    "deck_state, clearance",
    list(itertools.product(list(DeckState), list(Clearance))),
)
def test_state_round_trip_deck_and_clearance(
    adapter: StanagAdapter, deck_state: DeckState, clearance: Clearance
) -> None:
    report = make_report(deck_state=deck_state, clearance=clearance)
    parsed = adapter.parse_state(
        decode(encode(adapter.make_state(report, sequence=5, timestamp=9.0)))
    )
    assert parsed == report
    assert parsed.deck_state is deck_state
    assert parsed.clearance is clearance


def test_state_round_trip_includes_events(adapter: StanagAdapter) -> None:
    report = make_report()
    parsed = adapter.parse_state(
        decode(encode(adapter.make_state(report, sequence=1, timestamp=1.0)))
    )
    assert parsed.events == report.events
    assert [event.type for event in parsed.events] == [
        EventType.CLEARANCE_GRANTED,
        EventType.TOUCHDOWN_ARRESTED,
    ]
    assert parsed.events[1].detail == "wire-2"
    empty = adapter.parse_state(
        adapter.make_state(make_report(events=()), sequence=2, timestamp=2.0)
    )
    assert empty.events == ()


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"mode": "WARP"},
        {"sim_time": 1.0, "mode": "LANDING"},
        {"sim_time": 0.0, "mode": "CRUISE", "events": [{"event": "WARP"}]},
    ],
)
def test_parse_state_rejects_invalid_payload(adapter: StanagAdapter, payload) -> None:
    message = make_message(payload, message_id=int(MessageId.VEHICLE_STATE))
    with pytest.raises(AdapterError):
        adapter.parse_state(message)


# ---------------------------------------------------------------------------
# adapter: wrong message ids and non-message inputs
# ---------------------------------------------------------------------------

def test_parse_rejects_wrong_message_id(adapter: StanagAdapter) -> None:
    command_msg = adapter.make_command(
        Command(CommandType.TAKEOFF, {}), sequence=1, timestamp=1.0
    )
    ack_msg = adapter.make_ack(
        CommandAck(sequence=1, command=CommandType.TAKEOFF, accepted=True, reason=""),
        sequence=2,
        timestamp=1.0,
    )
    state_msg = adapter.make_state(make_report(), sequence=3, timestamp=1.0)
    for method, message in [
        (adapter.parse_command, ack_msg),
        (adapter.parse_command, state_msg),
        (adapter.parse_ack, command_msg),
        (adapter.parse_ack, state_msg),
        (adapter.parse_state, command_msg),
        (adapter.parse_state, ack_msg),
    ]:
        with pytest.raises(AdapterError, match="message_id"):
            method(message)


@pytest.mark.parametrize("method", ["parse_command", "parse_ack", "parse_state"])
def test_parse_rejects_non_message(adapter: StanagAdapter, method: str) -> None:
    with pytest.raises(AdapterError):
        getattr(adapter, method)(make_message().to_dict())


def test_parse_rejects_header_identity_mismatch(adapter: StanagAdapter) -> None:
    other = StanagAdapter(cucs_id=2, vsm_id=3, vehicle_id=404)
    messages = [
        (adapter.parse_command, other.make_command(
            Command(CommandType.TAKEOFF, {}), sequence=1, timestamp=1.0
        )),
        (adapter.parse_ack, other.make_ack(
            CommandAck(sequence=1, command=CommandType.TAKEOFF, accepted=True),
            sequence=2, timestamp=1.0,
        )),
        (adapter.parse_state, other.make_state(make_report(), sequence=3, timestamp=1.0)),
    ]
    for method, message in messages:
        with pytest.raises(AdapterError, match="header"):
            method(message)
````

## 51. `tests/test_web.py`

````python
"""Tests for the stdlib HTTP/SSE dashboard backend."""

from __future__ import annotations

import contextlib
import http.client
import json
import socket
import threading
import time
from typing import Iterator

import pytest

from carrier_sim.web import DashboardApp, WebError, create_server


def _request(
    port: int,
    method: str,
    path: str,
    body: dict | bytes | None = None,
) -> tuple[int, dict[str, str], bytes]:
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        headers = {"Content-Type": "application/json"}
        payload: bytes | None
        if isinstance(body, bytes):
            payload = body
        elif body is None:
            payload = None
        else:
            payload = json.dumps(body).encode("utf-8")
        conn.request(method, path, body=payload, headers=headers)
        response = conn.getresponse()
        data = response.read()
        return response.status, dict(response.getheaders()), data
    finally:
        conn.close()


def _json(data: bytes) -> dict:
    return json.loads(data.decode("utf-8"))


@contextlib.contextmanager
def running_dashboard(
    scenario: str = "case1_pattern", time_scale: float = 100.0
) -> Iterator[tuple[DashboardApp, int]]:
    httpd, app = create_server("127.0.0.1", 0, scenario, time_scale)
    port = httpd.server_address[1]
    thread = threading.Thread(
        target=httpd.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True
    )
    thread.start()
    try:
        yield app, port
    finally:
        app.shutdown()
        httpd.shutdown()
        thread.join(timeout=3.0)
        httpd.server_close()


def _wait_for(predicate, timeout: float = 5.0, interval: float = 0.02):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        value = predicate()
        if value:
            return value
        time.sleep(interval)
    return predicate()


def _latest_snapshot(port: int) -> dict | None:
    status, _, body = _request(port, "GET", "/api/latest")
    if status != 200:
        return None
    frame = _json(body)
    return frame if frame.get("type") == "snapshot" else None


def test_index_and_assets_are_served() -> None:
    with running_dashboard() as (_app, port):
        status, headers, body = _request(port, "GET", "/")
        assert status == 200
        assert "text/html" in headers["Content-Type"]
        text = body.decode("utf-8")
        assert "Carrier Recovery" in text
        assert "https://" not in text, "the dashboard must work offline (no CDN)"

        status, headers, body = _request(port, "GET", "/app.js")
        assert status == 200
        assert "javascript" in headers["Content-Type"]
        assert b"EventSource" in body

        status, headers, _ = _request(port, "GET", "/style.css")
        assert status == 200
        assert "css" in headers["Content-Type"]

        status, _, _ = _request(port, "GET", "/nope")
        assert status == 404


def test_meta_lists_builtin_scenarios() -> None:
    with running_dashboard() as (_app, port):
        status, _, body = _request(port, "GET", "/api/meta")
        assert status == 200
        meta = _json(body)
        assert meta["type"] == "meta"
        names = {item["name"] for item in meta["scenarios"]}
        assert {"case1_pattern", "nominal_landing", "go_around", "bolter",
                "catapult_takeoff"} <= names
        assert meta["run"]["status"] == "idle"
        assert meta["run"]["scenario"] == "case1_pattern"


def test_latest_is_idle_before_any_run() -> None:
    with running_dashboard() as (_app, port):
        status, _, body = _request(port, "GET", "/api/latest")
        assert status == 200
        assert _json(body) == {"type": "idle"}


def test_run_streams_snapshots() -> None:
    with running_dashboard() as (app, port):
        status, _, body = _request(
            port, "POST", "/api/run",
            {"scenario": "case1_pattern", "time_scale": 100},
        )
        assert status == 202
        assert _json(body)["ok"] is True

        latest = _wait_for(lambda: _latest_snapshot(port), timeout=5.0)
        assert latest is not None
        assert latest["state"]["sim_time"] >= 0.0
        assert set(
            ("mode", "altitude", "airspeed", "sink_rate", "clearance", "deck_state")
        ) <= set(latest["state"])
        assert app.run_info()["status"] in ("running", "done")


def test_invalid_requests_are_rejected() -> None:
    with running_dashboard() as (_app, port):
        status, _, body = _request(
            port, "POST", "/api/run", {"scenario": "does_not_exist", "time_scale": 20}
        )
        assert status == 400
        assert _json(body)["ok"] is False

        status, _, _ = _request(
            port, "POST", "/api/run", {"scenario": "case1_pattern", "time_scale": 0}
        )
        assert status == 400

        status, _, _ = _request(port, "POST", "/api/run", b"not-json")
        assert status == 400

        status, _, _ = _request(port, "POST", "/api/run", b"x" * 9000)
        assert status == 413

        status, _, _ = _request(port, "POST", "/api/control", {"action": "explode"})
        assert status == 400


def test_pause_and_resume() -> None:
    with running_dashboard(time_scale=5.0) as (app, port):
        assert _request(
            port, "POST", "/api/run",
            {"scenario": "case1_pattern", "time_scale": 5},
        )[0] == 202

        first = _wait_for(lambda: _latest_snapshot(port), timeout=5.0)
        assert first is not None

        assert _request(port, "POST", "/api/control", {"action": "pause"})[0] == 200
        assert _wait_for(lambda: app.run_info()["status"] == "paused", timeout=2.0)
        time.sleep(0.3)

        paused_a = app.run_info()["sim_time"]
        time.sleep(0.4)
        paused_b = app.run_info()["sim_time"]
        assert paused_b - paused_a <= 1.0, (paused_a, paused_b)

        assert _request(port, "POST", "/api/control", {"action": "resume"})[0] == 200
        assert _wait_for(lambda: app.run_info()["status"] == "running", timeout=2.0)
        time.sleep(0.4)
        resumed = _wait_for(
            lambda: app.run_info()["sim_time"] > paused_b + 0.5, timeout=3.0
        )
        assert resumed

        assert _request(port, "POST", "/api/control", {"action": "stop"})[0] == 200
        assert _wait_for(lambda: app.run_info()["status"] == "idle", timeout=3.0)


def test_sse_emits_meta_and_snapshot() -> None:
    with running_dashboard() as (app, port):
        assert _request(
            port, "POST", "/api/run",
            {"scenario": "nominal_landing", "time_scale": 100},
        )[0] == 202

        sock = socket.create_connection(("127.0.0.1", port), timeout=6.0)
        try:
            sock.sendall(
                b"GET /events HTTP/1.1\r\nHost: 127.0.0.1\r\n"
                b"Accept: text/event-stream\r\n\r\n"
            )
            buffer = b""
            frames: list[dict] = []
            headers_done = False
            deadline = time.monotonic() + 6.0
            while time.monotonic() < deadline:
                chunk = sock.recv(8192)
                if not chunk:
                    break
                buffer += chunk
                if not headers_done and b"\r\n\r\n" in buffer:
                    header_blob, buffer = buffer.split(b"\r\n\r\n", 1)
                    assert b"200" in header_blob.split(b"\r\n")[0]
                    assert b"text/event-stream" in header_blob
                    headers_done = True
                if not headers_done:
                    continue
                while b"\n\n" in buffer:
                    part, buffer = buffer.split(b"\n\n", 1)
                    for line in part.split(b"\n"):
                        if line.startswith(b"data: "):
                            frames.append(json.loads(line[6:].decode("utf-8")))
                types = [frame.get("type") for frame in frames]
                if "meta" in types and "snapshot" in types and "protocol" in types:
                    break
            types = [frame.get("type") for frame in frames]
            assert "meta" in types
            assert "snapshot" in types
            assert "protocol" in types
        finally:
            sock.close()
            app.stop()


def test_replay_returns_history_and_respects_upto() -> None:
    with running_dashboard() as (_app, port):
        status, _, body = _request(port, "GET", "/api/replay?scenario=case1_pattern")
        assert status == 200
        replay = _json(body)
        assert replay["type"] == "replay"
        assert replay["outcome"] == "ARRESTED"
        assert len(replay["reports"]) > 50
        assert replay["acks"]
        assert replay["reports"][-1]["state"]["mode"] in ("ROLLOUT", "GROUND")
        phases = [
            event["detail"]
            for report in replay["reports"]
            for event in report["events"]
            if event["event"] == "PATTERN_PHASE"
        ]
        assert phases[:5] == ["INITIAL", "BREAK", "DOWNWIND", "FINAL_TURN", "GROOVE"]

        status, _, body = _request(
            port, "GET", "/api/replay?scenario=case1_pattern&upto=130"
        )
        assert status == 200
        truncated = _json(body)
        assert truncated["outcome"] is None
        assert truncated["reports"][-1]["state"]["sim_time"] <= 130.0
        assert len(truncated["reports"]) < len(replay["reports"])

        status, _, _ = _request(port, "GET", "/api/replay?scenario=nope")
        assert status == 400
        status, _, _ = _request(port, "GET", "/api/replay?scenario=case1_pattern&upto=abc")
        assert status == 400


def test_create_server_rejects_unknown_scenario() -> None:
    with pytest.raises(WebError):
        create_server("127.0.0.1", 0, "not-a-scenario", 20.0)


def test_replay_acks_respect_upto_cutoff() -> None:
    with running_dashboard() as (_app, port):
        status, _, body = _request(
            port, "GET", "/api/replay?scenario=go_around&upto=10"
        )
        assert status == 200
        replay = _json(body)
        assert replay["outcome"] is None
        commands = [item["ack"]["command"] for item in replay["acks"]]
        assert "REQUEST_LANDING" in commands
        assert "GO_AROUND" not in commands
````
