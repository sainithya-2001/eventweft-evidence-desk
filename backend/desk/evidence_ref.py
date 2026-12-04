"""Read EVENTWEFT's evidence.yaml, read-only, without making PyYAML a Desk dependency."""
from __future__ import annotations

import json
import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from . import settings

_LOADER = (
    "import sys, json, yaml;"
    "d = yaml.safe_load(open(sys.argv[1], encoding='utf-8'));"
    "print(json.dumps(d, default=str))"
)
_cache: dict[tuple[str, float], "Evidence"] = {}


class EvidenceUnavailable(RuntimeError):
    pass


@dataclass
class Evidence:
    incident_id: str
    sources: dict[str, dict] = field(default_factory=dict)  # id -> source
    claims: list[dict] = field(default_factory=list)

    def source_id_for_url(self, url: str) -> str | None:
        for sid, s in self.sources.items():
            if s.get("url") == url:
                return sid
        return None

    def max_claim_number(self) -> int:
        nums = [int(m.group(1)) for c in self.claims if (m := re.fullmatch(r"C(\d+)", str(c.get("id", ""))))]
        return max(nums, default=0)

    def urls(self) -> list[str]:
        seen: list[str] = []
        for s in self.sources.values():
            if s.get("url") and s["url"] not in seen:
                seen.append(s["url"])
        return seen


def _parse_text(path: Path) -> dict:
    try:
        import yaml  # type: ignore[import-not-found]
        return yaml.safe_load(path.read_text(encoding="utf-8"))
    except ImportError:
        pass
    py = settings.eventweft_python()
    if not py.exists():
        raise EvidenceUnavailable(f"PyYAML is not importable and {py} does not exist")
    proc = subprocess.run([str(py), "-c", _LOADER, str(path)], capture_output=True, text=True, timeout=60)
    if proc.returncode != 0:
        raise EvidenceUnavailable(f"could not parse {path}: {proc.stderr.strip()[-300:]}")
    return json.loads(proc.stdout)


def load(path: Path | None = None) -> Evidence:
    path = path or settings.evidence_file()
    try:
        mtime = path.stat().st_mtime
    except OSError as exc:
        raise EvidenceUnavailable(f"cannot read {path}: {exc}") from None
    key = (str(path), mtime)
    if key in _cache:
        return _cache[key]
    data = _parse_text(path)
    ev = Evidence(
        incident_id=str(data.get("incident_id", "")),
        sources={s["id"]: s for s in data.get("sources", [])},
        claims=list(data.get("claims", [])),
    )
    _cache.clear()
    _cache[key] = ev
    return ev
