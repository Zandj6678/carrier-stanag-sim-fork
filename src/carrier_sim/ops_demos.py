"""Deterministic, publicly-modelled carrier operation demos.

The random ``SortieDirector`` is useful for fuzzing, but a classroom demo needs
the same event sequence every time.  These three scripts use the same public
event vocabulary as the rest of the project (deck move, catapult launch,
check-in, ball call, LSO call, waveoff, bolter, arrest, deck foul, maintenance
discrepancy, CAS brief) and are documented in ``docs/DEMO_EVENTS.md``.

Nothing here reproduces a classified or unverified incident.
"""

from __future__ import annotations

import threading
import uuid
from typing import Any, Callable

from .ops import (
    AIRCRAFT_SEED,
    MISSION_SEED,
    PILOT_SEED,
    OpsStore,
    _utc_now,
)


DEMO_SPECS: dict[str, dict[str, Any]] = {
    "recovery_cycle": {
        "name": "演示 1 · 常规弹射与回收循环",
        "description": "机库 → 升甲板 → 弹射 → 报到 → 球叫 → LSO → 拦阻 → 送回机库",
        "reference": "公开航母作业流程中的弹射、着舰信号与拦阻回收事件类型",
    },
    "waveoff_bolter": {
        "name": "演示 2 · 复飞与逃逸复飞",
        "description": "进近复飞 → 重新进近 → 未挂索逃逸 → 再次进近 → 正常拦阻",
        "reference": "公开 LSO 着舰分级资料中的 WAVEOFF / BOLTER / ARREST 处置",
    },
    "deck_emergency": {
        "name": "演示 3 · 甲板异常与弹射中止",
        "description": "升甲板 → 甲板异物 → 弹射 NO-GO → 维修异常 → 重新弹射 → 近距 CAS",
        "reference": "公开航母甲板作业中的 DECK_FOUL、维护异常、弹射中止与 CAS 风险通报",
    },
}


def _base_state(ac: tuple, pilot: tuple, mission: tuple) -> dict[str, Any]:
    aircraft_id, type_, squadron, status, fuel, ordnance, mission_id, _, discrepancy = ac
    damage = discrepancy if discrepancy and discrepancy != "-" else "NONE"
    return {
        "aircraft_type": type_,
        "squadron": squadron,
        "callsign": pilot[1],
        "mission_type": mission[1],
        "speed_kt": 0.0,
        "alt_ft": 0.0,
        "vsi_fpm": 0.0,
        "glideslope_error_deg": 0.0,
        "lineup_m": 0.0,
        "aoa_deg": 0.0,
        "g": 1.0,
        "throttle_pct": 0,
        "fuel_pct": float(fuel),
        "heading_deg": 90.0,
        "bank_deg": 0.0,
        "pitch_deg": 0.0,
        "gear": "UP",
        "flaps": "UP",
        "loadout": ordnance or "—",
        "damage": damage,
        "clearance": "—",
        "wire": None,
        "phase": "HANGAR",
    }


def _initial_entities() -> dict[str, dict[str, Any]]:
    entities: dict[str, dict[str, Any]] = {}
    for index, ac in enumerate(AIRCRAFT_SEED):
        pilot = PILOT_SEED[index % len(PILOT_SEED)]
        mission = MISSION_SEED[index % len(MISSION_SEED)]
        state = _base_state(ac, pilot, mission)
        if ac[3] == "NMC":
            state.update({"phase": "MAINT", "damage": ac[8] or "MAINTENANCE"})
        entities[ac[0]] = {
            "aircraft_id": ac[0],
            "pilot_id": pilot[0],
            "callsign": pilot[1],
            "type": ac[1],
            "squadron": ac[2],
            "mission_id": mission[0],
            "mission_type": mission[1],
            "phase": state["phase"],
            "action": state["phase"],
            "status": ac[3],
            "retries": 0,
            "state": state,
        }
    return entities


def _deck(state: dict[str, Any], action: str = "DECK_READY") -> None:
    state.update({
        "speed_kt": 0.0, "alt_ft": 0.0, "vsi_fpm": 0.0,
        "aoa_deg": 0.0, "g": 1.0, "throttle_pct": 0,
        "heading_deg": 90.0, "bank_deg": 0.0, "pitch_deg": 0.0,
        "gear": "DOWN", "flaps": "FULL", "clearance": "—", "wire": None,
    })


def _approach(state: dict[str, Any]) -> None:
    state.update({
        "speed_kt": 135.0, "alt_ft": 620.0, "vsi_fpm": -710.0,
        "glideslope_error_deg": 0.0, "lineup_m": 0.0, "aoa_deg": 8.2,
        "g": 1.0, "throttle_pct": 62, "heading_deg": 90.0,
        "bank_deg": 0.0, "pitch_deg": 3.6, "gear": "DOWN",
        "flaps": "FULL", "clearance": "CLEARED", "wire": None,
    })


def _airborne(state: dict[str, Any], phase: str = "AIRBORNE") -> None:
    state.update({
        "speed_kt": 300.0, "alt_ft": 5000.0, "vsi_fpm": 0.0,
        "glideslope_error_deg": 0.0, "lineup_m": 0.0, "aoa_deg": 4.0,
        "g": 1.0, "throttle_pct": 65, "heading_deg": 90.0,
        "bank_deg": 0.0, "pitch_deg": 0.0, "gear": "UP",
        "flaps": "UP", "clearance": "—", "wire": None,
    })
    state["phase"] = phase


def _step(
    aircraft_id: str,
    event_type: str,
    phase: str,
    action: str,
    source: str = "SIM",
    severity: str = "info",
    payload: dict[str, Any] | None = None,
    state_patch: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "aircraft_id": aircraft_id,
        "type": event_type,
        "phase": phase,
        "action": action,
        "source": source,
        "severity": severity,
        "payload": payload or {},
        "state": state_patch or {},
    }


DEMO_SCRIPTS: dict[str, list[dict[str, Any]]] = {
    "recovery_cycle": [
        _step("FA18-112", "DECK_MOVE", "DECK", "DECK_READY", "DECK",
              payload={"direction": "up", "reason": "AUTO"}),
        _step("FA18-112", "CATAPULT_LAUNCH", "AIRBORNE", "CHECK_IN", "SIM",
              payload={
                  "mode": "steam", "weight_lb": 47000, "wod_kt": 27,
                  "pressure_psi": 3800, "energy_mj": 80, "stroke_m": 95,
              },
              state_patch={"speed_kt": 148.0, "alt_ft": 80.0, "vsi_fpm": 3000.0,
                           "gear": "UP", "flaps": "UP"}),
        _step("FA18-112", "CHECK_IN", "MARSHAL", "CHECK_IN", "SIM",
              payload={"marshal_alt_ft": 5000}),
        _step("FA18-112", "BALL_CALL", "FINAL", "BALL", "SIM",
              payload={"glideslope_error_deg": 0.0, "lineup_m": 0.0, "sink_fpm": 710}),
        _step("FA18-112", "LSO_CALL", "FINAL", "LSO", "LSO", "caution",
              payload={"call": "ROGER BALL"}),
        _step("FA18-112", "ARREST", "DECK", "CLEAR_DECK", "LSO",
              payload={"sink_fpm": 710, "wire": 3, "grade": "OK"},
              state_patch={"clearance": "—", "wire": 3}),
        _step("FA18-112", "DECK_MOVE", "HANGAR", "HANGAR", "DECK",
              payload={"direction": "down", "reason": "CLEAR"},
              state_patch={"gear": "UP", "flaps": "UP"}),
    ],
    "waveoff_bolter": [
        _step("FA18-116", "WAVEOFF", "GO_AROUND", "BALL", "LSO", "warning",
              payload={"reason": "LINEUP"},
              state_patch={"speed_kt": 155.0, "alt_ft": 420.0, "vsi_fpm": 2500.0,
                           "clearance": "WAVEOFF", "gear": "DOWN", "flaps": "HALF"}),
        _step("FA18-116", "BALL_CALL", "FINAL", "BALL", "SIM",
              payload={"glideslope_error_deg": 0.1, "lineup_m": 1.2, "sink_fpm": 730}),
        _step("FA18-116", "LSO_CALL", "FINAL", "LSO", "LSO", "caution",
              payload={"call": "POWER"}),
        _step("FA18-116", "BOLTER", "GO_AROUND", "BALL", "LSO", "warning",
              payload={"reason": "MISSED WIRES"},
              state_patch={"speed_kt": 150.0, "alt_ft": 380.0, "vsi_fpm": 2300.0,
                           "clearance": "WAVEOFF", "gear": "DOWN", "flaps": "HALF"}),
        _step("FA18-116", "BALL_CALL", "FINAL", "BALL", "SIM",
              payload={"glideslope_error_deg": 0.0, "lineup_m": 0.4, "sink_fpm": 705}),
        _step("FA18-116", "LSO_CALL", "FINAL", "LSO", "LSO", "caution",
              payload={"call": "ROGER BALL"}),
        _step("FA18-116", "ARREST", "DECK", "CLEAR_DECK", "LSO",
              payload={"sink_fpm": 705, "wire": 2, "grade": "OK"},
              state_patch={"clearance": "—", "wire": 2}),
    ],
    "deck_emergency": [
        _step("FA18-114", "DECK_MOVE", "DECK", "DECK_READY", "DECK",
              payload={"direction": "up", "reason": "MAINT COMPLETE"},
              state_patch={"damage": "NONE"}),
        _step("FA18-114", "DECK_FOUL", "DECK", "DECK_READY", "DECK", "warning",
              payload={"reason": "FOD"}),
        _step("FA18-114", "CATAPULT_LAUNCH", "DECK", "DECK_READY", "SIM", "warning",
              payload={
                  "mode": "steam", "weight_lb": 51000, "wod_kt": 12,
                  "pressure_psi": 2100, "energy_mj": 30, "stroke_m": 95,
              }),
        _step("FA18-118", "MAINT_DISCREPANCY", "MAINT", "MAINT", "MAINT", "warning",
              payload={"description": "HYDRAULIC LEAK"},
              state_patch={"damage": "HYDRAULIC LEAK"}),
        _step("FA18-114", "CATAPULT_LAUNCH", "AIRBORNE", "CHECK_IN", "SIM",
              payload={
                  "mode": "steam", "weight_lb": 47000, "wod_kt": 27,
                  "pressure_psi": 3900, "energy_mj": 80, "stroke_m": 95,
              },
              state_patch={"speed_kt": 148.0, "alt_ft": 80.0, "vsi_fpm": 3000.0,
                           "gear": "UP", "flaps": "UP"}),
        _step("FA18-114", "CHECK_IN", "MARSHAL", "CHECK_IN", "SIM",
              payload={"marshal_alt_ft": 5000}),
        _step("FA18-114", "CAS_BRIEF", "CAS", "CAS", "FAC", "warning",
              payload={
                  "target": "TECHNICAL / 2 VEHICLES",
                  "target_location": "4QFJ12345678",
                  "friendlies": {"distance_m": 180, "danger_close": True},
                  "laser_code": "1688",
              }),
    ],
}


class ScriptedDemoDirector:
    """Read-only deterministic actor with the same snapshot API as SortieDirector."""

    def __init__(self, demo: str = "recovery_cycle") -> None:
        if demo not in DEMO_SCRIPTS:
            raise ValueError(f"unknown demo {demo!r}")
        self.demo = demo
        self.auto_ops = True
        self.supports_commands = False
        self._lock = threading.RLock()
        self._entities = _initial_entities()
        self._index = 0
        self._cycle = 0
        self._prepare_aircraft()

    def _prepare_aircraft(self) -> None:
        ids = {step["aircraft_id"] for step in DEMO_SCRIPTS[self.demo]}
        if self.demo == "recovery_cycle":
            self._entities["FA18-112"]["phase"] = "HANGAR"
        elif self.demo == "waveoff_bolter":
            entity = self._entities["FA18-116"]
            entity["phase"] = "FINAL"
            entity["state"]["phase"] = "FINAL"
            _approach(entity["state"])
        elif self.demo == "deck_emergency":
            self._entities["FA18-118"]["phase"] = "MAINT"
            self._entities["FA18-118"]["state"]["phase"] = "MAINT"
        for aircraft_id in ids:
            entity = self._entities[aircraft_id]
            entity["state"]["phase"] = entity["phase"]

    def reset(self) -> None:
        self._entities = _initial_entities()
        self._prepare_aircraft()

    def next_event(self) -> dict[str, Any]:
        with self._lock:
            steps = DEMO_SCRIPTS[self.demo]
            if self._index >= len(steps):
                self._cycle += 1
                self._index = 0
                self.reset()
            index = self._index
            step = steps[index]
            self._index += 1
            aircraft_id = step["aircraft_id"]
            entity = self._entities[aircraft_id]
            state = entity["state"]
            phase = step["phase"]
            entity["phase"] = phase
            state["phase"] = phase
            entity["action"] = step["action"]
            patch = dict(step["state"])
            if phase in {"HANGAR", "MAINT"}:
                state.update({"speed_kt": 0.0, "alt_ft": 0.0, "vsi_fpm": 0.0,
                              "gear": "UP", "flaps": "UP"})
            elif phase == "DECK":
                _deck(state)
            elif phase in {"APPROACH", "FINAL", "GROOVE"}:
                _approach(state)
            elif phase in {"AIRBORNE", "MARSHAL", "GO_AROUND", "CAS"}:
                _airborne(state, phase)
            state.update(patch)
            payload = dict(step["payload"])
            payload["state"] = dict(state)
            return {
                "event_id": f"demo-{self.demo}-{self._cycle}-{index}",
                "event_time": _utc_now(),
                "source": step["source"],
                "type": step["type"],
                "severity": step["severity"],
                "mission_id": entity["mission_id"],
                "aircraft_id": aircraft_id,
                "pilot_id": entity["pilot_id"],
                "phase": phase,
                "payload": payload,
            }

    def snapshot_entities(self) -> list[dict[str, Any]]:
        with self._lock:
            priority = {
                "FINAL": 0, "APPROACH": 1, "GROOVE": 2, "GO_AROUND": 3,
                "AIRBORNE": 4, "MARSHAL": 5, "DECK": 6, "HANGAR": 7, "MAINT": 8,
            }
            entities = []
            for entity in self._entities.values():
                item = dict(entity)
                item["state"] = dict(entity["state"])
                item["state"]["phase"] = entity["phase"]
                entities.append(item)
            entities.sort(key=lambda item: (
                priority.get(item["phase"], 9), item.get("callsign") or ""
            ))
            return entities

    def set_auto_ops(self, enabled: bool) -> bool:
        with self._lock:
            self.auto_ops = bool(enabled)
            return self.auto_ops

    # Read-only demo: operator commands are rejected by the API.
    def force_waveoff(self, *args: Any, **kwargs: Any) -> None:
        return None

    def force_clearance(self, *args: Any, **kwargs: Any) -> None:
        return None

    def force_to_deck(self, *args: Any, **kwargs: Any) -> None:
        return None

    def force_to_hangar(self, *args: Any, **kwargs: Any) -> None:
        return None

    def force_launch(self, *args: Any, **kwargs: Any) -> bool:
        return False


class ScriptedDemoGenerator:
    """Background event feed for one deterministic demo script."""

    def __init__(self, store: OpsStore, demo: str = "recovery_cycle",
                 rate: float = 2.0, loop: bool = True) -> None:
        if demo not in DEMO_SCRIPTS:
            raise ValueError(f"unknown demo {demo!r}")
        self.store = store
        self.demo = demo
        self.loop = loop
        self.read_only = True
        self.rate = max(0.1, min(20.0, float(rate)))
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._director: ScriptedDemoDirector | None = None

    @property
    def running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def start(self) -> None:
        if self.running:
            return
        self._director = ScriptedDemoDirector(self.demo)
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, name="scripted-demo", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        thread = self._thread
        if thread is not None and thread is not threading.current_thread():
            thread.join(timeout=2.0)
        self._thread = None

    def director(self) -> ScriptedDemoDirector:
        if self._director is None:
            self._director = ScriptedDemoDirector(self.demo)
        return self._director

    def generate(self) -> dict[str, Any]:
        return self.director().next_event()

    def snapshot_entities(self) -> list[dict[str, Any]]:
        return self.director().snapshot_entities()

    def _run(self) -> None:
        while not self._stop.is_set():
            director = self.director()
            if not self.loop and director._index >= len(DEMO_SCRIPTS[self.demo]):
                break
            event = self.generate()
            self.store.ingest(event)
            self._stop.wait(1.0 / self.rate)


def demo_list() -> list[dict[str, str]]:
    return [
        {"id": key, "name": spec["name"], "description": spec["description"],
         "reference": spec["reference"]}
        for key, spec in DEMO_SPECS.items()
    ]
