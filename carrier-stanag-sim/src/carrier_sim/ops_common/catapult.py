from __future__ import annotations

from typing import Any

from .constants import _PEAK_FACTOR, _as_float

def simulate_catapult(
    mode: str,
    weight_lb: float,
    wod_kt: float,
    *,
    pressure_psi: float = 3800.0,
    energy_mj: float = 80.0,
    stroke_m: float = 95.0,
) -> dict[str, Any]:
    """Simplified launch model for the demo UI (not operational data).

    The numbers are plausible ranges for a demonstrator, not a specific
    catapult or aircraft performance model.
    """

    if not isinstance(mode, str) or mode.lower() not in {"steam", "emals"}:
        raise ValueError(f"unsupported catapult mode {mode!r}; expected 'steam' or 'emals'")
    mode = mode.lower()
    weight_lb = max(20000.0, min(80000.0, _as_float(weight_lb, 46000.0)))
    wod_kt = max(0.0, min(45.0, _as_float(wod_kt, 25.0)))
    pressure_psi = max(2000.0, min(5200.0, _as_float(pressure_psi, 3800.0)))
    energy_mj = max(20.0, min(140.0, _as_float(energy_mj, 80.0)))
    stroke_m = max(70.0, min(110.0, _as_float(stroke_m, 95.0)))

    if mode == "emals":
        end_speed_kt = (
            118.0
            + 0.22 * energy_mj
            + 0.55 * wod_kt
            - 0.00055 * (weight_lb - 46000.0)
            + 0.05 * (stroke_m - 95.0)
        )
        v_mps = end_speed_kt * 0.514444
        drive_label = f"{energy_mj:.0f} MJ"
    else:
        end_speed_kt = (
            96.0
            + 0.013 * pressure_psi
            + 0.55 * wod_kt
            - 0.00060 * (weight_lb - 46000.0)
            + 0.06 * (stroke_m - 95.0)
        )
        v_mps = end_speed_kt * 0.514444
        drive_label = f"{pressure_psi:.0f} PSI"

    # Mean longitudinal acceleration over the stroke, with a small peak
    # factor for the early-stroke spike (demo simplification).
    mean_g = (v_mps**2) / (2.0 * stroke_m * 9.81)
    peak_g = _PEAK_FACTOR * mean_g

    min_end_speed = 135.0
    max_g = 4.2
    warnings: list[str] = []
    if end_speed_kt < min_end_speed:
        warnings.append("END SPEED BELOW MINIMUM")
    if peak_g > max_g:
        warnings.append("PEAK G ABOVE LIMIT")
    if wod_kt < 20.0:
        warnings.append("LOW WOD")
    decision = "GO" if not warnings else "NO-GO"
    return {
        "mode": mode,
        "drive": drive_label,
        "weight_lb": round(weight_lb),
        "wod_kt": round(wod_kt, 1),
        "stroke_m": round(stroke_m, 1),
        "end_speed_kt": round(end_speed_kt, 1),
        "peak_g": round(peak_g, 2),
        "min_end_speed_kt": min_end_speed,
        "max_g": max_g,
        "decision": decision,
        "warnings": warnings,
        "model": "demo-simplified-v0.1",
    }
