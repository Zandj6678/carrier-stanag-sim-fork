"""Carrier deck / landing-clearance state machine.

``CarrierOps`` owns the two pieces of carrier state the flight layer needs:
whether the deck is available (``CLEAR``/``BUSY``) and the current landing
clearance (``Clearance``).  The dry-run model mutates it through
:meth:`CarrierOps.set_busy` / :meth:`CarrierOps.set_clear` and asks it to
adjudicate landing requests via :meth:`CarrierOps.evaluate_request`.
"""

from __future__ import annotations

import math

from ..config import NM, SimConfig
from ..messages import Clearance, DeckState

__all__ = ["CarrierOps"]

# The approach is flown towards +x, i.e. heading 90 degrees.
APPROACH_HEADING_DEG = 90.0

REASON_CLEARED = "cleared"
REASON_OUT_OF_RANGE = "out of range"
REASON_LATERAL_OFFSET = "lateral offset"
REASON_HEADING_ERROR = "heading error"
REASON_DECK_BUSY = "deck busy"


def wrap180(angle_deg: float) -> float:
    """Wrap an angle difference into ``(-180, 180]`` degrees."""
    return (angle_deg + 180.0) % 360.0 - 180.0


class CarrierOps:
    """Deck availability plus landing-clearance state machine."""

    def __init__(self, config: SimConfig) -> None:
        self._config = config
        self._deck_state: DeckState = DeckState.CLEAR
        self._clearance: Clearance = Clearance.NONE

    # -- read-only properties ------------------------------------------------
    @property
    def config(self) -> SimConfig:
        return self._config

    @property
    def deck_state(self) -> DeckState:
        return self._deck_state

    @property
    def clearance(self) -> Clearance:
        return self._clearance

    # -- explicit state transitions -----------------------------------------
    def reset(self) -> None:
        """Return to a freshly recovered deck: ``CLEAR`` / ``NONE``."""
        self._deck_state = DeckState.CLEAR
        self._clearance = Clearance.NONE

    def set_busy(self) -> None:
        """Mark the deck as occupied (e.g. after an arrested landing)."""
        self._deck_state = DeckState.BUSY

    def set_clear(self) -> None:
        """Mark the deck as available."""
        self._deck_state = DeckState.CLEAR

    def clear_clearance(self) -> None:
        """Drop any active landing clearance."""
        self._clearance = Clearance.NONE

    def grant_clearance(self) -> None:
        """Force a landing clearance (used by the LSO auto-clearance hand-off)."""
        self._clearance = Clearance.GRANTED

    def deny_clearance(self) -> None:
        """Record a denied clearance (e.g. a request made before the groove)."""
        self._clearance = Clearance.DENIED

    # -- request adjudication ------------------------------------------------
    def evaluate_request(
        self,
        *,
        range_m: float,
        lateral_m: float,
        heading_deg: float,
    ) -> tuple[Clearance, str]:
        """Adjudicate a landing request and update the stored clearance.

        Conditions, checked in order: within ``clearance_max_range_nm``,
        lateral offset within ``clearance_max_offset``, heading within
        ``clearance_max_lateral_deg`` of 90 degrees, and the deck ``CLEAR``.

        Returns ``(Clearance.GRANTED, "cleared")`` or
        ``(Clearance.DENIED, reason)``.
        """
        range_m = _finite(range_m, "range_m")
        lateral_m = _finite(lateral_m, "lateral_m")
        heading_deg = _finite(heading_deg, "heading_deg")

        cfg = self._config
        max_range = cfg.clearance_max_range_nm * NM

        if range_m > max_range:
            result = (Clearance.DENIED, REASON_OUT_OF_RANGE)
        elif abs(lateral_m) > cfg.clearance_max_offset:
            result = (Clearance.DENIED, REASON_LATERAL_OFFSET)
        elif abs(wrap180(heading_deg - APPROACH_HEADING_DEG)) > cfg.clearance_max_lateral_deg:
            result = (Clearance.DENIED, REASON_HEADING_ERROR)
        elif self._deck_state is not DeckState.CLEAR:
            result = (Clearance.DENIED, REASON_DECK_BUSY)
        else:
            result = (Clearance.GRANTED, REASON_CLEARED)

        self._clearance = result[0]
        return result


def _finite(value: float, name: str) -> float:
    """Coerce ``value`` to a finite float or raise :class:`ValueError`."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a number")
    result = float(value)
    if not math.isfinite(result):
        raise ValueError(f"{name} must be finite")
    return result
