import pytest
from conftest import FAA_URL, NEW_URL, PAGE, base_proposal, make_snapshot, NO_RAW

from desk import duplicates, proposals


def rules(evidence, **over):
    return {(f["claim_id"], f["rule"]) for f in duplicates.find_duplicates(base_proposal(**over), evidence)}


def test_same_excerpt_is_flagged(evidence):
    assert ("C01", "excerpt_equal") in rules(evidence)


def test_excerpt_flag_ignores_whitespace(evidence):
    assert ("C01", "excerpt_equal") in rules(evidence, excerpt="I ordered  a ground stop\nat approximately 7:15 a.m. EST")


def test_same_statement_is_flagged(evidence):
    c01 = next(c for c in evidence.claims if c["id"] == "C01")
    got = rules(evidence, text=c01["text"], excerpt="a different quote from the page")
    assert ("C01", "text_equal") in got


def test_same_source_and_locator_is_flagged(evidence):
    c01 = next(c for c in evidence.claims if c["id"] == "C01")
    got = rules(evidence, excerpt="something else", text="unrelated words", locator=c01["sources"][0]["locator"])
    assert ("C01", "source_locator_equal") in got


def test_locator_on_a_different_url_is_not_flagged(evidence):
    c01 = next(c for c in evidence.claims if c["id"] == "C01")
    src = {**base_proposal()["source"], "url": NEW_URL}
    got = rules(evidence, excerpt="something else", text="unrelated words", locator=c01["sources"][0]["locator"], source=src)
    assert not [r for r in got if r[1] == "source_locator_equal"]


def test_excerpt_overlap_is_flagged(evidence):
    got = rules(evidence, excerpt="I ordered a ground stop at approximately 7:15 a.m. EST on January 11")
    assert ("C01", "excerpt_overlap") in got


def test_short_overlap_is_not_flagged(evidence):
    assert not [r for r in rules(evidence, excerpt="ground stop", text="x", locator="y") if r[1] == "excerpt_overlap"]


def test_a_new_claim_is_not_flagged(evidence):
    got = duplicates.find_duplicates(base_proposal(
        text="The agency published a hearing schedule on 2023-02-20.",
        excerpt="the agency published a new summary on 2023-02-20 describing a hearing schedule",
        locator="paragraph 3", source={**base_proposal()["source"], "url": NEW_URL}), evidence)
    assert got == []


def test_flagged_proposal_is_still_queued_and_shows_matches(conn):
    snap = make_snapshot(conn)
    run = proposals.start_run(conn)["run_id"]
    out = proposals.submit(conn, run, snap, base_proposal(), None, ground_stop_raw=NO_RAW)
    assert out["status"] == "pending"
    p = proposals.get_proposal(conn, out["proposal_id"])
    assert {f["claim_id"] for f in p["duplicate_flags"]} >= {"C01"}
    assert p["checks"]["desk"]["duplicates"] == p["duplicate_flags"]


def test_same_quote_twice_is_skipped_not_rejected(conn):
    snap = make_snapshot(conn)
    run = proposals.start_run(conn)["run_id"]
    proposals.submit(conn, run, snap, base_proposal(), None, ground_stop_raw=NO_RAW)
    with pytest.raises(proposals.DeskError) as e:
        proposals.submit(conn, run, snap, base_proposal(), None, ground_stop_raw=NO_RAW)
    assert e.value.code == "already_proposed"
    assert conn.execute("SELECT COUNT(*) FROM run_log WHERE event='skipped'").fetchone()[0] == 1
    assert conn.execute("SELECT COUNT(*) FROM run_log WHERE event='rejected'").fetchone()[0] == 0
