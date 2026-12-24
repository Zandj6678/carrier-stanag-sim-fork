"""Tests for the SQLite ops store, rules, catapult model and ops web API."""

from __future__ import annotations

import collections
import contextlib
import http.client
import json
import random
import re
import socket
import threading
import time
from pathlib import Path
from typing import Iterator

import pytest

from carrier_sim.ops import (
    FakeEventGenerator,
    OpsStore,
    RULE_VERSION,
    SortieDirector,
    initial_state,
    simulate_catapult,
)
from carrier_sim.web import create_server


# --------------------------------------------------------------- model tests
def test_steam_default_is_go() -> None:
    result = simulate_catapult("steam", 46000, 27, pressure_psi=3800)
    assert result["decision"] == "GO"
    assert result["warnings"] == []
    assert 130.0 < result["end_speed_kt"] < 200.0
    assert 1.0 < result["peak_g"] < result["max_g"]
    assert result["drive"] == "3800 PSI"
    assert result["stroke_m"] == 95.0


def test_emals_uses_energy_drive() -> None:
    result = simulate_catapult("EMALS", 46000, 27, energy_mj=80)
    assert result["mode"] == "emals"
    assert result["drive"] == "80 MJ"
    assert result["decision"] == "GO"
    assert result["end_speed_kt"] == pytest.approx(150.4, abs=0.2)


def test_low_pressure_and_low_wod_are_no_go() -> None:
    result = simulate_catapult("steam", 56000, 10, pressure_psi=3000)
    assert result["decision"] == "NO-GO"
    assert "END SPEED BELOW MINIMUM" in result["warnings"]
    assert "LOW WOD" in result["warnings"]


def test_excessive_peak_g_is_no_go() -> None:
    result = simulate_catapult("steam", 40000, 40, pressure_psi=5000)
    assert result["decision"] == "NO-GO"
    assert "PEAK G ABOVE LIMIT" in result["warnings"]
    assert result["peak_g"] > result["max_g"]


def test_model_clamps_hostile_inputs() -> None:
    result = simulate_catapult("steam", "not-a-number", None, pressure_psi="?", energy_mj=[])
    assert isinstance(result["end_speed_kt"], float)
    assert isinstance(result["peak_g"], float)
    assert 2000.0 <= result["weight_lb"] <= 80000.0

    big = simulate_catapult("steam", 1e9, 1e9, pressure_psi=1e9)
    assert 20000.0 <= big["weight_lb"] <= 80000.0
    assert 0.0 <= big["wod_kt"] <= 45.0


# --------------------------------------------------------------- store tests
@pytest.fixture()
def store(tmp_path: Path) -> Iterator[OpsStore]:
    db = OpsStore(tmp_path / "ops.db")
    try:
        yield db
    finally:
        db.close()


def test_store_seeds_reference_data(store: OpsStore, tmp_path: Path) -> None:
    assert (tmp_path / "ops.db").exists()
    assert len(store.aircraft()) == 10
    assert len(store.pilots()) == 8
    assert len(store.missions()) == 6
    assert {rule["name"] for rule in store.rules()} >= {
        "waveoff_detection", "autograde_lso", "danger_close_cas",
    }
    summary = store.summary()
    assert summary["db"]["events"] == 0
    assert summary["db"]["catapult_runs"] == 0
    assert summary["rule_pack"] == RULE_VERSION


def test_ingest_escalates_waveoff_and_is_idempotent(store: OpsStore) -> None:
    raw = {
        "event_id": "evt-test-waveoff",
        "type": "waveoff",
        "source": "lso",
        "mission_id": "M-2041",
        "aircraft_id": "FA18-112",
        "pilot_id": "P-019",
        "phase": "final",
        "payload": {"reason": "LINEUP"},
    }
    event = store.ingest(raw)
    assert event["type"] == "WAVEOFF"
    assert event["source"] == "LSO"
    assert event["severity"] == "warning"
    assert event["duplicate"] is False

    again = store.ingest(raw)
    assert again["duplicate"] is True

    rows = store.events()
    assert len(rows) == 1
    assert rows[0]["payload"]["reason"] == "LINEUP"
    assert store.summary()["counts"]["by_severity"] == {"warning": 1}


def test_arrest_grade_and_recovery_aggregate(store: OpsStore) -> None:
    ok = store.ingest({
        "type": "ARREST", "phase": "TOUCHDOWN",
        "payload": {"wire": 3, "sink_fpm": 700},
    })
    assert ok["payload"]["grade"] == "OK"
    cut = store.ingest({
        "type": "ARREST", "phase": "TOUCHDOWN",
        "payload": {"wire": 4, "sink_fpm": 900},
    })
    assert cut["payload"]["grade"] == "OK CUT"

    store.ingest({"type": "WAVEOFF", "payload": {"reason": "LINEUP"}})
    store.ingest({"type": "BOLTER", "payload": {"reason": "MISSED WIRES"}})
    recovery = store.summary()["recovery"]
    assert recovery == {
        "passes": 4, "arrest": 2, "waveoff": 1, "bolter": 1, "boarding_rate": 50.0,
    }


def test_catapult_event_records_run(store: OpsStore) -> None:
    event = store.ingest({
        "type": "CATAPULT_LAUNCH",
        "mission_id": "M-2041",
        "aircraft_id": "FA18-112",
        "payload": {
            "mode": "steam", "weight_lb": 46000, "wod_kt": 27,
            "pressure_psi": 3800, "stroke_m": 95,
        },
    })
    payload = event["payload"]
    assert payload["decision"] == "GO"
    assert payload["rule_flags"] == ["CATAPULT_GO"]
    assert event["severity"] == "info"

    runs = store.catapult_runs()
    assert len(runs) == 1
    assert runs[0]["run_id"] == event["event_id"]
    assert runs[0]["end_speed_kt"] == payload["end_speed_kt"]
    assert store.summary()["db"]["catapult_runs"] == 1


def test_cas_danger_close_rule(store: OpsStore) -> None:
    close = store.ingest({
        "type": "CAS_BRIEF", "source": "FAC",
        "payload": {"target": "TECHNICAL", "friendlies": {"distance_m": 220}},
    })
    assert close["payload"]["danger_close"] is True
    assert close["severity"] == "warning"
    assert "DANGER_CLOSE" in close["payload"]["rule_flags"]

    safe = store.ingest({
        "type": "CAS_BRIEF", "source": "FAC",
        "payload": {"target": "TECHNICAL", "friendlies": {"distance_m": 800}},
    })
    assert "danger_close" not in safe["payload"]
    assert safe["severity"] == "info"


def test_events_filter_and_limit(store: OpsStore) -> None:
    for index in range(5):
        store.ingest({
            "event_id": f"evt-{index}", "type": "BALL_CALL",
            "source": "SIM", "payload": {"glideslope_error_deg": index / 10},
        })
    store.ingest({"event_id": "evt-wo", "type": "WAVEOFF", "payload": {}})
    assert len(store.events(limit=3)) == 3
    assert [row["type"] for row in store.events(type_="WAVEOFF")] == ["WAVEOFF"]
    assert len(store.events(source="SIM", limit=10)) == 5


def test_ingest_rejects_non_objects(store: OpsStore) -> None:
    with pytest.raises(ValueError):
        store.ingest(["not", "an", "event"])  # type: ignore[arg-type]


def test_subscriber_receives_processed_event(store: OpsStore) -> None:
    seen: list[dict] = []
    store.subscribe(seen.append)
    store.ingest({"type": "WAVEOFF", "payload": {"reason": "GLIDESLOPE"}})
    assert len(seen) == 1
    assert seen[0]["severity"] == "warning"
    assert seen[0]["payload"]["reason"] == "GLIDESLOPE"


def test_fake_generator_writes_mixed_events(store: OpsStore) -> None:
    processed: list[dict] = []
    fake = FakeEventGenerator(store, seed=3, rate=20.0, on_event=processed.append)
    fake.start()
    try:
        deadline = time.monotonic() + 5.0
        while time.monotonic() < deadline and len(store.events(limit=50)) < 5:
            time.sleep(0.02)
    finally:
        fake.stop()
    assert fake.running is False
    rows = store.events(limit=50)
    assert len(rows) >= 5
    assert len(processed) >= 5
    valid = {
        "CATAPULT_LAUNCH", "CHECK_IN", "BALL_CALL", "LSO_CALL", "WAVEOFF",
        "BOLTER", "ARREST", "CAS_BRIEF", "DECK_FOUL", "MAINT_DISCREPANCY",
        "TELEMETRY",
    }
    assert {row["type"] for row in rows} <= valid
    assert all(row["source"] in {"SIM", "FAC", "DECK", "MAINT", "LSO"} for row in rows)


def test_sortie_director_complete_coherent_cycles(tmp_path: Path) -> None:
    store = OpsStore(tmp_path / "ops.db")
    now = [0.0]
    director = SortieDirector(store, random.Random(5), clock=lambda: now[0])
    events: list[dict] = []
    try:
        for _ in range(500):
            now[0] += 1.0
            events.append(director.next_event())
    finally:
        store.close()

    lifecycle = collections.defaultdict(list)
    for event in events:
        if event["type"] != "TELEMETRY":
            lifecycle[event["aircraft_id"]].append(event)

    assert len(lifecycle) >= 5
    completed = 0
    for sequence in lifecycle.values():
        types = [event["type"] for event in sequence]
        assert "CATAPULT_LAUNCH" in types
        for index, type_ in enumerate(types):
            if type_ in {"WAVEOFF", "BOLTER"}:
                # A go-around must be followed by a new approach, never a launch.
                following = types[index + 1:]
                next_meaningful = next(
                    (item for item in following if item not in {"TELEMETRY"}), None
                )
                if index + 1 < len(types):
                    assert next_meaningful == "BALL_CALL", (types, index)
            if type_ == "CATAPULT_LAUNCH":
                if "WAVEOFF" in types[:index] or "BOLTER" in types[:index]:
                    last_go = max(
                        (i for i, t in enumerate(types[:index]) if t in {"WAVEOFF", "BOLTER"}),
                        default=-1,
                    )
                    last_arrest = max(
                        (i for i, t in enumerate(types[:index]) if t == "ARREST"),
                        default=-1,
                    )
                    assert last_arrest > last_go, types
        if "ARREST" in types and types.index("CATAPULT_LAUNCH") < types.index("ARREST"):
            completed += 1
    assert completed >= 3

    telemetry = [event for event in events if event["type"] == "TELEMETRY"]
    assert telemetry
    state = telemetry[0]["payload"]["state"]
    for key in (
        "aircraft_type", "callsign", "speed_kt", "alt_ft", "vsi_fpm",
        "aoa_deg", "g", "throttle_pct", "fuel_pct", "heading_deg",
        "bank_deg", "pitch_deg", "glideslope_error_deg", "lineup_m",
        "gear", "flaps", "loadout", "damage", "clearance",
    ):
        assert key in state


def _isolated_sortie(store: OpsStore, seed: int = 5) -> tuple[SortieDirector, dict, list[float]]:
    """A director whose fleet is parked except for one controllable sortie."""

    now = [0.0]
    director = SortieDirector(store, random.Random(seed), clock=lambda: now[0])
    for sortie in director._sorties:
        sortie["due"] = 1e9
        sortie["phase"] = "DECK"
    director._focus = None
    return director, director._sorties[0], now


def test_initial_state_is_complete_and_reusable() -> None:
    ac = {
        "aircraft_id": "FA18-112", "type": "F/A-18E", "squadron": "VFA-27",
        "fuel_pct": 92, "ordnance": "A2A 4x", "last_discrepancy": "Radar BIT",
    }
    state = initial_state(ac, {"callsign": "VIPER 11"}, {"type": "STRIKE"})
    assert state["callsign"] == "VIPER 11"
    assert state["mission_type"] == "STRIKE"
    assert state["fuel_pct"] == 92.0
    assert state["damage"] == "Radar BIT"
    assert state["gear"] == "DOWN"
    assert state["wire"] is None
    assert initial_state({**ac, "last_discrepancy": "-"})["damage"] == "NONE"


def test_lso_call_matches_approach_deviation(store: OpsStore) -> None:
    director, sortie, _ = _isolated_sortie(store)
    cases = [
        ({"glideslope_error_deg": -0.5, "lineup_m": 0.5, "vsi_fpm": -820}, "POWER"),
        ({"glideslope_error_deg": 0.1, "lineup_m": 4.2, "vsi_fpm": -680}, "LINEUP"),
        ({"glideslope_error_deg": 0.1, "lineup_m": 0.5, "vsi_fpm": -680}, "ON & ON"),
    ]
    for cues, expected in cases:
        sortie["state"].update(cues)
        sortie["phase"] = "FINAL"
        sortie["action"] = "LSO"
        sortie["due"] = 0.0
        event = director.next_event()
        assert event["type"] == "LSO_CALL"
        assert event["payload"]["call"] == expected
        assert event["payload"]["state"]["phase"] == "FINAL"


def test_waveoff_reason_matches_approach_deviation(store: OpsStore) -> None:
    director, sortie, _ = _isolated_sortie(store)
    director._rng.random = lambda: 0.0  # force the waveoff branch
    cases = [
        ({"glideslope_error_deg": -0.55, "lineup_m": 0.5, "vsi_fpm": -820}, "GLIDESLOPE"),
        ({"glideslope_error_deg": 0.1, "lineup_m": 4.2, "vsi_fpm": -680}, "LINEUP"),
        ({"glideslope_error_deg": 0.1, "lineup_m": 0.5, "vsi_fpm": -680}, "DECK FOUL"),
    ]
    for cues, expected in cases:
        sortie["retries"] = 0
        sortie["state"].update(cues)
        sortie["phase"] = "FINAL"
        sortie["action"] = "OUTCOME"
        sortie["due"] = 0.0
        event = director.next_event()
        assert event["type"] == "WAVEOFF"
        assert event["payload"]["reason"] == expected
        assert event["payload"]["state"]["phase"] == "GO_AROUND"
        assert event["payload"]["state"]["wire"] is None
        assert event["payload"]["state"]["vsi_fpm"] > 0


def test_arrest_payload_matches_approach_state(store: OpsStore) -> None:
    director, sortie, _ = _isolated_sortie(store)
    director._rng.random = lambda: 1.0  # force the arrest branch
    sortie["state"].update({
        "glideslope_error_deg": 0.1, "lineup_m": 2.4, "vsi_fpm": -700,
    })
    sortie["phase"] = "FINAL"
    sortie["action"] = "OUTCOME"
    sortie["due"] = 0.0
    event = director.next_event()
    assert event["type"] == "ARREST"
    assert event["payload"]["wire"] in {2, 3, 4}
    assert event["payload"]["sink_fpm"] == 700
    assert event["payload"]["lineup_m"] == 2.4
    assert event["payload"]["grade"] == "OK"
    assert event["payload"]["state"]["phase"] == "DECK"
    assert event["payload"]["state"]["wire"] == event["payload"]["wire"]


def test_launch_clears_damage_and_refuels(store: OpsStore, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "carrier_sim.ops.simulate_catapult",
        lambda *args, **kwargs: {
            "mode": "steam", "drive": "3800 PSI", "end_speed_kt": 152.0,
            "peak_g": 2.4, "decision": "GO", "warnings": [],
        },
    )
    director, sortie, _ = _isolated_sortie(store)
    director._rng.random = lambda: 1.0  # clear of deck-foul / maintenance rolls
    seed_fuel = float(sortie["aircraft"]["fuel_pct"])
    sortie["phase"] = "MAINT"
    sortie["state"].update({"damage": "HYDRAULIC LEAK", "fuel_pct": 18.0})
    sortie["action"] = "LAUNCH"
    sortie["due"] = 0.0
    event = director.next_event()
    assert event["type"] == "CATAPULT_LAUNCH"
    assert event["payload"]["decision"] == "GO"
    assert event["payload"]["state"]["damage"] == "NONE"
    assert event["payload"]["state"]["fuel_pct"] == seed_fuel
    assert event["payload"]["state"]["phase"] == "AIRBORNE"
    assert event["payload"]["state"]["wire"] is None


def test_telemetry_consumes_fuel_and_climbs_on_go_around(store: OpsStore) -> None:
    director, sortie, _ = _isolated_sortie(store)
    director._focus = sortie
    sortie["phase"] = "FINAL"
    sortie["state"].update({"fuel_pct": 80.0, "alt_ft": 380.0})
    for _ in range(10):
        director._telemetry()
    assert 70.0 < sortie["state"]["fuel_pct"] < 80.0
    assert sortie["state"]["alt_ft"] < 380.0

    sortie["phase"] = "GO_AROUND"
    sortie["state"].update({"alt_ft": 120.0, "speed_kt": 155.0, "vsi_fpm": 2500.0})
    event = director._telemetry()
    assert event["payload"]["state"]["alt_ft"] > 120.0
    assert event["payload"]["state"]["speed_kt"] > 155.0
    assert event["payload"]["state"]["vsi_fpm"] > 0


def test_same_seed_reproduces_event_sequence(tmp_path: Path) -> None:
    def sequence(db_path: Path) -> list[tuple]:
        store = OpsStore(db_path)
        now = [0.0]
        director = SortieDirector(store, random.Random(11), clock=lambda: now[0])
        try:
            events = []
            for _ in range(120):
                now[0] += 1.0
                event = director.next_event()
                events.append((
                    event["type"], event["aircraft_id"], event["phase"],
                    event["payload"].get("reason"), event["payload"].get("call"),
                ))
            return events
        finally:
            store.close()

    assert sequence(tmp_path / "a.db") == sequence(tmp_path / "b.db")


# ------------------------------------------------------------------ web tests
def _request(
    port: int, method: str, path: str, body: dict | bytes | None = None
) -> tuple[int, dict[str, str], bytes]:
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        payload: bytes | None
        if isinstance(body, bytes):
            payload = body
        elif body is None:
            payload = None
        else:
            payload = json.dumps(body).encode("utf-8")
        conn.request(method, path, body=payload, headers={"Content-Type": "application/json"})
        response = conn.getresponse()
        return response.status, dict(response.getheaders()), response.read()
    finally:
        conn.close()


def _json(data: bytes) -> dict:
    return json.loads(data.decode("utf-8"))


@contextlib.contextmanager
def running_ops_dashboard() -> Iterator[tuple[int, object]]:
    httpd, app = create_server(
        "127.0.0.1", 0, "case1_pattern", 20.0, ops_db_path=":memory:"
    )
    port = httpd.server_address[1]
    thread = threading.Thread(
        target=httpd.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True
    )
    thread.start()
    try:
        yield port, app
    finally:
        app.shutdown()
        httpd.shutdown()
        thread.join(timeout=3.0)
        httpd.server_close()


def _wait_for(predicate, timeout: float = 5.0, interval: float = 0.02):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        value = predicate()
        if value:
            return value
        time.sleep(interval)
    return predicate()


def test_ops_console_assets_are_served() -> None:
    with running_ops_dashboard() as (port, _app):
        status, headers, body = _request(port, "GET", "/ops")
        assert status == 200
        assert "text/html" in headers["Content-Type"]
        text = body.decode("utf-8")
        assert "舰载机作业控制台" in text
        assert "https://" not in text
        script = re.search(r"(/ops/assets/[^\"]+\.js)", text)
        assert script is not None
        status, headers, body = _request(port, "GET", script.group(1))
        assert status == 200
        assert "javascript" in headers["Content-Type"]
        assert b"/api/ops/stream" in body

        status, headers, body = _request(port, "GET", "/ops/console.js")
        assert status == 200
        assert "javascript" in headers["Content-Type"]
        assert b"EventSource" in body
        assert b"/api/ops/stream" in body

        status, headers, _ = _request(port, "GET", "/ops/console.css")
        assert status == 200
        assert "css" in headers["Content-Type"]


def test_sortie_director_snapshot_and_commands(tmp_path: Path) -> None:
    store = OpsStore(tmp_path / "ops.db")
    now = [0.0]
    director = SortieDirector(store, random.Random(5), clock=lambda: now[0])
    try:
        snapshot = director.snapshot_entities()
        assert len(snapshot) == 10
        assert {"aircraft_id", "callsign", "phase", "state"} <= set(snapshot[0])
        assert snapshot[0]["state"]["phase"] == snapshot[0]["phase"]

        approach = None
        for _ in range(240):
            now[0] += 1.0
            director.next_event()
            snapshot = director.snapshot_entities()
            approach = next(
                (item for item in snapshot
                 if item["phase"] in {"FINAL", "APPROACH", "GROOVE"}),
                None,
            )
            if approach:
                break
        assert approach is not None

        cleared = director.force_clearance(approach["aircraft_id"])
        assert cleared is not None
        assert cleared["type"] == "LSO_CALL"
        assert cleared["payload"]["call"] == "ROGER BALL"

        waveoff = director.force_waveoff(approach["aircraft_id"], "CONTROL")
        assert waveoff is not None
        assert waveoff["type"] == "WAVEOFF"
        updated = director.snapshot_entities()
        target = next(
            item for item in updated if item["aircraft_id"] == approach["aircraft_id"]
        )
        assert target["phase"] == "GO_AROUND"
        assert target["state"]["clearance"] == "WAVEOFF"

        deck = next((item for item in updated if item["phase"] == "DECK"), None)
        if deck:
            assert director.force_launch(deck["aircraft_id"]) is True
        assert director.force_launch(approach["aircraft_id"]) is False
    finally:
        store.close()


def test_ops_entities_endpoint_without_feed() -> None:
    with running_ops_dashboard() as (port, _app):
        status, _, body = _request(port, "GET", "/api/ops/entities")
        assert status == 200
        data = _json(body)
        assert data["running"] is False
        assert len(data["entities"]) == 10
        assert {"aircraft_id", "callsign", "phase", "state"} <= set(data["entities"][0])
        assert data["entities"][0]["callsign"] != "—"
        assert data["entities"][0]["state"]["aircraft_type"]
        assert data["entities"][0]["state"]["fuel_pct"] > 0


def test_ops_command_requires_running_feed() -> None:
    with running_ops_dashboard() as (port, _app):
        status, _, body = _request(
            port, "POST", "/api/ops/command",
            {"aircraft_id": "FA18-112", "action": "waveoff"},
        )
        assert status == 400
        assert _json(body)["ok"] is False


def test_ops_summary_and_reference_tables() -> None:
    with running_ops_dashboard() as (port, _app):
        status, _, body = _request(port, "GET", "/api/ops/summary")
        assert status == 200
        summary = _json(body)
        assert summary["db"]["path"] == ":memory:"
        assert summary["counts"]["total"] == 0
        assert summary["rule_pack"] == RULE_VERSION

        status, _, body = _request(port, "GET", "/api/ops/aircraft")
        assert status == 200
        assert len(_json(body)["aircraft"]) == 10

        status, _, body = _request(port, "GET", "/api/ops/pilots")
        assert len(_json(body)["pilots"]) == 8

        status, _, body = _request(port, "GET", "/api/ops/missions")
        assert len(_json(body)["missions"]) == 6

        status, _, body = _request(port, "GET", "/api/ops/pipeline")
        assert status == 200
        pipeline = _json(body)
        assert pipeline["ok"] is True
        assert pipeline["tables"]["aircraft"] == 10
        assert len(pipeline["rules"]) == 5


def test_ops_ingest_is_persisted_and_deduplicated() -> None:
    with running_ops_dashboard() as (port, _app):
        raw = {
            "event_id": "evt-api-1",
            "type": "WAVEOFF",
            "source": "LSO",
            "aircraft_id": "FA18-112",
            "mission_id": "M-2041",
            "phase": "FINAL",
            "payload": {"reason": "GLIDESLOPE"},
        }
        status, _, body = _request(port, "POST", "/api/ops/ingest", raw)
        assert status == 202
        event = _json(body)["event"]
        assert event["severity"] == "warning"
        assert event["payload"]["reason"] == "GLIDESLOPE"

        duplicate = _request(port, "POST", "/api/ops/ingest", raw)
        assert duplicate[0] == 202
        assert _json(duplicate[2])["event"]["duplicate"] is True

        status, _, body = _request(port, "GET", "/api/ops/events?limit=10")
        assert status == 200
        events = _json(body)["events"]
        assert len(events) == 1
        assert events[0]["event_id"] == "evt-api-1"

        status, _, body = _request(port, "GET", "/api/ops/summary")
        assert _json(body)["counts"]["total"] == 1

        bad = _request(port, "POST", "/api/ops/ingest", b"[1,2,3]")
        assert bad[0] == 400


def test_ops_catapult_simulate_endpoint() -> None:
    with running_ops_dashboard() as (port, _app):
        status, _, body = _request(port, "POST", "/api/ops/catapult/simulate", {
            "mode": "steam", "weight_lb": 46000, "wod_kt": 27, "pressure_psi": 3800,
        })
        assert status == 200
        result = _json(body)["result"]
        assert result["decision"] == "GO"

        status, _, body = _request(port, "POST", "/api/ops/catapult/simulate", {
            "mode": "emals", "weight_lb": 46000, "wod_kt": 27, "energy_mj": 80,
        })
        assert _json(body)["result"]["drive"] == "80 MJ"

        status, _, body = _request(port, "POST", "/api/ops/catapult/simulate", {
            "mode": "steam", "weight_lb": 56000, "wod_kt": 10, "pressure_psi": 3000,
        })
        assert _json(body)["result"]["decision"] == "NO-GO"


def test_ops_fake_generator_start_stop() -> None:
    with running_ops_dashboard() as (port, _app):
        status, _, body = _request(port, "POST", "/api/ops/fake",
                                   {"action": "start", "rate": 20, "seed": 5})
        assert status == 200
        assert _json(body)["fake"]["running"] is True

        def _at_least_two() -> int | None:
            total = _json(_request(port, "GET", "/api/ops/summary")[2])["counts"]["total"]
            return total if total >= 2 else None

        total = _wait_for(_at_least_two, timeout=5.0)
        assert total and total >= 2

        status, _, body = _request(port, "POST", "/api/ops/fake", {"action": "stop"})
        assert status == 200
        assert _json(body)["fake"]["running"] is False

        bad = _request(port, "POST", "/api/ops/fake", {"action": "explode"})
        assert bad[0] == 400


def test_ops_stream_does_not_duplicate_fake_events() -> None:
    with running_ops_dashboard() as (port, _app):
        sock = socket.create_connection(("127.0.0.1", port), timeout=6.0)
        try:
            sock.sendall(
                b"GET /api/ops/stream HTTP/1.1\r\nHost: 127.0.0.1\r\n"
                b"Accept: text/event-stream\r\n\r\n"
            )
            buffer = b""
            frames: list[dict] = []
            headers_done = False
            deadline = time.monotonic() + 3.0
            while time.monotonic() < deadline and not headers_done:
                buffer += sock.recv(8192)
                if b"\r\n\r\n" in buffer:
                    _, buffer = buffer.split(b"\r\n\r\n", 1)
                    headers_done = True
            assert headers_done

            assert _request(
                port, "POST", "/api/ops/fake", {"action": "start", "rate": 10, "seed": 9}
            )[0] == 200

            sock.settimeout(0.3)
            deadline = time.monotonic() + 1.8
            while time.monotonic() < deadline:
                try:
                    buffer += sock.recv(8192)
                except socket.timeout:
                    continue
                while b"\n\n" in buffer:
                    part, buffer = buffer.split(b"\n\n", 1)
                    for line in part.split(b"\n"):
                        if line.startswith(b"data: "):
                            frames.append(json.loads(line[6:].decode("utf-8")))
            assert _request(port, "POST", "/api/ops/fake", {"action": "stop"})[0] == 200

            events = [
                frame["event"] for frame in frames if frame.get("type") == "ops_event"
            ]
            assert len(events) >= 2
            ids = [event["event_id"] for event in events]
            assert len(ids) == len(set(ids))
        finally:
            sock.close()


def test_ops_stream_emits_meta_and_ingested_event() -> None:
    with running_ops_dashboard() as (port, _app):
        sock = socket.create_connection(("127.0.0.1", port), timeout=6.0)
        try:
            sock.sendall(
                b"GET /api/ops/stream HTTP/1.1\r\nHost: 127.0.0.1\r\n"
                b"Accept: text/event-stream\r\n\r\n"
            )
            buffer = b""
            frames: list[dict] = []
            headers_done = False
            deadline = time.monotonic() + 6.0
            posted = False
            while time.monotonic() < deadline:
                chunk = sock.recv(8192)
                if not chunk:
                    break
                buffer += chunk
                if not headers_done and b"\r\n\r\n" in buffer:
                    header_blob, buffer = buffer.split(b"\r\n\r\n", 1)
                    assert b"200" in header_blob.split(b"\r\n")[0]
                    assert b"text/event-stream" in header_blob
                    headers_done = True
                if not headers_done:
                    continue
                while b"\n\n" in buffer:
                    part, buffer = buffer.split(b"\n\n", 1)
                    for line in part.split(b"\n"):
                        if line.startswith(b"data: "):
                            frames.append(json.loads(line[6:].decode("utf-8")))
                types = [frame.get("type") for frame in frames]
                if "ops_meta" in types and not posted:
                    status, _, _ = _request(port, "POST", "/api/ops/ingest", {
                        "type": "WAVEOFF", "payload": {"reason": "LINEUP"},
                    })
                    assert status == 202
                    posted = True
                if "ops_meta" in types and "ops_event" in types:
                    break
            types = [frame.get("type") for frame in frames]
            assert "ops_meta" in types
            assert "ops_event" in types
            meta = next(frame for frame in frames if frame["type"] == "ops_meta")
            assert meta["summary"]["db"]["path"] == ":memory:"
            assert meta["pipeline"]["rule_pack"] == RULE_VERSION
        finally:
            sock.close()
