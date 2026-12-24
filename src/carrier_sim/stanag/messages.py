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
