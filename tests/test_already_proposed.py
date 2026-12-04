"""The already-proposed refusal: the same URL, a quote equal to an earlier one or overlapping it, whatever that proposal's status.

Run 7 queued P-0016, whose excerpt is the first 63 characters of P-0001's (run 4, rejected). The exact-match check missed it.
"""
import pytest

from conftest import C01_EXCERPT, NO_RAW, PAGE, base_proposal, make_snapshot
from desk import exporter, proposals

AOPA_URL = "https://aopa.org/news-and-media/all-news/2023/january/11/notam-outage-halted-air-traffic"
AOPA_SOURCE = {"publisher": "AOPA (Jim Moore)", "title": "Notam outage halted air traffic", "url": AOPA_URL,
               "published_on": "2023-01-11", "source_type": "secondary"}
# The real excerpts and statements, as stored in the Desk.
P0001_EXCERPT = "A national ground stop was lifted just after 9 a.m. Eastern time, about 8 hours after the incident began."
P0016_EXCERPT = "A national ground stop was lifted just after 9 a.m. Eastern time"
AOPA_PAGE = "Notam outage halted air traffic\n" + P0001_EXCERPT + "\n" + PAGE


def p0001():
    return base_proposal(
        text="AOPA reported that a national ground stop was lifted just after 9 a.m. Eastern time on 2023-01-11, about 8 hours after the incident began.",
        excerpt=P0001_EXCERPT, locator="paragraph 1 (standfirst under the headline)", source=AOPA_SOURCE, confidence="medium",
        valid_time="2023-01-11T14:00:00Z",
        uncertainty_note="'Just after 9 a.m.' is approximate. 14:00Z is a lower-bound reading of 9 a.m. EST (UTC-5), not an instant.")


def p0016():
    return base_proposal(
        text="AOPA reported that a national ground stop was lifted just after 9 a.m. Eastern time on 2023-01-11.",
        excerpt=P0016_EXCERPT, locator="paragraph 1 of the article body", source=AOPA_SOURCE, confidence="medium",
        valid_time="2023-01-11T09:00:00-05:00",
        uncertainty_note="Stated as 'just after 9 a.m.', so 9:00 a.m. Eastern is a lower bound, not an instant.")


@pytest.fixture
def aopa(conn):
    snap = make_snapshot(conn, AOPA_URL, AOPA_PAGE)
    run = proposals.start_run(conn)["run_id"]
    return conn, run, snap


def submit(conn, run, snap, p):
    return proposals.submit(conn, run, snap, p, None, ground_stop_raw=NO_RAW)


def refused(conn, run, snap, p) -> proposals.DeskError:
    before = conn.execute("SELECT COUNT(*) FROM proposals").fetchone()[0]
    with pytest.raises(proposals.DeskError) as e:
        submit(conn, run, snap, p)
    assert e.value.code == "already_proposed"
    assert conn.execute("SELECT COUNT(*) FROM proposals").fetchone()[0] == before  # nothing queued
    return e.value


def test_the_real_excerpts_overlap_and_differ():
    assert P0001_EXCERPT.startswith(P0016_EXCERPT) and P0001_EXCERPT != P0016_EXCERPT


def test_shorter_cut_of_a_proposed_quote_is_refused(aopa):
    """P-0016 after P-0001: the case run 7 let through."""
    conn, run, snap = aopa
    first = submit(conn, run, snap, p0001())["proposal_id"]
    err = refused(conn, run, snap, p0016())
    assert err.details[0]["reason"] == f"already_proposed:{first} (pending)"
    assert err.details[0]["match"] == "excerpt_overlap"
    assert err.message.startswith(f"already_proposed:{first} (pending)")
    row = conn.execute("SELECT code, detail FROM run_log WHERE event='skipped' ORDER BY id DESC").fetchone()
    assert row["code"] == "already_proposed" and row["detail"] == f"already_proposed:{first} (pending); one quote contains the other"


def test_longer_cut_of_a_proposed_quote_is_refused(aopa):
    conn, run, snap = aopa
    first = submit(conn, run, snap, p0016())["proposal_id"]
    assert refused(conn, run, snap, p0001()).details[0]["reason"] == f"already_proposed:{first} (pending)"


def test_same_quote_again_still_says_same_quote(aopa):
    conn, run, snap = aopa
    first = submit(conn, run, snap, p0001())["proposal_id"]
    err = refused(conn, run, snap, p0001())
    assert err.details[0] == {"reason": f"already_proposed:{first} (pending)", "proposal_id": first, "status": "pending",
                              "match": "excerpt_equal"}


@pytest.mark.parametrize("again", [p0001, p0016], ids=["same quote", "shorter cut"])
def test_re_proposed_after_rejection_is_refused(aopa, again):
    conn, run, snap = aopa
    first = submit(conn, run, snap, p0001())["proposal_id"]
    proposals.reject(conn, first, "lower-bound reading of an approximate time; not usable")
    assert refused(conn, run, snap, again()).details[0]["reason"] == f"already_proposed:{first} (rejected)"


@pytest.mark.parametrize("again", [p0001, p0016], ids=["same quote", "shorter cut"])
def test_re_proposed_after_approval_is_refused(aopa, again):
    conn, run, snap = aopa
    first = submit(conn, run, snap, p0001())["proposal_id"]
    proposals.approve(conn, first)
    assert refused(conn, run, snap, again()).details[0]["reason"] == f"already_proposed:{first} (approved)"


@pytest.mark.parametrize("again", [p0001, p0016], ids=["same quote", "shorter cut"])
def test_re_proposed_after_export_is_refused(aopa, again):
    conn, run, snap = aopa
    first = submit(conn, run, snap, p0001())["proposal_id"]
    proposals.approve(conn, first)
    exporter.export_approved(conn)  # into the conftest stand-in repo's pinned evidence; Desk storage only
    assert proposals.get_proposal(conn, first)["status"] == "exported"
    assert refused(conn, run, snap, again()).details[0]["reason"] == f"already_proposed:{first} (exported)"


def test_the_same_quote_on_another_url_is_not_refused_by_this_check(conn):
    aopa_snap = make_snapshot(conn, AOPA_URL, AOPA_PAGE)
    other_url = "https://example.org/reprint-of-the-aopa-story"
    other = make_snapshot(conn, other_url, AOPA_PAGE)
    run = proposals.start_run(conn)["run_id"]
    submit(conn, run, aopa_snap, p0001())
    out = submit(conn, run, other, {**p0016(), "source": {**AOPA_SOURCE, "url": other_url}})
    assert out["status"] == "pending"


def test_a_short_shared_fragment_is_not_an_overlap(aopa):
    """Under 25 characters is not excerpt_overlap, so a different quote that shares a short phrase is queued."""
    conn, run, snap = aopa
    submit(conn, run, snap, p0001())
    out = submit(conn, run, snap, base_proposal(text="AOPA reported the incident.", excerpt="the incident began.",
                                                locator="paragraph 1", source=AOPA_SOURCE, valid_time=None))
    assert out["status"] == "pending"


def test_already_proposed_runs_before_the_evidence_and_duplicate_checks(conn):
    """C01's exact quote both overlaps a queued proposal and equals C01 from C01's source. The earlier proposal wins."""
    snap = make_snapshot(conn)
    run = proposals.start_run(conn)["run_id"]
    first = submit(conn, run, snap, base_proposal())["proposal_id"]  # contains C01's quote; queued with a flag
    err = refused(conn, run, snap, base_proposal(excerpt=C01_EXCERPT))
    assert err.details[0]["reason"] == f"already_proposed:{first} (pending)"
    codes = [r["code"] for r in conn.execute("SELECT code FROM run_log WHERE run_id=? AND event='skipped'", (run,))]
    assert codes == ["already_proposed"]  # not already_in_evidence
