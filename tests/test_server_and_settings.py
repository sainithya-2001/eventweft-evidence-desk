import hashlib
import hmac
import json
import threading
import time
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

import server
from desk import evidence_ref, proposals, settings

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