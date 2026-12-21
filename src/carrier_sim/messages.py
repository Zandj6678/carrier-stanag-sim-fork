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
