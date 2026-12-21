"""End-to-end tests: VSM + CUCS over in-memory and UDP transports.

These exercise the real ``DryRunFlightModel`` and the STANAG codec/adapter via
the services, so they are intentionally an integration layer rather than unit
tests.
"""

from __future__ import annotations

import asyncio
import contextlib
import dataclasses
import json
import time

import pytest

from carrier_sim.config import SimConfig
from carrier_sim.cucs import CucsResult, CucsClient
from carrier_sim.messages import Command, CommandType, EventType
from carrier_sim.scenario import ScenarioError, load_scenario
from carrier_sim.stanag.adapter import StanagAdapter
from carrier_sim.stanag.codec import decode, encode
from carrier_sim.stanag.constants import MessageId
from carrier_sim.stanag.messages import StanagHeader, StanagMessage
from carrier_sim.transport import make_in_memory_pair, open_udp_endpoint
from carrier_sim.vsm import VsmService

FAST = SimConfig(time_scale=500.0, telemetry_hz=20.0)


def _run_pair(config: SimConfig, scenario, timeout_s: float = 10.0) -> CucsResult:
    """Run a VSM and a CUCS against an in-memory endpoint pair."""

    async def main() -> CucsResult:
        vsm_endpoint, client_endpoint = make_in_memory_pair()
        service = VsmService(config)
        client = CucsClient(client_endpoint, config, scenario)

        vsm_task = asyncio.create_task(
            service.run(vsm_endpoint, duration_s=scenario.duration_s)
        )
        try:
            return await asyncio.wait_for(client.run(timeout_s=timeout_s), timeout_s)
        finally:
            vsm_task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await vsm_task

    return asyncio.run(main())


# ---------------------------------------------------------------------------
# Scenario loading
# ---------------------------------------------------------------------------

def test_load_builtin_scenario() -> None:
    scenario = load_scenario("nominal_landing")

    assert scenario.name == "nominal_landing"
    assert scenario.initial == "final"
    assert scenario.duration_s == pytest.approx(130.0)
    assert [step.command for step in scenario.steps] == [
        CommandType.REQUEST_LANDING,
        CommandType.SET_SPEED,
    ]
    assert all(step.at >= 0 for step in scenario.steps)
    assert scenario.pending_at(0.0)


def test_load_scenario_by_path(tmp_path) -> None:
    path = tmp_path / "custom.json"
    path.write_text(
        json.dumps(
            {
                "name": "custom",
                "description": "test",
                "initial": "airborne",
                "duration_s": 5.0,
                "steps": [{"at": 1.0, "command": "APPROACH", "params": {}}],
            }
        ),
        encoding="utf-8",
    )

    scenario = load_scenario(str(path))

    assert scenario.name == "custom"
    assert scenario.initial == "airborne"
    assert scenario.steps[0].command is CommandType.APPROACH


def test_unknown_scenario_raises() -> None:
    with pytest.raises(ScenarioError):
        load_scenario("scenario_that_does_not_exist")


@pytest.mark.parametrize(
    "payload",
    [
        {"name": "bad", "initial": "space", "duration_s": 1.0, "steps": []},
        {"name": "bad", "initial": "final", "duration_s": -1.0, "steps": []},
        {
            "name": "bad",
            "initial": "final",
            "duration_s": 10.0,
            "steps": [{"at": 5.0, "command": "REQUEST_LANDING", "params": {}},
                      {"at": 1.0, "command": "REQUEST_LANDING", "params": {}}],
        },
        {
            "name": "bad",
            "initial": "final",
            "duration_s": 10.0,
            "steps": [{"at": 0.0, "command": "TELEPORT", "params": {}}],
        },
    ],
)
def test_invalid_scenarios_raise(tmp_path, payload) -> None:
    path = tmp_path / "bad.json"
    path.write_text(json.dumps(payload), encoding="utf-8")

    with pytest.raises(ScenarioError):
        load_scenario(str(path))


# ---------------------------------------------------------------------------
# In-memory end-to-end
# ---------------------------------------------------------------------------

def test_nominal_landing_in_memory() -> None:
    scenario = load_scenario("nominal_landing")

    result = _run_pair(FAST, scenario)

    assert result.acks, "expected at least one command acknowledgement"
    assert any(ack.accepted for ack in result.acks)
    assert result.reports, "expected telemetry state reports"

    events = [event for report in result.reports for event in report.events]
    assert any(
        event.type is EventType.TOUCHDOWN_ARRESTED for event in events
    ), "the arrested landing event should appear in telemetry"
    assert result.reports[-1].sim_time >= scenario.duration_s


def test_case1_pattern_in_memory() -> None:
    scenario = load_scenario("case1_pattern")

    started = time.perf_counter()
    result = _run_pair(FAST, scenario)
    elapsed = time.perf_counter() - started
    assert elapsed < 3.0, f"CASE I e2e took {elapsed:.2f}s"

    assert any(ack.accepted for ack in result.acks)
    events = [event for report in result.reports for event in report.events]
    phases = [
        event.detail for event in events if event.type is EventType.PATTERN_PHASE
    ]
    assert phases == ["INITIAL", "BREAK", "DOWNWIND", "FINAL_TURN", "GROOVE"]
    assert any(event.type is EventType.LSO_CALL for event in events)
    assert any(event.type is EventType.TOUCHDOWN_ARRESTED for event in events)
    assert result.reports[-1].sim_time >= scenario.duration_s


# ---------------------------------------------------------------------------
# UDP loopback smoke test
# ---------------------------------------------------------------------------

def test_udp_loopback_smoke() -> None:
    # Short duration + gentle time scale keeps the datagram volume low enough
    # that UDP loopback is reliable on Windows.
    scenario = dataclasses.replace(load_scenario("nominal_landing"), duration_s=20.0)
    config = SimConfig(time_scale=50.0, telemetry_hz=2.0)

    async def main() -> CucsResult:
        vsm_endpoint = await open_udp_endpoint("127.0.0.1", 0)
        port = vsm_endpoint.local_addr[1]
        client_endpoint = await open_udp_endpoint(
            "127.0.0.1", 0, remote=("127.0.0.1", port)
        )
        service = VsmService(config)
        client = CucsClient(client_endpoint, config, scenario)

        vsm_task = asyncio.create_task(
            service.run(vsm_endpoint, duration_s=scenario.duration_s)
        )
        try:
            return await client.run(timeout_s=8.0)
        finally:
            vsm_task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await vsm_task
            await client_endpoint.close()
            await vsm_endpoint.close()

    result = asyncio.run(asyncio.wait_for(main(), 10.0))

    assert result.acks, "UDP round-trip should deliver an ack"
    assert result.reports, "UDP round-trip should deliver telemetry"


# ---------------------------------------------------------------------------
# VSM datagram handling details
# ---------------------------------------------------------------------------

def _make_command_message(
    adapter: StanagAdapter,
    command: Command,
    sequence: int,
) -> bytes:
    return encode(adapter.make_command(command, sequence=sequence))


def test_duplicate_and_out_of_order_sequences_dropped() -> None:
    service = VsmService(FAST)
    adapter = service.adapter
    command = Command(type=CommandType.REQUEST_LANDING, params={}, sequence=7)
    datagram = _make_command_message(adapter, command, sequence=7)

    first = service.handle_datagram(datagram)
    duplicate = service.handle_datagram(datagram)

    stale = service.handle_datagram(
        _make_command_message(adapter, command, sequence=3)
    )

    assert len(first) == 1
    assert duplicate == []
    assert stale == []
    ack_message = decode(first[0])
    assert ack_message.header.message_id == int(MessageId.COMMAND_ACK)


def test_malformed_and_unexpected_datagrams_ignored() -> None:
    service = VsmService(FAST)

    assert service.handle_datagram(b"definitely not json") == []
    assert service.handle_datagram(b"{}") == []
    assert service.handle_datagram(encode(service.adapter.make_state(
        service.bridge.state, 1
    ))) == []


def test_semantically_invalid_command_is_rejected_with_ack() -> None:
    service = VsmService(FAST)
    header = StanagHeader(
        cucs_id=1,
        vsm_id=1,
        vehicle_id=101,
        message_id=int(MessageId.MISSION_COMMAND),
        sequence=3,
        timestamp=time.time(),
    )
    message = StanagMessage(
        header=header,
        payload={
            "command": "SET_SPEED",
            "params": {"airspeed": 9999.0},
            "sequence": 3,
            "issued_at": 0.0,
        },
    )

    replies = service.handle_datagram(encode(message))

    assert len(replies) == 1
    ack_message = decode(replies[0])
    assert ack_message.header.message_id == int(MessageId.COMMAND_ACK)
    ack = service.adapter.parse_ack(ack_message)
    assert ack.accepted is False
    assert ack.reason.startswith("rejected:")


def test_telemetry_emitted_per_period_and_events_only_on_first() -> None:
    config = SimConfig(time_scale=1.0, telemetry_hz=2.0, dt=0.05)
    service = VsmService(config)
    adapter = service.adapter

    # Land request is accepted at t=0 and produces a CLEARANCE_GRANTED event.
    service.handle_datagram(
        _make_command_message(
            adapter,
            Command(type=CommandType.REQUEST_LANDING, params={}, sequence=1),
            sequence=1,
        )
    )

    datagrams = service.advance(1.0)  # sim_time 1.0 -> periods 0.0, 0.5, 1.0

    assert len(datagrams) == 3
    states = [adapter.parse_state(decode(d)) for d in datagrams]
    assert all(state.sim_time == pytest.approx(1.0) for state in states)
    assert any(
        event.type is EventType.CLEARANCE_GRANTED for event in states[0].events
    )
    assert all(state.events == () for state in states[1:])
