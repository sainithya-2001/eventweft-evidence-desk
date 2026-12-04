"""Unchanged pages: a page whose SHA-256 equals what the last finished run that tried it read is not mined again.

Run 8 queued 6 new cuts from pages with the same hash as run 7 and the runs before it.
"""
import hashlib
import json
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

import server
from conftest import FAA_URL, NO_RAW, PAGE, base_proposal
from desk import fetcher, proposals
from desk.fetcher import FetchError, Fetched
from test_server_and_settings import SECRET, sign

PAGE_V2 = PAGE + "\nA correction was added to this page on 2023-02-20.\n"
FAKE_PAGES: dict[str, object] = {}  # url -> page text, or a FetchError to raise


def h(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


@pytest.fixture(autouse=True)
def fake_fetch(monkeypatch, conn):
    FAKE_PAGES.clear()
    FAKE_PAGES[FAA_URL] = PAGE

    def fetch(url, watchlist_urls, **_):
        page = FAKE_PAGES[url]
        if isinstance(page, Exception):
            raise page
        return Fetched(url, url, 200, "text/html", page, h(page), False)

    monkeypatch.setattr(fetcher, "fetch", fetch)
    conn.execute("INSERT OR IGNORE INTO watchlist(url,origin,added_at) VALUES(?,?,?)", (FAA_URL, "seed", "2026-01-01T00:00:00+00:00"))


def a_run(conn, submit=True, reread=False):
    """One scout run over the FAA page: start, fetch, try to submit one proposal, finish. Returns (start, fetch, outcome, done)."""
    if reread:
        proposals.request_run(conn, reread_all=True)
    started = proposals.start_run(conn)
    run = started["run_id"]
    try:
        got = proposals.fetch_and_store(conn, run, FAA_URL)
    except proposals.DeskError as exc:
        got = {"failed": exc.code}
    outcome = None
    if submit and "snapshot_id" in got:
        try:
            outcome = proposals.submit(conn, run, got["snapshot_id"], base_proposal(), None, ground_stop_raw=NO_RAW)
        except proposals.DeskError as exc:
            outcome = exc
    return started, got, outcome, proposals.finish_run(conn, run, "")


def first_read(conn):
    """A finished earlier run that read the page and queued its proposal (the proposal's quote then exists)."""
    _, got, outcome, done = a_run(conn)
    assert not got["unchanged"] and outcome["status"] == "pending"
    return done


def test_an_unchanged_page_gives_no_proposals_and_is_counted(conn):
    first = first_read(conn)
    started, got, outcome, done = a_run(conn)
    assert started["reread_all"] is False and started["trigger"] == "cron"  # a scheduled run gets the check
    assert got["unchanged"] is True and got["unchanged_since_run"] == first["id"]
    assert got["text"] == "" and got["note"].startswith(f"page_unchanged:{h(PAGE)[:12]}")
    assert isinstance(outcome, proposals.DeskError) and outcome.code == "page_unchanged"
    assert outcome.details[0]["reason"] == f"page_unchanged:{h(PAGE)[:12]}"
    assert conn.execute("SELECT COUNT(*) FROM proposals WHERE run_id=?", (done["id"],)).fetchone()[0] == 0
    c = done["counters"]
    assert (c["pages_read"], c["pages_unchanged"], c["pages_failed"], c["queued"], c["refused_page_unchanged"]) == (1, 1, 0, 0, 1)
    assert (done["pages_unchanged"], done["refused_page_unchanged"], done["skipped"]) == (1, 1, 1)
    assert done["summary"].startswith("Pages read 1; pages unchanged 1; pages failed 0; queued 0;")
    assert "refused as page unchanged 1" in done["summary"]
    log = conn.execute("SELECT event, code, detail FROM run_log WHERE run_id=? ORDER BY id", (done["id"],)).fetchall()
    assert [(r["event"], r["code"]) for r in log] == [("fetched", "unchanged"), ("skipped", "page_unchanged")]
    assert log[0]["detail"].endswith(f"unchanged since run {first['id']}")
    w = conn.execute("SELECT last_status, last_content_hash FROM watchlist WHERE url=?", (FAA_URL,)).fetchone()
    assert (w["last_status"], w["last_content_hash"]) == ("unchanged", h(PAGE))


def test_the_page_unchanged_refusal_comes_before_every_other_check(conn):
    """Even a proposal that would break a guardrail is refused as page_unchanged: nothing from the page is considered."""
    first_read(conn)
    run = proposals.start_run(conn)["run_id"]
    snap = proposals.fetch_and_store(conn, run, FAA_URL)["snapshot_id"]
    with pytest.raises(proposals.DeskError) as e:
        proposals.submit(conn, run, snap, base_proposal(locator=""), None, ground_stop_raw=NO_RAW)
    assert e.value.code == "page_unchanged"


NEW_SENTENCE = "Separately the agency published a notice on 2023-03-01."


def test_a_changed_hash_allows_drafting(conn):
    first_read(conn)
    FAKE_PAGES[FAA_URL] = PAGE_V2 + "\n" + NEW_SENTENCE + "\n"
    run = proposals.start_run(conn)["run_id"]
    got = proposals.fetch_and_store(conn, run, FAA_URL)
    assert got["unchanged"] is False and NEW_SENTENCE in got["text"]
    out = proposals.submit(conn, run, got["snapshot_id"], base_proposal(
        excerpt=NEW_SENTENCE, text="The FAA page said the agency published a notice on 2023-03-01.", locator="last paragraph",
        valid_time="2023-03-01"), None, ground_stop_raw=NO_RAW)
    assert out["status"] == "pending"
    done = proposals.finish_run(conn, run, "")
    assert done["counters"]["pages_unchanged"] == 0 and done["counters"]["queued"] == 1
    # the queued proposal has its own line in the run log now
    log = conn.execute("SELECT detail FROM run_log WHERE run_id=? AND event='queued'", (run,)).fetchall()
    assert [r["detail"] for r in log] == [f"queued {out['proposal_id']}"]


def test_a_changed_page_still_gets_the_other_refusals(conn):
    """A changed hash only lifts page_unchanged: the same quote as before is still refused as already proposed."""
    first_read(conn)
    FAKE_PAGES[FAA_URL] = PAGE_V2
    _, got, outcome, _ = a_run(conn)
    assert got["unchanged"] is False
    assert isinstance(outcome, proposals.DeskError) and outcome.code == "already_proposed"


def test_queued_lines_name_duplicate_flags(conn):
    _, _, outcome, done = a_run(conn)  # base_proposal is a near match of C01: queued with a flag
    detail = conn.execute("SELECT detail FROM run_log WHERE run_id=? AND event='queued'", (done["id"],)).fetchone()["detail"]
    assert detail == f"queued {outcome['proposal_id']}; flagged as a duplicate of C01"


def test_re_read_all_pages_bypasses_the_check_and_is_recorded(conn):
    first_read(conn)
    started, got, outcome, done = a_run(conn, submit=False, reread=True)
    assert started["trigger"] == "manual" and started["reread_all"] is True
    assert got["unchanged"] is False and got["text"] == PAGE  # full text, no refusal
    assert done["reread_all"] == 1 and done["counters"]["pages_unchanged"] == 0
    assert done["summary"].rstrip().endswith("Re-read all pages: on (unchanged check off for this run).")
    assert proposals.unchanged_in_run(conn, done["id"], FAA_URL) is None
    # the option lasts one run: the next scheduled run checks again
    _, again, _, done2 = a_run(conn, submit=False)
    assert again["unchanged"] is True and done2["reread_all"] == 0


def test_re_read_is_off_by_default():
    assert proposals.request_run.__defaults__ == (False,)


def test_a_page_that_failed_last_time_and_is_fetched_now_counts_as_changed(conn):
    first_read(conn)  # run 1 read PAGE
    FAKE_PAGES[FAA_URL] = FetchError("blocked", "HTTP 403: the site refused the request. Not worked around.", 403)
    _, got, _, _ = a_run(conn)  # run 2 failed on it
    assert got == {"failed": "blocked"}
    FAKE_PAGES[FAA_URL] = PAGE  # the same content as run 1 read
    _, got, outcome, done = a_run(conn, submit=False)
    assert got["unchanged"] is False  # the last finished run that tried it failed, so it counts as changed
    assert done["counters"]["pages_unchanged"] == 0


def test_a_page_no_finished_run_read_counts_as_changed(conn):
    run = proposals.start_run(conn)["run_id"]
    assert proposals.fetch_and_store(conn, run, FAA_URL)["unchanged"] is False
    assert proposals.fetch_and_store(conn, run, FAA_URL)["unchanged"] is False  # the second chunk of the same run


def test_runs_that_did_not_finish_are_not_the_baseline(conn):
    started = proposals.start_run(conn)
    proposals.fetch_and_store(conn, started["run_id"], FAA_URL)
    conn.execute("UPDATE runs SET status='abandoned' WHERE id=?", (started["run_id"],))
    run = proposals.start_run(conn)["run_id"]
    assert proposals.fetch_and_store(conn, run, FAA_URL)["unchanged"] is False


def test_rows_logged_before_the_full_hash_was_kept_still_match(conn):
    """Runs 1 to 8 logged only 'sha256 <12 characters>' in the detail. The first run after the update must still see them."""
    cur = conn.execute("INSERT INTO runs(trigger,status,started_at,finished_at) VALUES('cron','finished','2026-12-04T16:30:00+00:00','2026-12-04T16:31:00+00:00')")
    conn.execute("INSERT INTO run_log(run_id,at,url,event,detail) VALUES(?,?,?,?,?)",
                 (cur.lastrowid, "2026-12-04T16:30:10+00:00", FAA_URL, "fetched", f"{len(PAGE)} characters, sha256 {h(PAGE)[:12]}"))
    run = proposals.start_run(conn)["run_id"]
    got = proposals.fetch_and_store(conn, run, FAA_URL)
    assert got["unchanged"] is True and got["unchanged_since_run"] == cur.lastrowid


def test_run_scout_now_records_the_re_read_option_over_http(desk_data):
    srv = ThreadingHTTPServer(("127.0.0.1", 0), server.make_handler(SECRET, run_scout=lambda: {"job": "fake"}))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"

    def post(path, body):
        raw = json.dumps(body).encode()
        req = urllib.request.Request(base + path, data=raw, method="POST")
        req.add_header("X-KiroCrew-Proxy", sign("POST", path, raw))
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())

    try:
        assert post("/api/run", {"reread_all": "yes"})[0] == 422  # only true or false
        status, body = post("/api/run", {"reread_all": True})
        assert status == 200
        from desk.store import connect
        c = connect()
        try:
            assert c.execute("SELECT reread_all FROM runs WHERE id=?", (body["run_id"],)).fetchone()[0] == 1
            assert proposals.start_run(c)["reread_all"] is True  # the scout's start_run adopts it
            proposals.finish_run(c, body["run_id"], "")
        finally:
            c.close()
        status, body = post("/api/run", {})
        assert status == 200
        c = connect()
        try:
            assert c.execute("SELECT reread_all FROM runs WHERE id=?", (body["run_id"],)).fetchone()[0] == 0  # off by default
        finally:
            c.close()
    finally:
        srv.shutdown()

def test_the_scout_s_fetch_page_reply_says_unchanged_and_carries_no_text(conn, monkeypatch):
    import mcp_server
    monkeypatch.setitem(mcp_server.state, "run_id", None)
    first_read(conn)
    started = mcp_server.call("start_run", {})
    assert started["reread_all"] is False and started["unchanged_pages"].startswith("on:")
    out = mcp_server.call("fetch_page", {"url": FAA_URL})
    assert out["unchanged"] is True and out["text"] == "" and out["next_offset"] is None
    assert out["note"].startswith(f"page_unchanged:{h(PAGE)[:12]}")
    FAKE_PAGES[FAA_URL] = PAGE_V2
    changed = mcp_server.call("fetch_page", {"url": FAA_URL})  # same run, new content: read normally
    assert changed["unchanged"] is False and changed["text"] == PAGE_V2
