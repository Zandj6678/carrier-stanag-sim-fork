"""Frontend-facing /ops API contract, runnable against stdlib or FastAPI.

By default the fixture starts the bundled stdlib server on an ephemeral port.
To verify xun's FastAPI implementation against the exact same contract::

    OPS_API_BASE=http://127.0.0.1:8000 pytest -q tests/test_ops_api_contract.py

The tests only assert the JSON/SSE shapes that ``frontend/src/services/opsApi.js``
and ``frontend/src/composables/useOpsStore.js`` consume.
"""

from __future__ import annotations

import http.client
import json
import os
import re
import socket
import threading
import time
from typing import Any, Callable, Iterator
from urllib.parse import urlsplit

import pytest

from carrier_sim.web import create_server

Request = Callable[[str, str, dict[str, Any] | None], tuple[int, dict[str, str], Any]]


@pytest.fixture(scope="module")
def ops_api() -> Iterator[tuple[str, int, Request]]:
    base = os.environ.get("OPS_API_BASE", "").strip()
    if base:
        parts = urlsplit(base)
        host = parts.hostname or "127.0.0.1"
        port = parts.port or (443 if parts.scheme == "https" else 80)
        prefix = parts.path.rstrip("/")
        yield host, port, _make_request(host, port, prefix)
        return

    httpd, app = create_server(
        "127.0.0.1", 0, "case1_pattern", 20.0, ops_db_path=":memory:"
    )
    port = httpd.server_address[1]
    thread = threading.Thread(
        target=httpd.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True
    )
    thread.start()
    try:
        yield "127.0.0.1", port, _make_request("127.0.0.1", port, "")
    finally:
        app.shutdown()
        httpd.shutdown()
        thread.join(timeout=3.0)
        httpd.server_close()


def _make_request(host: str, port: int, prefix: str) -> Request:
    def request(method: str, path: str, body: dict[str, Any] | None = None):
        conn = http.client.HTTPConnection(host, port, timeout=5)
        try:
            payload = json.dumps(body).encode("utf-8") if body is not None else None
            headers = {"Content-Type": "application/json"} if payload else {}
            conn.request(method, prefix + path, body=payload, headers=headers)
            response = conn.getresponse()
            raw = response.read()
            try:
                data = json.loads(raw.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                data = raw
            return response.status, dict(response.getheaders()), data
        finally:
            conn.close()
    return request


def _wait_until(predicate: Callable[[], Any], timeout: float = 5.0) -> Any:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        value = predicate()
        if value:
            return value
        time.sleep(0.03)
    return predicate()


TELEMETRY_KEYS = {
    "aircraft_type", "callsign", "speed_kt", "alt_ft", "vsi_fpm",
    "glideslope_error_deg", "lineup_m", "aoa_deg", "g", "throttle_pct",
    "fuel_pct", "heading_deg", "bank_deg", "pitch_deg", "gear", "flaps",
    "loadout", "damage", "clearance",
}


def test_ops_html_and_bundled_asset(ops_api: tuple[str, int, Request]) -> None:
    _, _, request = ops_api
    status, headers, body = request("GET", "/ops")
    assert status == 200
    assert "text/html" in headers["Content-Type"]
    text = body.decode("utf-8")
    assert "舰载机作业控制台" in text
    script = re.search(r"(/ops/assets/[^\"]+\.js)", text)
    assert script is not None
    status, headers, body = request("GET", script.group(1))
    assert status == 200
    assert "javascript" in headers["Content-Type"]
    assert b"/api/ops/stream" in body
    assert b"/api/ops/entities" in body


def test_read_endpoints_match_frontend_contract(ops_api: tuple[str, int, Request]) -> None:
    _, _, request = ops_api

    status, _, entities = request("GET", "/api/ops/entities")
    assert status == 200
    assert isinstance(entities["running"], bool)
    assert isinstance(entities["entities"], list) and entities["entities"]
    first = entities["entities"][0]
    assert {"aircraft_id", "callsign", "type", "phase", "state"} <= set(first)
    assert TELEMETRY_KEYS <= set(first["state"])

    status, _, summary = request("GET", "/api/ops/summary")
    assert status == 200
    assert summary["db"]["events"] >= 0
    assert "by_severity" in summary["counts"]
    assert {
        "passes", "arrest", "waveoff", "bolter", "boarding_rate",
    } <= set(summary["recovery"])
    assert summary["rule_pack"]

    status, _, pipeline = request("GET", "/api/ops/pipeline")
    assert status == 200
    assert pipeline["rule_pack"] == summary["rule_pack"]
    assert {"events", "catapult_runs", "aircraft", "pilots", "missions"} <= set(pipeline["tables"])
    assert isinstance(pipeline["rules"], list)

    status, _, missions = request("GET", "/api/ops/missions")
    assert status == 200 and isinstance(missions["missions"], list)

    status, _, events = request("GET", "/api/ops/events?limit=10")
    assert status == 200 and isinstance(events["events"], list)


def test_write_endpoints_match_frontend_contract(ops_api: tuple[str, int, Request]) -> None:
    _, _, request = ops_api

    status, _, simulated = request("POST", "/api/ops/catapult/simulate", {
        "mode": "steam", "weight_lb": 46000, "wod_kt": 27, "pressure_psi": 3800,
    })
    assert status == 200
    result = simulated["result"]
    assert {"mode", "drive", "end_speed_kt", "peak_g", "decision", "warnings"} <= set(result)
    assert result["decision"] in {"GO", "NO-GO"}

    raw_event = {
        "event_id": "evt-contract-launch",
        "type": "CATAPULT_LAUNCH",
        "source": "SIM",
        "aircraft_id": "FA18-112",
        "mission_id": "M-2041",
        "phase": "LAUNCH",
        "payload": {
            "mode": "steam", "weight_lb": 46000, "wod_kt": 27, "pressure_psi": 3800,
        },
    }
    status, _, ingested = request("POST", "/api/ops/ingest", raw_event)
    assert status == 202
    assert ingested["event"]["event_id"] == "evt-contract-launch"
    assert ingested["event"]["payload"]["decision"] == "GO"
    again = request("POST", "/api/ops/ingest", raw_event)
    assert again[0] == 202 and again[2]["event"]["duplicate"] is True

    status, _, rejected = request("POST", "/api/ops/command", {
        "aircraft_id": "FA18-112", "action": "waveoff",
    })
    assert status == 400 and rejected["ok"] is False


def test_fake_and_stream_contract(ops_api: tuple[str, int, Request]) -> None:
    host, port, request = ops_api

    # SSE frame on connect must carry everything the store reads on ops_meta.
    sock = socket.create_connection((host, port), timeout=6.0)
    try:
        sock.sendall(
            b"GET /api/ops/stream HTTP/1.1\r\n"
            + f"Host: {host}:{port}\r\n".encode("ascii")
            + b"Accept: text/event-stream\r\n\r\n"
        )
        buffer = b""
        deadline = time.monotonic() + 5.0
        meta = None
        while time.monotonic() < deadline:
            if b"\n\n" in buffer:
                part, buffer = buffer.split(b"\n\n", 1)
                for line in part.split(b"\n"):
                    if line.startswith(b"data: "):
                        frame = json.loads(line[6:].decode("utf-8"))
                        if frame.get("type") == "ops_meta":
                            meta = frame
                            break
                if meta:
                    break
            chunk = sock.recv(8192)
            if not chunk:
                break
            buffer += chunk
        assert meta is not None
        assert {"summary", "pipeline", "fake"} <= set(meta)
        assert {"running", "rate"} <= set(meta["fake"])
    finally:
        sock.close()

    status, _, started = request("POST", "/api/ops/fake", {
        "action": "start", "rate": 10, "seed": 7,
    })
    assert status == 200
    assert {"running", "rate"} <= set(started["fake"])
    assert started["fake"]["running"] is True
    try:
        total = _wait_until(
            lambda: request("GET", "/api/ops/summary")[2]["db"]["events"], timeout=5.0
        )
        assert total and total >= 2
        status, _, entities = request("GET", "/api/ops/entities")
        assert status == 200 and entities["running"] is True
        assert TELEMETRY_KEYS <= set(entities["entities"][0]["state"])
        status, _, command = request("POST", "/api/ops/command", {
            "aircraft_id": entities["entities"][0]["aircraft_id"], "action": "clear",
        })
        assert status in (200, 400)
        assert "event" in command or "queued" in command or command["ok"] is False
    finally:
        status, _, stopped = request("POST", "/api/ops/fake", {"action": "stop"})
        assert status == 200 and stopped["fake"]["running"] is False
