"""The export must load through EVENTWEFT's own schema code, and the patch must apply with git."""
import re
import shutil
import subprocess
from pathlib import Path

import pytest
from conftest import FIXTURE_EVIDENCE as FIXTURE, FAA_URL, NEW_URL, PAGE, base_proposal, make_snapshot, NO_RAW

from desk import exporter, proposals, settings

seed = pytest.importorskip("eventweft.evidence.seed", reason="run these tests with EVENTWEFT's interpreter")

NEW_PAGE = ("Follow-up report from a news outlet. " * 8) + "\nThe agency said it \"will hold a hearing\" on 2023-02-20 in Washington.\n"


def approve_two(conn):
    run = proposals.start_run(conn)["run_id"]
    s1 = make_snapshot(conn)
    # a claim on an existing source (unique quote, so not skipped as already proposed)
    a = proposals.submit(conn, run, s1, base_proposal(
        text="The agency published a new summary on 2023-02-20 describing a hearing schedule.",
        excerpt="Separately the agency published a new summary on 2023-02-20 describing a hearing schedule.",
        locator="paragraph 3", valid_time="2023-02-20"), None, ground_stop_raw=NO_RAW)["proposal_id"]
    # a claim on a new source, with characters that need YAML escaping
    s2 = make_snapshot(conn, NEW_URL, NEW_PAGE)
    b = proposals.submit(conn, run, s2, base_proposal(
        text='The agency said it would hold a hearing on 2023-02-20 in Washington (quoted: "will hold a hearing").',
        excerpt='The agency said it "will hold a hearing" on 2023-02-20 in Washington.',
        locator='paragraph 1: "Follow-up report"', valid_time="2023-02-20",
        uncertainty_note="Date only; no time of day given: it\u2019s a date reading.",
        source={"publisher": "Example Wire: News & Co", "title": 'Hearing "scheduled"', "url": NEW_URL,
                "published_on": "2023-02-21", "source_type": "secondary"}), None, ground_stop_raw=NO_RAW)["proposal_id"]
    proposals.approve(conn, a)
    proposals.approve(conn, b)
    return a, b


@pytest.fixture
def evidence_copy(tmp_path, monkeypatch):
    """Point the Desk at a repo layout holding the pinned 12-claim fixture, so results do not depend on the real EVENTWEFT repo."""
    repo = tmp_path / "eventweft"
    (repo / "data" / "seed").mkdir(parents=True)
    shutil.copyfile(FIXTURE, repo / "data" / "seed" / "evidence.yaml")
    monkeypatch.setenv("EVENTWEFT_PATH", str(repo))
    return repo


def test_export_loads_through_eventweft_schema(conn, evidence_copy):
    a, b = approve_two(conn)
    result = exporter.export_approved(conn)
    merged = Path(result["files"]["merged"])
    loaded = seed.read_seed(merged)  # EVENTWEFT's own schema code (extra keys forbidden)
    original = seed.read_seed(evidence_copy / "data" / "seed" / "evidence.yaml")
    assert len(loaded.claims) == len(original.claims) + 2
    new = loaded.claims[-2:]
    assert [c.id for c in new] == ["C13", "C14"]
    assert all(c.classification == "reported" for c in new)
    assert new[0].sources[0].source_id == "faa-nolen-testimony-2023-02-15"  # existing source reused
    new_source_id = new[1].sources[0].source_id
    assert new_source_id in {s.id for s in loaded.sources} - {s.id for s in original.sources}
    assert new[1].sources[0].excerpt == 'The agency said it "will hold a hearing" on 2023-02-20 in Washington.'
    assert "\u2019" in new[1].uncertainty_note
    # the copy has no interpreter, so the Desk reports that it could not validate rather than claiming success
    assert result["validation"]["ok"] is None


def test_exported_claims_list_their_proposal_ids(conn, evidence_copy):
    a, b = approve_two(conn)
    result = exporter.export_approved(conn)
    block = Path(result["files"]["block"]).read_text(encoding="utf-8")
    assert f"# from proposal {a}" in block and f"# from proposal {b}" in block
    assert {v["proposal_id"] for v in result["claims"].values()} == {a, b}
    assert proposals.get_proposal(conn, a)["status"] == "exported"


def test_patch_applies_with_git_and_matches_merged(conn, evidence_copy, tmp_path):
    approve_two(conn)
    result = exporter.export_approved(conn)
    repo = tmp_path / "apply"
    (repo / "data" / "seed").mkdir(parents=True)
    shutil.copyfile(evidence_copy / "data" / "seed" / "evidence.yaml", repo / "data" / "seed" / "evidence.yaml")
    run = lambda *a: subprocess.run(["git", "-c", "core.autocrlf=false", *a], cwd=repo, capture_output=True, text=True)
    assert run("init", "-q").returncode == 0
    check = run("apply", "--check", result["files"]["patch"])
    assert check.returncode == 0, check.stderr
    assert run("apply", result["files"]["patch"]).returncode == 0
    assert (repo / "data" / "seed" / "evidence.yaml").read_bytes() == Path(result["files"]["merged"]).read_bytes()
    seed.read_seed(repo / "data" / "seed" / "evidence.yaml")


def test_claim_ids_continue_and_are_not_reused(conn, evidence_copy):
    approve_two(conn)
    first = exporter.export_approved(conn)
    assert list(first["claims"]) == ["C13", "C14"]
    # apply the first export to the copy, then a second export must continue at C15
    shutil.copyfile(first["files"]["merged"], evidence_copy / "data" / "seed" / "evidence.yaml")
    proposals.finish_run(conn, 1)
    run = proposals.start_run(conn)["run_id"]
    snap = make_snapshot(conn, NEW_URL, NEW_PAGE)
    pid = proposals.submit(conn, run, snap, base_proposal(
        text="The agency scheduled a hearing in Washington.", excerpt="will hold a hearing", locator="paragraph 2",
        valid_time=None, source={**base_proposal()["source"], "url": NEW_URL, "source_type": "secondary"}), None,
        ground_stop_raw=NO_RAW)["proposal_id"]
    proposals.approve(conn, pid)
    from desk import evidence_ref
    evidence_ref._cache.clear()
    second = exporter.export_approved(conn)
    assert list(second["claims"]) == ["C15"]
    seed.read_seed(Path(second["files"]["merged"]))


def test_next_claim_id_follows_whatever_the_real_evidence_file_contains(conn, monkeypatch, tmp_path):
    """Not pinned: reads the live EVENTWEFT file, so it holds however many claims that repo has now."""
    monkeypatch.delenv("EVENTWEFT_PATH", raising=False)
    real = settings.evidence_file()
    if not real.exists():
        pytest.skip(f"EVENTWEFT evidence file not present at {real}")
    ids = [int(n) for n in re.findall(r"^\s*- id: C(\d+)\s*$", real.read_text(encoding="utf-8"), re.M)]
    assert ids, "no claim ids found in the real evidence file"
    # Export from a copy so the real repo is never touched. A missing final newline is refused by its own guard
    # (evidence_no_eol, covered elsewhere); it says nothing about id numbering, so the copy gets one.
    text = real.read_text(encoding="utf-8")
    copy = tmp_path / "eventweft" / "data" / "seed" / "evidence.yaml"
    copy.parent.mkdir(parents=True)
    copy.write_text(text if text.endswith("\n") else text + "\n", encoding="utf-8", newline="")
    monkeypatch.setenv("EVENTWEFT_PATH", str(tmp_path / "eventweft"))
    approve_two(conn)
    result = exporter.export_approved(conn)
    assert list(result["claims"]) == [f"C{max(ids) + 1:02d}", f"C{max(ids) + 2:02d}"]


def test_only_approved_proposals_are_exported(conn, evidence_copy):
    run = proposals.start_run(conn)["run_id"]
    snap = make_snapshot(conn)
    pid = proposals.submit(conn, run, snap, base_proposal(), None, ground_stop_raw=NO_RAW)["proposal_id"]
    with pytest.raises(proposals.DeskError) as e:
        exporter.export_approved(conn)
    assert e.value.code == "nothing_to_export"
    assert proposals.get_proposal(conn, pid)["status"] == "pending"


def test_yaml_quoting_survives_hard_characters():
    for s in ['plain', 'has "quotes"', "it's", "colon: here", "# not a comment", "tab\there", "line\nbreak", "\u2028sep", "back\\slash", "- dash"]:
        import yaml
        assert yaml.safe_load("k: " + exporter.q(s))["k"] == s


def test_validation_runs_through_eventweft_interpreter_and_catches_bad_files(conn, tmp_path, monkeypatch):
    """Uses the real EVENTWEFT interpreter (the default path), on a file that lives outside the repo."""
    monkeypatch.delenv("EVENTWEFT_PATH", raising=False)
    if not settings.eventweft_python().exists():
        pytest.skip(f"EVENTWEFT interpreter not present at {settings.eventweft_python()}")
    good = tmp_path / "good.yaml"
    shutil.copyfile(FIXTURE, good)
    assert exporter.validate_merged(good)["ok"] is True
    bad = tmp_path / "bad.yaml"
    bad.write_text(good.read_text(encoding="utf-8").replace("classification: reported", "classification: confirmed", 1), encoding="utf-8")
    result = exporter.validate_merged(bad)
    assert result["ok"] is False and "classification" in result["detail"]