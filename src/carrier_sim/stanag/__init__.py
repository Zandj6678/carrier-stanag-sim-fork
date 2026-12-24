"""STANAG-inspired envelope, JSON codec and internal-model adapter.

This package implements a deliberately simplified STANAG 4586-inspired
subset (header + compact JSON envelope, three message types).  It is not a
full or certified STANAG 4586 implementation.
"""

from __future__ import annotations

from .adapter import AdapterError, StanagAdapter
from .codec import ProtocolError, decode, encode
from .constants import (
    DEFAULT_CUCS_ID,
    DEFAULT_VEHICLE_ID,
    DEFAULT_VSM_ID,
    MAX_DATAGRAM_BYTES,
    PROTOCOL_VERSION,
    MessageId,
)
from .messages import StanagHeader, StanagMessage

__all__ = [
    "AdapterError",
    "DEFAULT_CUCS_ID",
    "DEFAULT_VEHICLE_ID",
    "DEFAULT_VSM_ID",
    "MAX_DATAGRAM_BYTES",
    "MessageId",
    "PROTOCOL_VERSION",
    "ProtocolError",
    "StanagAdapter",
    "StanagHeader",
    "StanagMessage",
    "decode",
    "encode",
]
