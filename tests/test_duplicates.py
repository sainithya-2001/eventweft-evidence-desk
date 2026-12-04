import pytest
from conftest import (C01_EXCERPT, C02_EXCERPT, FAA_URL, NEW_URL, NO_RAW, PAGE, TESTIMONY_LOCATOR, base_proposal,
                      make_snapshot)

from desk import duplicates, proposals


def rules(evidence, **over):
    return {(f["claim_id"], f["rule"]) for f in duplicates.find_duplicates(base_proposal(**over), evidence)}


def test_same_excerpt_is_flagged(evidence):
    assert ("C01", "excerpt_equal") in rules(evidence, excerpt=C01_EXCERPT)


def test_excerpt_flag_ignores_whitespace(evidence):
    assert ("C01", "excerpt_equal") in rules(evidence, excerpt="I ordered  a ground stop\nat approximately 7:15 a.m. EST")


def test_same_statement_is_flagged(evidence):
    c01 = next(c for c in evidence.claims if c["id"] == "C01")
    got = rules(evidence, text=c01["text"], excerpt="a different quote from the page")
    assert ("C01", "text_equal") in got


def test_a_shared_locator_alone_is_not_a_duplicate(evidence):
    # A different quote from the same paragraph of the same source: the locator matches C01 and C02, nothing else does.
    got = rules(evidence, excerpt="something else", text="unrelated words", locator=TESTIMONY_LOCATOR)
    assert got == set()


def test_a_shared_locator_is_reported_alongside_a_real_match(evidence):
    got = rules(evidence, excerpt=C01_EXCERPT, text="unrelated words", locator=TESTIMONY_LOCATOR)
    assert got == {("C01", "excerpt_equal"), ("C01", "source_locator_equal")}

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

# ---- P-0014 / P-0015 (run 6): the start and end quotes of the testimony share one paragraph -----------------------------
# C01 (7:15 a.m. start) and C02 (9:07 a.m. end) in the pinned fixture both cite the testimony page with the same locator.

TESTIMONY_PAGE = (PAGE + "\nIn paragraph 2 of the testimony: I ordered a ground stop at approximately 7:15 a.m. EST, and later "
                  "I lifted the ground stop at 9:07 a.m. EST on January 11, 2023.\n")


def p14(**over):
    return base_proposal(**{"text": "FAA Acting Administrator Billy Nolen told the committee he ordered the ground stop at approximately 7:15 a.m. EST.",
                            "excerpt": C01_EXCERPT, "locator": TESTIMONY_LOCATOR, **over})


def p15(**over):
    return base_proposal(**{"text": "FAA Acting Administrator Billy Nolen told the committee he lifted the ground stop at 9:07 a.m. EST.",
                            "excerpt": C02_EXCERPT, "locator": TESTIMONY_LOCATOR, "valid_time": "2023-01-11T14:07:00Z",
                            "uncertainty_note": "Stated to the minute.", **over})


def test_end_quote_is_not_flagged_against_the_start_claim_for_sharing_a_paragraph(evidence):
    """P-0015 was flagged as a duplicate of C01 only because both quotes sit in paragraph 2."""
    assert {f["claim_id"] for f in duplicates.find_duplicates(p15(), evidence)} == {"C02"}
    assert {f["claim_id"] for f in duplicates.find_duplicates(p14(), evidence)} == {"C01"}


@pytest.mark.parametrize("make, claim", [(p14, "C01"), (p15, "C02")])
def test_exact_quote_from_the_same_source_is_refused_as_already_in_evidence(conn, make, claim):
    snap = make_snapshot(conn, FAA_URL, TESTIMONY_PAGE)
    run = proposals.start_run(conn)["run_id"]
    with pytest.raises(proposals.DeskError) as e:
        proposals.submit(conn, run, snap, make(), None, ground_stop_raw=NO_RAW)
    assert e.value.code == "already_in_evidence"
    assert e.value.details[0]["reason"] == f"already_in_evidence:{claim}"
    assert "excerpt_equal" in e.value.details[0]["rules"]
    assert conn.execute("SELECT COUNT(*) FROM proposals").fetchone()[0] == 0
    logged = conn.execute("SELECT event, code, detail FROM run_log WHERE run_id=?", (run,)).fetchall()
    assert [(r["event"], r["code"]) for r in logged] == [("skipped", "already_in_evidence")]
    assert logged[0]["detail"].startswith(f"already_in_evidence:{claim}")


def test_same_statement_from_the_same_source_is_refused_as_already_in_evidence(evidence, conn):
    c01 = next(c for c in evidence.claims if c["id"] == "C01")
    snap = make_snapshot(conn)
    run = proposals.start_run(conn)["run_id"]
    with pytest.raises(proposals.DeskError) as e:  # base excerpt is a near match; the statement is C01's word for word
        proposals.submit(conn, run, snap, base_proposal(text=c01["text"]), None, ground_stop_raw=NO_RAW)
    assert e.value.details[0]["reason"] == "already_in_evidence:C01" and e.value.details[0]["rules"] == ["text_equal"]


def test_same_quote_from_a_different_source_is_flagged_and_queued(conn):
    other = make_snapshot(conn, NEW_URL, TESTIMONY_PAGE)
    run = proposals.start_run(conn)["run_id"]
    src = {**base_proposal()["source"], "url": NEW_URL, "source_type": "secondary"}
    out = proposals.submit(conn, run, other, p15(source=src), None, ground_stop_raw=NO_RAW)
    assert out["status"] == "pending"
    assert {(f["claim_id"], f["rule"]) for f in out["duplicate_flags"]} == {("C02", "excerpt_equal")}


def test_near_match_from_the_same_source_stays_queued_with_its_flag(conn):
    snap = make_snapshot(conn, FAA_URL, TESTIMONY_PAGE)
    run = proposals.start_run(conn)["run_id"]
    out = proposals.submit(conn, run, snap, p14(excerpt="I ordered a ground stop at approximately 7:15 a.m. EST, and later"),
                           None, ground_stop_raw=NO_RAW)
    assert out["status"] == "pending"
    assert {(f["claim_id"], f["rule"]) for f in out["duplicate_flags"]} == {("C01", "excerpt_overlap"), ("C01", "source_locator_equal")}
