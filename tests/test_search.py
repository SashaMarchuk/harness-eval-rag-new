"""Tests for SRCH-001: BM25 ranking, citations and formatting.

The requirement text lives in openspec/specs/search/spec.md.
"""

from pathlib import Path

import pytest

from mnv.chunking import Chunk, chunk_utterances
from mnv.index import build_index, collect_transcripts
from mnv.ingest import read_transcript
from mnv.search import (
    MAX_RESULTS,
    SNIPPET_CHARS,
    Hit,
    format_hit,
    format_time,
    make_snippet,
    search,
)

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
def test_sample_ranking_matches_hand_computation(query, expected_citations, expected_scores):
    index = build_index([
        (path.name, chunk_utterances(read_transcript(path).utterances, path.stem))
        for path in collect_transcripts(DATA_DIR)
    ])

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
    assert [hit.start_seconds for hit in search(index, "alpha", limit=6)] == [0, 10, 20, 30, 40, 50]


def test_ties_are_stable_when_query_terms_are_reordered():
    chunks = [
        Chunk("m", ["Ann"], 0, "alpha beta gamma gamma"),
        Chunk("m", ["Bo"], 10, "alpha alpha beta gamma"),
    ]
    index = build_index([("m.txt", chunks)])

    forward = search(index, "alpha beta gamma")
    backward = search(index, "gamma beta alpha")

    assert citations(forward) == [("m", 0), ("m", 10)]
    assert backward == forward
    assert forward[0].score == forward[1].score


def test_repeated_query_words_count_once():
    index = tiny_index()

    assert search(index, "outage outage OUTAGE") == search(index, "outage")


def test_query_uses_the_index_tokenizer():
    index = tiny_index()

    hits = search(index, "Database, OUTAGE!")

    assert hits == search(index, "database outage")
    assert hits


@pytest.mark.parametrize(
    ("seconds", "expected"),
    [
        pytest.param(0, "00:00:00", id="zero"),
        pytest.param(4, "00:00:04", id="four_seconds"),
        pytest.param(181, "00:03:01", id="three_minutes_one"),
        pytest.param(3599, "00:59:59", id="last_second_of_hour"),
        pytest.param(3600, "01:00:00", id="one_hour"),
        pytest.param(360005, "100:00:05", id="over_99_hours"),
    ],
)
def test_format_time(seconds, expected):
    assert format_time(seconds) == expected


def test_snippet_keeps_short_text_and_collapses_whitespace():
    assert make_snippet("short  text\n here") == "short text here"

    text = " ".join(["word"] * 32)
    assert len(text) == 159
    assert make_snippet(text) == text


def test_snippet_cuts_long_text_at_a_word_boundary():
    assert SNIPPET_CHARS == 160
    exact = "a" * 156 + " end"
    assert len(exact) == 160
    assert make_snippet(exact) == exact
    assert make_snippet(exact + "s") == "a" * 156 + "..."

    snippet = make_snippet(" ".join(["word"] * 100))

    assert snippet == " ".join(["word"] * 31) + "..."
    assert len(snippet) == 157


def test_hit_cites_first_speaker_and_chunk_start():
    hits = search(tiny_index(), "fix")

    assert [(h.meeting_id, h.speaker, h.start_seconds, h.snippet) for h in hits] == [
        ("a", "Ann", 30, "The outage, the fix!"),
        ("b", "Cy", 5, "Fix-it: DB_pool 80%"),
    ]
    assert [h.score for h in hits] == pytest.approx([0.470003629, 0.422475172], abs=1e-9)


def test_format_hit_prints_citation_then_snippet():
    hit = Hit("m", "Ann", 181, "hello there", 1.0)

    assert format_hit(2, hit) == "2. m, Ann, 00:03:01\n   hello there"


@pytest.mark.parametrize(
    "query",
    [
        pytest.param("", id="empty"),
        pytest.param("   ", id="spaces"),
        pytest.param("!!!", id="punctuation"),
        pytest.param("zzzz", id="unknown_word"),
    ],
)
def test_no_query_token_gives_no_hits(query):
    assert search(tiny_index(), query) == []


def test_limit_returns_up_to_limit_results():
    chunks = [Chunk("m", ["Ann"], 10 * i, "alpha") for i in range(7)]
    index = build_index([("m.txt", chunks)])

    assert [hit.start_seconds for hit in search(index, "alpha", limit=7)] == [
        0,
        10,
        20,
        30,
        40,
        50,
        60,
    ]
    assert [hit.start_seconds for hit in search(index, "alpha", limit=1)] == [0]


def test_default_results_are_a_prefix_of_a_larger_limit():
    chunks = [Chunk("m", ["Ann"], 10 * i, "alpha") for i in range(7)]
    index = build_index([("m.txt", chunks)])

    assert search(index, "alpha", limit=7)[:5] == search(index, "alpha")
    assert len(search(index, "alpha")) == 5
