"""Run with EVENTWEFT's interpreter so the real schema code (eventweft.evidence.seed) is importable:

    C:\\Projects\\eventweft\\backend\\.venv\\Scripts\\python.exe -m pytest tests
"""
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from desk import evidence_ref, proposals, settings  # noqa: E402
from desk.store import connect  # noqa: E402

FAA_URL = "https://www.transportation.gov/federal-aviation-administrations-notam-system-failure-and-its-impacts-resilient-national-airspace"
NEW_URL = "https://example.org/news/notam-follow-up"
# EVENTWEFT data/seed/evidence.yaml at commit 8e43727 (claims C01-C12). Every test reads this copy, never the live file,
# except the skip-if-absent numbering test in test_export_schema.py.
FIXTURE_EVIDENCE = ROOT / "tests" / "fixtures" / "evidence_12_claims.yaml"
# From the pinned fixture: C01 (start) and C02 (end) cite the same testimony page and the same paragraph.
C01_EXCERPT = "I ordered a ground stop at approximately 7:15 a.m. EST"
C02_EXCERPT = "I lifted the ground stop at 9:07 a.m. EST on January 11, 2023"
TESTIMONY_LOCATOR = 'section "NOTAM Service Interruption and Response", paragraph 2'

FILLER = " ".join(f"Background sentence number {i} describes routine facts about the national airspace system." for i in range(8))
PAGE = (
    "NOTAM Service Interruption and Response\n"
    "Acting Administrator Billy Nolen told the committee: I ordered a ground stop at approximately 7:15 a.m. EST\n"
    "and the FAA later reported a   wider\u00a0review of the   outage.\n"
    "Separately the agency published a new summary on 2023-02-20 describing a hearing schedule.\n" + FILLER
)


@pytest.fixture(autouse=True)
def desk_data(tmp_path, monkeypatch):
    monkeypatch.setenv("EVIDENCE_DESK_DATA", str(tmp_path / "data"))
    # A stand-in EVENTWEFT repo holding only the pinned evidence file. It has no interpreter, so the EVENTWEFT MCP
    # server and schema validation report "unavailable" instead of reaching the real repo. Set in os.environ, so
    # subprocesses (the MCP server test) see it too. Tests that need the real interpreter delete it.
    repo = tmp_path / "eventweft-pinned"
    repo.joinpath(*settings.EVIDENCE_RELPATH).parent.mkdir(parents=True)
    shutil.copyfile(FIXTURE_EVIDENCE, repo.joinpath(*settings.EVIDENCE_RELPATH))
    monkeypatch.setenv("EVENTWEFT_PATH", str(repo))
    return tmp_path / "data"


@pytest.fixture
def conn(desk_data):
    c = connect()
    yield c
    c.close()


@pytest.fixture(scope="session")
def evidence():
    return evidence_ref.load(FIXTURE_EVIDENCE)


def base_proposal(**over):
    p = {
        "text": "FAA Acting Administrator Billy Nolen told the committee he ordered the ground stop at approximately 7:15 a.m. EST.",
        # Contains C01's quote, so it is a near match (excerpt_overlap): flagged and queued. C01's exact quote from the
        # same source would be refused as already_in_evidence:C01; tests that want that pass C01_EXCERPT.
        "excerpt": "Billy Nolen told the committee: I ordered a ground stop at approximately 7:15 a.m. EST",
        "locator": 'section "NOTAM Service Interruption and Response", paragraph 1',
        "source": {"publisher": "Federal Aviation Administration", "title": "NOTAM testimony", "url": FAA_URL,
                   "published_on": "2023-02-15", "source_type": "primary"},
        "classification": "reported", "confidence": "medium", "valid_time": "2023-01-11T12:15:00Z",
        "uncertainty_note": "Stated as approximate.",
    }
    p.update(over)
    return p


def make_snapshot(conn, url=FAA_URL, text=PAGE):
    conn.execute("INSERT OR IGNORE INTO watchlist(url,origin,added_at) VALUES(?,?,?)", (url, "user", "2026-01-01T00:00:00+00:00"))
    cur = conn.execute("INSERT INTO snapshots(url,fetched_at,content_hash,text) VALUES(?,?,?,?)",
                       (url, "2026-12-05T06:00:00+00:00", "abc123", text))
    return cur.lastrowid


NO_RAW = lambda: {"skipped": "test"}  # noqa: E731
