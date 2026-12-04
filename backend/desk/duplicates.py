"""The duplicate flag and the already-in-evidence refusal.

A proposal is flagged as a duplicate of a claim when its statement or quote matches the claim's (text_equal,
excerpt_equal, excerpt_overlap). A shared locator on the same source (source_locator_equal) is not a match by itself:
two different quotes often sit in the same paragraph. It is reported only alongside one of the other rules.

A proposal that exactly restates a claim from the same source (text_equal or excerpt_equal, on a claim that cites the
proposal's URL) is already in the evidence; submit refuses it. Everything else that matches is flagged and queued.
"""
from __future__ import annotations
from .evidence_ref import Evidence
from .textnorm import normalize

MIN_OVERLAP_CHARS = 25
MATCH_RULES = ("excerpt_equal", "text_equal", "excerpt_overlap")  # any one of these makes a duplicate flag
RULES = MATCH_RULES + ("source_locator_equal",)  # source_locator_equal only ever accompanies a match rule
EXACT_RULES = ("excerpt_equal", "text_equal")


def excerpts_overlap(a: str, b: str) -> bool:
    """The excerpt_overlap test, on normalized excerpts: not equal, one contains the other, both at least 25 characters.

    Shared by the duplicate flag and the already-proposed refusal, so the two cannot drift apart.
    """
    return bool(a and b) and a != b and min(len(a), len(b)) >= MIN_OVERLAP_CHARS and (a in b or b in a)


def _claim_rules(proposal: dict, claim: dict, evidence: Evidence) -> tuple[list[str], list[str]]:
    """(all rules that hold for this claim, the exact rules that hold on a link citing the proposal's URL)."""
    p_excerpt = normalize(proposal.get("excerpt", ""))
    p_text = normalize(proposal.get("text", ""))
    p_locator = normalize(proposal.get("locator", ""))
    p_url = (proposal.get("source") or {}).get("url", "")
    text_equal = bool(p_text) and normalize(claim.get("text", "")) == p_text
    rules: list[str] = ["text_equal"] if text_equal else []
    same_source_exact: list[str] = []
    for link in claim.get("sources", []):
        same_url = bool(p_url) and evidence.sources.get(link.get("source_id"), {}).get("url") == p_url
        c_excerpt = normalize(link.get("excerpt") or "")
        if p_excerpt and c_excerpt:
            if p_excerpt == c_excerpt:
                rules.append("excerpt_equal")
                if same_url:
                    same_source_exact.append("excerpt_equal")
            elif excerpts_overlap(p_excerpt, c_excerpt):
                rules.append("excerpt_overlap")
        if same_url:
            if text_equal:
                same_source_exact.append("text_equal")
            if p_locator and normalize(link.get("locator", "")) == p_locator:
                rules.append("source_locator_equal")
    return list(dict.fromkeys(rules)), list(dict.fromkeys(same_source_exact))


def find_duplicates(proposal: dict, evidence: Evidence) -> list[dict]:
    """Return [{claim_id, rule}] for every existing claim the proposal restates. Empty means none found."""
    flags: list[dict] = []
    for claim in evidence.claims:
        rules, _ = _claim_rules(proposal, claim, evidence)
        if not any(r in MATCH_RULES for r in rules):
            continue  # a locator match alone is not a duplicate
        flags.extend({"claim_id": claim["id"], "rule": r} for r in rules)
    return flags


def already_in_evidence(proposal: dict, evidence: Evidence) -> dict | None:
    """The first claim that cites the proposal's URL and has the same text or the same excerpt there, else None.

    Returns {claim_id, rules}. excerpt_overlap never counts here; a near match is flagged and queued instead.
    """
    for claim in evidence.claims:
        _, exact = _claim_rules(proposal, claim, evidence)
        if exact:
            return {"claim_id": claim["id"], "rules": exact}
    return None
