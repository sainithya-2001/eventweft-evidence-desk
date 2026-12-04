"""The Desk must never write into the EVENTWEFT repository."""
import hashlib
import shutil
from pathlib import Path

import pytest
from conftest import NO_RAW, base_proposal, make_snapshot

from desk import exporter, proposals, settings


def tree_fingerprint(root: Path) -> dict[str, tuple[str, int]]:
    out = {}
    for p in sorted(root.rglob("*")):
        if p.is_file() and ".git" not in p.parts:
            out[str(p.relative_to(root))] = (hashlib.sha256(p.read_bytes()).hexdigest(), p.stat().st_mtime_ns)
    return out


def test_export_leaves_the_eventweft_tree_untouched(conn, tmp_path, monkeypatch):
    real = settings.eventweft_path()
    if not (real / "data" / "seed" / "evidence.yaml").exists():
        pytest.skip("EVENTWEFT not found")
    repo = tmp_path / "eventweft"
    (repo / "data" / "seed").mkdir(parents=True)
    (repo / "data" / "frozen").mkdir(parents=True)
    (repo / "results").mkdir()
    shutil.copyfile(real / "data" / "seed" / "evidence.yaml", repo / "data" / "seed" / "evidence.yaml")
    (repo / "data" / "frozen" / "record.json").write_text("{}", encoding="utf-8")
    (repo / "results" / "manifest.json").write_text("{}", encoding="utf-8")
    monkeypatch.setenv("EVENTWEFT_PATH", str(repo))

    before = tree_fingerprint(repo)
    run = proposals.start_run(conn)["run_id"]
    snap = make_snapshot(conn)
    pid = proposals.submit(conn, run, snap, base_proposal(), None, ground_stop_raw=NO_RAW)["proposal_id"]
    proposals.approve(conn, pid)
    result = exporter.export_approved(conn)
    assert tree_fingerprint(repo) == before
    assert not str(Path(result["folder"]).resolve()).startswith(str(repo.resolve()))
    assert Path(result["folder"]).resolve().is_relative_to(settings.data_dir().resolve())


def test_export_refuses_to_write_inside_the_eventweft_repo(conn, tmp_path, monkeypatch):
    real = settings.eventweft_path()
    repo = tmp_path / "eventweft"
    (repo / "data" / "seed").mkdir(parents=True)
    shutil.copyfile(real / "data" / "seed" / "evidence.yaml", repo / "data" / "seed" / "evidence.yaml")
    monkeypatch.setenv("EVENTWEFT_PATH", str(repo))
    run = proposals.start_run(conn)["run_id"]
    pid = proposals.submit(conn, run, make_snapshot(conn), base_proposal(), None, ground_stop_raw=NO_RAW)["proposal_id"]
    proposals.approve(conn, pid)
    with pytest.raises(proposals.DeskError) as e:
        exporter.export_approved(conn, out_root=repo / "exports")
    assert e.value.code == "unsafe_output"
    assert not (repo / "exports").exists()
