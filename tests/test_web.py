"""Tests for the stdlib HTTP/SSE dashboard backend."""

from __future__ import annotations

import contextlib
import http.client
import json
import socket
import threading
import time
from typing import Iterator

import pytest

from carrier_sim.web import DashboardApp, WebError, create_server


def _request(
    port: int,
    method: str,
    path: str,
    body: dict | bytes | None = None,
) -> tuple[int, dict[str, str], bytes]:
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        headers = {"Content-Type": "application/json"}
        payload: bytes | None
        if isinstance(body, bytes):
            payload = body
        elif body is None:
            payload = None
        else:
            payload = json.dumps(body).encode("utf-8")
        conn.request(method, path, body=payload, headers=headers)
        response = conn.getresponse()
        data = response.read()
        return response.status, dict(response.getheaders()), data
    finally:
        conn.close()


def _json(data: bytes) -> dict:
    return json.loads(data.decode("utf-8"))


@contextlib.contextmanager
def running_dashboard(
    scenario: str = "case1_pattern", time_scale: float = 100.0
) -> Iterator[tuple[DashboardApp, int]]:
    httpd, app = create_server("127.0.0.1", 0, scenario, time_scale)
    port = httpd.server_address[1]
    thread = threading.Thread(
        target=httpd.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True
    )
    thread.start()
    try:
        yield app, port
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


def _latest_snapshot(port: int) -> dict | None:
    status, _, body = _request(port, "GET", "/api/latest")
    if status != 200:
        return None
    frame = _json(body)
    return frame if frame.get("type") == "snapshot" else None


def test_index_and_assets_are_served() -> None:
    with running_dashboard() as (_app, port):
        status, headers, body = _request(port, "GET", "/")
        assert status == 200
        assert "text/html" in headers["Content-Type"]
        text = body.decode("utf-8")
        assert "Carrier Recovery" in text
        assert "https://" not in text, "the dashboard must work offline (no CDN)"

        status, headers, body = _request(port, "GET", "/app.js")
        assert status == 200
        assert "javascript" in headers["Content-Type"]
        assert b"EventSource" in body

        status, headers, _ = _request(port, "GET", "/style.css")
        assert status == 200
        assert "css" in headers["Content-Type"]

        status, _, _ = _request(port, "GET", "/nope")
        assert status == 404


def test_meta_lists_builtin_scenarios() -> None:
    with running_dashboard() as (_app, port):
        status, _, body = _request(port, "GET", "/api/meta")
        assert status == 200
        meta = _json(body)
        assert meta["type"] == "meta"
        names = {item["name"] for item in meta["scenarios"]}
        assert {"case1_pattern", "nominal_landing", "go_around", "bolter",
                "catapult_takeoff"} <= names
        assert meta["run"]["status"] == "idle"
        assert meta["run"]["scenario"] == "case1_pattern"


def test_latest_is_idle_before_any_run() -> None:
    with running_dashboard() as (_app, port):
        status, _, body = _request(port, "GET", "/api/latest")
        assert status == 200
        assert _json(body) == {"type": "idle"}


def test_run_streams_snapshots() -> None:
    with running_dashboard() as (app, port):
        status, _, body = _request(
            port, "POST", "/api/run",
            {"scenario": "case1_pattern", "time_scale": 100},
        )
        assert status == 202
        assert _json(body)["ok"] is True

        latest = _wait_for(lambda: _latest_snapshot(port), timeout=5.0)
        assert latest is not None
        assert latest["state"]["sim_time"] >= 0.0
        assert set(
            ("mode", "altitude", "airspeed", "sink_rate", "clearance", "deck_state")
        ) <= set(latest["state"])
        assert app.run_info()["status"] in ("running", "done")


def test_invalid_requests_are_rejected() -> None:
    with running_dashboard() as (_app, port):
        status, _, body = _request(
            port, "POST", "/api/run", {"scenario": "does_not_exist", "time_scale": 20}
        )
        assert status == 400
        assert _json(body)["ok"] is False

        status, _, _ = _request(
            port, "POST", "/api/run", {"scenario": "case1_pattern", "time_scale": 0}
        )
        assert status == 400

        status, _, _ = _request(port, "POST", "/api/run", b"not-json")
        assert status == 400

        status, _, _ = _request(port, "POST", "/api/run", b"x" * 9000)
        assert status == 413

        status, _, _ = _request(port, "POST", "/api/control", {"action": "explode"})
        assert status == 400


def test_pause_and_resume() -> None:
    with running_dashboard(time_scale=5.0) as (app, port):
        assert _request(
            port, "POST", "/api/run",
            {"scenario": "case1_pattern", "time_scale": 5},
        )[0] == 202

        first = _wait_for(lambda: _latest_snapshot(port), timeout=5.0)
        assert first is not None

        assert _request(port, "POST", "/api/control", {"action": "pause"})[0] == 200
        assert _wait_for(lambda: app.run_info()["status"] == "paused", timeout=2.0)
        time.sleep(0.3)

        paused_a = app.run_info()["sim_time"]
        time.sleep(0.4)
        paused_b = app.run_info()["sim_time"]
        assert paused_b - paused_a <= 1.0, (paused_a, paused_b)

        assert _request(port, "POST", "/api/control", {"action": "resume"})[0] == 200
        assert _wait_for(lambda: app.run_info()["status"] == "running", timeout=2.0)
        time.sleep(0.4)
        resumed = _wait_for(
            lambda: app.run_info()["sim_time"] > paused_b + 0.5, timeout=3.0
        )
        assert resumed

        assert _request(port, "POST", "/api/control", {"action": "stop"})[0] == 200
        assert _wait_for(lambda: app.run_info()["status"] == "idle", timeout=3.0)


def test_sse_emits_meta_and_snapshot() -> None:
    with running_dashboard() as (app, port):
        assert _request(
            port, "POST", "/api/run",
            {"scenario": "nominal_landing", "time_scale": 100},
        )[0] == 202

        sock = socket.create_connection(("127.0.0.1", port), timeout=6.0)
        try:
            sock.sendall(
                b"GET /events HTTP/1.1\r\nHost: 127.0.0.1\r\n"
                b"Accept: text/event-stream\r\n\r\n"
            )
            buffer = b""
            frames: list[dict] = []
            headers_done = False
            deadline = time.monotonic() + 6.0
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
                if "meta" in types and "snapshot" in types and "protocol" in types:
                    break
            types = [frame.get("type") for frame in frames]
            assert "meta" in types
            assert "snapshot" in types
            assert "protocol" in types
        finally:
            sock.close()
            app.stop()


def test_replay_returns_history_and_respects_upto() -> None:
    with running_dashboard() as (_app, port):
        status, _, body = _request(port, "GET", "/api/replay?scenario=case1_pattern")
        assert status == 200
        replay = _json(body)
        assert replay["type"] == "replay"
        assert replay["outcome"] == "ARRESTED"
        assert len(replay["reports"]) > 50
        assert replay["acks"]
        assert replay["reports"][-1]["state"]["mode"] in ("ROLLOUT", "GROUND")
        phases = [
            event["detail"]
            for report in replay["reports"]
            for event in report["events"]
            if event["event"] == "PATTERN_PHASE"
        ]
        assert phases[:5] == ["INITIAL", "BREAK", "DOWNWIND", "FINAL_TURN", "GROOVE"]

        status, _, body = _request(
            port, "GET", "/api/replay?scenario=case1_pattern&upto=130"
        )
        assert status == 200
        truncated = _json(body)
        assert truncated["outcome"] is None
        assert truncated["reports"][-1]["state"]["sim_time"] <= 130.0
        assert len(truncated["reports"]) < len(replay["reports"])

        status, _, _ = _request(port, "GET", "/api/replay?scenario=nope")
        assert status == 400
        status, _, _ = _request(port, "GET", "/api/replay?scenario=case1_pattern&upto=abc")
        assert status == 400


def test_create_server_rejects_unknown_scenario() -> None:
    with pytest.raises(WebError):
        create_server("127.0.0.1", 0, "not-a-scenario", 20.0)


def test_replay_acks_respect_upto_cutoff() -> None:
    with running_dashboard() as (_app, port):
        status, _, body = _request(
            port, "GET", "/api/replay?scenario=go_around&upto=10"
        )
        assert status == 200
        replay = _json(body)
        assert replay["outcome"] is None
        commands = [item["ack"]["command"] for item in replay["acks"]]
        assert "REQUEST_LANDING" in commands
        assert "GO_AROUND" not in commands
