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
