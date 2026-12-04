"""Operations on the watch list, runs, snapshots and proposals. The only place statuses change."""
from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta, timezone

from . import duplicates, eventweft_client, evidence_ref, fetcher, guardrails
from .fetcher import FetchError
from .store import connect, dumps, loads, now_iso, parse_pid, pid
from .textnorm import normalize

RUN_STALE_AFTER = timedelta(minutes=45)
REQUEST_STALE_AFTER = timedelta(minutes=5)
EDITABLE = ("text", "excerpt", "locator", "valid_time", "uncertainty_note", "confidence", "rationale", "entity_ids")
SCOUT_ASSESSMENTS = ("agree", "contradict", "add", "none")


class DeskError(Exception):
    def __init__(self, code: str, message: str, details: list[dict] | None = None):
        super().__init__(message)
        self.code, self.message, self.details = code, message, details or []


# ---- watch list -------------------------------------------------------------------------------

def seed_watchlist(conn: sqlite3.Connection) -> int:
    """Requirement 1.1: when the watch list is empty, fill it from the Evidence file's source URLs."""
    if conn.execute("SELECT COUNT(*) FROM watchlist").fetchone()[0]:
        return 0
    ev = evidence_ref.load()
    n = 0
    for s in ev.sources.values():
        url = s.get("url")
        if url and not conn.execute("SELECT 1 FROM watchlist WHERE url=?", (url,)).fetchone():
            conn.execute(
                "INSERT INTO watchlist(url,source_id,title,publisher,source_type,origin,added_at) VALUES(?,?,?,?,?,'seed',?)",
                (url, s["id"], s.get("title"), s.get("publisher"), s.get("source_type"), now_iso()))
            n += 1
    return n


def add_url(conn: sqlite3.Connection, url: str) -> dict:
    url = (url or "").strip()
    try:
        fetcher.validate_url(url)
    except FetchError as exc:
        raise DeskError(exc.code, exc.message) from None
    if conn.execute("SELECT 1 FROM watchlist WHERE url=?", (url,)).fetchone():
        raise DeskError("already_watched", "this URL is already on the watch list")
    conn.execute("INSERT INTO watchlist(url,origin,added_at) VALUES(?, 'user', ?)", (url, now_iso()))
    return {"url": url}


def remove_url(conn: sqlite3.Connection, url: str) -> None:
    conn.execute("DELETE FROM watchlist WHERE url=?", (url,))  # proposals and snapshots stay


def watchlist(conn: sqlite3.Connection) -> list[dict]:
    return [dict(r) for r in conn.execute("SELECT * FROM watchlist ORDER BY origin, added_at, url")]


def watchlist_urls(conn: sqlite3.Connection) -> list[str]:
    return [r["url"] for r in conn.execute("SELECT url FROM watchlist")]


# ---- runs ------------------------------------------------------------------------------------

def _age(ts: str | None) -> timedelta:
    if not ts:
        return timedelta(days=999)
    return datetime.now(timezone.utc) - datetime.fromisoformat(ts)


def active_run(conn: sqlite3.Connection) -> dict | None:
    """The run that is requested or in progress, ignoring ones that went stale."""
    for r in conn.execute("SELECT * FROM runs WHERE status IN ('requested','running') ORDER BY id DESC"):
        if r["status"] == "running" and _age(r["started_at"]) < RUN_STALE_AFTER:
            return dict(r)
        if r["status"] == "requested" and _age(r["requested_at"]) < REQUEST_STALE_AFTER:
            return dict(r)
        conn.execute("UPDATE runs SET status='abandoned', finished_at=? WHERE id=?", (now_iso(), r["id"]))
    return None


def request_run(conn: sqlite3.Connection) -> int:
    """UI 'Run scout now'. Refuses a second run while one is requested or in progress (Requirement 2.3)."""
    conn.execute("BEGIN IMMEDIATE")
    try:
        if active_run(conn):
            raise DeskError("run_in_progress", "a scout run is already in progress")
        cur = conn.execute("INSERT INTO runs(trigger,status,requested_at) VALUES('manual','requested',?)", (now_iso(),))
        conn.execute("COMMIT")
        return cur.lastrowid
    except BaseException:
        conn.execute("ROLLBACK")
        raise


def cancel_requested_run(conn: sqlite3.Connection, run_id: int, error: str = "") -> None:
    """The scout could not be started. Keep the reason in the run's summary and log so the UI can show it."""
    reason = (error or "").strip() or "unknown error"
    cur = conn.execute("UPDATE runs SET status='abandoned', finished_at=?, summary=? WHERE id=? AND status='requested'",
                       (now_iso(), f"could not start the scout: {reason}"[:2000], run_id))
    if cur.rowcount:
        log(conn, run_id, "start_failed", "gateway_error", reason)

def start_run(conn: sqlite3.Connection) -> dict:
    """Scout calls this first. It adopts a run the UI requested, or starts a scheduled one."""
    conn.execute("BEGIN IMMEDIATE")
    try:
        act = active_run(conn)
        if act and act["status"] == "running":
            raise DeskError("run_in_progress", f"run {act['id']} is already in progress; do not start another")
        if act:  # requested from the UI
            conn.execute("UPDATE runs SET status='running', started_at=? WHERE id=?", (now_iso(), act["id"]))
            run_id, trigger = act["id"], "manual"
        else:
            cur = conn.execute("INSERT INTO runs(trigger,status,started_at) VALUES('cron','running',?)", (now_iso(),))
            run_id, trigger = cur.lastrowid, "cron"
        conn.execute("COMMIT")
    except BaseException:
        conn.execute("ROLLBACK")
        raise
    return {"run_id": run_id, "trigger": trigger}


def log(conn, run_id, event, code=None, detail=None, url=None, http_status=None) -> None:
    conn.execute("INSERT INTO run_log(run_id,at,url,event,code,detail,http_status) VALUES(?,?,?,?,?,?,?)",
                 (run_id, now_iso(), url, event, code, detail, http_status))


def run_counters(conn: sqlite3.Connection, run_id: int) -> dict:
    """The run's counts, from the Desk's own records (run_log and proposals), never from the agent.

    Pages are counted once per URL: fetch_page re-fetches for each chunk, and a URL that failed and then
    fetched counts as read. Refusals are counted per refused submission.
    """
    rows = conn.execute("SELECT url, event, code, http_status FROM run_log WHERE run_id=? ORDER BY id", (run_id,)).fetchall()
    read = list(dict.fromkeys(r["url"] for r in rows if r["event"] == "fetched"))
    failed: dict[str, dict] = {}
    for r in rows:
        if r["event"] == "fetch_failed" and r["url"] not in read:
            failed[r["url"]] = {"url": r["url"], "code": r["code"], "http_status": r["http_status"]}  # last failure wins
    refused = lambda code: sum(1 for r in rows if r["event"] == "skipped" and r["code"] == code)  # noqa: E731
    return {
        "pages_read": len(read),
        "pages_failed": len(failed),
        "pages_failed_detail": list(failed.values()),
        "queued": conn.execute("SELECT COUNT(*) FROM proposals WHERE run_id=?", (run_id,)).fetchone()[0],
        "refused_already_proposed": refused("already_proposed"),
        "refused_already_in_evidence": refused("already_in_evidence"),
        "rejected_by_guardrails": sum(1 for r in rows if r["event"] == "rejected"),
    }


def _failure_label(f: dict) -> str:
    return f"HTTP {f['http_status']}" if f.get("http_status") else str(f.get("code") or "failed")


def counters_sentence(c: dict) -> str:
    """The counts as one sentence. The stored summary starts with this, so the counts in it are the Desk's."""
    failed = ""
    if c["pages_failed_detail"]:
        by_label: dict[str, int] = {}
        for f in c["pages_failed_detail"]:
            by_label[_failure_label(f)] = by_label.get(_failure_label(f), 0) + 1
        failed = " (" + ", ".join(f"{label} x{n}" for label, n in by_label.items()) + ")"
    return (f"Pages read {c['pages_read']}; pages failed {c['pages_failed']}{failed}; queued {c['queued']}; "
            f"refused as already proposed {c['refused_already_proposed']}; "
            f"refused as already in evidence {c['refused_already_in_evidence']}; "
            f"rejected by guardrails {c['rejected_by_guardrails']}.")


def finish_run(conn: sqlite3.Connection, run_id: int, summary: str = "") -> dict:
    row = conn.execute("SELECT * FROM runs WHERE id=?", (run_id,)).fetchone()
    if not row:
        raise DeskError("unknown_run", f"no run {run_id}")
    c = run_counters(conn, run_id)
    note = (summary or "").strip()
    full = counters_sentence(c) + (f" Scout's note: {note}" if note else "")
    skipped = c["refused_already_proposed"] + c["refused_already_in_evidence"]
    conn.execute(
        "UPDATE runs SET status='finished', finished_at=?, summary=?, urls_checked=?, urls_failed=?, queued=?, rejected=?, skipped=?, "
        "pages_read=?, pages_failed=?, pages_failed_detail=?, refused_already_proposed=?, refused_already_in_evidence=? WHERE id=?",
        (now_iso(), full[:2000], c["pages_read"] + c["pages_failed"], c["pages_failed"], c["queued"], c["rejected_by_guardrails"],
         skipped, c["pages_read"], c["pages_failed"], dumps(c["pages_failed_detail"]), c["refused_already_proposed"],
         c["refused_already_in_evidence"], run_id))
    out = _run_row(conn.execute("SELECT * FROM runs WHERE id=?", (run_id,)).fetchone())
    return {**out, "counters": c,
            "report_these_counts": "Quote the counters above and this run's summary as given. Do not count for yourself."}


def _run_row(r: sqlite3.Row) -> dict:
    d = dict(r)
    d["pages_failed_detail"] = loads(d.get("pages_failed_detail"))
    return d


# ---- fetching --------------------------------------------------------------------------------

def fetch_and_store(conn: sqlite3.Connection, run_id: int | None, url: str, **fetch_kwargs) -> dict:
    """Fetch a watch-list URL, store the Snapshot, update the watch list entry, return the page text."""
    try:
        got = fetcher.fetch(url, watchlist_urls(conn), **fetch_kwargs)
    except FetchError as exc:
        if exc.code != "not_on_watch_list":
            conn.execute("UPDATE watchlist SET last_checked_at=?, last_status=?, last_error=? WHERE url=?",
                         (now_iso(), exc.code, exc.message, url))
            log(conn, run_id, "fetch_failed", exc.code, exc.message, url, getattr(exc, "http_status", None))
        raise DeskError(exc.code, exc.message) from None
    cur = conn.execute(
        "INSERT INTO snapshots(url,fetched_at,final_url,http_status,content_type,content_hash,text,truncated) VALUES(?,?,?,?,?,?,?,?)",
        (url, now_iso(), got.final_url, got.http_status, got.content_type, got.content_hash, got.text, int(got.truncated)))
    snap_id = cur.lastrowid
    conn.execute("UPDATE watchlist SET last_checked_at=?, last_status='fetched', last_error=NULL, last_snapshot_id=? WHERE url=?",
                 (now_iso(), snap_id, url))
    log(conn, run_id, "fetched", None, f"{len(got.text)} characters, sha256 {got.content_hash[:12]}", url)
    return {"snapshot_id": snap_id, "url": url, "final_url": got.final_url, "content_hash": got.content_hash, "text": got.text}


# ---- proposals -------------------------------------------------------------------------------

def _row_to_proposal(row: sqlite3.Row) -> dict:
    d = dict(row)
    d["id"] = pid(d.pop("num"))
    for k in ("entity_ids", "source", "checks", "duplicate_flags"):
        d[k] = loads(d[k])
    return d


def _snapshot(conn, snapshot_id: int) -> sqlite3.Row:
    row = conn.execute("SELECT * FROM snapshots WHERE id=?", (snapshot_id,)).fetchone()
    if not row:
        raise DeskError("unknown_snapshot", f"no snapshot {snapshot_id}; call fetch_page first")
    return row


def _already_proposed(conn: sqlite3.Connection, key: str, url: str) -> dict | None:
    """An earlier proposal for this URL whose quote equals this one or overlaps it (excerpt_overlap's test).

    Every status counts (pending, approved, rejected, exported): a rejected quote must not come back in a later run as a
    slightly longer or shorter cut of the same sentence. An exact match wins over an overlap; then the oldest.
    """
    hits = []
    for r in conn.execute("SELECT num, status, excerpt, source FROM proposals ORDER BY num"):
        if loads(r["source"]).get("url") != url:
            continue
        other = normalize(r["excerpt"])
        match = "excerpt_equal" if other == key else "excerpt_overlap" if duplicates.excerpts_overlap(key, other) else None
        if match:
            hits.append({"proposal_id": pid(r["num"]), "status": r["status"], "match": match})
    hits.sort(key=lambda h: h["match"] != "excerpt_equal")  # stable: exact first, each group oldest first
    return hits[0] if hits else None


def _duplicate_check(proposal: dict) -> tuple[list[dict], str | None]:
    try:
        return duplicates.find_duplicates(proposal, evidence_ref.load()), None
    except evidence_ref.EvidenceUnavailable as exc:
        return [], str(exc)


def _clean_scout_checks(raw: dict | None) -> dict:
    raw = raw if isinstance(raw, dict) else {}
    gs = raw.get("ground_stop") if isinstance(raw.get("ground_stop"), dict) else {}
    assessment = gs.get("assessment") if gs.get("assessment") in SCOUT_ASSESSMENTS else "none"
    return {
        "tools_called": [str(t) for t in raw.get("tools_called", [])][:20] if isinstance(raw.get("tools_called"), list) else [],
        "eventweft_status": "ok" if raw.get("eventweft_status") == "ok" else "unavailable",
        "duplicate_candidates": [str(c) for c in raw.get("duplicate_candidates", [])][:20] if isinstance(raw.get("duplicate_candidates"), list) else [],
        "ground_stop": {
            "assessment": assessment,
            "boundary": gs.get("boundary") if gs.get("boundary") in ("start", "end") else None,
            "candidate": str(gs.get("candidate") or "")[:300],
            "reason": str(gs.get("reason") or "")[:1000],
        },
    }


def submit(conn: sqlite3.Connection, run_id: int | None, snapshot_id: int, proposal: dict, scout_checks: dict | None,
           ground_stop_raw=eventweft_client.ground_stop_raw) -> dict:
    snap = _snapshot(conn, snapshot_id)
    url = snap["url"]
    violations = guardrails.check_proposal(proposal, snap["text"], url)
    if violations:
        detail = "; ".join(f"{v.code}: {v.message}" for v in violations)
        log(conn, run_id, "rejected", violations[0].code, detail + f" | quote: {str(proposal.get('excerpt', ''))[:120]}", url)
        raise DeskError("guardrail", "proposal rejected by the guardrails", [v.as_dict() for v in violations])
    key = normalize(proposal["excerpt"])
    earlier = _already_proposed(conn, key, url)
    if earlier:
        reason = f"already_proposed:{earlier['proposal_id']} ({earlier['status']})"
        how = "same quote" if earlier["match"] == "excerpt_equal" else "one quote contains the other"
        log(conn, run_id, "skipped", "already_proposed", f"{reason}; {how}", url)
        raise DeskError("already_proposed", f"{reason}: this quote for this URL is already proposed ({how})",
                        [{"reason": reason, **earlier}])
    try:
        hit = duplicates.already_in_evidence(proposal, evidence_ref.load())
    except evidence_ref.EvidenceUnavailable:
        hit = None  # cannot tell; _duplicate_check below records why, and the reviewer sees it
    if hit:
        reason = f"already_in_evidence:{hit['claim_id']}"
        log(conn, run_id, "skipped", "already_in_evidence", f"{reason} ({', '.join(hit['rules'])}, same source)", url)
        raise DeskError("already_in_evidence", f"{reason}: claim {hit['claim_id']} already says this from the same source",
                        [{"reason": reason, "claim_id": hit["claim_id"], "rules": hit["rules"]}])
    flags, dup_error = _duplicate_check(proposal)
    raw = ground_stop_raw() if proposal.get("valid_time") else {"skipped": "no valid_time on this proposal"}
    checks = {
        "scout": _clean_scout_checks(scout_checks),
        "desk": {"duplicates": flags, "duplicate_check_error": dup_error, "raw": raw, "raw_fetched_at": now_iso()},
        "snapshot": {"id": snap["id"], "fetched_at": snap["fetched_at"], "content_hash": snap["content_hash"]},
    }
    src = {k: proposal["source"].get(k) for k in ("publisher", "title", "url", "published_on", "source_type")}
    src["published_on"] = src["published_on"] or None
    ev_id = None
    try:
        ev = evidence_ref.load()
        ev_id = ev.source_id_for_url(url)
        entity = proposal.get("entity_ids") or [f"incident:{ev.incident_id}"]
    except evidence_ref.EvidenceUnavailable:
        entity = proposal.get("entity_ids") or []
    src["existing_source_id"] = ev_id
    conn.execute("BEGIN IMMEDIATE")
    try:
        cur = conn.execute(
            "INSERT INTO proposals(run_id,snapshot_id,status,text,excerpt,locator,classification,confidence,valid_time,uncertainty_note,rationale,"
            "entity_ids,source,checks,duplicate_flags,created_at) VALUES(?,?,'pending',?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (run_id, snapshot_id, proposal["text"].strip(), proposal["excerpt"].strip(), proposal["locator"].strip(), "reported",
             proposal["confidence"], proposal.get("valid_time") or None, proposal.get("uncertainty_note") or None,
             proposal.get("rationale") or None, dumps(entity), dumps(src), dumps(checks), dumps(flags), now_iso()))
        new_id = pid(cur.lastrowid)
        _event(conn, new_id, "created", {"run_id": run_id, "snapshot_id": snapshot_id, "content_hash": snap["content_hash"],
                                          "duplicates": flags, "scout_tools": checks["scout"]["tools_called"]})
        conn.execute("COMMIT")
    except BaseException:
        conn.execute("ROLLBACK")
        raise
    return {"proposal_id": new_id, "status": "pending", "duplicate_flags": flags,
            "note": "queued for human review" + ("; flagged as a duplicate, not dropped" if flags else "")}


def _event(conn, proposal_id: str, kind: str, detail: dict) -> None:
    conn.execute("INSERT INTO proposal_events(proposal_id,at,kind,detail) VALUES(?,?,?,?)", (proposal_id, now_iso(), kind, dumps(detail)))


def list_proposals(conn: sqlite3.Connection, status: str | None = None) -> list[dict]:
    q = "SELECT * FROM proposals" + (" WHERE status=?" if status else "") + " ORDER BY num DESC"
    return [_row_to_proposal(r) for r in conn.execute(q, (status,) if status else ())]


def get_proposal(conn: sqlite3.Connection, proposal_id: str) -> dict:
    try:
        num = parse_pid(proposal_id)
    except KeyError:
        raise DeskError("unknown_proposal", f"no proposal {proposal_id!r}") from None
    row = conn.execute("SELECT * FROM proposals WHERE num=?", (num,)).fetchone()
    if not row:
        raise DeskError("unknown_proposal", f"no proposal {proposal_id!r}")
    p = _row_to_proposal(row)
    p["events"] = [{**dict(e), "detail": loads(e["detail"])} for e in
                   conn.execute("SELECT * FROM proposal_events WHERE proposal_id=? ORDER BY id", (p["id"],))]
    snap = conn.execute("SELECT id,url,fetched_at,content_hash,final_url FROM snapshots WHERE id=?", (p["snapshot_id"],)).fetchone()
    p["snapshot"] = dict(snap) if snap else None
    return p


def _revalidate(conn, p: dict) -> list[guardrails.Violation]:
    snap = _snapshot(conn, p["snapshot_id"])
    return guardrails.check_proposal({**p, "source": p["source"]}, snap["text"], snap["url"])


def edit(conn: sqlite3.Connection, proposal_id: str, changes: dict) -> dict:
    p = get_proposal(conn, proposal_id)
    if p["status"] != "pending":
        raise DeskError("not_pending", f"{proposal_id} is {p['status']} and cannot be edited")
    unknown = [k for k in changes if k not in EDITABLE]
    if unknown:
        raise DeskError("bad_field", f"cannot edit: {', '.join(unknown)}")
    new = {**p, **{k: v for k, v in changes.items()}}
    if "entity_ids" in changes and not (isinstance(changes["entity_ids"], list) and all(isinstance(x, str) for x in changes["entity_ids"])):
        raise DeskError("bad_field", "entity_ids must be a list of strings")
    viol = _revalidate(conn, new)
    if viol:
        raise DeskError("guardrail", "edit refused by the guardrails; previous values kept", [v.as_dict() for v in viol])
    flags, dup_error = _duplicate_check(new)
    before = {k: p[k] for k in changes}
    checks = p["checks"]
    checks["desk"]["duplicates"], checks["desk"]["duplicate_check_error"] = flags, dup_error
    conn.execute("BEGIN IMMEDIATE")
    try:
        conn.execute(
            "UPDATE proposals SET text=?,excerpt=?,locator=?,valid_time=?,uncertainty_note=?,confidence=?,rationale=?,entity_ids=?,"
            "checks=?,duplicate_flags=? WHERE num=?",
            (new["text"].strip(), new["excerpt"].strip(), new["locator"].strip(), new.get("valid_time") or None,
             new.get("uncertainty_note") or None, new["confidence"], new.get("rationale") or None, dumps(new["entity_ids"]),
             dumps(checks), dumps(flags), parse_pid(proposal_id)))
        _event(conn, proposal_id, "edited", {"before": before, "after": {k: new[k] for k in changes}})
        conn.execute("COMMIT")
    except BaseException:
        conn.execute("ROLLBACK")
        raise
    return get_proposal(conn, proposal_id)


def approve(conn: sqlite3.Connection, proposal_id: str, reviewer: str = "reviewer") -> dict:
    """Only a user request reaches this. The Scout's MCP server has no tool that does."""
    p = get_proposal(conn, proposal_id)
    if p["status"] != "pending":
        raise DeskError("not_pending", f"{proposal_id} is {p['status']}")
    viol = _revalidate(conn, p)
    if viol:
        raise DeskError("guardrail", "the proposal no longer passes the guardrails", [v.as_dict() for v in viol])
    return _decide(conn, p, "approved", None, reviewer)


def reject(conn: sqlite3.Connection, proposal_id: str, reason: str, reviewer: str = "reviewer") -> dict:
    if not isinstance(reason, str) or not reason.strip():
        raise DeskError("reason_required", "a reason is required to reject a proposal")
    p = get_proposal(conn, proposal_id)
    if p["status"] != "pending":
        raise DeskError("not_pending", f"{proposal_id} is {p['status']}")
    return _decide(conn, p, "rejected", reason.strip(), reviewer)


def _decide(conn, p: dict, decision: str, reason: str | None, reviewer: str) -> dict:
    conn.execute("BEGIN IMMEDIATE")
    try:
        conn.execute("UPDATE proposals SET status=?, decision=?, decision_reason=?, decided_at=? WHERE num=? AND status='pending'",
                     (decision, decision, reason, now_iso(), parse_pid(p["id"])))
        _event(conn, p["id"], decision, {"reason": reason, "reviewer": reviewer})
        conn.execute("COMMIT")
    except BaseException:
        conn.execute("ROLLBACK")
        raise
    return get_proposal(conn, p["id"])


def run_log(conn: sqlite3.Connection, run_id: int) -> list[dict]:
    return [dict(r) for r in conn.execute("SELECT * FROM run_log WHERE run_id=? ORDER BY id", (run_id,))]


def state(conn: sqlite3.Connection) -> dict:
    from . import settings
    counts = {r["status"]: r["n"] for r in conn.execute("SELECT status, COUNT(*) n FROM proposals GROUP BY status")}
    act = active_run(conn)
    return {
        "settings": settings.load_settings(),
        "watchlist": watchlist(conn),
        "runs": [_run_row(r) for r in conn.execute("SELECT * FROM runs ORDER BY id DESC LIMIT 15")],
        "counts": counts,
        "run_active": act,
        "exports": [{**dict(r), "files": loads(r["files"]), "claim_map": loads(r["claim_map"]), "validation": loads(r["validation"])}
                    for r in conn.execute("SELECT * FROM exports ORDER BY id DESC LIMIT 10")],
    }
