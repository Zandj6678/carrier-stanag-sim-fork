"""Constants for the STANAG-inspired wire format.

This is a deliberately small, JSON-based subset inspired by STANAG 4586.  It
is *not* a complete STANAG 4586 implementation: only three message types and a
single compact JSON envelope are supported.
"""

from __future__ import annotations

from enum import IntEnum

PROTOCOL_VERSION = "0.1"
DEFAULT_CUCS_ID = 1
DEFAULT_VSM_ID = 1
DEFAULT_VEHICLE_ID = 101
MAX_DATAGRAM_BYTES = 60_000


class MessageId(IntEnum):
    """Message identifiers carried in the envelope header."""

    MISSION_COMMAND = 200
    COMMAND_ACK = 201
    VEHICLE_STATE = 300
