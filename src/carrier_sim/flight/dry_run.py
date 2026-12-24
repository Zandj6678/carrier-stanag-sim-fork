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
        # guard that stops a wave-off from immediately re-touching down
        self._deck_touchdown_suppressed = False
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
        self._deck_touchdown_suppressed = False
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

        if self._deck_touchdown_suppressed and self._altitude > cfg.deck_altitude + 5.0:
            self._deck_touchdown_suppressed = False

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
        self._deck_touchdown_suppressed = True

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
