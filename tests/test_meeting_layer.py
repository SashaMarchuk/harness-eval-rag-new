from pathlib import Path
from unittest.mock import Mock

import numpy as np
import pytest

from mnv.embeddings import get_embedder
from mnv.ingest import Transcript, Utterance, read_transcript
from mnv.layers import build_meeting_layers

DATA = Path(__file__).resolve().parents[1] / "data"


def test_weekly_meeting():
    path = DATA / "2026-11-03-weekly-sync.txt"
    transcript = read_transcript(path)
    backend = Mock(wraps=get_embedder("hash"))
    _, segments, meeting = build_meeting_layers(path.stem, transcript, backend)

    assert meeting.meeting_id == path.stem
    assert meeting.title == "Weekly sync — 2026-11-03"
    assert meeting.date == "2026-11-03"
    assert meeting.participants == ["Anna", "Marco", "Priya"]
    assert meeting.duration_seconds == 260
    assert meeting.segment_ids == [path.stem + suffix for suffix in ("#s01", "#s02", "#s03")]
    assert meeting.segment_ids == [s.segment_id for s in segments]
    assert all(s.meeting_id == meeting.meeting_id for s in segments)

    by_start = {u.start_seconds: u.text for u in transcript.utterances}
    expected = " ".join(by_start[t] for t in (5, 62, 104))
    assert meeting.summary == expected
    batch = [f"Weekly sync — 2026-11-03. {expected}"]
    backend.embed.assert_called_with(batch)
    np.testing.assert_array_equal(meeting.embedding, get_embedder("hash").embed(batch)[0])


def test_webvtt_meeting():
    path = DATA / "2026-11-17-incident-retro.vtt"
    _, _, meeting = build_meeting_layers(path.stem, read_transcript(path), get_embedder("hash"))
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
    _, _, meeting = build_meeting_layers(meeting_id, transcript, get_embedder("hash"))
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
    _, _, meeting = build_meeting_layers("sync", transcript, get_embedder("hash"))
    assert meeting.duration_seconds == 10
    assert meeting.participants == ["Ana", "Pat", "Mo"]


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
    _, _, meeting = build_meeting_layers("sync", transcript, get_embedder("hash"))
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
    _, _, meeting = build_meeting_layers("sync", transcript, get_embedder("hash"))
    assert meeting.summary == " ".join(texts[:3])
