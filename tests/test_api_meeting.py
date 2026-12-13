"""Tests for API-002: GET /api/meetings/<id>.

The requirement text lives in openspec/specs/api/spec.md.
"""

import json
import re
import shutil
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from mnv.api import INDEX_UNAVAILABLE, create_app
from mnv.chunking import chunk_utterances
from mnv.index import IndexBuildError, build_index, index_folder, save_index
from mnv.ingest import Utterance, read_transcript

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def write(path: Path, lines: list[str]) -> None:
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def client_for(folder: Path, tmp_path: Path) -> TestClient:
    index_folder(folder, tmp_path / "index")
    return TestClient(create_app(tmp_path / "index"))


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


@pytest.mark.parametrize("meeting_id", ["no-such-meeting", "2026-11-03-weekly-sync.txt"])
def test_no_such_meeting_returns_404(client, meeting_id):
    response = client.get(f"/api/meetings/{meeting_id}")

    assert response.status_code == 404
    assert response.json() == {"detail": "meeting not found"}


def test_meeting_without_utterances_returns_empty_list(tmp_path):
    """SRC-009: mnv index refuses a title-only file, so the API still serves an index row
    without utterances, but that row is now built directly with build_index."""
    folder = tmp_path / "t"
    folder.mkdir()
    write(folder / "a.txt", ["# A", "[00:00:01] Ann: Hello"])
    write(folder / "e.txt", ["# Only title"])
    with pytest.raises(IndexBuildError, match=re.escape("cannot read e.txt: no utterances")):
        index_folder(folder, tmp_path / "refused")

    hello = [Utterance("Ann", 1, "Hello")]
    index = build_index(
        [("a.txt", chunk_utterances(hello, "a")), ("e.txt", [])],
        {"a.txt": "A", "e.txt": "Only title"},
        {"a.txt": hello},
    )
    save_index(index, tmp_path / "index")

    response = TestClient(create_app(tmp_path / "index")).get("/api/meetings/e")

    assert response.status_code == 200
    assert response.json() == {"meeting_id": "e", "title": "Only title", "utterances": []}


@pytest.mark.parametrize("meeting_id", ["2026-11-17-incident-retro", "n", "b"])
def test_missing_title_falls_back_to_meeting_id(tmp_path, meeting_id):
    folder = tmp_path / "t"
    folder.mkdir()
    shutil.copy(DATA_DIR / "2026-11-17-incident-retro.vtt", folder)
    write(folder / "n.txt", ["[00:00:01] Ann: No title line"])
    write(folder / "b.txt", ["#", "[00:00:01] Bo: Bare title line"])

    response = client_for(folder, tmp_path).get(f"/api/meetings/{meeting_id}")

    assert response.status_code == 200
    assert response.json()["title"] == meeting_id


def test_utterances_keep_transcript_order_not_time_order(tmp_path):
    folder = tmp_path / "t"
    folder.mkdir()
    write(
        folder / "m.txt",
        [
            "# T",
            "[00:00:30] A: third by clock",
            "[00:00:10] B: first by clock",
            "[00:00:20] C: second",
        ],
    )
    (folder / "v.vtt").write_text(
        "WEBVTT\n\n"
        "00:00:30.000 --> 00:00:31.000\n<v A>late cue\n\n"
        "00:00:05.000 --> 00:00:06.000\n<v B>early cue\n",
        encoding="utf-8",
    )
    client = client_for(folder, tmp_path)

    def pairs(meeting_id):
        body = client.get(f"/api/meetings/{meeting_id}").json()
        return [(u["speaker"], u["start_seconds"]) for u in body["utterances"]]

    assert pairs("m") == [("A", 30), ("B", 10), ("C", 20)]
    assert pairs("v") == [("A", 30), ("B", 5)]


@pytest.mark.parametrize(
    "contents",
    [
        None,  # no index folder at all
        "{not json",
        '{"version": 1, "meetings": [{"meeting_id": "x"}]}',
        '{"version": 2, "meetings": [{"meeting_id": "x", "title": null}]}',
        "[]",
    ],
    ids=["missing", "not-json", "version-1", "row-without-utterances", "wrong-shape"],
)
def test_index_unavailable_returns_503(tmp_path, contents):
    index_dir = tmp_path / "index"
    if contents is not None:
        index_dir.mkdir()
        (index_dir / "index.json").write_text(contents, encoding="utf-8")

    response = TestClient(create_app(index_dir)).get("/api/meetings/x")

    assert response.status_code == 503
    assert response.json() == {"detail": INDEX_UNAVAILABLE}
    assert "Errno" not in response.text
    assert str(tmp_path) not in response.text


@pytest.mark.parametrize(
    "meetings",
    [
        {},
        [{"meeting_id": 1, "title": "Meeting", "utterances": []}],
        [{"meeting_id": "x", "title": 7, "utterances": []}],
        [{"meeting_id": "x", "title": "Meeting", "utterances": {}}],
        [
            {
                "meeting_id": "x",
                "title": "Meeting",
                "utterances": [{"speaker": "Ann", "start_seconds": "1", "text": "Hello"}],
            }
        ],
    ],
    ids=["meeting-object", "invalid-id", "invalid-title", "utterance-object", "string-seconds"],
)
def test_index_with_invalid_field_types_returns_503(tmp_path, meetings):
    (tmp_path / "index.json").write_text(
        json.dumps({"version": 2, "meetings": meetings}), encoding="utf-8"
    )

    response = TestClient(create_app(tmp_path)).get("/api/meetings/x")

    assert response.status_code == 503
    assert response.json() == {"detail": INDEX_UNAVAILABLE}


MIXED_UTTERANCES = [
    Utterance("Anna", 5, "first"),
    Utterance(None, None, "second"),
    Utterance("Omar", None, "third"),
]


def save_mixed_meeting(index_dir: Path) -> dict:
    """Save meeting `mixed` with a timed, a speakerless untimed and a named untimed utterance."""
    index = build_index(
        [("mixed.txt", chunk_utterances(MIXED_UTTERANCES, "mixed"))],
        {"mixed.txt": "Mixed"},
        {"mixed.txt": MIXED_UTTERANCES},
    )
    save_index(index, index_dir)
    return index


def test_null_speaker_and_time_are_shown_as_unknown_and_dashes(tmp_path):
    """ING-002: a null speaker is Unknown, a null start stays null and its time is --:--:--."""
    save_mixed_meeting(tmp_path / "index")

    response = TestClient(create_app(tmp_path / "index")).get("/api/meetings/mixed")

    assert response.status_code == 200
    assert response.json() == {
        "meeting_id": "mixed",
        "title": "Mixed",
        "utterances": [
            {"speaker": "Anna", "start_seconds": 5, "time": "00:00:05", "text": "first"},
            {"speaker": "Unknown", "start_seconds": None, "time": "--:--:--", "text": "second"},
            {"speaker": "Omar", "start_seconds": None, "time": "--:--:--", "text": "third"},
        ],
    }
    assert "00:00:00" not in response.text


@pytest.mark.parametrize(
    ("field", "value"),
    [("speaker", 5), ("start_seconds", "5"), ("start_seconds", -1), ("start_seconds", True)],
    ids=["number-speaker", "string-start", "negative-start", "bool-start"],
)
def test_utterance_with_wrong_speaker_or_start_type_returns_503(tmp_path, field, value):
    """ING-002 allows only null as a missing speaker or start; other wrong values give 503."""
    utterances = [Utterance("Anna", 5, "first")]
    index = build_index(
        [("timed.txt", chunk_utterances(utterances, "timed"))], {}, {"timed.txt": utterances}
    )
    index["meetings"][0]["utterances"][0][field] = value
    save_index(index, tmp_path / "index")

    response = TestClient(create_app(tmp_path / "index")).get("/api/meetings/timed")

    assert response.status_code == 503
    assert response.json() == {"detail": INDEX_UNAVAILABLE}


def write_speakerless_folder(folder: Path) -> Path:
    """A WebVTT cue without a voice tag and a TXT file with plain paragraphs (ING-002)."""
    folder.mkdir()
    (folder / "retro.vtt").write_text(
        "WEBVTT\n\n00:00:05.000 --> 00:00:06.000\nJust text\n", encoding="utf-8"
    )
    write(
        folder / "notes.txt",
        ["The budget review moved to Friday.", "", "We agreed to ship the dashboard next sprint."],
    )
    return folder


def test_real_reader_nulls_show_unknown_and_dashes(tmp_path):
    """ING-002: real reader output with no speaker or time reaches the API as Unknown,
    start_seconds null and --:--:--; a cue keeps its time."""
    index_folder(write_speakerless_folder(tmp_path / "t"), tmp_path / "index")
    client = TestClient(create_app(tmp_path / "index"))

    cue = client.get("/api/search", params={"q": "just text"})
    assert cue.status_code == 200
    assert cue.json() == [
        {
            "meeting_id": "retro",
            "title": "retro",
            "speaker": "Unknown",
            "start_seconds": 5,
            "time": "00:00:05",
            "snippet": "Just text",
        }
    ]

    (paragraph,) = client.get("/api/search", params={"q": "budget"}).json()
    assert paragraph["meeting_id"] == "notes"
    assert (paragraph["speaker"], paragraph["start_seconds"], paragraph["time"]) == (
        "Unknown",
        None,
        "--:--:--",
    )

    meeting = client.get("/api/meetings/notes")
    assert meeting.status_code == 200
    assert meeting.json() == {
        "meeting_id": "notes",
        "title": "notes",
        "utterances": [
            {
                "speaker": "Unknown",
                "start_seconds": None,
                "time": "--:--:--",
                "text": "The budget review moved to Friday.",
            },
            {
                "speaker": "Unknown",
                "start_seconds": None,
                "time": "--:--:--",
                "text": "We agreed to ship the dashboard next sprint.",
            },
        ],
    }
