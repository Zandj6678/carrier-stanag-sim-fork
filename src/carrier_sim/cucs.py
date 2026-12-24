"""CUCS client: drive a VSM with a scenario over an arbitrary endpoint.

The client sends mission commands in file order as telemetry reaches the
scheduled time, collecting acks and state reports.  It never opens sockets
itself; the endpoint is injected by the caller.
"""

from __future__ import annotations

import asyncio
import logging
import time
from dataclasses import dataclass

from .config import SimConfig
from .messages import Command, CommandAck, MessageError, StateReport
from .scenario import Scenario
from .stanag.adapter import AdapterError, StanagAdapter
from .stanag.codec import ProtocolError, decode, encode
from .stanag.constants import MessageId
from .transport import Endpoint

logger = logging.getLogger(__name__)

_RECV_POLL = 0.1


@dataclass(frozen=True)
class CucsResult:
    """Outcome of a CUCS run."""

    reports: tuple[StateReport, ...]
    acks: tuple[CommandAck, ...]
    timed_out: bool


class CucsClient:
    """A scripted CUCS that plays back a :class:`Scenario`."""

    def __init__(
        self,
        endpoint: Endpoint,
        config: SimConfig,
        scenario: Scenario,
        adapter: StanagAdapter | None = None,
    ) -> None:
        self.endpoint = endpoint
        self.config = config
        self.scenario = scenario
        self.adapter = adapter if adapter is not None else StanagAdapter()
        self._sequence = 0

    async def _send_step(self, step_index: int) -> None:
        step = self.scenario.steps[step_index]
        self._sequence += 1
        sequence = self._sequence
        command = Command(
            type=step.command,
            params=dict(step.params),
            sequence=sequence,
            issued_at=time.time(),
        )
        try:
            message = self.adapter.make_command(command, sequence=sequence)
        except (AdapterError, MessageError) as exc:
            logger.warning("skipping command %s: %s", step.command.value, exc)
            return
        await self.endpoint.send(encode(message))

    async def run(self, timeout_s: float = 30.0) -> CucsResult:
        """Play the scenario and return observed reports/acks."""

        reports: list[StateReport] = []
        acks: list[CommandAck] = []
        steps = self.scenario.steps
        index = 0
        timed_out = False
        start = time.monotonic()

        # Send everything due at the start of the run.
        while index < len(steps) and steps[index].at <= 0.0:
            await self._send_step(index)
            index += 1

        while True:
            done = (
                index >= len(steps)
                and bool(reports)
                and reports[-1].sim_time >= self.scenario.duration_s
            )
            if done:
                break
            if time.monotonic() - start >= timeout_s:
                timed_out = True
                break

            try:
                data = await asyncio.wait_for(
                    self.endpoint.recv(), timeout=_RECV_POLL
                )
            except asyncio.TimeoutError:
                continue
            except (ConnectionError, OSError):
                break

            try:
                message = decode(data)
            except ProtocolError as exc:
                logger.debug("ignoring malformed datagram: %s", exc)
                continue

            message_id = message.header.message_id
            if message_id == int(MessageId.COMMAND_ACK):
                try:
                    acks.append(self.adapter.parse_ack(message))
                except (AdapterError, MessageError) as exc:
                    logger.debug("ignoring bad ack: %s", exc)
                continue

            if message_id == int(MessageId.VEHICLE_STATE):
                try:
                    report = self.adapter.parse_state(message)
                except (AdapterError, MessageError) as exc:
                    logger.debug("ignoring bad state: %s", exc)
                    continue
                reports.append(report)
                while index < len(steps) and steps[index].at <= report.sim_time:
                    await self._send_step(index)
                    index += 1

        return CucsResult(
            reports=tuple(reports),
            acks=tuple(acks),
            timed_out=timed_out,
        )


__all__ = ["CucsClient", "CucsResult"]
