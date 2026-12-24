"""In-process bridge between decoded commands and the flight model.

The bridge owns a :class:`~carrier_sim.flight.model.FlightModel`, resets it,
dispatches commands and advances the simulation in fixed chunks of
``config.dt``.  It performs no I/O and no asyncio work; the network layers
(``vsm``/``cucs``) sit on top of it.
"""

from __future__ import annotations

import dataclasses
import logging
from typing import TYPE_CHECKING

from .config import SimConfig
from .messages import Command, CommandAck, Event, StateReport

if TYPE_CHECKING:  # pragma: no cover - typing only, keeps the import lazy
    from .flight.model import FlightModel

logger = logging.getLogger(__name__)

# Guard against pathological dt/time_scale combinations.
_MAX_CHUNKS = 1_000_000


def _strip_events(report: StateReport) -> StateReport:
    return dataclasses.replace(report, events=())


class Bridge:
    """Glue object: reset/dispatch/advance around a flight model."""

    def __init__(self, config: SimConfig, model: "FlightModel | None" = None) -> None:
        self.config = config
        if model is None:
            # Imported lazily so this module (and its unit tests) do not
            # depend on the flight layer being importable.
            from .flight.dry_run import DryRunFlightModel

            model = DryRunFlightModel(config)
        self._model = model

        # Establish a well-defined initial state so ``state`` is always valid.
        self._model.reset("final")
        self._state: StateReport = _strip_events(self._model.snapshot())

    @property
    def state(self) -> StateReport:
        """Return the most recently produced report (events stripped)."""

        return self._state

    def reset(self, initial: str = "final") -> StateReport:
        """Reset the model and return the resulting report (with events)."""

        self._model.reset(initial)
        report = self._model.snapshot()
        self._state = _strip_events(report)
        return report

    def handle_command(self, command: Command) -> CommandAck:
        """Dispatch a command to the flight model and return its ack."""

        return self._model.apply_command(command)

    def flush(self) -> StateReport:
        """Drain model events/state after out-of-band commands (e.g. final tick)."""

        report = self._model.snapshot()
        self._state = _strip_events(report)
        return report

    def advance(self, real_dt: float) -> StateReport:
        """Advance by ``real_dt * time_scale`` simulated seconds.

        The model is stepped in chunks of at most ``config.dt`` (the final
        chunk may be shorter but is never zero).  Events produced during all
        chunks are merged into the returned report and cleared afterwards.
        """

        if real_dt < 0:
            raise ValueError("real_dt must be non-negative")

        sim_dt = real_dt * self.config.time_scale
        if sim_dt <= 0.0:
            return _strip_events(self._state)

        tol = 1e-9
        dt_cap = self.config.dt
        remaining = sim_dt
        events: list[Event] = []
        last: StateReport | None = None
        chunks = 0

        while remaining > tol:
            chunk = dt_cap if remaining >= dt_cap else remaining
            self._model.step(chunk)
            last = self._model.snapshot()
            events.extend(last.events)
            remaining -= chunk
            chunks += 1
            if chunks >= _MAX_CHUNKS:  # pragma: no cover - defensive
                logger.warning("advance() hit the chunk cap")
                break

        if last is None:  # pragma: no cover - sim_dt > 0 guarantees a chunk
            return _strip_events(self._state)

        merged = dataclasses.replace(last, events=tuple(events))
        self._state = _strip_events(merged)
        return merged
