from __future__ import annotations

import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

RULE_VERSION = "3.1"
KEY_EVENT_TYPES = (
    "ARREST",
    "WAVEOFF",
    "BOLTER",
    "CATAPULT_LAUNCH",
    "DECK_FOUL",
    "MAINT_DISCREPANCY",
    "CAS_BRIEF",
    "CRASH",
    "DECK_MOVE",
)
_PEAK_FACTOR = 1.08
_DEFAULT_DB = Path(__file__).resolve().parents[3] / "data" / "ops.db"

EVENT_SOURCES = {"CATCC", "LSO", "DECK", "MAINT", "SIM", "METOC", "FAC", "JTAC", "STANAG", "API"}
SEVERITIES = ("info", "caution", "warning", "critical")

AIRCRAFT_SEED = [
    ("FA18-112", "F/A-18E", "VFA-27", "MC", 92, "A2A 4x", "M-2041", 42, "Radar BIT"),
    ("FA18-113", "F/A-18E", "VFA-27", "MC", 88, "A2G 2x", "M-2041", 44, "-"),
    ("FA18-114", "F/A-18F", "VFA-27", "MC", 76, "A2A 2x", "M-2042", 38, "ECS"),
    ("FA18-115", "F/A-18E", "VFA-27", "PMC", 64, "-", "-", 110, "Hydraulic leak"),
    ("FA18-116", "F/A-18E", "VFA-27", "MC", 95, "A2G 4x", "M-2044", 51, "-"),
    ("EA18-117", "EA-18G", "VAQ-131", "MC", 81, "EW pod", "M-2044", 57, "-"),
    ("FA18-118", "F/A-18F", "VFA-27", "NMC", 22, "-", "-", None, "Engine vibration"),
    ("FA18-119", "F/A-18E", "VFA-27", "MC", 90, "A2A 4x", "M-2042", 46, "-"),
    ("F35-120", "F-35C", "VFA-147", "PMC", 58, "A2G 2x", "M-2046", 92, "ALIS sync"),
    ("F35-121", "F-35C", "VFA-147", "MC", 84, "A2G 2x", "M-2046", 88, "-"),
]

PILOT_SEED = [
    ("P-019", "VIPER 11", "LCDR", "CASE I/II/III · LSO", 12, 1850, 42, "OK"),
    ("P-020", "VIPER 12", "LT", "CASE I/II · SEC LEAD", 4, 1120, 28, "OK"),
    ("P-021", "VIPER 21", "LCDR", "CASE I/III · TANKER", 18, 2010, 51, "OK"),
    ("P-022", "VIPER 22", "LTJG", "CASE I", 2, 480, 11, "CURRENCY"),
    ("P-023", "VIPER 31", "LT", "CASE I/II", 9, 990, 24, "OK"),
    ("P-024", "VIPER 32", "LT", "CASE I/III · LSO", 7, 1410, 38, "OK"),
    ("P-025", "RAMP 01", "LCDR", "CASE III · NIGHT", 21, 2300, 63, "DNS"),
    ("P-026", "SHELL 01", "LT", "TANKER · CASE I/II", 6, 1280, 31, "OK"),
]

MISSION_SEED = [
    ("M-2041", "STRIKE", "4x F/A-18E", 10, 38, "LAUNCHED"),
    ("M-2042", "CAP", "2x F/A-18F", 32, 46, "RECOVERING"),
    ("M-2043", "TANKER", "1x F/A-18E", 55, 32, "PLANNED"),
    ("M-2044", "EW", "2x EA-18G", 64, 40, "PLANNED"),
    ("M-2045", "SAR", "1x MH-60S", 40, 20, "STANDBY"),
    ("M-2046", "STRIKE", "2x F-35C", 20, 30, "MAINT"),
]

RULE_SEED = [
    ("waveoff_detection", "2.3", 1),
    ("touchdown_dispersion", "1.8", 1),
    ("autograde_lso", "3.1", 1),
    ("readiness_score", "3.1", 1),
    ("danger_close_cas", "1.2", 1),
]


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _as_float(value: Any, default: float) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return default
    return number if math.isfinite(number) else default

