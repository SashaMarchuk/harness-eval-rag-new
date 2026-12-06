"""Tests for API-002: GET /api/meetings/<id>.

The requirement text lives in openspec/changes/add-web-ui/specs/api/spec.md.
"""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from mnv.api import create_app
from mnv.index import index_folder
from mnv.ingest import read_transcript

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


@pytest.fixture
def client(tmp_path):
    index_folder(DATA_DIR, tmp_path / "index")
    return TestClient(create_app(tmp_path / "index"))


def test_known_meeting_returns_title_and_every_utterance(client):
    response = client.get("/api/meetings/2026-11-03-weekly-sync")

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"meeting_id", "title", "utterances"}
    assert body["meeting_id"] == "2026-11-03-weekly-sync"
    assert body["title"] == "Weekly sync — 2026-11-03"
    utterances = body["utterances"]
    for utterance in utterances:
        assert set(utterance) == {"speaker", "start_seconds", "time", "text"}
    assert (utterances[0]["speaker"], utterances[0]["start_seconds"]) == ("Anna", 5)
    assert utterances[0]["time"] == "00:00:05"
    assert (utterances[-1]["speaker"], utterances[-1]["start_seconds"]) == ("Anna", 260)
    assert utterances[-1]["time"] == "00:04:20"

    expected = read_transcript(DATA_DIR / "2026-11-03-weekly-sync.txt").utterances
    assert len(expected) == 13
    assert [(u["speaker"], u["start_seconds"], u["text"]) for u in utterances] == [
        (u.speaker, u.start_seconds, u.text) for u in expected
    ]
