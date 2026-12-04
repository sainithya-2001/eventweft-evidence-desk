"""Export approved proposals as a YAML block in evidence.yaml's schema, plus a patch the user applies themselves.

Everything is written under Desk storage. Nothing here opens a file under the EVENTWEFT repository for writing.
"""
from __future__ import annotations

import difflib
import hashlib
import json
import re
import subprocess
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

from . import evidence_ref, proposals, settings
from .store import dumps, loads, now_iso, pid, parse_pid

_LINE_BREAKS = {"\u2028": "\\u2028", "\u2029": "\\u2029", "\u0085": "\\u0085"}


def q(value: str) -> str:
    """A YAML double-quoted scalar. JSON strings are valid YAML; the three Unicode line breaks are escaped."""
    s = json.dumps(value, ensure_ascii=False)
    for ch, esc in _LINE_BREAKS.items():
        s = s.replace(ch, esc)
    return s


def slug(text: str) -> str:
    t = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    t = re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")
    return t[:32].strip("-") or "source"


def _source_id(p: dict, taken: set[str]) -> str:
    when = (p["source"].get("published_on") or p["checks"]["snapshot"]["fetched_at"])[:10]
    base = f"{slug(p['source']['publisher'])}-{when}"
    sid, n = base, 2
    while sid in taken:
        sid, n = f"{base}-{n}", n + 1
    return sid


def source_block(sid: str, p: dict, retrieved_on: str) -> list[str]:
    s = p["source"]
    lines = [f"  - id: {sid}", f"    title: {q(s['title'])}", f"    publisher: {q(s['publisher'])}", f"    url: {q(s['url'])}",
             f"    source_type: {s['source_type']}"]
    if s.get("published_on"):
        lines.append(f"    published_on: {s['published_on']}")
    lines.append(f"    retrieved_on: {retrieved_on}")
    return lines


def claim_block(claim_id: str, source_id: str, p: dict) -> list[str]:
    lines = [f"  # from proposal {p['id']}",
             f"  - id: {claim_id}", f"    text: {q(p['text'])}", f"    classification: {p['classification']}",
             f"    confidence: {p['confidence']}"]
    if p.get("valid_time"):
        lines.append(f"    valid_time: {q(p['valid_time'])}")
    lines.append("    entity_ids: [" + ", ".join(q(e) for e in p["entity_ids"]) + "]")
    if p.get("uncertainty_note"):
        lines.append(f"    uncertainty_note: {q(p['uncertainty_note'])}")
    if p.get("rationale"):
        lines.append(f"    rationale: {q(p['rationale'])}")
    lines += ["    sources:", f"      - source_id: {source_id}", f"        locator: {q(p['locator'])}", f"        excerpt: {q(p['excerpt'])}"]
    return lines


def build(approved: list[dict], evidence: evidence_ref.Evidence, evidence_text: str) -> dict:
    """Pure function: returns the block, the merged text and the claim map. No I/O."""
    taken = set(evidence.sources)
    new_sources: dict[str, tuple[str, dict]] = {}  # url -> (id, first proposal)
    next_num = evidence.max_claim_number() + 1
    source_lines: list[str] = []
    claim_lines: list[str] = []
    claim_map: dict[str, dict] = {}
    for p in sorted(approved, key=lambda x: parse_pid(x["id"])):
        url = p["source"]["url"]
        sid = evidence.source_id_for_url(url)
        if sid is None:
            if url not in new_sources:
                new_id = _source_id(p, taken)
                taken.add(new_id)
                new_sources[url] = (new_id, p)
                retrieved = p["checks"]["snapshot"]["fetched_at"][:10]
                source_lines += source_block(new_id, p, retrieved)
            sid = new_sources[url][0]
        cid = f"C{next_num:02d}"
        next_num += 1
        claim_lines += claim_block(cid, sid, p)
        claim_map[cid] = {"proposal_id": p["id"], "source_id": sid, "new_source": url in new_sources}

    header = ["# EVENTWEFT Evidence Desk export. Review, then apply evidence.patch from the EVENTWEFT repo root.",
              "# The Desk never writes to the EVENTWEFT repository."]
    block_parts = list(header)
    if source_lines:
        block_parts += ["sources:"] + source_lines
    block_parts += ["claims:"] + claim_lines
    block = "\n".join(block_parts) + "\n"

    eol = "\r\n" if "\r\n" in evidence_text else "\n"
    a_lines = evidence_text.splitlines(keepends=True)
    if a_lines and not a_lines[-1].endswith(("\n", "\r")):
        raise proposals.DeskError("evidence_no_eol", "evidence.yaml does not end with a newline; the patch cannot be generated safely")
    b_lines = list(a_lines)

    def top_level(key: str) -> int | None:
        for i, line in enumerate(b_lines):
            if re.match(rf"^{key}:\s*$", line.rstrip("\r\n")):
                return i
        return None

    claims_at = top_level("claims")
    if claims_at is None:
        raise proposals.DeskError("evidence_shape", "evidence.yaml has no top-level 'claims:' key")
    timeline_at = top_level("timeline")
    insert_claims_at = timeline_at if timeline_at is not None and timeline_at > claims_at else len(b_lines)
    b_lines[insert_claims_at:insert_claims_at] = [l + eol for l in claim_lines]
    if source_lines:
        b_lines[claims_at:claims_at] = [l + eol for l in source_lines]
    merged = "".join(b_lines)
    patch = "".join(difflib.unified_diff(a_lines, b_lines, f"a/{settings.EVIDENCE_PATCH_PATH}", f"b/{settings.EVIDENCE_PATCH_PATH}", lineterm="\n"))
    return {"block": block, "merged": merged, "patch": patch, "claim_map": claim_map,
            "new_sources": {u: sid for u, (sid, _) in new_sources.items()}}


def validate_merged(merged_path: Path) -> dict:
    """Load the merged file through EVENTWEFT's own schema code (read_seed), using EVENTWEFT's interpreter."""
    py = settings.eventweft_python()
    if not py.exists():
        return {"ok": None, "detail": f"EVENTWEFT interpreter not found at {py}; the export was not validated"}
    code = ("import sys; from pathlib import Path; from eventweft.evidence.seed import read_seed;"
            "s = read_seed(Path(sys.argv[1])); print(len(s.claims), len(s.sources))")
    proc = subprocess.run([str(py), "-c", code, str(merged_path)], capture_output=True, text=True, timeout=120,
                          cwd=str(settings.eventweft_path() / "backend"))
    if proc.returncode == 0:
        return {"ok": True, "detail": f"read_seed loaded the merged file: {proc.stdout.strip()} (claims, sources)"}
    return {"ok": False, "detail": (proc.stderr.strip() or proc.stdout.strip())[-1500:]}


def export_approved(conn, out_root: Path | None = None) -> dict:
    approved = proposals.list_proposals(conn, "approved")
    if not approved:
        raise proposals.DeskError("nothing_to_export", "no approved proposals to export")
    evidence_path = settings.evidence_file()
    evidence_text = evidence_path.read_bytes().decode("utf-8")  # read-only
    evidence = evidence_ref.load(evidence_path)
    full = [proposals.get_proposal(conn, p["id"]) for p in approved]
    built = build(full, evidence, evidence_text)

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    root = (out_root or settings.data_dir() / "exports")
    folder = root / stamp
    n = 1
    while folder.exists():
        n += 1
        folder = root / f"{stamp}-{n}"
    eventweft_root = settings.eventweft_path().resolve()
    if eventweft_root in [folder.resolve(), *folder.resolve().parents]:
        raise proposals.DeskError("unsafe_output", "exports must not be written inside the EVENTWEFT repository")
    folder.mkdir(parents=True)
    (folder / "evidence-block.yaml").write_text(built["block"], encoding="utf-8", newline="")
    (folder / "evidence.patch").write_bytes(built["patch"].encode("utf-8"))
    (folder / "merged-evidence.yaml").write_bytes(built["merged"].encode("utf-8"))
    validation = validate_merged(folder / "merged-evidence.yaml")
    manifest = {
        "created_at": now_iso(), "evidence_file": str(evidence_path),
        "evidence_sha256": hashlib.sha256(evidence_text.encode("utf-8")).hexdigest(),
        "claims": built["claim_map"], "new_sources": built["new_sources"], "validation": validation,
        "apply": f'cd "{eventweft_root}" && git apply --check "{folder / "evidence.patch"}" && git apply "{folder / "evidence.patch"}"',
    }
    (folder / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    files = {k: str(folder / v) for k, v in (("block", "evidence-block.yaml"), ("patch", "evidence.patch"),
                                              ("merged", "merged-evidence.yaml"), ("manifest", "manifest.json"))}
    conn.execute("BEGIN IMMEDIATE")
    try:
        cur = conn.execute("INSERT INTO exports(created_at,folder,files,claim_map,validation) VALUES(?,?,?,?,?)",
                           (now_iso(), str(folder), dumps(files), dumps(built["claim_map"]), dumps(validation)))
        for cid, info in built["claim_map"].items():
            conn.execute("UPDATE proposals SET status='exported', exported_in=?, exported_claim_id=? WHERE num=?",
                         (cur.lastrowid, cid, parse_pid(info["proposal_id"])))
            proposals._event(conn, info["proposal_id"], "exported", {"export_id": cur.lastrowid, "claim_id": cid, "folder": str(folder)})
        conn.execute("COMMIT")
    except BaseException:
        conn.execute("ROLLBACK")
        raise
    return {"export_id": cur.lastrowid, "folder": str(folder), "files": files, "claims": built["claim_map"],
            "validation": validation, "apply": manifest["apply"]}
