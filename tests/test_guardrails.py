import pytest
from conftest import PAGE, FAA_URL, base_proposal, make_snapshot, NO_RAW

from desk import guardrails, proposals


def codes(**over):
    return [v.code for v in guardrails.check_proposal(base_proposal(**over), PAGE, FAA_URL)]


def test_clean_proposal_passes():
    assert codes() == []


@pytest.mark.parametrize("locator", ["", "   ", None])
def test_missing_locator_is_rejected(locator):
    assert "missing_locator" in codes(locator=locator)


@pytest.mark.parametrize("cls", ["confirmed", "inferred", "assumed", "hypothetical", "", None])
def test_only_reported_is_accepted(cls):
    assert "bad_classification" in codes(classification=cls)


def test_excerpt_over_300_chars_is_rejected():
    long_page = PAGE + " " + "x" * 400
    p = base_proposal(excerpt=("word " * 70).strip())
    assert len(p["excerpt"]) > 300
    v = guardrails.check_proposal(p, long_page, FAA_URL)
    assert "excerpt_too_long" in [x.code for x in v]


@pytest.mark.parametrize("phrase", ["The outage was caused by a database fault.", "It happened because of a file.",
                                    "A delay due to the ground stop.", "The stop led to cancellations.", "This resulted in delays."])
def test_causal_language_in_statement_is_rejected(phrase):
    assert "causal_language" in codes(text=phrase)


def test_causal_language_in_uncertainty_note_is_rejected():
    assert "causal_language" in codes(uncertainty_note="Triggered by an overnight job.")


def test_causal_language_is_allowed_inside_the_quote():
    page = PAGE + " The agency said delays were due to air traffic congestion in those areas."
    p = base_proposal(excerpt="delays were due to air traffic congestion in those areas")
    assert guardrails.check_proposal(p, page, FAA_URL) == []


def test_bad_valid_time_and_source():
    assert "bad_valid_time" in codes(valid_time="yesterday")
    assert "bad_valid_time" in codes(valid_time="2023-01-11T12:15:00")  # no offset
    assert codes(valid_time="2023-01-11") == []
    assert "bad_source" in codes(source={**base_proposal()["source"], "source_type": "tertiary"})
    assert "url_mismatch" in codes(source={**base_proposal()["source"], "url": "https://elsewhere.example/"})


def test_guardrail_rejection_is_stored_in_the_run_log_not_the_queue(conn):
    snap = make_snapshot(conn)
    run = proposals.start_run(conn)["run_id"]
    with pytest.raises(proposals.DeskError):
        proposals.submit(conn, run, snap, base_proposal(locator=""), None, ground_stop_raw=NO_RAW)
    assert proposals.list_proposals(conn) == []
    assert conn.execute("SELECT code FROM run_log WHERE event='rejected'").fetchone()["code"] == "missing_locator"


def test_a_proposal_is_never_approved_by_submission(conn):
    snap = make_snapshot(conn)
    run = proposals.start_run(conn)["run_id"]
    out = proposals.submit(conn, run, snap, base_proposal(), {"ground_stop": {"assessment": "agree"}}, ground_stop_raw=NO_RAW)
    assert proposals.get_proposal(conn, out["proposal_id"])["status"] == "pending"


def test_scout_tools_cannot_approve_reject_or_export():
    import mcp_server
    names = {t["name"] for t in mcp_server.TOOLS}
    assert names == {"start_run", "list_watchlist", "fetch_page", "submit_proposal", "finish_run"}


def test_reject_needs_a_reason_and_edit_revalidates(conn):
    snap = make_snapshot(conn)
    run = proposals.start_run(conn)["run_id"]
    pid = proposals.submit(conn, run, snap, base_proposal(), None, ground_stop_raw=NO_RAW)["proposal_id"]
    with pytest.raises(proposals.DeskError) as e:
        proposals.reject(conn, pid, "  ")
    assert e.value.code == "reason_required"
    assert proposals.get_proposal(conn, pid)["status"] == "pending"
    with pytest.raises(proposals.DeskError):
        proposals.edit(conn, pid, {"excerpt": "a quote that is not on the page at all"})
    assert proposals.get_proposal(conn, pid)["excerpt"] == base_proposal()["excerpt"]
    edited = proposals.edit(conn, pid, {"locator": 'section "NOTAM Service Interruption and Response", paragraph 2'})
    assert edited["locator"].endswith("paragraph 2")
    assert [e["kind"] for e in edited["events"]] == ["created", "edited"]
    done = proposals.reject(conn, pid, "wrong paragraph")
    assert done["status"] == "rejected" and done["decision_reason"] == "wrong paragraph" and done["decided_at"]
