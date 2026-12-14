from pathlib import Path
from unittest.mock import Mock

import numpy as np
import pytest

from mnv.embeddings import get_embedder
from mnv.ingest import (
    Transcript,
    Utterance,
    parse_transcript_bytes,
    parse_txt,
    read_transcript,
)
from mnv.layers import build_meeting_layers

DATA = Path(__file__).resolve().parents[1] / "data"


def test_weekly_meeting():
    path = DATA / "2026-11-03-weekly-sync.txt"
    transcript = read_transcript(path)
    backend = Mock(wraps=get_embedder("hash"))
    layers = build_meeting_layers(path.stem, transcript, backend)
    segments, meeting = layers.segments, layers.meeting

    assert meeting.meeting_id == path.stem
    assert meeting.title == "Weekly sync — 2026-11-03"
    assert meeting.date == "2026-11-03"
    assert meeting.participants == ["Anna", "Marco", "Priya"]
    assert meeting.duration_seconds == 260
    # LAY-006 "The sample meetings": one segment.
    assert meeting.segment_ids == [path.stem + "#s01"]
    assert meeting.segment_ids == [s.segment_id for s in segments]
    assert all(s.meeting_id == meeting.meeting_id for s in segments)

    by_start = {u.start_seconds: u.text for u in transcript.utterances}
    expected = " ".join(by_start[t] for t in (5, 62, 104))
    assert meeting.summary == expected
    batch = [f"Weekly sync — 2026-11-03. {expected}"]
    backend.embed.assert_called_with(batch)
    # LAY-006: utterances, windows, meeting; a segment vector is not embedded.
    assert backend.embed.call_count == 3
    np.testing.assert_array_equal(meeting.embedding, get_embedder("hash").embed(batch)[0])


def test_webvtt_meeting():
    path = DATA / "2026-11-17-incident-retro.vtt"
    meeting = build_meeting_layers(path.stem, read_transcript(path), get_embedder("hash")).meeting
    assert meeting.title == path.stem
    assert meeting.participants == ["Priya", "Omar", "Anna"]


@pytest.mark.parametrize(
    ("meeting_id", "expected_date"),
    [
        ("2024-02-29-sync", "2024-02-29"),
        ("2023-02-29-sync", None),
        ("sync-2024-02-29", None),
        ("20240229", None),
        ("2024-W09-4", None),
        ("2024-2-29", None),
    ],
)
def test_date_prefix_and_empty_title(meeting_id, expected_date):
    transcript = Transcript("", [Utterance("Mo", 0, "hello")])
    meeting = build_meeting_layers(meeting_id, transcript, get_embedder("hash")).meeting
    assert meeting.date == expected_date
    assert meeting.title == meeting_id


def test_metadata_uses_retained_turns_in_stable_time_order():
    transcript = Transcript(None, [
        Utterance("Mo", 10, "later"),
        Utterance("Ana", 5, "first"),
        Utterance("Pat", 5, "second"),
        Utterance("Ana", 8, "again"),
        Utterance("Lee", 20, " "),
    ])
    meeting = build_meeting_layers("sync", transcript, get_embedder("hash")).meeting
    assert meeting.duration_seconds == 10
    assert meeting.participants == ["Ana", "Pat", "Mo"]


@pytest.mark.parametrize(
    ("header", "expected_date"),
    [("# Planning\n2026-11-10\n\n", "2026-11-10"), ("# Planning\n\n", "2026-11-03")],
    ids=["header-date-wins", "file-name-date"],
)
def test_meeting_date_comes_from_the_reader(header, expected_date):
    """SRC-008: a header date wins over the file name date."""
    raw = (header + "[00:00:01] Ana: hello there\n[00:00:05] Mo: budget is fine\n").encode()
    transcript = parse_transcript_bytes(raw, filename="2026-11-03-x.txt", meeting_id="2026-11-03-x")
    meeting = build_meeting_layers("2026-11-03-x", transcript, get_embedder("hash")).meeting
    assert meeting.date == expected_date


def test_null_speakers_and_times_stay_null_in_meeting_metadata():
    """ING-002: null speakers stay None entries.

    LAY-003 and D-13: the duration is the start of the last timed utterance in record order.
    """
    transcript = Transcript(None, [
        Utterance(None, 5, "opening words"),
        Utterance("Anna", None, "untimed words"),
        Utterance(None, 30, "closing words"),
    ])
    layers = build_meeting_layers("sync", transcript, get_embedder("hash"))
    segments, meeting = layers.segments, layers.meeting
    assert meeting.participants == [None, "Anna"]
    assert [segment.speakers for segment in segments] == [[None, "Anna"]]
    assert meeting.duration_seconds == 30

    untimed = Transcript(None, [Utterance("Anna", None, "one"), Utterance(None, None, "two")])
    meeting = build_meeting_layers("sync", untimed, get_embedder("hash")).meeting
    assert meeting.duration_seconds is None
    assert meeting.participants == ["Anna", None]


def test_duration_is_last_timed_start_in_record_order():
    """LAY-003 and D-13: starts [30, None, 5] keep source order, so the duration is 5."""
    transcript = Transcript(None, [
        Utterance("Ana", 30, "later"),
        Utterance(None, None, "untimed"),
        Utterance("Mo", 5, "earlier"),
    ])
    meeting = build_meeting_layers("sync", transcript, get_embedder("hash")).meeting
    assert meeting.duration_seconds == 5


@pytest.mark.parametrize(
    ("texts", "expected_summary"),
    [
        (["one"], "one"),
        (["one", "two"], "one two"),
        (["the", "to", "a", "an"], "the to a"),
        (["blue", "red", "red red", "green"], "blue red red red"),
    ],
)
def test_extractive_selection(texts, expected_summary):
    transcript = Transcript(None, [Utterance("Mo", i, text) for i, text in enumerate(texts)])
    meeting = build_meeting_layers("sync", transcript, get_embedder("hash")).meeting
    assert meeting.summary == expected_summary


@pytest.mark.parametrize("texts", [[], [" ", "\t"]])
def test_empty_transcript_rejected_before_embedding(texts):
    transcript = Transcript(None, [Utterance("Mo", i, text) for i, text in enumerate(texts)])
    backend = Mock(spec=get_embedder("hash"))
    with pytest.raises(ValueError, match="no nonblank utterances"):
        build_meeting_layers("sync", transcript, backend)
    backend.embed.assert_not_called()


def test_summary_prefers_earlier_turns_across_tied_topics():
    texts = [
        "turn3 topic3", "turn5 topic0", "turn4 topic2", "turn0 topic0",
        "turn2 topic3", "turn1 topic2", "turn6 topic1",
    ]
    transcript = Transcript(None, [Utterance("Mo", i, text) for i, text in enumerate(texts)])
    meeting = build_meeting_layers("sync", transcript, get_embedder("hash")).meeting
    assert meeting.summary == " ".join(texts[:3])


def test_summary_four_way_hash_tie():
    groups = [
        "morning everyone three items today onboarding flow billing bug q4",
        "hiring plan new welcome email went out friday open rate",
        "41 percent far good any complaints about verification link two",
        "users said expired fast valid 15 now suggest 24 hours",
    ]
    counts = [5, 1, 2, 3, 4, 5, 6, 7, 8, 9]
    texts = [
        " ".join(word for word, count in zip(group.split(), counts, strict=True)
                 for _ in range(count))
        for group in groups
    ]
    transcript = parse_txt("\n".join(f"[00:00:0{i}] Anna: {text}" for i, text in enumerate(texts)))
    meeting = build_meeting_layers("sync", transcript, get_embedder("hash")).meeting
    assert meeting.summary == " ".join(texts[:3])


@pytest.mark.parametrize(
    ("vectors", "expected"),
    [
        ([[1, 0], [1, 0], [1, 0], [1, 2**-149]], "first second fourth"),
        ([[1, 0], [0, 1], [-1, 0], [0, -1]], "first second third"),
    ],
    ids=["subnormal-breaks-cutoff-tie", "opposite-vectors-cancel"],
)
def test_summary_float32_scores(vectors, expected):
    texts = ["first", "second", "third", "fourth"]
    transcript = Transcript(None, [Utterance("Mo", i, text) for i, text in enumerate(texts)])
    backend = Mock(spec=get_embedder("hash"))
    backend.embed.side_effect = [
        np.array(vectors, dtype=np.float32),
        np.zeros((1, 2), dtype=np.float32),
        np.zeros((1, 2), dtype=np.float32),
    ]
    meeting = build_meeting_layers("sync", transcript, backend).meeting
    assert meeting.summary == expected
