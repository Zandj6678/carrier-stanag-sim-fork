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
