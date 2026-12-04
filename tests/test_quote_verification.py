from conftest import PAGE, FAA_URL, NEW_URL, base_proposal, make_snapshot, NO_RAW
import pytest

from desk import guardrails, proposals
from desk.textnorm import normalize, quote_in_text


def test_exact_quote_passes():
    assert quote_in_text("I ordered a ground stop at approximately 7:15 a.m. EST", PAGE)


def test_changed_word_fails():
    assert not quote_in_text("I ordered a ground stop at approximately 7:20 a.m. EST", PAGE)
    assert not quote_in_text("I ordered the ground stop at approximately 7:15 a.m. EST", PAGE)


def test_whitespace_differences_pass():
    # the page has three spaces and a non-breaking space inside this sentence
    assert quote_in_text("the FAA later reported a wider review of the outage", PAGE)
    assert quote_in_text("  I ordered   a ground stop\nat approximately 7:15 a.m. EST ", PAGE)


def test_case_difference_fails():
    assert not quote_in_text("i ordered a ground stop at approximately 7:15 a.m. est", PAGE)


def test_quote_from_another_page_fails():
    other = "A different page. " * 30 + "Airlines cancelled 1,400 flights on Wednesday."
    assert quote_in_text("Airlines cancelled 1,400 flights on Wednesday.", other)
    assert not quote_in_text("Airlines cancelled 1,400 flights on Wednesday.", PAGE)


def test_empty_quote_fails():
    assert not quote_in_text("   ", PAGE)


def test_unicode_normalization_nfc():
    assert normalize("caf\u0065\u0301") == normalize("caf\u00e9")


def test_guardrail_reports_quote_not_in_page():
    v = guardrails.check_proposal(base_proposal(excerpt="The FAA admitted the ground stop was a mistake."), PAGE, FAA_URL)
    assert [x.code for x in v] == ["quote_not_in_page"]


def test_invented_quote_is_rejected_and_logged_not_queued(conn):
    snap = make_snapshot(conn)
    run = proposals.start_run(conn)["run_id"]
    with pytest.raises(proposals.DeskError) as e:
        proposals.submit(conn, run, snap, base_proposal(excerpt="I ordered a ground stop at about 7:15 a.m."), None, ground_stop_raw=NO_RAW)
    assert e.value.code == "guardrail"
    assert conn.execute("SELECT COUNT(*) FROM proposals").fetchone()[0] == 0
    row = conn.execute("SELECT * FROM run_log WHERE event='rejected'").fetchone()
    assert row["code"] == "quote_not_in_page"


def test_quote_from_a_different_snapshot_is_rejected(conn):
    other = make_snapshot(conn, NEW_URL, "Unrelated page text. " * 30)
    run = proposals.start_run(conn)["run_id"]
    with pytest.raises(proposals.DeskError):
        proposals.submit(conn, run, other, base_proposal(source={**base_proposal()["source"], "url": NEW_URL}), None, ground_stop_raw=NO_RAW)
