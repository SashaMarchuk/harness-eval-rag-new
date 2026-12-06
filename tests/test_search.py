"""Tests for SRCH-001: BM25 ranking, citations and formatting.

The requirement text lives in openspec/changes/add-search-core/specs/search/spec.md.
"""

from pathlib import Path

import pytest

from mnv.chunking import Chunk
from mnv.index import build_index, index_folder
from mnv.search import MAX_RESULTS, search

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

# Hand-built chunks, so ranking needs no reader. The expected scores were computed by hand.
A = [
    Chunk("a", ["Ann"], 0, "Database database outage"),
    Chunk("a", ["Ann", "Bo"], 30, "The outage, the fix!"),
]
B = [Chunk("b", ["Cy"], 5, "Fix-it: DB_pool 80%")]


def tiny_index() -> dict:
    return build_index([("a.txt", A), ("b.vtt", B)])


def citations(hits) -> list[tuple[str, int]]:
    return [(hit.meeting_id, hit.start_seconds) for hit in hits]


def test_scores_match_hand_computation():
    index = tiny_index()

    hits = search(index, "outage")
    assert citations(hits) == [("a", 0), ("a", 30)]
    assert [hit.score for hit in hits] == pytest.approx([0.529581554, 0.470003629], abs=1e-9)

    hits = search(index, "database")
    assert citations(hits) == [("a", 0)]
    assert [hit.score for hit in hits] == pytest.approx([1.523618257], abs=1e-9)

    hits = search(index, "database outage")
    assert citations(hits) == [("a", 0), ("a", 30)]
    assert [hit.score for hit in hits] == pytest.approx([2.053199811, 0.470003629], abs=1e-9)


@pytest.mark.parametrize(
    ("query", "expected_citations", "expected_scores"),
    [
        pytest.param(
            "database connections outage",
            [("2026-11-17-incident-retro", 4)],
            [3.564613224],
            id="outage_scenario",
        ),
        pytest.param(
            "billing",
            [("2026-11-03-weekly-sync", 5), ("2026-11-03-weekly-sync", 181)],
            [0.918206156, 0.835224999],
            id="billing",
        ),
        pytest.param(
            "status page",
            [("2026-11-17-incident-retro", 4), ("2026-11-10-product-review", 3)],
            [3.138725901, 0.661999484],
            id="status_page",
        ),
        pytest.param(
            "the",
            [
                ("2026-11-17-incident-retro", 4),
                ("2026-11-10-product-review", 3),
                ("2026-11-03-weekly-sync", 5),
                ("2026-11-03-weekly-sync", 181),
            ],
            [0.233560492, 0.226725545, 0.220021306, 0.207617895],
            id="the",
        ),
    ],
)
def test_sample_ranking_matches_hand_computation(
    tmp_path, query, expected_citations, expected_scores
):
    index = index_folder(DATA_DIR, tmp_path / "index")

    hits = search(index, query)

    assert citations(hits) == expected_citations
    assert [hit.score for hit in hits] == pytest.approx(expected_scores, abs=1e-9)


def test_ties_break_by_chunk_index():
    index = build_index(
        [("m.txt", [Chunk("m", ["Ann"], 0, "alpha gamma"), Chunk("m", ["Bo"], 10, "beta gamma")])]
    )

    forward = search(index, "beta alpha")
    backward = search(index, "alpha beta")

    assert [hit.start_seconds for hit in forward] == [0, 10]
    assert [hit.start_seconds for hit in backward] == [0, 10]
    assert forward[0].score == forward[1].score


def test_results_are_capped_at_max_results():
    chunks = [Chunk("m", ["Ann"], 10 * i, "alpha") for i in range(7)]
    index = build_index([("m.txt", chunks)])

    hits = search(index, "alpha")

    assert MAX_RESULTS == 5
    assert [hit.start_seconds for hit in hits] == [0, 10, 20, 30, 40]


def test_repeated_query_words_count_once():
    index = tiny_index()

    assert search(index, "outage outage OUTAGE") == search(index, "outage")


def test_query_uses_the_index_tokenizer():
    index = tiny_index()

    hits = search(index, "Database, OUTAGE!")

    assert hits == search(index, "database outage")
    assert hits
