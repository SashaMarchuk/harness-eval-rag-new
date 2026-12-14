"""Keyword terms of layer items for the store's keyword table (SEM-002).

The requirement text is in
openspec/changes/add-collections-and-hybrid-search/specs/semantic-search/spec.md.
"""

import unicodedata
from collections import Counter

from mnv.index import tokenize


def fold(text: str) -> str:
    """Remove accents: NFKD, then drop every combining mark. Case is left to `tokenize`."""
    return "".join(
        char for char in unicodedata.normalize("NFKD", text) if not unicodedata.combining(char)
    )


def keyword_tokens(text: str) -> list[str]:
    """Fold before tokenizing, so a combining mark never splits a word."""
    return tokenize(fold(text))


def term_rows(
    item_type: str, item_id: str, text: str
) -> tuple[list[tuple[str, str, str, int]], int]:
    """Return `(item_type, item_id, term, tf)` rows sorted by term and the document length."""
    tokens = keyword_tokens(text)
    counts = Counter(tokens)
    rows = [(item_type, item_id, term, counts[term]) for term in sorted(counts)]
    return rows, len(tokens)
