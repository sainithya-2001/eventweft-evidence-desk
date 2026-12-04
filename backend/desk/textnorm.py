"""Text normalization used by the verbatim-quote check and by duplicate matching."""
from __future__ import annotations

import re
import unicodedata

_WS = re.compile(r"\s+")


def normalize(text: str) -> str:
    """NFC, then every run of whitespace (including U+00A0) becomes one space, then strip.
    Case, punctuation and quote marks are kept: a quote must match the page, not approximately."""
    return _WS.sub(" ", unicodedata.normalize("NFC", text or "")).strip()


def quote_in_text(excerpt: str, page_text: str) -> bool:
    needle = normalize(excerpt)
    return bool(needle) and needle in normalize(page_text)
