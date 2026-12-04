import hashlib
import hmac
import json
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

import pytest

import server
from desk import evidence_ref, gateway, proposals, settings

SECRET = "test-secret"


def sign(method, target, body=b"", ts=None, secret=SECRET):
    ts = str(int(time.time()) if ts is None else ts)
    sig = hmac.new(secret.encode(), f"{ts}:{method}:{target}:{hashlib.sha256(body).hexdigest()}".encode(), hashlib.sha256).hexdigest()
    return f"{ts}:{sig}"


def test_verify_proxy_accepts_good_and_rejects_bad():
    h = sign("GET", "/api/state")
    assert server.verify_proxy(h, "GET", "/api/state", b"", SECRET)
    assert not server.verify_proxy(h, "POST", "/api/state", b"", SECRET)
    assert not server.verify_proxy(h, "GET", "/api/other", b"", SECRET)
    assert not server.verify_proxy(h, "GET", "/api/state", b"x", SECRET)
    assert not server.verify_proxy(h, "GET", "/api/state", b"", "")
    assert not server.verify_proxy("", "GET", "/api/state", b"", SECRET)
    assert not server.verify_proxy(sign("GET", "/api/state", ts=int(time.time()) - 120), "GET", "/api/state", b"", SECRET)
    assert not server.verify_proxy("abc:def", "GET", "/api/state", b"", SECRET)


@pytest.fixture
def http():
    srv = ThreadingHTTPServer(("127.0.0.1", 0), server.make_handler(SECRET, run_scout=lambda: {"job": "fake"}))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"

    def call(method, path, body=None, signed=True):
        raw = json.dumps(body).encode() if body is not None else b""
        req = urllib.request.Request(base + path, data=raw or None, method=method)
        if signed:
            req.add_header("X-KiroCrew-Proxy", sign(method, path, raw))
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())
    yield call
    srv.shutdown()


def test_health_is_open_and_everything_else_needs_a_signature(http):
    assert http("GET", "/health", signed=False)[0] == 200
    assert http("GET", "/api/state", signed=False)[0] == 401
    assert http("POST", "/api/export", {}, signed=False)[0] == 401


def test_state_seeds_the_watch_list_from_the_evidence_file(http, evidence):
    status, state = http("GET", "/api/state")
    assert status == 200
    urls = {w["url"] for w in state["watchlist"]}
    assert urls == set(evidence.urls())
    assert all(w["origin"] == "seed" for w in state["watchlist"])
    assert len(urls) == 7


def test_user_can_add_and_remove_urls(http, evidence):
    http("GET", "/api/state")
    assert http("POST", "/api/watchlist", {"url": "https://example.org/x"})[0] == 200
    assert http("POST", "/api/watchlist", {"url": "https://example.org/x"})[0] == 409
    assert http("POST", "/api/watchlist", {"url": "javascript:alert(1)"})[0] == 422
    _, state = http("GET", "/api/state")
    assert "https://example.org/x" in {w["url"] for w in state["watchlist"]}
    http("DELETE", "/api/watchlist", {"url": "https://example.org/x"})
    _, state = http("GET", "/api/state")
    assert "https://example.org/x" not in {w["url"] for w in state["watchlist"]}


def test_run_now_refuses_a_second_run(http):
    assert http("POST", "/api/run", {})[0] == 200
    status, body = http("POST", "/api/run", {})
    assert status == 409 and body["error"] == "run_in_progress"


def test_reject_without_reason_is_refused(http, conn):
    from conftest import base_proposal, make_snapshot, NO_RAW
    run = proposals.start_run(conn)["run_id"]
    pid = proposals.submit(conn, run, make_snapshot(conn), base_proposal(), None, ground_stop_raw=NO_RAW)["proposal_id"]
    status, body = http("POST", f"/api/proposals/{pid}/reject", {"reason": ""})
    assert status == 422 and body["error"] == "reason_required"
    assert http("GET", f"/api/proposals/{pid}")[1]["status"] == "pending"
    assert http("POST", f"/api/proposals/{pid}/approve", {})[1]["status"] == "approved"


def test_eventweft_path_is_one_setting(desk_data, monkeypatch):
    monkeypatch.delenv("EVENTWEFT_PATH")  # conftest points it at the pinned copy; this test is about the default
    assert settings.load_settings()["eventweft_path"] == settings.DEFAULT_EVENTWEFT_PATH
    settings.save_settings(r"D:\elsewhere\eventweft")
    assert str(settings.eventweft_path()) == r"D:\elsewhere\eventweft"
    assert str(settings.evidence_file()).startswith(r"D:\elsewhere\eventweft")
    assert str(settings.eventweft_python()).startswith(r"D:\elsewhere\eventweft")
    with pytest.raises(ValueError):
        settings.save_settings("relative\\path")


def test_the_eventweft_path_appears_in_one_source_module():
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    skip = {"node_modules", "dist", ".git", "tests", ".kiro", "__pycache__", ".pytest_cache"}
    hits = [p.relative_to(root).as_posix() for p in root.rglob("*")
            if p.is_file() and not skip & set(p.parts) and p.suffix in (".py", ".json", ".tsx", ".ts", ".md", ".mjs")
            and "C:\\Projects\\eventweft" in p.read_text(encoding="utf-8", errors="ignore")]
    assert set(hits) <= {"backend/desk/settings.py", "README.md", "KIRO_NOTES.md", "skills/evidence-scout/SKILL.md"}, hits

def _failing_http(message):
    def boom():
        raise server.gateway.GatewayError(message)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), server.make_handler(SECRET, run_scout=boom))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    def call(method, path, body=None):
        raw = json.dumps(body).encode() if body is not None else b""
        req = urllib.request.Request(base + path, data=raw or None, method=method)
        req.add_header("X-KiroCrew-Proxy", sign(method, path, raw))
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())
    return srv, call


def test_failed_scout_start_records_the_full_error_in_summary_and_log(desk_data):
    msg = "GET http://127.0.0.1:1/api/crons answered HTTP 403: cookie auth failed: no token"
    srv, call = _failing_http(msg)
    try:
        status, body = call("POST", "/api/run", {})
        assert status == 502 and body["message"] == msg
        run = call("GET", "/api/state")[1]["runs"][0]
        assert run["status"] == "abandoned"
        assert msg in run["summary"] and run["summary"].startswith("could not start the scout")
        log = call("GET", f"/api/runs/{run['id']}/log")[1]["log"]
        assert [(e["event"], e["detail"]) for e in log] == [("start_failed", msg)]
        # the failed run no longer blocks a new request
        assert call("POST", "/api/run", {})[0] == 502
    finally:
        srv.shutdown()


class _FakeCrew(BaseHTTPRequestHandler):
    """Mimics the gateway: /api/ routes read the app token from ?token=; a Bearer header there is ignored."""
    seen = []
    def log_message(self, *a): pass
    def _reply(self, status, obj):
        data = json.dumps(obj).encode()
        self.send_response(status)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)
    def _serve(self):
        parts = urlsplit(self.path)
        _FakeCrew.seen.append((self.command, parts.path))
        n = int(self.headers.get("Content-Length") or 0)
        self.rfile.read(n)
        if parts.path == "/api/apps/evidence-desk/token":
            return self._reply(200, {"token": "tok en", "expires_in": 600}) if self.headers.get("X-App-Secret") == "s3" else self._reply(403, {"error": "invalid secret"})
        if parse_qs(parts.query).get("token") != ["tok en"]:
            return self._reply(403, {"error": "Forbidden"})
        if parts.path == "/api/crons":
            return self._reply(200, {"jobs": [{"id": "fed5c4a3", "name": "evidence-desk/evidence-scout-daily"}]})
        if parts.path == "/api/crons/fed5c4a3/run":
            return self._reply(200, {"ok": True})
        self._reply(404, {})
    do_GET = do_POST = _serve


@pytest.fixture
def fake_crew():
    _FakeCrew.seen = []
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _FakeCrew)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()


def test_run_scout_now_sends_the_app_token_as_a_query_token(fake_crew):
    out = gateway.run_scout_now(fake_crew, "s3")
    assert out["job"] == "fed5c4a3"
    assert ("POST", "/api/crons/fed5c4a3/run") in _FakeCrew.seen


def test_run_scout_now_error_names_the_failing_call_without_the_token(fake_crew):
    with pytest.raises(gateway.GatewayError) as e:
        gateway.run_scout_now(fake_crew, "wrong")
    assert "token answered HTTP 403" in str(e.value) and "invalid secret" in str(e.value)
    with pytest.raises(gateway.GatewayError, match="KIROCREW_GATEWAY_ORIGIN|origin"):
        gateway.run_scout_now("", "s3")
