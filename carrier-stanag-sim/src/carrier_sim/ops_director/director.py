from __future__ import annotations

import random
import threading
import time
import uuid
from typing import Any, Callable

from ..ops_common import _utc_now, simulate_catapult
from ..ops_store import OpsStore


class SortieDirector:
    """Coherent per-aircraft sortie lifecycle generator.

    Each aircraft follows a real recovery cycle rather than independent random
    events::

        DECK -> LAUNCH -> AIRBORNE -> CHECK_IN -> BALL_CALL -> LSO_CALL
             -> ARREST | WAVEOFF | BOLTER
             -> (go-around -> BALL_CALL -> ... -> ARREST) -> DECK -> ...

    Randomness chooses aircraft, mission, timings and outcomes, but a waveoff
    can never be followed by the same aircraft's next catapult launch: the jet
    must first fly a go-around and recover.
    """

    def __init__(
        self,
        store: OpsStore,
        rng: random.Random,
        clock: Callable[[], float] | None = None,
    ) -> None:
        self.store = store
        self._rng = rng
        self._clock = clock or time.monotonic
        self._lock = threading.RLock()
        self._sorties: list[dict[str, Any]] = []
        self._focus: dict[str, Any] | None = None
        self.auto_ops = True
        self._launch_free_at = 0.0
        self._build_fleet()

    # -- fleet setup --------------------------------------------------------
    def _build_fleet(self) -> None:
        aircraft = self.store.aircraft()
        pilots = self.store.pilots()
        missions = self.store.missions()
        if not aircraft or not pilots or not missions:
            return
        mission_by_id = {m["mission_id"]: m for m in missions}
        now = self._clock()
        for index, ac in enumerate(aircraft):
            pilot = pilots[index % len(pilots)]
            mission = mission_by_id.get(ac.get("next_mission")) or missions[index % len(missions)]
            state = self._base_state(ac, pilot, mission)
            phase = "HANGAR"
            action = "HANGAR"
            due = now + self._rng.uniform(6.0, 24.0)
            if ac.get("status") == "NMC":
                phase = "MAINT"
                action = "MAINT"
                due = now + self._rng.uniform(8.0, 20.0)
                self._set_deck(state)
                state.update({"gear": "UP", "flaps": "UP"})
            else:
                roll = self._rng.random()
                if roll < 0.25:
                    # Already on mission when the feed starts.
                    phase = "AIRBORNE"
                    action = "CHECK_IN"
                    due = now + self._rng.uniform(2.0, 14.0)
                    self._set_airborne(state)
                elif roll < 0.45:
                    # Already in the pattern; no fake launch in this session.
                    phase = "APPROACH"
                    action = "BALL"
                    due = now + self._rng.uniform(1.0, 8.0)
                    self._set_approach(state)
                elif roll < 0.60:
                    # Spot two aircraft on deck ready at start.
                    phase = "DECK"
                    action = "DECK_READY"
                    due = now + self._rng.uniform(1.5, 5.0)
                    self._set_deck(state)
                else:
                    # Remainder wait in the hangar; auto mode brings them up.
                    self._set_deck(state)
                    state.update({"gear": "UP", "flaps": "UP"})
            self._sorties.append({
                "aircraft": ac,
                "pilot": pilot,
                "mission": mission,
                "phase": phase,
                "action": action,
                "due": due,
                "retries": 0,
                "state": state,
            })
        approaches = [s for s in self._sorties if s["phase"] == "APPROACH"]
        self._focus = approaches[0] if approaches else None

    def _base_state(
        self, ac: dict[str, Any], pilot: dict[str, Any], mission: dict[str, Any]
    ) -> dict[str, Any]:
        damage = ac.get("last_discrepancy")
        return {
            "aircraft_type": ac.get("type") or "UNKNOWN",
            "squadron": ac.get("squadron") or "—",
            "callsign": pilot.get("callsign") or "—",
            "mission_type": mission.get("type") or "—",
            "speed_kt": 0.0,
            "alt_ft": 0.0,
            "vsi_fpm": 0.0,
            "glideslope_error_deg": 0.0,
            "lineup_m": 0.0,
            "aoa_deg": 0.0,
            "g": 1.0,
            "throttle_pct": 0,
            "fuel_pct": float(ac.get("fuel_pct") or 70.0),
            "heading_deg": 90.0,
            "bank_deg": 0.0,
            "pitch_deg": 0.0,
            "gear": "DOWN",
            "flaps": "FULL",
            "loadout": ac.get("ordnance") or "—",
            "damage": damage if damage and damage != "-" else "NONE",
            "clearance": "—",
            "wire": None,
        }

    def _set_airborne(self, state: dict[str, Any]) -> None:
        state.update({
            "speed_kt": round(self._rng.uniform(300.0, 430.0), 1),
            "alt_ft": float(self._rng.randint(8000, 26000)),
            "vsi_fpm": float(self._rng.randint(-300, 900)),
            "glideslope_error_deg": 0.0,
            "lineup_m": 0.0,
            "aoa_deg": round(self._rng.uniform(2.5, 5.5), 1),
            "g": round(self._rng.uniform(1.0, 1.4), 2),
            "throttle_pct": self._rng.randint(55, 85),
            "heading_deg": float(self._rng.choice([90, 120, 180, 270])),
            "bank_deg": float(self._rng.randint(-20, 20)),
            "pitch_deg": round(self._rng.uniform(-2.0, 5.0), 1),
            "gear": "UP",
            "flaps": "UP",
            "clearance": "—",
            "wire": None,
        })

    def _set_approach(self, state: dict[str, Any], alt_ft: int = 380) -> None:
        state.update({
            "speed_kt": round(self._rng.uniform(132.0, 142.0), 1),
            "alt_ft": float(alt_ft),
            "vsi_fpm": float(-self._rng.randint(650, 780)),
            "glideslope_error_deg": round(self._rng.uniform(-0.4, 0.4), 2),
            "lineup_m": round(self._rng.uniform(-5.0, 5.0), 1),
            "aoa_deg": round(self._rng.uniform(7.6, 8.8), 1),
            "g": 1.0,
            "throttle_pct": self._rng.randint(55, 70),
            "heading_deg": 90.0,
            "bank_deg": round(self._rng.uniform(-1.5, 1.5), 1),
            "pitch_deg": round(self._rng.uniform(3.0, 4.5), 1),
            "gear": "DOWN",
            "flaps": "FULL",
            "clearance": "CLEARED",
            "wire": None,
        })

    def _set_deck(self, state: dict[str, Any], wire: int | None = None) -> None:
        state.update({
            "speed_kt": 0.0,
            "alt_ft": 0.0,
            "vsi_fpm": 0.0,
            "glideslope_error_deg": 0.0,
            "lineup_m": 0.0,
            "aoa_deg": 0.0,
            "g": 1.0,
            "throttle_pct": 0,
            "heading_deg": 90.0,
            "bank_deg": 0.0,
            "pitch_deg": 0.0,
            "gear": "DOWN",
            "flaps": "FULL",
            "clearance": "—",
            "wire": wire,
        })

    # -- scheduling ---------------------------------------------------------
    def _later(self, sortie: dict[str, Any], action: str, low: float, high: float) -> None:
        sortie["action"] = action
        sortie["due"] = self._clock() + self._rng.uniform(low, high)

    def _event(
        self,
        sortie: dict[str, Any],
        type_: str,
        severity: str,
        source: str,
        phase: str,
        extra: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        payload = dict(extra or {})
        payload["state"] = dict(sortie["state"])
        payload["state"]["phase"] = sortie["phase"]
        return {
            "event_id": f"evt-{uuid.uuid4().hex[:12]}",
            "event_time": _utc_now(),
            "source": source,
            "type": type_,
            "severity": severity,
            "mission_id": sortie["mission"]["mission_id"],
            "aircraft_id": sortie["aircraft"]["aircraft_id"],
            "pilot_id": sortie["pilot"]["pilot_id"],
            "phase": phase,
            "payload": payload,
        }

    def next_event(self) -> dict[str, Any]:
        with self._lock:
            now = self._clock()
            due = [sortie for sortie in self._sorties if sortie["due"] <= now]
            if due:
                sortie = min(due, key=lambda item: item["due"])
                return self._advance(sortie)
            return self._telemetry()

    # -- operator-facing state / commands ----------------------------------
    def snapshot_entities(self) -> list[dict[str, Any]]:
        """Current state of every aircraft, safe to call from an HTTP thread."""
        with self._lock:
            now = self._clock()
            entities: list[dict[str, Any]] = []
            for sortie in self._sorties:
                state = dict(sortie["state"])
                state["phase"] = sortie["phase"]
                entities.append({
                    "aircraft_id": sortie["aircraft"]["aircraft_id"],
                    "pilot_id": sortie["pilot"]["pilot_id"],
                    "callsign": state.get("callsign"),
                    "type": state.get("aircraft_type"),
                    "squadron": state.get("squadron"),
                    "mission_id": sortie["mission"]["mission_id"],
                    "mission_type": sortie["mission"].get("type"),
                    "phase": sortie["phase"],
                    "action": sortie["action"],
                    "status": sortie["aircraft"].get("status"),
                    "retries": sortie["retries"],
                    "due_in": round(max(0.0, sortie["due"] - now), 1),
                    "state": state,
                })
            # Approach traffic first, then airborne, then deck, maintenance.
            priority = {
                "FINAL": 0, "APPROACH": 1, "GROOVE": 2, "GO_AROUND": 3,
                "AIRBORNE": 4, "MARSHAL": 5, "DECK": 6,
                "HANGAR": 7, "MAINT": 8,
            }
            entities.sort(key=lambda item: (priority.get(item["phase"], 9), item["callsign"] or ""))
            return entities

    def _find_sortie(self, aircraft_id: str) -> dict[str, Any] | None:
        for sortie in self._sorties:
            if sortie["aircraft"]["aircraft_id"] == aircraft_id:
                return sortie
        return None

    def force_waveoff(self, aircraft_id: str, reason: str = "CONTROL") -> dict[str, Any] | None:
        with self._lock:
            sortie = self._find_sortie(aircraft_id)
            if sortie is None or sortie["phase"] not in {"FINAL", "APPROACH", "GROOVE"}:
                return None
            state = sortie["state"]
            state.update({
                "speed_kt": 155.0,
                "alt_ft": 120.0,
                "vsi_fpm": 2500.0,
                "aoa_deg": 8.5,
                "g": 1.2,
                "throttle_pct": 95,
                "bank_deg": 15.0,
                "pitch_deg": 10.0,
                "gear": "DOWN",
                "flaps": "HALF",
                "clearance": "WAVEOFF",
            })
            sortie["phase"] = "GO_AROUND"
            sortie["retries"] += 1
            self._later(sortie, "BALL", 10.0, 18.0)
            self._focus = sortie
            return self._event(
                sortie, "WAVEOFF", "warning", "LSO", "FINAL", {"reason": reason}
            )

    def force_clearance(self, aircraft_id: str) -> dict[str, Any] | None:
        with self._lock:
            sortie = self._find_sortie(aircraft_id)
            if sortie is None or sortie["phase"] not in {"FINAL", "APPROACH", "GROOVE"}:
                return None
            sortie["state"]["clearance"] = "CLEARED"
            return self._event(
                sortie, "LSO_CALL", "info", "LSO", "GROOVE",
                {"call": "ROGER BALL"},
            )

    def set_auto_ops(self, enabled: bool) -> bool:
        with self._lock:
            self.auto_ops = bool(enabled)
            return self.auto_ops

    def force_to_deck(self, aircraft_id: str, reason: str = "CONTROL") -> dict[str, Any] | None:
        with self._lock:
            sortie = self._find_sortie(aircraft_id)
            if sortie is None or sortie["phase"] not in {"HANGAR", "MAINT"}:
                return None
            self._set_deck(sortie["state"])
            sortie["state"]["damage"] = "NONE"
            sortie["phase"] = "DECK"
            self._later(sortie, "DECK_READY", 1.0, 3.0)
            return self._event(
                sortie, "DECK_MOVE", "info", "DECK", "DECK",
                {"direction": "up", "reason": reason},
            )

    def force_to_hangar(self, aircraft_id: str, reason: str = "CONTROL") -> dict[str, Any] | None:
        with self._lock:
            sortie = self._find_sortie(aircraft_id)
            if sortie is None or sortie["phase"] != "DECK":
                return None
            if sortie["action"] == "LAUNCH":
                return None
            self._set_deck(sortie["state"])
            sortie["state"].update({"gear": "UP", "flaps": "UP"})
            sortie["phase"] = "HANGAR"
            self._later(sortie, "HANGAR", 8.0, 16.0)
            return self._event(
                sortie, "DECK_MOVE", "info", "DECK", "HANGAR",
                {"direction": "down", "reason": reason},
            )

    def force_launch(self, aircraft_id: str) -> bool:
        with self._lock:
            sortie = self._find_sortie(aircraft_id)
            if sortie is None or sortie["phase"] != "DECK":
                return False
            if sortie["action"] not in {"DECK_READY", "CLEAR_DECK", "HANGAR"}:
                return False
            self._set_deck(sortie["state"])
            sortie["state"]["damage"] = "NONE"
            sortie["phase"] = "DECK"
            sortie["action"] = "LAUNCH"
            sortie["due"] = max(self._clock(), self._launch_free_at)
            return True

    # -- lifecycle ----------------------------------------------------------
    def _do_launch(self, sortie: dict[str, Any]) -> dict[str, Any]:
        now = self._clock()
        state = sortie["state"]
        roll = self._rng.random()
        if roll < 0.06:
            sortie["phase"] = "DECK"
            self._set_deck(state)
            self._launch_free_at = now + 2.0
            self._later(sortie, "DECK_READY", 3.0, 7.0)
            return self._event(
                sortie, "DECK_FOUL", "warning", "DECK", "DECK",
                {"reason": self._rng.choice(["ELEVATOR MOVING", "FOD", "PERSONNEL"])},
            )
        if roll < 0.10:
            description = self._rng.choice(["HYDRAULIC LEAK", "RADAR BIT", "ECS"])
            state["damage"] = description
            sortie["phase"] = "MAINT"
            self._later(sortie, "HANGAR", 8.0, 16.0)
            return self._event(
                sortie, "MAINT_DISCREPANCY", "warning", "MAINT", "MAINT",
                {"description": description},
            )

        mode = "emals" if self._rng.random() < 0.45 else "steam"
        weight = self._rng.randint(42000, 54000)
        wod = self._rng.randint(18, 32)
        energy = self._rng.randint(55, 120)
        pressure = self._rng.randint(3000, 5000)
        result = simulate_catapult(
            mode, weight, wod, energy_mj=energy, pressure_psi=pressure
        )
        state.update({
            "speed_kt": result["end_speed_kt"],
            "alt_ft": 40.0,
            "vsi_fpm": 3000.0,
            "aoa_deg": 6.0,
            "g": min(result["peak_g"], 5.0),
            "throttle_pct": 100,
            "heading_deg": 90.0,
            "bank_deg": 8.0,
            "pitch_deg": 9.0,
            "gear": "UP",
            "flaps": "UP",
            "clearance": "—",
            "wire": None,
        })
        extra = {
            "mode": mode,
            "weight_lb": weight,
            "wod_kt": wod,
            "energy_mj": energy,
            "pressure_psi": pressure,
            "stroke_m": 95,
            "end_speed_kt": result["end_speed_kt"],
            "peak_g": result["peak_g"],
            "decision": result["decision"],
            "warnings": result["warnings"],
        }
        if result["decision"] == "NO-GO":
            sortie["phase"] = "DECK"
            self._set_deck(state)
            self._launch_free_at = now + 3.0
            self._later(sortie, "DECK_READY", 5.0, 9.0)
            return self._event(
                sortie, "CATAPULT_LAUNCH", "warning", "SIM", "LAUNCH", extra
            )

        sortie["phase"] = "AIRBORNE"
        self._focus = sortie
        self._launch_free_at = now + self._rng.uniform(6.0, 12.0)
        mission_type = sortie["mission"].get("type")
        if mission_type in {"STRIKE", "EW"} and self._rng.random() < 0.45:
            self._later(sortie, "CAS", 3.0, 8.0)
        else:
            self._later(sortie, "CHECK_IN", 4.0, 10.0)
        return self._event(sortie, "CATAPULT_LAUNCH", "info", "SIM", "LAUNCH", extra)

    def _advance(self, sortie: dict[str, Any]) -> dict[str, Any]:
        action = sortie["action"]
        state = sortie["state"]
        if action == "MAINT":
            description = self._rng.choice(["HYDRAULIC LEAK", "RADAR BIT", "ECS"])
            state["damage"] = description
            sortie["phase"] = "MAINT"
            self._later(sortie, "HANGAR", 8.0, 16.0)
            return self._event(
                sortie, "MAINT_DISCREPANCY", "warning", "MAINT", "MAINT",
                {"description": description},
            )

        if action == "HANGAR":
            if self.auto_ops:
                deck_ready = sum(
                    1 for s in self._sorties
                    if s["phase"] == "DECK" and s["action"] == "DECK_READY"
                )
                if deck_ready < 2:
                    sortie["phase"] = "DECK"
                    self._set_deck(state)
                    state["damage"] = "NONE"
                    self._later(sortie, "DECK_READY", 1.5, 4.0)
                    return self._event(
                        sortie, "DECK_MOVE", "info", "DECK", "DECK",
                        {"direction": "up", "reason": "AUTO"},
                    )
            self._later(sortie, "HANGAR", 4.0, 9.0)
            return self._telemetry()

        if action == "DECK_READY":
            if self.auto_ops and self._clock() >= self._launch_free_at:
                return self._do_launch(sortie)
            self._later(sortie, "DECK_READY", 1.0, 2.5)
            return self._telemetry()

        if action == "LAUNCH":
            if self._clock() < self._launch_free_at:
                sortie["due"] = self._launch_free_at
                return self._telemetry()
            return self._do_launch(sortie)

        if action == "CLEAR_DECK":
            self._set_deck(state)
            state.update({"gear": "UP", "flaps": "UP"})
            sortie["phase"] = "HANGAR"
            self._later(sortie, "HANGAR", 10.0, 20.0)
            return self._event(
                sortie, "DECK_MOVE", "info", "DECK", "HANGAR",
                {"direction": "down", "reason": "CLEAR"},
            )

        if action == "CAS":
            friendlies = self._rng.randint(180, 700)
            self._set_airborne(state)
            self._later(sortie, "CHECK_IN", 3.0, 8.0)
            return self._event(
                sortie, "CAS_BRIEF", "info", "FAC", "CAS", {
                    "target": "TECHNICAL / 2 VEHICLES",
                    "target_location": "4QFJ12345678",
                    "friendlies": {
                        "distance_m": friendlies,
                        "danger_close": friendlies < 300,
                    },
                    "laser_code": "1688",
                },
            )

        if action == "CHECK_IN":
            marshal_alt = self._rng.choice([5000, 7000, 9000])
            state.update({
                "speed_kt": round(self._rng.uniform(260.0, 330.0), 1),
                "alt_ft": float(marshal_alt),
                "vsi_fpm": 0.0,
                "glideslope_error_deg": 0.0,
                "lineup_m": 0.0,
                "aoa_deg": round(self._rng.uniform(3.0, 5.0), 1),
                "g": 1.0,
                "throttle_pct": self._rng.randint(55, 75),
                "heading_deg": 90.0,
                "bank_deg": round(self._rng.uniform(-10.0, 10.0), 1),
                "pitch_deg": 0.0,
                "gear": "UP",
                "flaps": "UP",
                "clearance": "—",
            })
            sortie["phase"] = "MARSHAL"
            self._later(sortie, "BALL", 4.0, 10.0)
            self._focus = sortie
            return self._event(
                sortie, "CHECK_IN", "info", "SIM", "MARSHAL",
                {"marshal_alt_ft": marshal_alt},
            )

        if action in {"BALL", "BALL_CALL"}:
            self._set_approach(state)
            glide = round(self._rng.uniform(-0.4, 0.4), 2)
            lineup = round(self._rng.uniform(-5.0, 5.0), 1)
            sink = self._rng.randint(620, 820)
            state["glideslope_error_deg"] = glide
            state["lineup_m"] = lineup
            state["vsi_fpm"] = float(-sink)
            sortie["phase"] = "FINAL"
            self._later(sortie, "LSO", 1.5, 3.5)
            self._focus = sortie
            return self._event(
                sortie, "BALL_CALL", "info", "SIM", "GROOVE", {
                    "glideslope_error_deg": glide,
                    "lineup_m": lineup,
                    "sink_fpm": sink,
                },
            )

        if action == "LSO":
            call = self._rng.choice(["POWER", "LINEUP", "ON & ON"])
            self._later(sortie, "OUTCOME", 1.5, 3.0)
            return self._event(
                sortie, "LSO_CALL", "caution", "LSO", "GROOVE", {"call": call}
            )

        if action == "OUTCOME":
            return self._outcome(sortie)

        # Defensive fallback: never emit impossible transitions silently.
        self._later(sortie, "HANGAR", 5.0, 10.0)
        return self._telemetry()

    def _outcome(self, sortie: dict[str, Any]) -> dict[str, Any]:
        state = sortie["state"]
        roll = self._rng.random()
        if sortie["retries"] >= 2:
            outcome = "ARREST"
        elif roll < 0.16:
            outcome = "WAVEOFF"
        elif roll < 0.28:
            outcome = "BOLTER"
        else:
            outcome = "ARREST"

        if outcome == "WAVEOFF":
            state.update({
                "speed_kt": 155.0,
                "alt_ft": 120.0,
                "vsi_fpm": 2500.0,
                "aoa_deg": 8.5,
                "g": 1.2,
                "throttle_pct": 95,
                "bank_deg": 15.0,
                "pitch_deg": 10.0,
                "gear": "DOWN",
                "flaps": "HALF",
                "clearance": "WAVEOFF",
            })
            sortie["phase"] = "GO_AROUND"
            sortie["retries"] += 1
            self._later(sortie, "BALL", 10.0, 18.0)
            return self._event(
                sortie, "WAVEOFF", "warning", "LSO", "FINAL",
                {"reason": self._rng.choice(["GLIDESLOPE", "LINEUP", "DECK FOUL"])},
            )

        if outcome == "BOLTER":
            state.update({
                "speed_kt": 150.0,
                "alt_ft": 10.0,
                "vsi_fpm": 600.0,
                "aoa_deg": 9.5,
                "g": 1.3,
                "throttle_pct": 100,
                "bank_deg": 0.0,
                "pitch_deg": 8.0,
                "gear": "DOWN",
                "flaps": "FULL",
                "clearance": "WAVEOFF",
            })
            sortie["phase"] = "GO_AROUND"
            sortie["retries"] += 1
            self._later(sortie, "BALL", 12.0, 20.0)
            return self._event(
                sortie, "BOLTER", "warning", "LSO", "TOUCHDOWN",
                {"reason": self._rng.choice(["MISSED WIRES", "HOOK SKIP"])},
            )

        wire = self._rng.choice([2, 3, 3, 4])
        sink = self._rng.randint(620, 820)
        lineup = round(self._rng.uniform(-4.0, 4.0), 1)
        self._set_deck(state, wire=wire)
        sortie["phase"] = "DECK"
        sortie["retries"] = 0
        self._later(sortie, "CLEAR_DECK", 8.0, 14.0)
        self._focus = None
        return self._event(
            sortie, "ARREST", "info", "LSO", "TOUCHDOWN", {
                "wire": wire,
                "sink_fpm": sink,
                "lineup_m": lineup,
                "grade": "OK" if sink <= 800 else "OK CUT",
            },
        )

    # -- telemetry ----------------------------------------------------------
    def _focus_sortie(self) -> dict[str, Any] | None:
        if self._focus is not None and self._focus["phase"] in {
            "FINAL", "APPROACH", "GROOVE",
        }:
            return self._focus
        for sortie in self._sorties:
            if sortie["phase"] in {"FINAL", "APPROACH", "GROOVE"}:
                return sortie
        if self._focus is not None and self._focus["phase"] not in {"DECK", "MAINT"}:
            return self._focus
        for sortie in self._sorties:
            if sortie["phase"] in {"AIRBORNE", "MARSHAL", "GO_AROUND"}:
                return sortie
        return self._sorties[0] if self._sorties else None

    def _evolve(self, state: dict[str, Any], phase: str) -> None:
        if phase in {"FINAL", "APPROACH", "GROOVE"}:
            state["alt_ft"] = max(40.0, state["alt_ft"] - self._rng.uniform(6.0, 18.0))
            state["speed_kt"] = round(
                min(150.0, max(125.0, state["speed_kt"] + self._rng.uniform(-2.0, 2.0))), 1
            )
            state["vsi_fpm"] = float(-self._rng.randint(650, 790))
            state["glideslope_error_deg"] = round(
                max(-0.7, min(0.7, state.get("glideslope_error_deg", 0.0)
                              + self._rng.uniform(-0.06, 0.06))), 2
            )
            state["lineup_m"] = round(
                max(-8.0, min(8.0, state.get("lineup_m", 0.0)
                              + self._rng.uniform(-0.5, 0.5))), 1
            )
            state["aoa_deg"] = round(self._rng.uniform(7.2, 9.0), 1)
            state["g"] = round(self._rng.uniform(0.95, 1.08), 2)
            state["heading_deg"] = 90.0 + self._rng.uniform(-1.0, 1.0)
            state["bank_deg"] = self._rng.uniform(-2.0, 2.0)
            state["pitch_deg"] = round(self._rng.uniform(3.0, 4.5), 1)
        elif phase in {"AIRBORNE", "MARSHAL", "GO_AROUND"}:
            state["alt_ft"] = max(100.0, state["alt_ft"] + self._rng.uniform(-120.0, 120.0))
            state["speed_kt"] = round(
                min(480.0, max(220.0, state["speed_kt"] + self._rng.uniform(-4.0, 4.0))), 1
            )
            state["vsi_fpm"] = float(self._rng.randint(-900, 900))
            state["glideslope_error_deg"] = 0.0
            state["lineup_m"] = 0.0
            state["aoa_deg"] = round(self._rng.uniform(2.5, 6.0), 1)
            state["g"] = round(self._rng.uniform(1.0, 1.5), 2)
            state["heading_deg"] = (state["heading_deg"] + self._rng.uniform(-2.0, 2.0)) % 360
            state["bank_deg"] = self._rng.uniform(-25.0, 25.0)
            state["pitch_deg"] = round(self._rng.uniform(-3.0, 6.0), 1)
        elif phase == "DECK":
            state["speed_kt"] = 0.0
            state["alt_ft"] = 0.0
            state["vsi_fpm"] = 0.0

    def _telemetry(self) -> dict[str, Any]:
        sortie = self._focus_sortie()
        if sortie is None:  # pragma: no cover - seeded stores always have aircraft
            return {
                "event_id": f"evt-{uuid.uuid4().hex[:12]}",
                "event_time": _utc_now(),
                "source": "SIM",
                "type": "TELEMETRY",
                "severity": "info",
                "phase": "DECK",
                "payload": {"state": {}},
            }
        self._evolve(sortie["state"], sortie["phase"])
        return self._event(
            sortie, "TELEMETRY", "info", "SIM", sortie["phase"]
        )

