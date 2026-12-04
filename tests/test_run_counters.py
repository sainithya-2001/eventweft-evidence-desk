"""Per-run counters are the Desk's own, computed from its records; the agent's summary cannot change them."""
import sqlite3

import pytest

from conftest import C02_EXCERPT, FAA_URL, NEW_URL, NO_RAW, PAGE, TESTIMONY_LOCATOR, base_proposal
from desk import fetcher, proposals, store
from desk.fetcher import FetchError, Fetched
from desk.store import connect

BLOCKED_A = "https://m.investing.com/news/x"
BLOCKED_B = "https://newsinfo.inquirer.net/?p=1"
SLOW = "https://slow.example/page"
FLAKY = "https://flaky.example/page"
PAGE_WITH_END_QUOTE = PAGE + "\nI lifted the ground stop at 9:07 a.m. EST on January 11, 2023.\n"


@pytest.fixture
def fake_fetch(monkeypatch):
    calls = {FLAKY: 0}

    def fetch(url, watchlist_urls, **_):
        if url in (BLOCKED_A, BLOCKED_B):
            raise FetchError("blocked", "HTTP 403: the site refused the request. Not worked around.", 403)
        if url == SLOW:
            raise FetchError("timeout", "gave up after 30 seconds")
        if url == FLAKY:
            calls[FLAKY] += 1
            if calls[FLAKY] == 1:
                raise FetchError("http_error", "HTTP 503", 503)
        text = PAGE_WITH_END_QUOTE if url == FAA_URL else PAGE
        return Fetched(url, url, 200, "text/html", text, f"hash-{url}", False)

    monkeypatch.setattr(fetcher, "fetch", fetch)


def run6_like(conn):
    """Shaped like run 6: two 403s, a page read in two chunks, both kinds of refusal, and a scout that miscounts."""
    for url in (FAA_URL, NEW_URL, BLOCKED_A, BLOCKED_B, SLOW, FLAKY):
        conn.execute("INSERT OR IGNORE INTO watchlist(url,origin,added_at) VALUES(?,?,?)", (url, "user", "2026-01-01T00:00:00+00:00"))
    run = proposals.start_run(conn)["run_id"]
    faa = proposals.fetch_and_store(conn, run, FAA_URL)["snapshot_id"]
    proposals.fetch_and_store(conn, run, FAA_URL)  # the second chunk re-fetches; still one page read
    new = proposals.fetch_and_store(conn, run, NEW_URL)["snapshot_id"]
    for url in (BLOCKED_A, BLOCKED_B, SLOW, FLAKY):
        with pytest.raises(proposals.DeskError):
            proposals.fetch_and_store(conn, run, url)
    proposals.fetch_and_store(conn, run, FLAKY)  # failed once, then read: counts as read, not failed

    proposals.submit(conn, run, faa, base_proposal(), None, ground_stop_raw=NO_RAW)  # queued (near match)
    src_new = {**base_proposal()["source"], "url": NEW_URL, "source_type": "secondary"}
    proposals.submit(conn, run, new, base_proposal(source=src_new), None, ground_stop_raw=NO_RAW)  # queued
    for _ in range(2):  # the same quote again: refused as already proposed, twice
        with pytest.raises(proposals.DeskError, match="already proposed"):
            proposals.submit(conn, run, faa, base_proposal(), None, ground_stop_raw=NO_RAW)
    with pytest.raises(proposals.DeskError) as e:  # P-0015: C02's quote from C02's source
        proposals.submit(conn, run, faa, base_proposal(excerpt=C02_EXCERPT, locator=TESTIMONY_LOCATOR, valid_time=None,
                                                       text="Nolen said he lifted the ground stop at 9:07 a.m. EST."),
                         None, ground_stop_raw=NO_RAW)
    assert e.value.code == "already_in_evidence"
    with pytest.raises(proposals.DeskError):  # a guardrail rejection (no locator) is counted apart from refusals
        proposals.submit(conn, run, faa, base_proposal(locator="", excerpt="NOTAM Service Interruption and Response"), None,
                         ground_stop_raw=NO_RAW)
    return run, proposals.finish_run(conn, run, "Read 9 pages and refused 6.")  # wrong on purpose


EXPECTED = {"pages_read": 3, "pages_failed": 3, "queued": 2, "refused_already_proposed": 2, "refused_already_in_evidence": 1,
            "rejected_by_guardrails": 1}


def test_finish_run_counts_from_the_desk_records(conn, fake_fetch):
    _, done = run6_like(conn)
    c = done["counters"]
    assert {k: c[k] for k in EXPECTED} == EXPECTED
    assert sorted((f["url"], f["code"], f["http_status"]) for f in c["pages_failed_detail"]) == [
        (BLOCKED_A, "blocked", 403), (BLOCKED_B, "blocked", 403), (SLOW, "timeout", None)]


def test_counters_are_stored_on_the_run_and_shown_in_state(conn, fake_fetch):
    run, _ = run6_like(conn)
    row = next(r for r in proposals.state(conn)["runs"] if r["id"] == run)
    for k in ("pages_read", "pages_failed", "queued", "refused_already_proposed", "refused_already_in_evidence"):
        assert row[k] == EXPECTED[k], k
    assert {f["http_status"] for f in row["pages_failed_detail"]} == {403, None}
    assert row["rejected"] == 1  # guardrail rejections stay in their own column, never mixed with refusals
    assert row["skipped"] == 3  # the older column now holds refusals only, never failed pages


def test_summary_quotes_the_desk_counts_not_the_scout_count(conn, fake_fetch):
    _, done = run6_like(conn)
    s = done["summary"]
    assert s.startswith("Pages read 3; pages unchanged 0; pages failed 3 (HTTP 403 x2, timeout x1); queued 2; "
                        "refused as already proposed 2; refused as already in evidence 1; refused as page unchanged 0; "
                        "rejected by guardrails 1.")
    assert s.endswith("Scout's note: Read 9 pages and refused 6.")  # kept, labelled as the scout's, after the Desk's counts


def test_fetch_failures_record_the_http_status_in_the_run_log(conn, fake_fetch):
    run, _ = run6_like(conn)
    rows = conn.execute("SELECT url, http_status FROM run_log WHERE run_id=? AND event='fetch_failed'", (run,)).fetchall()
    assert {(r["url"], r["http_status"]) for r in rows} == {(BLOCKED_A, 403), (BLOCKED_B, 403), (SLOW, None), (FLAKY, 503)}


def test_an_older_database_gains_the_counter_columns_and_keeps_its_runs(desk_data):
    from desk import settings
    old = sqlite3.connect(settings.data_dir() / "desk.db")
    old.executescript(
        "CREATE TABLE runs(id INTEGER PRIMARY KEY AUTOINCREMENT, trigger TEXT NOT NULL, status TEXT NOT NULL, requested_at TEXT, "
        "started_at TEXT, finished_at TEXT, summary TEXT, urls_checked INTEGER NOT NULL DEFAULT 0, urls_failed INTEGER NOT NULL DEFAULT 0, "
        "queued INTEGER NOT NULL DEFAULT 0, rejected INTEGER NOT NULL DEFAULT 0, skipped INTEGER NOT NULL DEFAULT 0);"
        "CREATE TABLE run_log(id INTEGER PRIMARY KEY AUTOINCREMENT, run_id INTEGER, at TEXT NOT NULL, url TEXT, event TEXT NOT NULL, code TEXT, detail TEXT);"
        "INSERT INTO runs(trigger,status,summary,urls_checked,skipped) VALUES('cron','finished','run 6 as it was',7,7);")
    old.close()
    conn = connect()
    try:
        cols = {r["name"] for r in conn.execute("PRAGMA table_info(runs)")}
        assert {name for name, _ in store.ADDED_COLUMNS["runs"]} <= cols
        assert "http_status" in {r["name"] for r in conn.execute("PRAGMA table_info(run_log)")}
        row = proposals.state(conn)["runs"][0]
        assert row["summary"] == "run 6 as it was" and row["skipped"] == 7
        assert row["pages_read"] is None and row["pages_failed_detail"] is None  # not recorded, which is not zero
    finally:
        conn.close()
    connect().close()  # a second open finds the columns already there
