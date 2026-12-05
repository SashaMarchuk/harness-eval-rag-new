from dataclasses import dataclass, fields
from pathlib import Path

import pytest

from mnv.chunking import Chunk, chunk_utterances
from mnv.ingest import read_txt


@dataclass(frozen=True)
class U:
    # Stands in for the reader's utterance (ticket #4 decision 3: build utterances in the test).
    speaker: str
    start_seconds: int | float
    text: str


def words(n: int, word: str = "w") -> str:
    return " ".join([word] * n)


def test_tracer_end_to_end_chunks_carry_all_fields():
    utterances = [
        U("Anna", 5, "Morning everyone"),
        U("Marco", 21, "On onboarding"),
        U("Anna", 48, "Good"),
    ]

    chunks = chunk_utterances(utterances, "2026-11-03-weekly-sync")

    assert chunks == [
        Chunk(
            meeting_id="2026-11-03-weekly-sync",
            speakers=["Anna", "Marco"],
            start_seconds=5,
            text="Morning everyone On onboarding Good",
        )
    ]


def test_chunk_fields_are_exactly_the_four_ticket_fields():
    assert [f.name for f in fields(Chunk)] == ["meeting_id", "speakers", "start_seconds", "text"]


def test_meeting_id_is_kept_on_every_chunk():
    meeting_id = Path("data/2026-11-03-weekly-sync.txt").stem
    utterances = [U("A", 0, words(50)), U("B", 10, words(50)), U("A", 20, words(50))]

    chunks = chunk_utterances(utterances, meeting_id)

    assert len(chunks) == 2
    assert all(c.meeting_id == "2026-11-03-weekly-sync" for c in chunks)


def test_empty_input_gives_no_chunks():
    assert chunk_utterances([], "m") == []


def test_group_consecutive_utterances_while_at_most_120_words():
    utterances = [U("A", i * 10, words(40)) for i in range(4)]

    chunks = chunk_utterances(utterances, "m")

    assert [c.start_seconds for c in chunks] == [0, 30]
    assert len(chunks[0].text.split()) == 120


def test_boundary_exactly_120_words_stays_one_chunk():
    chunks = chunk_utterances([U("A", 1, words(60)), U("B", 2, words(60))], "m")

    assert len(chunks) == 1
    assert len(chunks[0].text.split()) == 120


def test_boundary_121_words_starts_new_chunk():
    chunks = chunk_utterances([U("A", 1, words(60)), U("B", 2, words(61))], "m")

    assert [c.start_seconds for c in chunks] == [1, 2]
    assert [c.speakers for c in chunks] == [["A"], ["B"]]
    assert chunks[0].text == words(60)


def test_boundary_word_count_splits_on_any_whitespace():
    irregular = "  ".join(["w"] * 30) + "\t" + "\n".join(["w"] * 30)

    chunks = chunk_utterances([U("A", 1, irregular), U("B", 2, words(60))], "m")

    assert len(chunks) == 1


def test_never_split_each_utterance_text_whole_in_one_chunk():
    sizes = [50, 50, 50, 130, 10, 70, 70]
    utterances = [U("A", i * 10, words(n, f"u{i}")) for i, n in enumerate(sizes)]

    chunks = chunk_utterances(utterances, "m")

    assert [c.start_seconds for c in chunks] == [0, 20, 30, 40, 60]
    assert " ".join(c.text for c in chunks) == " ".join(u.text for u in utterances)
    for i in range(len(sizes)):
        holders = [c for c in chunks if f"u{i}" in c.text.split()]
        assert len(holders) == 1


OVERSIZE = words(125, "x")


@pytest.mark.parametrize(
    ("utterances", "starts"),
    [
        ([U("A", 0, OVERSIZE), U("B", 1, words(10))], [0, 1]),
        ([U("A", 0, words(10)), U("B", 1, OVERSIZE), U("C", 2, words(10))], [0, 1, 2]),
        ([U("A", 0, words(10)), U("B", 1, OVERSIZE)], [0, 1]),
    ],
    ids=["first", "middle", "last"],
)
def test_oversize_utterance_is_own_chunk(utterances, starts):
    chunks = chunk_utterances(utterances, "m")

    assert [c.start_seconds for c in chunks] == starts
    assert [c.text for c in chunks].count(OVERSIZE) == 1


def test_time_gap_does_not_break_chunk():
    chunks = chunk_utterances([U("A", 0, words(10)), U("A", 7200, words(10))], "m")

    assert [c.start_seconds for c in chunks] == [0]


def test_speaker_turn_does_not_break_chunk():
    utterances = [U(s, i, words(10)) for i, s in enumerate("ABAB")]

    chunks = chunk_utterances(utterances, "m")

    assert len(chunks) == 1
    assert chunks[0].speakers == ["A", "B"]


def test_speakers_unique_in_order_of_first_appearance():
    utterances = [U(s, i, words(5)) for i, s in enumerate("BABCA")]

    chunks = chunk_utterances(utterances, "m")

    assert len(chunks) == 1
    assert chunks[0].speakers == ["B", "A", "C"]


def test_speakers_computed_per_chunk():
    utterances = [
        U("A", 0, words(60)),
        U("B", 1, words(60)),
        U("B", 2, words(60)),
        U("C", 3, words(60)),
    ]

    chunks = chunk_utterances(utterances, "m")

    assert [c.speakers for c in chunks] == [["A", "B"], ["B", "C"]]
    assert chunks[0].speakers is not chunks[1].speakers


def test_start_seconds_is_first_utterance_start():
    utterances = [U("A", 30.5, words(10)), U("B", 10, words(10)), U("C", 50, words(110))]

    chunks = chunk_utterances(utterances, "m")

    assert [c.start_seconds for c in chunks] == [30.5, 50]


def test_blank_utterance_first_is_skipped():
    chunks = chunk_utterances([U("Ghost", 0, ""), U("A", 10, "hello")], "m")

    assert chunks == [Chunk("m", ["A"], 10, "hello")]


@pytest.mark.parametrize(
    "blank",
    ["", " ", "   ", "\t\n", "\u00a0\u3000"],
    ids=["empty", "space", "spaces", "tab_newline", "unicode_spaces"],
)
def test_blank_utterance_in_the_middle_adds_nothing(blank):
    utterances = [U("A", 1, "one"), U("Ghost", 2, blank), U("B", 3, "two")]

    chunks = chunk_utterances(utterances, "m")

    assert chunks == [Chunk("m", ["A", "B"], 1, "one two")]


def test_blank_utterance_last_adds_nothing():
    chunks = chunk_utterances([U("A", 1, "one"), U("Ghost", 2, " ")], "m")

    assert chunks == [Chunk("m", ["A"], 1, "one")]


def test_all_blank_utterances_give_no_chunks():
    utterances = [U("Ghost", 0, ""), U("Ghost", 5, "  "), U("Ghost", 9, "\n")]

    assert chunk_utterances(utterances, "m") == []


@pytest.mark.parametrize(
    ("second", "expected"),
    [
        (
            words(60),
            [Chunk("m", ["A", "B"], 1, words(120))],
        ),
        (
            words(61),
            [Chunk("m", ["A"], 1, words(60)), Chunk("m", ["B"], 3, words(61))],
        ),
    ],
    ids=["exactly_120", "121"],
)
def test_blank_utterance_does_not_shift_120_word_boundary(second, expected):
    utterances = [U("A", 1, words(60)), U("Ghost", 2, "   "), U("B", 3, second)]

    assert chunk_utterances(utterances, "m") == expected


@pytest.mark.parametrize("text", ["ok", "?", "  ok  "], ids=["short", "punctuation", "padded"])
def test_non_blank_utterance_is_chunked_unchanged(text):
    chunks = chunk_utterances([U("A", 7, text)], "m")

    assert chunks == [Chunk("m", ["A"], 7, text)]


DATA_DIR = Path(__file__).resolve().parent.parent / "data"


# Runs the real reader on the real sample; the blank tests above use synthetic utterances.
def test_weekly_sync_is_chunked():
    path = DATA_DIR / "2026-11-03-weekly-sync.txt"

    chunks = chunk_utterances(read_txt(path).utterances, path.stem)

    assert chunks
    for chunk in chunks:
        assert chunk.meeting_id == "2026-11-03-weekly-sync"
        assert len(chunk.speakers) >= 1
        assert type(chunk.start_seconds) is int
    assert [c.start_seconds for c in chunks] == [5, 181]
