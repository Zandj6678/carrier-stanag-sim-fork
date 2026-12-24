"""CASE I left-hand landing pattern state machine.

A deliberately simplified kinematic pattern for the dry-run model::

    INITIAL -> BREAK -> DOWNWIND -> FINAL_TURN -> GROOVE

``CaseIPattern`` is a pure guidance/state machine.  It does not integrate any
dynamics; callers pass in the current aircraft state each step and receive a
:class:`PatternTarget` describing the heading, altitude, speed and (for the
reversals) the rate-limited turn to fly.  Phase transitions are reported once
through :meth:`CaseIPattern.on_phase_change` so the model can emit
``PATTERN_PHASE`` events.

Coordinate frame follows :mod:`carrier_sim.messages`: +x down the deck (+BRC
090), +y to the left of the approach centreline, altitude in metres MSL.
Headings use the same convention (0 = +y, 90 = +x).
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Optional

from ..config import NM, SimConfig

__all__ = ["CaseIPattern", "PatternPhase", "PatternTarget"]


class PatternPhase(str, Enum):
    """The five phases of the simplified CASE I pattern."""

    INITIAL = "INITIAL"
    BREAK = "BREAK"
    DOWNWIND = "DOWNWIND"
    FINAL_TURN = "FINAL_TURN"
    GROOVE = "GROOVE"


@dataclass(frozen=True)
class PatternTarget:
    """Guidance target for the current pattern phase.

    ``heading_deg`` of ``None`` means "hold current heading" (the groove hands
    off to the approach guidance).  ``turn_rate_deg_s`` of ``None`` means the
    heading is tracked first-order; otherwise the heading is rate-limited at
    ``turn_rate_deg_s`` in ``turn_direction`` (-1 left, +1 right, 0 none).
    """

    heading_deg: Optional[float]
    altitude: float
    airspeed: float
    turn_rate_deg_s: Optional[float]
    turn_direction: int


def _wrap180(angle_deg: float) -> float:
    return (angle_deg + 180.0) % 360.0 - 180.0


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


class CaseIPattern:
    """Simplified CASE I pattern state machine (see module docstring)."""

    def __init__(self, config: SimConfig) -> None:
        self.config = config
        self.phase: PatternPhase = PatternPhase.INITIAL
        self._pending: Optional[PatternPhase] = None
        self._phase_start: float = 0.0

    # -- lifecycle -----------------------------------------------------------
    def reset(self) -> None:
        """Return to the start of the initial leg."""
        self.phase = PatternPhase.INITIAL
        self._pending = None
        self._phase_start = 0.0

    def final_turn_expired(self, sim_time: float) -> bool:
        """True when FINAL_TURN has exceeded a full reversal plus slack.

        The lateral geometry is not guaranteed to converge for every positive
        turn-rate combination; the model uses this signal to wave off instead
        of circling the pattern forever.
        """
        if self.phase is not PatternPhase.FINAL_TURN:
            return False
        budget = 30.0 + 180.0 / self.config.pattern_final_turn_rate_deg_s
        return sim_time - self._phase_start > budget

    def on_phase_change(self) -> Optional[PatternPhase]:
        """Return the newly entered phase once, then ``None``."""
        pending = self._pending
        self._pending = None
        return pending

    # -- transitions ---------------------------------------------------------
    def _transition(
        self, x: float, y: float, heading_deg: float, sim_time: float
    ) -> None:
        """Advance at most one phase based on the supplied current state."""

        cfg = self.config
        if self.phase is PatternPhase.INITIAL:
            if x >= -0.05 * NM:
                self.phase = PatternPhase.BREAK
        elif self.phase is PatternPhase.BREAK:
            if abs(_wrap180(270.0 - heading_deg)) <= 10.0:
                self.phase = PatternPhase.DOWNWIND
        elif self.phase is PatternPhase.DOWNWIND:
            if x <= -cfg.pattern_abm_nm * NM:
                self.phase = PatternPhase.FINAL_TURN
        elif self.phase is PatternPhase.FINAL_TURN:
            # Require an almost complete rollout: handing off at 15 deg of
            # heading error leaves too much lateral offset for the 3/4 NM gate.
            if abs(_wrap180(90.0 - heading_deg)) <= 5.0 and y <= 0.7 * NM:
                self.phase = PatternPhase.GROOVE
        # GROOVE is terminal until reset().

    def _mark_phase_start(self, sim_time: float) -> None:
        self._phase_start = sim_time

    def update(
        self,
        *,
        x: float,
        y: float,
        heading_deg: float,
        altitude: float,
        airspeed: float,
        sim_time: float,
    ) -> PatternTarget:
        """Return guidance for the current phase, advancing it if due."""

        previous = self.phase
        self._transition(x, y, heading_deg, sim_time)
        if self.phase is not previous:
            self._pending = self.phase
            self._mark_phase_start(sim_time)

        cfg = self.config
        if self.phase is PatternPhase.INITIAL:
            return PatternTarget(
                heading_deg=90.0,
                altitude=cfg.pattern_initial_altitude,
                airspeed=cfg.pattern_initial_speed,
                turn_rate_deg_s=None,
                turn_direction=0,
            )
        if self.phase is PatternPhase.BREAK:
            return PatternTarget(
                heading_deg=270.0,
                altitude=cfg.pattern_downwind_altitude,
                airspeed=cfg.pattern_break_speed,
                turn_rate_deg_s=cfg.pattern_break_turn_rate_deg_s,
                turn_direction=-1,
            )
        if self.phase is PatternPhase.DOWNWIND:
            # Cross-track bias towards the configured abeam offset.  The gain
            # must be strong enough to null a few hundred metres of break-out
            # offset during the downwind leg; 0.001 deg/m was far too weak.
            target_heading = 270.0 + _clamp(
                0.05 * (cfg.pattern_abm_nm * NM - y), -15.0, 15.0
            )
            return PatternTarget(
                heading_deg=target_heading,
                altitude=cfg.pattern_downwind_altitude,
                airspeed=cfg.pattern_downwind_speed,
                turn_rate_deg_s=None,
                turn_direction=0,
            )
        if self.phase is PatternPhase.FINAL_TURN:
            return PatternTarget(
                heading_deg=90.0,
                altitude=cfg.pattern_final_altitude,
                airspeed=cfg.pattern_final_speed,
                turn_rate_deg_s=cfg.pattern_final_turn_rate_deg_s,
                turn_direction=-1,
            )
        # GROOVE: hand off to the approach guidance.
        return PatternTarget(
            heading_deg=None,
            altitude=cfg.pattern_final_altitude,
            airspeed=cfg.pattern_final_speed,
            turn_rate_deg_s=None,
            turn_direction=0,
        )
