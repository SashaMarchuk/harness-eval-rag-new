from pathlib import Path
from unittest.mock import Mock

import numpy as np

from mnv.embeddings import get_embedder
from mnv.ingest import read_transcript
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
