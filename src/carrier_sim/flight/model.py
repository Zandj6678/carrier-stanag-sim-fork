"""Flight-model contract implemented by the dry-run and FlightGear adapters.

The ``flight`` package depends only on :mod:`carrier_sim.messages` and
:mod:`carrier_sim.config` (it must never import the ``stanag`` layer).  Any
concrete model exposes four operations: :meth:`reset`, :meth:`apply_command`,
:meth:`step` and :meth:`snapshot`.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from ..messages import INITIAL_STATES, Command, CommandAck, StateReport

__all__ = ["FlightModel", "INITIAL_STATES"]


@runtime_checkable
class FlightModel(Protocol):
    """Minimal interface shared by every flight model.

    ``step`` advances the simulation by ``dt`` seconds of simulated time.
    ``snapshot`` returns the current state and drains any accumulated events.
    """

    def reset(self, initial: str = "final") -> None:
        """Reset the model to one of :data:`INITIAL_STATES`."""

    def apply_command(self, command: Command) -> CommandAck:
        """Apply a command and return the acknowledgement."""

    def step(self, dt: float) -> None:
        """Integrate the model forward by ``dt`` seconds."""

    def snapshot(self) -> StateReport:
        """Return the current state, draining accumulated events."""
