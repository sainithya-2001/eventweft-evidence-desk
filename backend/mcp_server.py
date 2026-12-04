"""The Scout's tools, as a stdio MCP server (newline-delimited JSON-RPC, standard library only).

Tools: start_run, list_watchlist, fetch_page, submit_proposal, finish_run.
There is no tool that approves, rejects, exports or edits anything. Only a person in the UI can do that.
"""
from __future__ import annotations

import json
import sys
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from desk import proposals  # noqa: E402
from desk.proposals import DeskError  # noqa: E402
from desk.store import connect  # noqa: E402

PAGE_CHUNK = 40_000
SERVER_INFO = {"name": "evidence-desk", "version": "0.1.0"}
SOURCE_SCHEMA = {
    "type": "object",
    "properties": {
        "publisher": {"type": "string"}, "title": {"type": "string"},
        "url": {"type": "string", "description": "exactly the watch-list URL the page was fetched from"},
        "published_on": {"type": "string", "description": "YYYY-MM-DD, omit if the page does not state it"},
        "source_type": {"enum": ["primary", "secondary"]},
    },
    "required": ["publisher", "title", "url", "source_type"],
}
TOOLS = [
    {"name": "start_run", "description": "Begin a scout run. Call this first. Returns run_id.",
     "inputSchema": {"type": "object", "properties": {}}},
    {"name": "list_watchlist", "description": "The URLs to check, with the source each one came from.",
     "inputSchema": {"type": "object", "properties": {}}},
    {"name": "fetch_page",
     "description": "Fetch one watch-list URL (public http/https only, size and time capped). Returns readable text in chunks "
                    "and a snapshot_id. Quotes are verified against this exact text. Pages that are blocked or need JavaScript "
                    "fail and are recorded; do not try to work around them. When the page is the same as the last finished run "
                    "read (same SHA-256), it returns unchanged: true and no text: do not draft from it, go to the next URL. "
                    "Proposals for an unchanged page are refused as page_unchanged:<short hash>.",
     "inputSchema": {"type": "object", "properties": {"url": {"type": "string"}, "offset": {"type": "integer", "minimum": 0}},
                     "required": ["url"]}},
    {"name": "submit_proposal",
     "description": "Queue one proposed claim for human review. The backend rejects it if the quote is not verbatim in the "
                    "snapshot text, if there is no locator, if the classification is not 'reported', or if text/uncertainty_note "
                    "use causal language. It refuses a quote already proposed for this URL in any run and any status, including a longer or shorter cut "
                    "of it (already_proposed:<proposal id> (<status>)), and a proposal whose text or "
                    "excerpt exactly equals an EVENTWEFT claim from the same source (already_in_evidence:<claim id>); do not "
                    "resubmit those. Near matches are flagged as duplicates and queued.",
     "inputSchema": {"type": "object", "properties": {
         "snapshot_id": {"type": "integer"},
         "text": {"type": "string", "description": "the statement, in EVENTWEFT claim style; says what the source says"},
         "excerpt": {"type": "string", "description": "verbatim quote, at most 300 characters"},
         "locator": {"type": "string", "description": "where on the page the quote is (section heading, paragraph, statement stamp)"},
         "source": SOURCE_SCHEMA,
         "classification": {"enum": ["reported"]},
         "confidence": {"enum": ["high", "medium", "low"]},
         "valid_time": {"type": "string", "description": "ISO 8601 instant with offset, or YYYY-MM-DD; only if the page states a time"},
         "uncertainty_note": {"type": "string", "description": "how valid_time was read, and any hedging in the source"},
         "checks": {"type": "object", "description": "what you checked in EVENTWEFT", "properties": {
             "tools_called": {"type": "array", "items": {"type": "string"}},
             "eventweft_status": {"enum": ["ok", "unavailable"]},
             "duplicate_candidates": {"type": "array", "items": {"type": "string"}, "description": "claim ids that look like the same statement"},
             "ground_stop": {"type": "object", "properties": {
                 "assessment": {"enum": ["agree", "contradict", "add", "none"]},
                 "boundary": {"enum": ["start", "end"]},
                 "candidate": {"type": "string"}, "reason": {"type": "string"}}}}}},
         "required": ["snapshot_id", "text", "excerpt", "locator", "source", "classification", "confidence"]}},
    {"name": "finish_run",
     "description": "End the run. The Desk counts pages read, pages failed (with HTTP status), proposals queued and refusals, "
                    "and writes those counts into the run summary itself. Returns them in `counters`; quote them, do not count "
                    "for yourself. `summary` is an optional note without numbers, for anything the counts do not say.",
     "inputSchema": {"type": "object", "properties": {"summary": {"type": "string", "description": "a short note; no counts"}}}},
]

state: dict = {"run_id": None}


def call(name: str, args: dict) -> dict:
    conn = connect()
    try:
        if name == "start_run":
            proposals.seed_watchlist(conn)
            r = proposals.start_run(conn)
            state["run_id"] = r["run_id"]
            return {**r, "watched_urls": len(proposals.watchlist_urls(conn))}
        if name == "list_watchlist":
            proposals.seed_watchlist(conn)
            return {"urls": [{k: w[k] for k in ("url", "title", "publisher", "source_type", "origin")} for w in proposals.watchlist(conn)]}
        if name == "fetch_page":
            got = proposals.fetch_and_store(conn, state["run_id"], args.get("url", ""))
            if got["unchanged"]:  # no text: there is nothing new to draft from, and the Desk refuses proposals for it
                return {"snapshot_id": got["snapshot_id"], "url": got["url"], "content_hash": got["content_hash"],
                        "unchanged": True, "unchanged_since_run": got["unchanged_since_run"], "note": got["note"],
                        "total_chars": 0, "offset": 0, "next_offset": None, "text": ""}
            text, off = got["text"], int(args.get("offset") or 0)
            chunk = text[off:off + PAGE_CHUNK]
            nxt = off + PAGE_CHUNK if off + PAGE_CHUNK < len(text) else None
            return {"snapshot_id": got["snapshot_id"], "url": got["url"], "content_hash": got["content_hash"], "unchanged": False,
                    "total_chars": len(text), "offset": off, "next_offset": nxt, "text": chunk}
        if name == "submit_proposal":
            args = dict(args)
            snapshot_id = int(args.pop("snapshot_id"))
            checks = args.pop("checks", None)
            return proposals.submit(conn, state["run_id"], snapshot_id, args, checks)
        if name == "finish_run":
            if state["run_id"] is None:
                raise DeskError("no_run", "call start_run first")
            return proposals.finish_run(conn, state["run_id"], args.get("summary", ""))
        raise DeskError("unknown_tool", f"unknown tool {name}")
    finally:
        conn.close()


def handle(msg: dict) -> dict | None:
    method, mid = msg.get("method"), msg.get("id")
    if method == "initialize":
        ver = (msg.get("params") or {}).get("protocolVersion") or "2025-06-18"
        return {"jsonrpc": "2.0", "id": mid, "result": {"protocolVersion": ver, "capabilities": {"tools": {}}, "serverInfo": SERVER_INFO}}
    if method == "ping":
        return {"jsonrpc": "2.0", "id": mid, "result": {}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": mid, "result": {"tools": TOOLS}}
    if method == "tools/call":
        p = msg.get("params") or {}
        try:
            out, err = call(p.get("name", ""), p.get("arguments") or {}), False
        except DeskError as exc:
            out, err = {"error": exc.code, "message": exc.message, "violations": exc.details}, True
        except (KeyError, TypeError, ValueError) as exc:
            out, err = {"error": "bad_arguments", "message": f"{type(exc).__name__}: {exc}"}, True
        except Exception as exc:  # noqa: BLE001 - report to the agent, keep serving
            traceback.print_exc(file=sys.stderr)
            out, err = {"error": "internal", "message": f"{type(exc).__name__}: {exc}"}, True
        return {"jsonrpc": "2.0", "id": mid, "result": {"content": [{"type": "text", "text": json.dumps(out, ensure_ascii=False)}], "isError": err}}
    if mid is not None:
        return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": f"method not found: {method}"}}
    return None  # notifications


def main() -> None:
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except ValueError:
            continue
        reply = handle(msg)
        if reply is not None:
            sys.stdout.write(json.dumps(reply, ensure_ascii=False) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
