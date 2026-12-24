"""Vehicle Specific Module: STANAG decoding, command dispatch and telemetry.

The VSM receives encoded mission commands, forwards them to a
:class:`~carrier_sim.bridge.Bridge` and periodically publishes vehicle-state
telemetry.  It is transport-agnostic; :meth:`VsmService.run` is the only part
that touches an :class:`~carrier_sim.transport.Endpoint`.
"""

from __future__ import annotations

import asyncio
import dataclasses
import logging
from collections.abc import Mapping

from .bridge import Bridge
from .config import SimConfig
from .messages import (
    CommandAck,
    CommandType,
    Event,
    MessageError,
    StateReport,
)
from .stanag.adapter import AdapterError, StanagAdapter
from .stanag.codec import ProtocolError, decode, encode
from .stanag.constants import (
    DEFAULT_CUCS_ID,
    DEFAULT_VEHICLE_ID,
    DEFAULT_VSM_ID,
    MessageId,
)
from .transport import Endpoint

logger = logging.getLogger(__name__)


class VsmService:
    """A single-vehicle VSM built on top of :class:`Bridge`."""

    def __init__(
        self,
        config: SimConfig = SimConfig(),
        vehicle_id: int = DEFAULT_VEHICLE_ID,
        cucs_id: int = DEFAULT_CUCS_ID,
        vsm_id: int = DEFAULT_VSM_ID,
    ) -> None:
        self.config = config
        self.vehicle_id = vehicle_id
        self.bridge = Bridge(config)
        self.adapter = StanagAdapter(
            cucs_id=cucs_id, vsm_id=vsm_id, vehicle_id=vehicle_id
        )

        self._sequence = 0
        self._last_command_sequence = -1
        self._next_telemetry = 0.0
        self._pending_events: list[Event] = []

    # -- helpers -----------------------------------------------------------
    def _next_sequence(self) -> int:
        self._sequence += 1
        return self._sequence

    def _reject(self, sequence: int, message: object, exc: Exception) -> list[bytes]:
        """Build a single ``accepted=False`` ack for a bad command."""

        name = None
        payload = getattr(message, "payload", None)
        if isinstance(payload, Mapping):
            name = payload.get("command")
        try:
            command_type = CommandType(name) if name is not None else None
        except ValueError:
            command_type = None
        if command_type is None:
            return []
        ack = CommandAck(
            sequence=sequence,
            command=command_type,
            accepted=False,
            reason=f"rejected: {exc}",
        )
        try:
            encoded = encode(self.adapter.make_ack(ack, self._next_sequence()))
        except (AdapterError, MessageError) as encode_exc:  # pragma: no cover
            logger.warning("could not encode rejection ack: %s", encode_exc)
            return []
        return [encoded]

    # -- command handling --------------------------------------------------
    def handle_datagram(self, data: bytes) -> list[bytes]:
        """Process one inbound datagram; return zero or more reply datagrams."""

        try:
            message = decode(data)
        except ProtocolError as exc:
            logger.debug("dropping undecodable datagram: %s", exc)
            return []

        if message.header.message_id != int(MessageId.MISSION_COMMAND):
            logger.debug(
                "ignoring unexpected message id %s", message.header.message_id
            )
            return []

        header = message.header
        if (
            header.cucs_id != self.adapter.cucs_id
            or header.vsm_id != self.adapter.vsm_id
            or header.vehicle_id != self.adapter.vehicle_id
        ):
            logger.debug("ignoring command addressed to another identity")
            return []

        sequence = header.sequence
        if sequence <= self._last_command_sequence:
            logger.debug(
                "dropping duplicate/out-of-order command sequence %s", sequence
            )
            return []
        self._last_command_sequence = sequence

        try:
            command = self.adapter.parse_command(message)
        except (AdapterError, MessageError) as exc:
            logger.debug("rejecting command: %s", exc)
            return self._reject(sequence, message, exc)

        ack = self.bridge.handle_command(command)
        return [encode(self.adapter.make_ack(ack, self._next_sequence()))]

    # -- telemetry ---------------------------------------------------------
    def advance(self, real_dt: float) -> list[bytes]:
        """Advance the bridge and return any due telemetry datagrams."""

        report = self.bridge.advance(real_dt)
        self._pending_events.extend(report.events)

        datagrams: list[bytes] = []
        first = True
        interval = self.config.telemetry_interval
        # A large time_scale can jump several telemetry periods at once; emit
        # one message per period to keep the schedule in sim time.
        while report.sim_time >= self._next_telemetry:
            if first:
                events = tuple(self._pending_events)
                self._pending_events.clear()
                first = False
            else:
                events = ()
            state = dataclasses.replace(report, events=events)
            datagrams.append(
                encode(self.adapter.make_state(state, self._next_sequence()))
            )
            self._next_telemetry += interval
        return datagrams

    # -- live loop ---------------------------------------------------------
    async def run(
        self,
        endpoint: Endpoint,
        duration_s: float | None = None,
        tick: float = 0.05,
    ) -> StateReport:
        """Pump inbound commands and publish telemetry until ``duration_s``."""

        async def pump() -> None:
            while True:
                try:
                    data = await endpoint.recv()
                except (ConnectionError, OSError):
                    return
                for reply in self.handle_datagram(data):
                    try:
                        await endpoint.send(reply)
                    except (ConnectionError, OSError):
                        return

        pump_task = asyncio.ensure_future(pump())
        endpoint_down = False
        try:
            while True:
                await asyncio.sleep(tick)
                for datagram in self.advance(tick):
                    try:
                        await endpoint.send(datagram)
                    except (ConnectionError, OSError):
                        logger.debug("endpoint closed while sending telemetry")
                        endpoint_down = True
                        break
                    # Let the receiver drain; a fast time_scale produces bursts.
                    await asyncio.sleep(0)
                if endpoint_down:
                    break
                if (
                    duration_s is not None
                    and self.bridge.state.sim_time >= duration_s
                ):
                    break
        finally:
            pump_task.cancel()
            try:
                await pump_task
            except (asyncio.CancelledError, ConnectionError):
                pass
            except Exception:  # pragma: no cover - defensive
                logger.debug("pump task ended with an error", exc_info=True)
        return self.bridge.state


__all__ = ["VsmService"]
