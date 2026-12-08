from pathlib import Path

import numpy as np
import pytest

from mnv.embeddings import get_embedder
from mnv.ingest import Transcript, Utterance, read_transcript
from mnv.layers import build_layers


def assert_records(meeting, transcript, backend, items, segments):
    kept = [u for u in transcript.utterances if u.text.strip()]
    ordered = sorted(enumerate(kept, 1), key=lambda pair: pair[1].start_seconds)
    assert len(items) == len(ordered)
    for item, (position, source) in zip(items, ordered, strict=True):
        assert item.utterance_id == f"{meeting}#u{position:04}"
        assert item.position == position
        assert item.meeting_id == meeting
        assert (item.speaker, item.start_seconds, item.text) == (
            source.speaker, source.start_seconds, source.text
        )
        np.testing.assert_allclose(item.embedding, backend.embed([source.text])[0])

    assert [uid for s in segments for uid in s.utterance_ids] == [i.utterance_id for i in items]
    by_id = {item.utterance_id: item for item in items}
    for pos, segment in enumerate(segments, 1):
        members = [by_id[uid] for uid in segment.utterance_ids]
        assert segment.position == pos
        assert segment.segment_id == f"{meeting}#s{pos:02}"
        assert segment.meeting_id == meeting
        assert all(item.segment_id == segment.segment_id for item in members)
        assert segment.speakers == list(dict.fromkeys(i.speaker for i in members))
        assert segment.start_seconds == members[0].start_seconds
        assert segment.last_start_seconds == members[-1].start_seconds
        assert segment.text == " ".join(i.text for i in members)
        np.testing.assert_allclose(segment.embedding, backend.embed([segment.text])[0])


def test_short_transcript_layers(tmp_path):
    path = tmp_path / "short.txt"
    path.write_text("[00:00:02] Ana: tea\n[00:00:01] Mo: jam\n[00:00:02] Mo: bread\n")
    transcript = read_transcript(path)
    backend = get_embedder("hash")
    items, segments = build_layers(path.stem, transcript, backend)
    assert len(segments) == 1
    assert_records(path.stem, transcript, backend, items, segments)


@pytest.mark.parametrize("texts", [
    [], [" ", "\t"], ["the"], [" hi ", "   ", "the"],
    ["red", "blue", "cyan", "price", "refund"],
])
def test_filter_and_short_meetings(texts):
    transcript = Transcript(None, [Utterance("Mo", i, t) for i, t in enumerate(texts)])
    backend = get_embedder("hash")
    items, segments = build_layers("m", transcript, backend)
    assert len(segments) == int(any(t.strip() for t in texts))
    assert_records("m", transcript, backend, items, segments)
