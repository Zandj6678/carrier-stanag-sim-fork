"""Tests for the STANAG-inspired envelope, codec and adapter layer."""

from __future__ import annotations

import itertools
import json
import math
import time

import pytest

from carrier_sim.messages import (
    Clearance,
    Command,
    CommandAck,
    CommandType,
    DeckState,
    Event,
    EventType,
    MessageError,
    Mode,
    StateReport,
    ack_to_dict,
    state_to_dict,
)
from carrier_sim.stanag import (
    DEFAULT_CUCS_ID,
    DEFAULT_VEHICLE_ID,
    DEFAULT_VSM_ID,
    MAX_DATAGRAM_BYTES,
    PROTOCOL_VERSION,
    AdapterError,
    MessageId,
    ProtocolError,
    StanagAdapter,
    StanagHeader,
    StanagMessage,
    decode,
    encode,
)

HEADER_FIELDS = (
    "cucs_id",
    "vsm_id",
    "vehicle_id",
    "message_id",
    "sequence",
    "timestamp",
)


def make_header(**overrides) -> StanagHeader:
    values = {
        "cucs_id": DEFAULT_CUCS_ID,
        "vsm_id": DEFAULT_VSM_ID,
        "vehicle_id": DEFAULT_VEHICLE_ID,
        "message_id": int(MessageId.MISSION_COMMAND),
        "sequence": 7,
        "timestamp": 1765000000.25,
    }
    values.update(overrides)
    return StanagHeader(**values)


def make_message(payload=None, **header_overrides) -> StanagMessage:
    body = {} if payload is None else payload
    return StanagMessage(make_header(**header_overrides), body)


def make_report(**overrides) -> StateReport:
    values = {
        "sim_time": 98.5,
        "mode": Mode.LANDING,
        "x": -120.0,
        "y": 2.5,
        "altitude": 361.6,
        "airspeed": 65.0,
        "ground_speed": 53.0,
        "sink_rate": 3.24,
        "heading_deg": 90.0,
        "flight_path_deg": -3.5,
        "throttle": 0.45,
        "gear_down": True,
        "flaps_deg": 30.0,
        "deck_state": DeckState.CLEAR,
        "clearance": Clearance.GRANTED,
        "events": (
            Event(EventType.CLEARANCE_GRANTED, "cleared", 0.0),
            Event(EventType.TOUCHDOWN_ARRESTED, "wire-2", 98.5),
        ),
    }
    values.update(overrides)
    return StateReport(**values)


@pytest.fixture()
def adapter() -> StanagAdapter:
    return StanagAdapter()


# ---------------------------------------------------------------------------
# constants
# ---------------------------------------------------------------------------

def test_constants_and_message_ids() -> None:
    assert PROTOCOL_VERSION == "0.1"
    assert DEFAULT_CUCS_ID == 1
    assert DEFAULT_VSM_ID == 1
    assert DEFAULT_VEHICLE_ID == 101
    assert MAX_DATAGRAM_BYTES == 60_000
    assert [int(member) for member in MessageId] == [200, 201, 300]


def test_error_hierarchy() -> None:
    assert issubclass(ProtocolError, MessageError)
    assert issubclass(AdapterError, MessageError)


# ---------------------------------------------------------------------------
# envelope objects
# ---------------------------------------------------------------------------

def test_header_round_trip() -> None:
    header = make_header()
    assert StanagHeader.from_dict(header.to_dict()) == header
    assert header.version == PROTOCOL_VERSION
    assert header.to_dict()["version"] == PROTOCOL_VERSION


def test_header_version_defaults_when_missing() -> None:
    data = make_header().to_dict()
    del data["version"]
    assert StanagHeader.from_dict(data).version == PROTOCOL_VERSION


BAD_HEADER_VALUES = [
    ("cucs_id", -1),
    ("cucs_id", 65536),
    ("cucs_id", True),
    ("cucs_id", 1.0),
    ("cucs_id", "1"),
    ("vsm_id", -1),
    ("vsm_id", 70000),
    ("vsm_id", False),
    ("vehicle_id", -5),
    ("vehicle_id", 65536),
    ("vehicle_id", None),
    ("message_id", -1),
    ("message_id", 65536),
    ("message_id", 200.0),
    ("message_id", True),
    ("sequence", -1),
    ("sequence", True),
    ("sequence", 1.5),
    ("sequence", "7"),
    ("timestamp", -0.5),
    ("timestamp", math.nan),
    ("timestamp", math.inf),
    ("timestamp", True),
    ("timestamp", "now"),
    ("timestamp", None),
    ("version", 1),
    ("version", ""),
    ("version", None),
]


@pytest.mark.parametrize("field, value", BAD_HEADER_VALUES)
def test_header_rejects_invalid_fields(field: str, value) -> None:
    with pytest.raises(MessageError):
        make_header(**{field: value})
    data = make_header().to_dict()
    data[field] = value
    with pytest.raises(MessageError):
        StanagHeader.from_dict(data)


@pytest.mark.parametrize("field", HEADER_FIELDS)
def test_header_from_dict_rejects_missing_field(field: str) -> None:
    data = make_header().to_dict()
    del data[field]
    with pytest.raises(MessageError, match="missing field"):
        StanagHeader.from_dict(data)


@pytest.mark.parametrize("value", [None, [], "header", 3])
def test_header_from_dict_requires_object(value) -> None:
    with pytest.raises(MessageError):
        StanagHeader.from_dict(value)


def test_message_round_trip() -> None:
    message = make_message(
        {"command": "TAKEOFF", "params": {}, "sequence": 7, "issued_at": 1.5}
    )
    assert StanagMessage.from_dict(message.to_dict()) == message
    assert message.to_dict()["payload"] == message.payload
    assert message.to_dict()["header"] == message.header.to_dict()


@pytest.mark.parametrize("root", [None, [], ["header"], "x", 1])
def test_message_from_dict_requires_object(root) -> None:
    with pytest.raises(MessageError):
        StanagMessage.from_dict(root)


@pytest.mark.parametrize(
    "envelope",
    [
        {},
        {"payload": {}},
        {"header": make_header().to_dict()},
        {"header": make_header().to_dict(), "payload": [1, 2]},
        {"header": make_header().to_dict(), "payload": None},
        {"header": "bad", "payload": {}},
    ],
)
def test_message_from_dict_rejects_invalid_envelopes(envelope) -> None:
    with pytest.raises(MessageError):
        StanagMessage.from_dict(envelope)


def test_message_constructor_rejects_bad_values() -> None:
    with pytest.raises(MessageError):
        StanagMessage(header="bad", payload={})
    with pytest.raises(MessageError):
        StanagMessage(header=make_header(), payload=["x"])


# ---------------------------------------------------------------------------
# codec
# ---------------------------------------------------------------------------

def test_codec_round_trip_with_unicode() -> None:
    payload = {"note": "détail ✓ 漢字", "nested": {"list": [1, 2, {"k": "v"}]}}
    message = make_message(payload)
    data = encode(message)
    assert isinstance(data, bytes)
    assert b", " not in data  # compact separators
    assert "détail".encode("utf-8") in data  # ensure_ascii=False
    assert decode(data) == message
    assert decode(bytearray(data)) == message
    assert decode(memoryview(data)) == message


@pytest.mark.parametrize("value", ["text", 123, None, [1], {"a": 1}])
def test_decode_rejects_non_bytes_like(value) -> None:
    with pytest.raises(ProtocolError):
        decode(value)


def test_decode_rejects_invalid_utf8() -> None:
    with pytest.raises(ProtocolError):
        decode(b"\xff\xfe\x00")


@pytest.mark.parametrize("data", [b"", b"{", b"null", b"[]", b"42", b'"text"'])
def test_decode_rejects_bad_json_or_root(data: bytes) -> None:
    with pytest.raises(ProtocolError):
        decode(data)


def test_decode_rejects_missing_header() -> None:
    with pytest.raises(ProtocolError):
        decode(b'{"payload":{}}')


def test_decode_rejects_invalid_header_fields() -> None:
    data = make_message().to_dict()
    data["header"]["sequence"] = -1
    with pytest.raises(ProtocolError):
        decode(json.dumps(data).encode("utf-8"))


@pytest.mark.parametrize("message_id", [1, 202, 999, 12345])
def test_decode_rejects_unknown_message_id(message_id: int) -> None:
    bad = make_message({"x": 1}, message_id=message_id)
    with pytest.raises(ProtocolError, match="unknown message_id"):
        decode(encode(bad))


def test_encode_rejects_non_message() -> None:
    with pytest.raises(ProtocolError):
        encode({"header": {}})


def test_encode_rejects_unserialisable_payload() -> None:
    with pytest.raises(ProtocolError):
        encode(make_message({"bad": object()}))


def test_max_datagram_size_boundary() -> None:
    base = encode(make_message({"blob": ""}))
    room = MAX_DATAGRAM_BYTES - len(base)
    exact = encode(make_message({"blob": "x" * room}))
    assert len(exact) == MAX_DATAGRAM_BYTES
    assert decode(exact).payload["blob"] == "x" * room
    with pytest.raises(ProtocolError, match="MAX_DATAGRAM_BYTES"):
        encode(make_message({"blob": "x" * (room + 1)}))


# ---------------------------------------------------------------------------
# adapter: identity and envelope
# ---------------------------------------------------------------------------

def test_adapter_default_ids(adapter: StanagAdapter) -> None:
    assert adapter.cucs_id == DEFAULT_CUCS_ID
    assert adapter.vsm_id == DEFAULT_VSM_ID
    assert adapter.vehicle_id == DEFAULT_VEHICLE_ID


def test_adapter_custom_ids_used_in_header() -> None:
    adapter = StanagAdapter(cucs_id=2, vsm_id=3, vehicle_id=404)
    message = adapter.make_command(
        Command(CommandType.TAKEOFF, {}), sequence=1, timestamp=2.0
    )
    assert isinstance(message.header, StanagHeader)
    assert (message.header.cucs_id, message.header.vsm_id, message.header.vehicle_id) == (
        2,
        3,
        404,
    )
    assert message.header.version == PROTOCOL_VERSION
    assert message.header.message_id == int(MessageId.MISSION_COMMAND)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"cucs_id": -1},
        {"cucs_id": 65536},
        {"cucs_id": 1.0},
        {"vsm_id": True},
        {"vsm_id": "1"},
        {"vehicle_id": 70000},
    ],
)
def test_adapter_rejects_invalid_ids(kwargs) -> None:
    with pytest.raises(AdapterError):
        StanagAdapter(**kwargs)


@pytest.mark.parametrize("sequence", [-1, True, 1.5, "1", None])
def test_make_command_rejects_bad_sequence(adapter: StanagAdapter, sequence) -> None:
    with pytest.raises(AdapterError):
        adapter.make_command(Command(CommandType.TAKEOFF, {}), sequence=sequence)


@pytest.mark.parametrize("timestamp", [-1.0, math.nan, math.inf, True, "now"])
def test_make_command_rejects_bad_timestamp(adapter: StanagAdapter, timestamp) -> None:
    with pytest.raises(AdapterError):
        adapter.make_command(
            Command(CommandType.TAKEOFF, {}), sequence=1, timestamp=timestamp
        )


def test_make_uses_time_when_timestamp_is_none(adapter: StanagAdapter) -> None:
    before = time.time()
    message = adapter.make_command(Command(CommandType.TAKEOFF, {}), sequence=1)
    after = time.time()
    assert before - 1.0 <= message.header.timestamp <= after + 1.0
    ack = adapter.make_ack(
        CommandAck(sequence=1, command=CommandType.TAKEOFF, accepted=True, reason="ok"),
        sequence=2,
    )
    assert before - 1.0 <= ack.header.timestamp <= after + 1.0


def test_make_sets_message_ids(adapter: StanagAdapter) -> None:
    command = adapter.make_command(
        Command(CommandType.TAKEOFF, {}), sequence=1, timestamp=5.0
    )
    ack = adapter.make_ack(
        CommandAck(sequence=1, command=CommandType.TAKEOFF, accepted=True, reason="ok"),
        sequence=2,
        timestamp=5.0,
    )
    state = adapter.make_state(make_report(), sequence=3, timestamp=5.0)
    assert command.header.message_id == int(MessageId.MISSION_COMMAND)
    assert ack.header.message_id == int(MessageId.COMMAND_ACK)
    assert state.header.message_id == int(MessageId.VEHICLE_STATE)
    assert (command.header.sequence, ack.header.sequence, state.header.sequence) == (
        1,
        2,
        3,
    )


# ---------------------------------------------------------------------------
# adapter: commands
# ---------------------------------------------------------------------------

VALID_COMMANDS = [
    (CommandType.TAKEOFF, {}),
    (CommandType.APPROACH, {}),
    (CommandType.REQUEST_LANDING, {}),
    (CommandType.GO_AROUND, {}),
    (CommandType.SET_SPEED, {"airspeed": 30}),
    (CommandType.SET_SPEED, {"airspeed": 200}),
    (CommandType.SET_SPEED, {"airspeed": 120.5}),
    (CommandType.SET_HEADING, {"heading_deg": 0}),
    (CommandType.SET_HEADING, {"heading_deg": 360}),
    (CommandType.SET_HEADING, {"heading_deg": 271.25}),
    (CommandType.SET_ALTITUDE, {"altitude": 0}),
    (CommandType.SET_ALTITUDE, {"altitude": 5000}),
    (CommandType.SET_ALTITUDE, {"altitude": 305.5}),
    (CommandType.NAV_TO, {"x": 0, "y": 0}),
    (CommandType.NAV_TO, {"x": -200000, "y": 200000}),
    (CommandType.NAV_TO, {"x": 12345.5, "y": -6789.25}),
    (CommandType.RESET, {"initial": "deck"}),
    (CommandType.RESET, {"initial": "final"}),
    (CommandType.RESET, {"initial": "airborne"}),
    (CommandType.RESET, {"initial": "initial"}),
    (CommandType.CHECK_IN, {}),
    (CommandType.ENTER_PATTERN, {}),
]


@pytest.mark.parametrize("command_type, params", VALID_COMMANDS)
def test_command_round_trip(
    adapter: StanagAdapter, command_type: CommandType, params: dict
) -> None:
    message = adapter.make_command(
        Command(command_type, params), sequence=11, timestamp=42.5
    )
    assert message.header.message_id == int(MessageId.MISSION_COMMAND)
    assert message.header.sequence == 11
    assert message.header.timestamp == 42.5
    parsed = adapter.parse_command(message)
    assert parsed.type is command_type
    assert parsed.params == params
    assert parsed.sequence == 11
    assert parsed.issued_at == 42.5
    # ... and again through the wire codec.
    assert adapter.parse_command(decode(encode(message))) == parsed


def test_make_command_payload_and_sequence_override(adapter: StanagAdapter) -> None:
    command = Command(
        CommandType.RESET, {"initial": "deck"}, sequence=99, issued_at=1.0
    )
    message = adapter.make_command(command, sequence=7, timestamp=12.5)
    assert message.payload["command"] == "RESET"
    assert message.payload["params"] == {"initial": "deck"}
    assert message.payload["sequence"] == 7
    assert message.payload["issued_at"] == 12.5
    parsed = adapter.parse_command(message)
    assert parsed.sequence == 7
    assert parsed.issued_at == 12.5


INVALID_COMMANDS = [
    (CommandType.TAKEOFF, {"airspeed": 100}),
    (CommandType.APPROACH, {"x": 1}),
    (CommandType.REQUEST_LANDING, {"reason": "x"}),
    (CommandType.GO_AROUND, {"speed": 75}),
    (CommandType.SET_SPEED, {}),
    (CommandType.SET_SPEED, {"airspeed": 100, "extra": 1}),
    (CommandType.SET_SPEED, {"airspeed": 100, "heading_deg": 90}),
    (CommandType.SET_SPEED, {"airspeed": 29.9}),
    (CommandType.SET_SPEED, {"airspeed": 200.1}),
    (CommandType.SET_SPEED, {"airspeed": True}),
    (CommandType.SET_SPEED, {"airspeed": "100"}),
    (CommandType.SET_SPEED, {"airspeed": None}),
    (CommandType.SET_SPEED, {"airspeed": math.nan}),
    (CommandType.SET_SPEED, {"airspeed": math.inf}),
    (CommandType.SET_HEADING, {}),
    (CommandType.SET_HEADING, {"heading_deg": -0.1}),
    (CommandType.SET_HEADING, {"heading_deg": 360.5}),
    (CommandType.SET_HEADING, {"heading_deg": False}),
    (CommandType.SET_ALTITUDE, {}),
    (CommandType.SET_ALTITUDE, {"altitude": -1}),
    (CommandType.SET_ALTITUDE, {"altitude": 5000.5}),
    (CommandType.SET_ALTITUDE, {"altitude": "high"}),
    (CommandType.NAV_TO, {"x": 0}),
    (CommandType.NAV_TO, {"y": 0}),
    (CommandType.NAV_TO, {"x": 0, "y": 0, "z": 0}),
    (CommandType.NAV_TO, {"x": -200000.5, "y": 0}),
    (CommandType.NAV_TO, {"x": 0, "y": 200000.5}),
    (CommandType.NAV_TO, {"x": math.nan, "y": 0}),
    (CommandType.NAV_TO, {"x": 0, "y": True}),
    (CommandType.RESET, {}),
    (CommandType.RESET, {"initial": "space"}),
    (CommandType.RESET, {"initial": 1}),
    (CommandType.RESET, {"initial": "deck", "extra": 1}),
    (CommandType.CHECK_IN, {"x": 1}),
    (CommandType.ENTER_PATTERN, {"reason": "x"}),
]


@pytest.mark.parametrize("command_type, params", INVALID_COMMANDS)
def test_make_command_rejects_semantic_errors(
    adapter: StanagAdapter, command_type: CommandType, params: dict
) -> None:
    with pytest.raises(AdapterError):
        adapter.make_command(Command(command_type, params), sequence=1, timestamp=1.0)


@pytest.mark.parametrize("command_type, params", INVALID_COMMANDS)
def test_parse_command_rejects_semantic_errors(
    adapter: StanagAdapter, command_type: CommandType, params: dict
) -> None:
    payload = {
        "command": command_type.value,
        "params": dict(params),
        "sequence": 1,
        "issued_at": 0.0,
    }
    message = make_message(payload, message_id=int(MessageId.MISSION_COMMAND))
    with pytest.raises(AdapterError):
        adapter.parse_command(message)


def test_command_validation_rejects_bad_objects(adapter: StanagAdapter) -> None:
    with pytest.raises(AdapterError):
        adapter.make_command("TAKEOFF", sequence=1)
    with pytest.raises(AdapterError):
        adapter.make_command(Command("TAKEOFF", {}), sequence=1)
    with pytest.raises(AdapterError):
        adapter.make_command(Command(CommandType.TAKEOFF, [("a", 1)]), sequence=1)


@pytest.mark.parametrize(
    "payload",
    [
        {"command": "WARP", "params": {}},
        {"command": 5, "params": {}},
        {"params": {}, "sequence": 1},
        {"command": "TAKEOFF", "params": {}, "sequence": -1},
        {"command": "SET_SPEED", "params": {"airspeed": 100.0}, "issued_at": "soon"},
    ],
)
def test_parse_command_rejects_invalid_payload(adapter: StanagAdapter, payload) -> None:
    message = make_message(payload, message_id=int(MessageId.MISSION_COMMAND))
    with pytest.raises(AdapterError):
        adapter.parse_command(message)


# ---------------------------------------------------------------------------
# adapter: acks and states
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "ack",
    [
        CommandAck(sequence=5, command=CommandType.SET_SPEED, accepted=True, reason="ok"),
        CommandAck(
            sequence=0,
            command=CommandType.RESET,
            accepted=False,
            reason="aircraft on deck",
        ),
    ],
)
def test_ack_round_trip(adapter: StanagAdapter, ack: CommandAck) -> None:
    message = adapter.make_ack(ack, sequence=21, timestamp=10.0)
    assert message.header.message_id == int(MessageId.COMMAND_ACK)
    assert message.header.sequence == 21
    assert message.payload == ack_to_dict(ack)
    assert adapter.parse_ack(message) == ack
    assert adapter.parse_ack(decode(encode(message))) == ack


@pytest.mark.parametrize(
    "payload",
    [
        {"command": "WARP", "sequence": 1, "accepted": True},
        {"command": "TAKEOFF", "accepted": True},
        {"command": "TAKEOFF", "sequence": 1, "accepted": "yes"},
        {"command": "TAKEOFF", "sequence": -1, "accepted": True},
    ],
)
def test_parse_ack_rejects_invalid_payload(adapter: StanagAdapter, payload) -> None:
    message = make_message(payload, message_id=int(MessageId.COMMAND_ACK))
    with pytest.raises(AdapterError):
        adapter.parse_ack(message)


def test_make_ack_and_state_reject_bad_objects(adapter: StanagAdapter) -> None:
    with pytest.raises(AdapterError):
        adapter.make_ack({"sequence": 1}, sequence=1)
    with pytest.raises(AdapterError):
        adapter.make_state({"mode": "LANDING"}, sequence=1)


@pytest.mark.parametrize("mode", list(Mode))
def test_state_round_trip_every_mode(adapter: StanagAdapter, mode: Mode) -> None:
    report = make_report(mode=mode)
    message = adapter.make_state(report, sequence=4, timestamp=8.0)
    assert message.header.message_id == int(MessageId.VEHICLE_STATE)
    assert message.payload == state_to_dict(report)
    assert adapter.parse_state(message) == report
    assert adapter.parse_state(decode(encode(message))) == report


@pytest.mark.parametrize(
    "deck_state, clearance",
    list(itertools.product(list(DeckState), list(Clearance))),
)
def test_state_round_trip_deck_and_clearance(
    adapter: StanagAdapter, deck_state: DeckState, clearance: Clearance
) -> None:
    report = make_report(deck_state=deck_state, clearance=clearance)
    parsed = adapter.parse_state(
        decode(encode(adapter.make_state(report, sequence=5, timestamp=9.0)))
    )
    assert parsed == report
    assert parsed.deck_state is deck_state
    assert parsed.clearance is clearance


def test_state_round_trip_includes_events(adapter: StanagAdapter) -> None:
    report = make_report()
    parsed = adapter.parse_state(
        decode(encode(adapter.make_state(report, sequence=1, timestamp=1.0)))
    )
    assert parsed.events == report.events
    assert [event.type for event in parsed.events] == [
        EventType.CLEARANCE_GRANTED,
        EventType.TOUCHDOWN_ARRESTED,
    ]
    assert parsed.events[1].detail == "wire-2"
    empty = adapter.parse_state(
        adapter.make_state(make_report(events=()), sequence=2, timestamp=2.0)
    )
    assert empty.events == ()


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"mode": "WARP"},
        {"sim_time": 1.0, "mode": "LANDING"},
        {"sim_time": 0.0, "mode": "CRUISE", "events": [{"event": "WARP"}]},
    ],
)
def test_parse_state_rejects_invalid_payload(adapter: StanagAdapter, payload) -> None:
    message = make_message(payload, message_id=int(MessageId.VEHICLE_STATE))
    with pytest.raises(AdapterError):
        adapter.parse_state(message)


# ---------------------------------------------------------------------------
# adapter: wrong message ids and non-message inputs
# ---------------------------------------------------------------------------

def test_parse_rejects_wrong_message_id(adapter: StanagAdapter) -> None:
    command_msg = adapter.make_command(
        Command(CommandType.TAKEOFF, {}), sequence=1, timestamp=1.0
    )
    ack_msg = adapter.make_ack(
        CommandAck(sequence=1, command=CommandType.TAKEOFF, accepted=True, reason=""),
        sequence=2,
        timestamp=1.0,
    )
    state_msg = adapter.make_state(make_report(), sequence=3, timestamp=1.0)
    for method, message in [
        (adapter.parse_command, ack_msg),
        (adapter.parse_command, state_msg),
        (adapter.parse_ack, command_msg),
        (adapter.parse_ack, state_msg),
        (adapter.parse_state, command_msg),
        (adapter.parse_state, ack_msg),
    ]:
        with pytest.raises(AdapterError, match="message_id"):
            method(message)


@pytest.mark.parametrize("method", ["parse_command", "parse_ack", "parse_state"])
def test_parse_rejects_non_message(adapter: StanagAdapter, method: str) -> None:
    with pytest.raises(AdapterError):
        getattr(adapter, method)(make_message().to_dict())


def test_parse_rejects_header_identity_mismatch(adapter: StanagAdapter) -> None:
    other = StanagAdapter(cucs_id=2, vsm_id=3, vehicle_id=404)
    messages = [
        (adapter.parse_command, other.make_command(
            Command(CommandType.TAKEOFF, {}), sequence=1, timestamp=1.0
        )),
        (adapter.parse_ack, other.make_ack(
            CommandAck(sequence=1, command=CommandType.TAKEOFF, accepted=True),
            sequence=2, timestamp=1.0,
        )),
        (adapter.parse_state, other.make_state(make_report(), sequence=3, timestamp=1.0)),
    ]
    for method, message in messages:
        with pytest.raises(AdapterError, match="header"):
            method(message)
