"""The duplicate flag. Duplicates are flagged and shown, never dropped."""
from __future__ import annotations

from .evidence_ref import Evidence
from .textnorm import normalize

MIN_OVERLAP_CHARS = 25
RULES = ("excerpt_equal", "text_equal", "source_locator_equal", "excerpt_overlap")


def find_duplicates(proposal: dict, evidence: Evidence) -> list[dict]:
    """Return [{claim_id, rule}] for every existing claim the proposal restates. Empty means none found."""
    p_excerpt = normalize(proposal.get("excerpt", ""))
    p_text = normalize(proposal.get("text", ""))
    p_locator = normalize(proposal.get("locator", ""))
    p_url = (proposal.get("source") or {}).get("url", "")
    flags: list[dict] = []
    for claim in evidence.claims:
        rules: list[str] = []
        if p_text and normalize(claim.get("text", "")) == p_text:
            rules.append("text_equal")
        for link in claim.get("sources", []):
            c_excerpt = normalize(link.get("excerpt") or "")
            if p_excerpt and c_excerpt:
                if p_excerpt == c_excerpt:
                    rules.append("excerpt_equal")
                elif min(len(p_excerpt), len(c_excerpt)) >= MIN_OVERLAP_CHARS and (
                    p_excerpt in c_excerpt or c_excerpt in p_excerpt
                ):
                    rules.append("excerpt_overlap")
            src = evidence.sources.get(link.get("source_id"), {})
            if p_locator and src.get("url") == p_url and normalize(link.get("locator", "")) == p_locator:
                rules.append("source_locator_equal")
        for rule in dict.fromkeys(rules):
            flags.append({"claim_id": claim["id"], "rule": rule})
    return flags
