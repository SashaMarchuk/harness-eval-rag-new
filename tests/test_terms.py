"""SEM-002 keyword terms build: fold, keyword tokens and the terms and term_docs tables.

Ranking (BM25) is phase 40. Per D-10 the `mnv find` scenarios (Cyrillic keywords, accent
folding, offline and locked) are checked here on the terms table and the window rows.
"""

import pytest

from mnv.terms import fold, keyword_tokens, term_rows


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        pytest.param("Йосип", ["иосип"], id="capital-yosyp"),
        pytest.param("йосип", ["иосип"], id="lower-yosyp"),
        pytest.param("РЕЛІЗ", ["реліз"], id="upper-reliz"),
        pytest.param("п'ятницю", ["п", "ятницю"], id="apostrophe-splits"),
        pytest.param("café", ["cafe"], id="nfc-cafe"),
        pytest.param("café", ["cafe"], id="nfd-cafe"),
        pytest.param("ﬁle", ["file"], id="fi-ligature"),
    ],
)
def test_fold_and_keyword_tokens(text: str, expected: list[str]) -> None:
    assert keyword_tokens(text) == expected


def test_fold_keeps_case_and_drops_combining_marks() -> None:
    assert fold("Йосип café") == "Иосип cafe"


def test_term_rows_counts_and_sorts() -> None:
    assert term_rows("window", "m#w0001", "b a b") == (
        [("window", "m#w0001", "a", 1), ("window", "m#w0001", "b", 2)],
        3,
    )


def test_term_rows_of_text_without_tokens() -> None:
    assert term_rows("utterance", "m#u0001", "... —") == ([], 0)
