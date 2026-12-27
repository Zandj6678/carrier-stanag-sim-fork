from __future__ import annotations

from typing import Any

from ..ops_common import _as_float, simulate_catapult


class RulesMixin:
    """Rule pack 3.1 enrichment applied before persisting an event."""

    def _apply_rules(self, event: dict[str, Any]) -> dict[str, Any]:
        payload = dict(event.get("payload") or {})
        flags: list[str] = []
        type_ = event["type"]
        if type_ in {"WAVEOFF", "BOLTER", "DECK_FOUL", "MAINT_DISCREPANCY"}:
            if event["severity"] == "info":
                event["severity"] = "warning"
        if type_ == "ARREST":
            payload.setdefault("grade", "OK" if _as_float(payload.get("sink_fpm"), 700) <= 800 else "OK CUT")
        if type_ == "CATAPULT_LAUNCH":
            mode = str(payload.get("mode") or "steam").lower()
            result = simulate_catapult(
                mode,
                _as_float(payload.get("weight_lb"), 46000),
                _as_float(payload.get("wod_kt"), 25),
                energy_mj=_as_float(payload.get("energy_mj"), 80),
                pressure_psi=_as_float(payload.get("pressure_psi"), 3800),
                stroke_m=_as_float(payload.get("stroke_m"), 95),
            )
            payload.update(result)
            if result["decision"] == "NO-GO":
                event["severity"] = "warning"
                flags.append("CATAPULT_NO_GO")
            else:
                event["severity"] = "info"
                flags.append("CATAPULT_GO")
        if type_ == "CAS_BRIEF":
            friendlies = payload.get("friendlies") or {}
            if isinstance(friendlies, dict):
                distance = _as_float(friendlies.get("distance_m"), 9999)
                close = bool(friendlies.get("danger_close")) or distance < 300
                if close:
                    payload["danger_close"] = True
                    event["severity"] = "warning"
                    flags.append("DANGER_CLOSE")
        if flags:
            payload["rule_flags"] = flags
        event["payload"] = payload
        return event
