from dataclasses import dataclass, fields
from pathlib import Path

from mnv.chunking import Chunk, chunk_utterances


@dataclass(frozen=True)
class U:
    # Stands in for the reader's utterance (ticket #4 decision 3: build utterances in the test).
    speaker: str
    start_seconds: int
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
