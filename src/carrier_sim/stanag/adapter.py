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
