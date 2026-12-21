"""Async endpoints used to exchange encoded STANAG datagrams.

Two implementations are provided:

* :class:`InMemoryEndpoint` -- an ``asyncio.Queue`` backed pair, handy for
  tests and for running the VSM and CUCS inside one process.
* :class:`UdpEndpoint` -- a one-datagram-per-message UDP endpoint built on
  ``asyncio.DatagramProtocol``.

Both satisfy the small :class:`Endpoint` protocol consumed by
``vsm.VsmService`` and ``cucs.CucsClient``.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Optional, Protocol, Tuple

logger = logging.getLogger(__name__)

Addr = Tuple[str, int]


class Endpoint(Protocol):
    """Minimal duplex byte-datagram endpoint."""

    async def send(self, data: bytes) -> None:
        """Send one datagram to the peer."""

    async def recv(self) -> bytes:
        """Await and return the next datagram from the peer."""

    async def close(self) -> None:
        """Release resources; further I/O raises :class:`ConnectionError`."""


class InMemoryEndpoint:
    """An in-process endpoint that delivers datagrams to its linked peer."""

    def __init__(self) -> None:
        self._queue: asyncio.Queue[Optional[bytes]] = asyncio.Queue()
        self._peer: "Optional[InMemoryEndpoint]" = None
        self._closed = False

    @property
    def closed(self) -> bool:
        return self._closed

    async def send(self, data: bytes) -> None:
        if self._closed:
            raise ConnectionError("cannot send on a closed endpoint")
        peer = self._peer
        if peer is None or peer._closed:
            raise ConnectionError("peer endpoint is not available")
        if not isinstance(data, (bytes, bytearray)):
            raise TypeError("send() expects bytes-like data")
        peer._queue.put_nowait(bytes(data))

    async def recv(self) -> bytes:
        if self._closed:
            raise ConnectionError("endpoint is closed")
        item = await self._queue.get()
        if item is None:  # close sentinel
            raise ConnectionError("endpoint is closed")
        return item

    async def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        # Wake a blocked receiver so it observes the close.
        self._queue.put_nowait(None)


def make_in_memory_pair() -> tuple[InMemoryEndpoint, InMemoryEndpoint]:
    """Return two endpoints wired to each other."""

    left = InMemoryEndpoint()
    right = InMemoryEndpoint()
    left._peer = right
    right._peer = left
    return left, right


class UdpEndpoint(asyncio.DatagramProtocol):
    """UDP endpoint where one datagram carries exactly one message."""

    def __init__(self, default_remote: Addr | None = None) -> None:
        self._default_remote = default_remote
        self._last_sender: Addr | None = None
        self._transport: asyncio.DatagramTransport | None = None
        self._queue: asyncio.Queue[Optional[bytes]] = asyncio.Queue()
        self._closed = False

    # -- asyncio.DatagramProtocol -----------------------------------------
    def connection_made(self, transport: asyncio.BaseTransport) -> None:
        self._transport = transport  # type: ignore[assignment]

    def datagram_received(self, data: bytes, addr: tuple[str, int]) -> None:
        self._last_sender = (addr[0], addr[1])
        if not self._closed:
            self._queue.put_nowait(bytes(data))

    def error_received(self, exc: Exception) -> None:
        # On Windows an ICMP port-unreachable surfaces here as
        # ConnectionRefusedError; it is normal for one-way UDP and harmless.
        if isinstance(exc, ConnectionRefusedError):
            logger.debug("ignoring UDP connection refused: %s", exc)
            return
        logger.debug("UDP socket error: %s", exc)

    def connection_lost(self, exc: Exception | None) -> None:
        self._closed = True
        self._transport = None
        self._queue.put_nowait(None)
        if exc is not None:
            logger.debug("UDP connection lost: %s", exc)

    # -- endpoint API ------------------------------------------------------
    @property
    def local_addr(self) -> Addr:
        transport = self._transport
        if transport is None:
            return ("0.0.0.0", 0)
        sockname = transport.get_extra_info("sockname")
        if not sockname:
            return ("0.0.0.0", 0)
        return (str(sockname[0]), int(sockname[1]))

    async def send(self, data: bytes) -> None:
        if self._closed or self._transport is None:
            raise ConnectionError("UDP endpoint is closed")
        if not isinstance(data, (bytes, bytearray)):
            raise TypeError("send() expects bytes-like data")
        remote = self._default_remote or self._last_sender
        if remote is None:
            # A listening server has no peer until the first datagram arrives;
            # there is nowhere to send yet, so drop instead of raising (which
            # would otherwise tear down the VSM loop before a client connects).
            logger.debug("dropping datagram: no peer address known yet")
            return
        self._transport.sendto(bytes(data), remote)

    async def recv(self) -> bytes:
        while True:
            item = await self._queue.get()
            if item is None:
                raise ConnectionError("UDP endpoint is closed")
            return item

    async def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        transport = self._transport
        if transport is not None:
            transport.close()
        self._queue.put_nowait(None)


async def open_udp_endpoint(
    host: str,
    port: int = 0,
    remote: Addr | None = None,
) -> UdpEndpoint:
    """Bind a UDP endpoint on ``host:port`` and optionally set a peer."""

    loop = asyncio.get_running_loop()
    _, protocol = await loop.create_datagram_endpoint(
        lambda: UdpEndpoint(default_remote=remote),
        local_addr=(host, port),
    )
    if not isinstance(protocol, UdpEndpoint):  # pragma: no cover - defensive
        raise RuntimeError("unexpected datagram protocol type")
    return protocol
