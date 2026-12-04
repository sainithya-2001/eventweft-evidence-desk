"""Guardrails. The same function runs when the Scout submits a proposal and when a reviewer edits one."""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, datetime

from .textnorm import normalize, quote_in_text

MAX_EXCERPT_CHARS = 300  # EVENTWEFT's limit (evidence.models.MAX_EXCERPT_CHARS)
CLASSIFICATION = "reported"
CONFIDENCES = ("high", "medium", "low")
SOURCE_TYPES = ("primary", "secondary")

CAUSAL_PHRASES = (
    "caused", "causes", "causing", "cause of", "root cause", "because", "due to", "owing to",
    "resulted in", "results in", "as a result", "result of", "led to", "leads to", "triggered",
    "responsible for", "attributable to", "stemmed from", "blamed for",
)
_CAUSAL = re.compile(r"\b(" + "|".join(re.escape(p).replace(r"\ ", r"\s+") for p in CAUSAL_PHRASES) + r")\b", re.I)


@dataclass(frozen=True)
class Violation:
    code: str
    message: str

    def as_dict(self) -> dict[str, str]:
        return {"code": self.code, "message": self.message}


def find_causal_language(text: str | None) -> str | None:
    m = _CAUSAL.search(text or "")
    return m.group(1) if m else None


def _valid_time_ok(value: str) -> bool:
    try:
        if "T" in value:
            return datetime.fromisoformat(value.replace("Z", "+00:00")).tzinfo is not None
        date.fromisoformat(value)
        return True
    except ValueError:
        return False


def _blank(v: object) -> bool:
    return not isinstance(v, str) or not v.strip()


def check_proposal(p: dict, page_text: str, snapshot_url: str) -> list[Violation]:
    """Return every violation; an empty list means the proposal may be queued."""
    out: list[Violation] = []
    if _blank(p.get("text")):
        out.append(Violation("missing_field", "text (the statement) is required"))
    if _blank(p.get("excerpt")):
        out.append(Violation("missing_field", "excerpt (the verbatim quote) is required"))
    if _blank(p.get("locator")):
        out.append(Violation("missing_locator", "a locator is required: say where on the page the quote is"))
    if p.get("classification") != CLASSIFICATION:
        out.append(Violation("bad_classification", f"classification must be 'reported', got {p.get('classification')!r}"))
    if p.get("confidence") not in CONFIDENCES:
        out.append(Violation("missing_field", f"confidence must be one of {', '.join(CONFIDENCES)}"))

    excerpt = p.get("excerpt")
    if isinstance(excerpt, str) and excerpt.strip():
        if len(excerpt) > MAX_EXCERPT_CHARS:
            out.append(Violation("excerpt_too_long", f"excerpt is {len(excerpt)} characters; the limit is {MAX_EXCERPT_CHARS}"))
        if not quote_in_text(excerpt, page_text):
            out.append(Violation("quote_not_in_page", "the quote does not appear verbatim in the fetched page text"))

    for field in ("text", "uncertainty_note", "rationale"):
        hit = find_causal_language(p.get(field))
        if hit:
            out.append(Violation("causal_language", f"{field} uses causal language ({hit!r}); state what the source says, not why"))

    vt = p.get("valid_time")
    if vt not in (None, "") and (not isinstance(vt, str) or not _valid_time_ok(vt)):
        out.append(Violation("bad_valid_time", "valid_time must be an ISO 8601 instant with offset, or a date (YYYY-MM-DD)"))

    src = p.get("source") if isinstance(p.get("source"), dict) else {}
    for key in ("publisher", "title", "url"):
        if _blank(src.get(key)):
            out.append(Violation("bad_source", f"source.{key} is required"))
    if src.get("source_type") not in SOURCE_TYPES:
        out.append(Violation("bad_source", "source.source_type must be 'primary' or 'secondary'"))
    po = src.get("published_on")
    if po not in (None, ""):
        try:
            date.fromisoformat(po)
        except (TypeError, ValueError):
            out.append(Violation("bad_source", "source.published_on must be YYYY-MM-DD"))
    if src.get("url") and normalize(src["url"]) != normalize(snapshot_url):
        out.append(Violation("url_mismatch", "source.url must be the URL of the page the quote was checked against"))
    return out
