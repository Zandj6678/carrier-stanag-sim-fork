"""Operations event store, rules and synthetic event generator (SQLite, stdlib).

This module is the data side of the operational management UI:

    raw event -> normalize -> enrich -> rules -> SQLite -> aggregates/API

It is deliberately small and local (SQLite).  The rule thresholds and the
catapult model are simplified demo values, not operational data.
"""

from __future__ import annotations

import json
import math
import random
import sqlite3
import threading
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Iterable

__all__ = [
    "FakeEventGenerator",
    "OpsStore",
    "RULE_VERSION",
    "SortieDirector",
    "simulate_catapult",
]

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
_DEFAULT_DB = Path(__file__).resolve().parents[2] / "data" / "ops.db"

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


class OpsStore:
    """SQLite-backed event store with a tiny rule/enrichment pipeline."""

    def __init__(self, path: str | Path | None = None) -> None:
        self.path = str(path) if path is not None else str(_DEFAULT_DB)
        if self.path != ":memory:":
            Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._conn = sqlite3.connect(self.path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._subscribers: list[Callable[[dict[str, Any]], None]] = []
        self._init_schema()
        self._seed()

    # -- schema / seed ------------------------------------------------------
    def _init_schema(self) -> None:
        with self._lock:
            self._conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS events (
                    event_id TEXT PRIMARY KEY,
                    event_time TEXT NOT NULL,
                    ingest_time TEXT NOT NULL,
                    source TEXT NOT NULL,
                    type TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    mission_id TEXT,
                    sortie_id TEXT,
                    aircraft_id TEXT,
                    pilot_id TEXT,
                    phase TEXT,
                    payload TEXT NOT NULL,
                    rule_pack TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_events_time ON events(event_time);
                CREATE INDEX IF NOT EXISTS idx_events_type ON events(type);
                CREATE INDEX IF NOT EXISTS idx_events_aircraft ON events(aircraft_id);

                CREATE TABLE IF NOT EXISTS dim_aircraft (
                    aircraft_id TEXT PRIMARY KEY,
                    type TEXT, squadron TEXT, status TEXT, fuel_pct REAL,
                    ordnance TEXT, next_mission TEXT, turn_min REAL,
                    last_discrepancy TEXT
                );
                CREATE TABLE IF NOT EXISTS dim_pilots (
                    pilot_id TEXT PRIMARY KEY,
                    callsign TEXT, rank TEXT, quals TEXT, currency_days INTEGER,
                    hours INTEGER, lso_passes INTEGER, status TEXT
                );
                CREATE TABLE IF NOT EXISTS dim_missions (
                    mission_id TEXT PRIMARY KEY,
                    type TEXT, assets TEXT, start_min INTEGER, duration_min INTEGER,
                    status TEXT
                );
                CREATE TABLE IF NOT EXISTS catapult_runs (
                    run_id TEXT PRIMARY KEY,
                    event_time TEXT NOT NULL,
                    aircraft_id TEXT,
                    mode TEXT,
                    weight_lb REAL,
                    wod_kt REAL,
                    drive TEXT,
                    end_speed_kt REAL,
                    peak_g REAL,
                    decision TEXT,
                    payload TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS rule_packs (
                    name TEXT PRIMARY KEY,
                    version TEXT NOT NULL,
                    enabled INTEGER NOT NULL,
                    updated_at TEXT NOT NULL
                );
                """
            )
            self._conn.commit()

    def _seed(self) -> None:
        with self._lock:
            cur = self._conn.cursor()
            cur.executemany(
                "INSERT OR IGNORE INTO dim_aircraft VALUES (?,?,?,?,?,?,?,?,?)",
                AIRCRAFT_SEED,
            )
            cur.executemany(
                "INSERT OR IGNORE INTO dim_pilots VALUES (?,?,?,?,?,?,?,?)",
                PILOT_SEED,
            )
            cur.executemany(
                "INSERT OR IGNORE INTO dim_missions VALUES (?,?,?,?,?,?)",
                MISSION_SEED,
            )
            now = _utc_now()
            cur.executemany(
                "INSERT OR IGNORE INTO rule_packs VALUES (?,?,?,?)",
                [(name, ver, enabled, now) for name, ver, enabled in RULE_SEED],
            )
            self._conn.commit()

    def close(self) -> None:
        with self._lock:
            self._conn.close()

    # -- subscriptions ------------------------------------------------------
    def subscribe(self, callback: Callable[[dict[str, Any]], None]) -> None:
        with self._lock:
            self._subscribers.append(callback)

    def _notify(self, event: dict[str, Any]) -> None:
        for callback in list(self._subscribers):
            try:
                callback(event)
            except Exception:  # pragma: no cover - isolate subscriber failures
                pass

    # -- ingest / rules -----------------------------------------------------
    def ingest(self, raw: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(raw, dict):
            raise ValueError("event must be a JSON object")
        event = self._normalize(raw)
        event = self._apply_rules(event)
        payload_text = json.dumps(event.get("payload", {}), ensure_ascii=False, sort_keys=True)
        with self._lock:
            existing = self._conn.execute(
                "SELECT event_id FROM events WHERE event_id = ?", (event["event_id"],)
            ).fetchone()
            if existing:
                event["duplicate"] = True
                return event
            self._conn.execute(
                """INSERT INTO events (
                    event_id, event_time, ingest_time, source, type, severity,
                    mission_id, sortie_id, aircraft_id, pilot_id, phase, payload, rule_pack
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    event["event_id"], event["event_time"], event["ingest_time"],
                    event["source"], event["type"], event["severity"],
                    event.get("mission_id"), event.get("sortie_id"),
                    event.get("aircraft_id"), event.get("pilot_id"),
                    event.get("phase"), payload_text, RULE_VERSION,
                ),
            )
            if event["type"] == "CATAPULT_LAUNCH":
                launch = event.get("payload", {})
                self._conn.execute(
                    "INSERT OR IGNORE INTO catapult_runs VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                    (
                        event["event_id"], event["event_time"], event.get("aircraft_id"),
                        launch.get("mode"), launch.get("weight_lb"), launch.get("wod_kt"),
                        launch.get("drive"), launch.get("end_speed_kt"), launch.get("peak_g"),
                        launch.get("decision"), payload_text,
                    ),
                )
            self._conn.commit()
        event["duplicate"] = False
        self._notify(event)
        return event

    def _normalize(self, raw: dict[str, Any]) -> dict[str, Any]:
        now = _utc_now()
        event_id = str(raw.get("event_id") or f"evt-{uuid.uuid4().hex[:12]}")
        event_time = str(raw.get("event_time") or now)
        source = str(raw.get("source") or "API").upper()
        type_ = str(raw.get("type") or "UNKNOWN").upper()
        severity = str(raw.get("severity") or "info").lower()
        if severity not in SEVERITIES:
            severity = "info"
        payload = raw.get("payload") or {}
        if not isinstance(payload, dict):
            payload = {"value": payload}

        def optional_id(value: Any) -> str | None:
            if value is None:
                return None
            if isinstance(value, (list, dict, tuple, set)):
                raise ValueError("event identifier fields must be scalar")
            return str(value)

        return {
            "event_id": event_id,
            "event_time": event_time,
            "ingest_time": now,
            "source": source if source in EVENT_SOURCES else "API",
            "type": type_,
            "severity": severity,
            "mission_id": optional_id(raw.get("mission_id")),
            "sortie_id": optional_id(raw.get("sortie_id")),
            "aircraft_id": optional_id(raw.get("aircraft_id")),
            "pilot_id": optional_id(raw.get("pilot_id")),
            "phase": optional_id(raw.get("phase")),
            "payload": payload,
            "rule_pack": RULE_VERSION,
        }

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

    # -- queries ------------------------------------------------------------
    def _rows(self, sql: str, params: Iterable[Any] = ()) -> list[dict[str, Any]]:
        with self._lock:
            return [dict(row) for row in self._conn.execute(sql, tuple(params)).fetchall()]

    def events(self, limit: int = 50, type_: str | None = None,
               source: str | None = None, key_only: bool = False) -> list[dict[str, Any]]:
        limit = max(1, min(500, int(limit)))
        sql = "SELECT * FROM events"
        clauses: list[str] = []
        params: list[Any] = []
        if type_:
            clauses.append("type = ?")
            params.append(type_.upper())
        if source:
            clauses.append("source = ?")
            params.append(source.upper())
        if key_only:
            key_types = tuple(t for t in KEY_EVENT_TYPES if t != "CAS_BRIEF")
            placeholders = ",".join("?" for _ in key_types)
            clauses.append(
                f"(type IN ({placeholders}) OR "
                "(type = 'CAS_BRIEF' AND payload LIKE '%\"danger_close\"%true%'))"
            )
            params.extend(key_types)
        if clauses:
            sql += " WHERE " + " AND ".join(clauses)
        sql += " ORDER BY event_time DESC LIMIT ?"
        params.append(limit)
        rows = self._rows(sql, params)
        for row in rows:
            try:
                row["payload"] = json.loads(row["payload"])
            except json.JSONDecodeError:
                row["payload"] = {}
        return rows

    def latest_aircraft_states(self) -> dict[str, dict[str, Any]]:
        """Latest stored event carrying a non-empty state, per aircraft."""
        rows = self._rows(
            """SELECT aircraft_id, payload
               FROM events
               WHERE aircraft_id IS NOT NULL
                 AND payload LIKE '%"state"%'
               ORDER BY event_time DESC, rowid DESC"""
        )
        latest: dict[str, dict[str, Any]] = {}
        for row in rows:
            aircraft_id = row["aircraft_id"]
            if aircraft_id in latest:
                continue
            try:
                payload = json.loads(row["payload"])
            except (TypeError, json.JSONDecodeError):
                continue
            state = payload.get("state") if isinstance(payload, dict) else None
            if isinstance(state, dict) and state:
                latest[aircraft_id] = state
        return latest

    def aircraft(self) -> list[dict[str, Any]]:
        return self._rows("SELECT * FROM dim_aircraft ORDER BY aircraft_id")

    def pilots(self) -> list[dict[str, Any]]:
        return self._rows("SELECT * FROM dim_pilots ORDER BY callsign")

    def missions(self) -> list[dict[str, Any]]:
        return self._rows("SELECT * FROM dim_missions ORDER BY mission_id")

    def catapult_runs(self, limit: int = 20) -> list[dict[str, Any]]:
        limit = max(1, min(200, int(limit)))
        rows = self._rows(
            "SELECT * FROM catapult_runs ORDER BY event_time DESC LIMIT ?", (limit,)
        )
        for row in rows:
            try:
                row["payload"] = json.loads(row["payload"])
            except json.JSONDecodeError:
                row["payload"] = {}
        return rows

    def rules(self) -> list[dict[str, Any]]:
        return self._rows("SELECT * FROM rule_packs ORDER BY name")

    def summary(self) -> dict[str, Any]:
        with self._lock:
            total = self._conn.execute("SELECT COUNT(*) FROM events").fetchone()[0]
            catapults = self._conn.execute("SELECT COUNT(*) FROM catapult_runs").fetchone()[0]
            by_severity = {
                row["severity"]: row["n"]
                for row in self._conn.execute(
                    "SELECT severity, COUNT(*) AS n FROM events GROUP BY severity"
                )
            }
            by_type = {
                row["type"]: row["n"]
                for row in self._conn.execute(
                    "SELECT type, COUNT(*) AS n FROM events GROUP BY type"
                )
            }
            recovery = {
                row["type"]: row["n"]
                for row in self._conn.execute(
                    "SELECT type, COUNT(*) AS n FROM events "
                    "WHERE type IN ('ARREST','WAVEOFF','BOLTER') GROUP BY type"
                )
            }
        passes = recovery.get("ARREST", 0) + recovery.get("WAVEOFF", 0) + recovery.get("BOLTER", 0)
        boarding = (recovery.get("ARREST", 0) / passes * 100.0) if passes else 0.0
        return {
            "db": {"path": self.path, "events": total, "catapult_runs": catapults},
            "counts": {"total": total, "by_severity": by_severity, "by_type": by_type},
            "recovery": {
                "passes": passes,
                "arrest": recovery.get("ARREST", 0),
                "waveoff": recovery.get("WAVEOFF", 0),
                "bolter": recovery.get("BOLTER", 0),
                "boarding_rate": round(boarding, 1),
            },
            "rule_pack": RULE_VERSION,
        }

    def pipeline_health(self) -> dict[str, Any]:
        summary = self.summary()
        return {
            "rule_pack": RULE_VERSION,
            "tables": {
                "events": summary["db"]["events"],
                "catapult_runs": summary["db"]["catapult_runs"],
                "aircraft": len(self.aircraft()),
                "pilots": len(self.pilots()),
                "missions": len(self.missions()),
            },
            "rules": self.rules(),
            "db_path": self.path,
        }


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


class FakeEventGenerator:
    """Synthetic feed backed by coherent per-aircraft sortie cycles."""

    def __init__(self, store: OpsStore, seed: int = 7, rate: float = 2.0,
                 on_event: Callable[[dict[str, Any]], None] | None = None) -> None:
        self.store = store
        self._rng = random.Random(seed)
        self.rate = max(0.1, min(20.0, float(rate)))
        self._on_event = on_event
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._director: SortieDirector | None = None

    @property
    def running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def start(self, rate: float | None = None) -> None:
        if rate is not None:
            self.rate = max(0.1, min(20.0, float(rate)))
        if self.running:
            return
        self._director = SortieDirector(self.store, self._rng)
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, name="fake-events", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        thread = self._thread
        if thread is not None and thread is not threading.current_thread():
            thread.join(timeout=2.0)
        self._thread = None

    def director(self) -> SortieDirector:
        if self._director is None:
            self._director = SortieDirector(self.store, self._rng)
        return self._director

    def generate(self) -> dict[str, Any]:
        return self.director().next_event()

    def snapshot_entities(self) -> list[dict[str, Any]]:
        return self.director().snapshot_entities()

    def _run(self) -> None:
        while not self._stop.is_set():
            event = self.generate()
            processed = self.store.ingest(event)
            if self._on_event is not None:
                self._on_event(processed)
            self._stop.wait(1.0 / self.rate)
