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
