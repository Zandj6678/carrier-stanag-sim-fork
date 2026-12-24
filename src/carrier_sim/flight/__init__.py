"""Flight layer: carrier state, dry-run model and experimental FlightGear glue.

The package deliberately depends only on :mod:`carrier_sim.messages` and
:mod:`carrier_sim.config` (never on the ``stanag`` layer).
"""

from __future__ import annotations

from .carrier import CarrierOps
from .dry_run import DryRunFlightModel, classify_lso_call
from .flightgear import (
    FGControls,
    FGState,
    FlightGearModel,
    format_control_line,
    format_state_line,
    parse_control_line,
    parse_state_line,
)
from .model import INITIAL_STATES, FlightModel
from .pattern import CaseIPattern, PatternPhase, PatternTarget

__all__ = [
    "CarrierOps",
    "CaseIPattern",
    "DryRunFlightModel",
    "FGControls",
    "FGState",
    "FlightGearModel",
    "FlightModel",
    "INITIAL_STATES",
    "PatternPhase",
    "PatternTarget",
    "classify_lso_call",
    "format_control_line",
    "format_state_line",
    "parse_control_line",
    "parse_state_line",
]
