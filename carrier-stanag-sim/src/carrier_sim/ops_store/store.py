from __future__ import annotations

import json
import sqlite3
import threading
import uuid
from pathlib import Path
from typing import Any, Callable, Iterable

from ..ops_common import (
    AIRCRAFT_SEED, EVENT_SOURCES, KEY_EVENT_TYPES, MISSION_SEED, PILOT_SEED,
    RULE_SEED, RULE_VERSION, SEVERITIES, _DEFAULT_DB, _utc_now,
)
from ..ops_rules import RulesMixin


class OpsStore(RulesMixin):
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

