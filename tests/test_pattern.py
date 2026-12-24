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

