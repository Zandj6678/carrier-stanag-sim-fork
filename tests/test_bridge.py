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
