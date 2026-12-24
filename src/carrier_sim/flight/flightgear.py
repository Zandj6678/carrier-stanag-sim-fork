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
