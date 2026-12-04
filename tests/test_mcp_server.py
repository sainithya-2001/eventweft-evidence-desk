"""The Scout's MCP server, driven over stdio the way an agent host drives it."""
import json
import subprocess
import sys
from pathlib import Path

import pytest
from conftest import FAA_URL, PAGE, base_proposal, make_snapshot

from desk import proposals
from desk.store import connect

SERVER = Path(__file__).resolve().parents[1] / "backend" / "mcp_server.py"


class Client:
    def __init__(self, data_dir):
        import os
        env = {**os.environ, "EVIDENCE_DESK_DATA": str(data_dir)}
        self.p = subprocess.Popen([sys.executable, str(SERVER)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                  text=True, encoding="utf-8", env=env)
        self.n = 0

    def rpc(self, method, params=None):
        self.n += 1
        self.p.stdin.write(json.dumps({"jsonrpc": "2.0", "id": self.n, "method": method, "params": params or {}}) + "\n")
        self.p.stdin.flush()
        return json.loads(self.p.stdout.readline())

    def tool(self, name, **args):
        r = self.rpc("tools/call", {"name": name, "arguments": args})["result"]
        return r["isError"], json.loads(r["content"][0]["text"])

    def close(self):
        self.p.kill()


@pytest.fixture
def client(desk_data):
    c = Client(desk_data)
    c.rpc("initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "t", "version": "1"}})
    yield c
    c.close()


def test_lists_only_read_and_queue_tools(client):
    names = [t["name"] for t in client.rpc("tools/list")["result"]["tools"]]
    assert names == ["start_run", "list_watchlist", "fetch_page", "submit_proposal", "finish_run"]


def test_a_full_scout_run_over_stdio(client, desk_data, evidence):
    err, started = client.tool("start_run")
    assert not err and started["watched_urls"] == 7
    err, wl = client.tool("list_watchlist")
    assert len(wl["urls"]) == 7

    err, out = client.tool("fetch_page", url="https://not-on-the-list.example/")
    assert err and out["error"] == "not_on_watch_list"
    err, out = client.tool("fetch_page", url="http://127.0.0.1:8080/admin")
    assert err and out["error"] == "not_on_watch_list"

    conn = connect()
    snap = make_snapshot(conn)  # stands in for a fetch: the network is not used in tests
    conn.close()

    err, out = client.tool("submit_proposal", snapshot_id=snap, **{**base_proposal(excerpt="an invented quote about a ground stop"), "valid_time": None})
    assert err and out["error"] == "guardrail" and out["violations"][0]["code"] == "quote_not_in_page"

    good = {k: v for k, v in base_proposal().items() if k != "valid_time"}
    err, out = client.tool("submit_proposal", snapshot_id=snap, checks={"tools_called": ["list_claims", "get_claim"], "eventweft_status": "ok",
                                                                      "duplicate_candidates": ["C01"]}, **good)
    assert not err and out["status"] == "pending" and out["duplicate_flags"]

    err, done = client.tool("finish_run", summary="one proposal queued")
    assert not err and done["queued"] == 1 and done["rejected"] == 1 and done["status"] == "finished"

    conn = connect()
    p = proposals.get_proposal(conn, out["proposal_id"])
    assert p["checks"]["scout"]["tools_called"] == ["list_claims", "get_claim"]
    assert p["checks"]["scout"]["duplicate_candidates"] == ["C01"]
    assert p["checks"]["snapshot"]["content_hash"] == "abc123"
    conn.close()


def test_second_start_run_is_refused_while_one_is_running(client):
    assert not client.tool("start_run")[0]
    err, out = client.tool("start_run")
    assert err and out["error"] == "run_in_progress"
