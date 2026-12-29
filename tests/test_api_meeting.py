"""Tests for API-002: GET /api/meetings/<id>.

The requirement text lives in openspec/specs/api/spec.md.
"""

import re
import shutil
from contextlib import closing
from pathlib import Path

import duckdb
import pytest
from fastapi.testclient import TestClient
from test_api import damage_store, write_damaged_index
from test_ingest_docx import _docx

from mnv.api import INDEX_UNAVAILABLE, create_app
from mnv.cli import main
from mnv.config import load_config
from mnv.ingest import read_transcript
from mnv.store import STORE_FILE, StoreError, ingest

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def write(path: Path, lines: list[str]) -> None:
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def client_for(folder: Path, tmp_path: Path) -> TestClient:
    ingest(folder, tmp_path / "index", "hash")
    return TestClient(create_app(tmp_path / "index"))


@pytest.fixture
def client(tmp_path):
    ingest(DATA_DIR, tmp_path / "index", "hash")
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


def title_only_client(tmp_path: Path) -> TestClient:
    """SRC-009 rejects title-only files. Exercise a stored meeting with no utterances directly."""
    folder = tmp_path / "t"
    folder.mkdir()
    write(folder / "a.txt", ["# A", "[00:00:01] Ann: Hello"])
    write(folder / "e.txt", ["# Only title"])
    with pytest.raises(StoreError, match=re.escape("cannot read e.txt: no utterances")):
        ingest(folder, tmp_path / "refused", "hash")

    client = client_for(folder / "a.txt", tmp_path)
    with closing(duckdb.connect(str(tmp_path / "index" / STORE_FILE))) as conn:
        conn.execute("""
            INSERT INTO meetings SELECT 'e', 'Only title', NULL, [], NULL, '', [], [],
                'e.txt', 'title-only', NULL, embedding FROM meetings WHERE meeting_id='a'
        """)
    return client


def test_meeting_without_utterances_returns_empty_list(tmp_path):
    response = title_only_client(tmp_path).get("/api/meetings/e")

    assert response.status_code == 200
    assert response.json() == {"meeting_id": "e", "title": "Only title", "utterances": []}


def test_docx_and_markdown_searches_open_ordered_utterances(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    Path("mnv.yaml").write_text(
        "models: {embed: {type: hash}}\n"
        "language: {mode: multilingual}\n"
        "sources: {team: {type: folder, path: t, suffixes: [.docx, .md]}}\n"
        "collections: {team: {}}\n"
        "routing: {rules: [{source: team, collection: team}]}\n"
    )
    folder = tmp_path / "t"
    folder.mkdir()
    (folder / "budget.docx").write_bytes(_docx(
        "Budget", "[00:00:15] Ann: Review the budget forecast", "[00:00:30] Bo: Approved"
    ))
    write(folder / "launch.md", [
        "# Launch", "[00:00:05] Cam: Confirm the release calendar", "[00:00:10] Dee: Friday"
    ])
    assert main(["sync"]) == 0
    assert main(["build"]) == 0
    client = TestClient(create_app(config=load_config()))
    legacy = tmp_path / "index" / "index.json"
    legacy.write_bytes(b"invalid")
    for query, name in (("budget forecast", "budget.docx"), ("release calendar", "launch.md")):
        transcript = read_transcript(folder / name)
        response = client.get("/api/search", params={"q": query})
        assert response.status_code == 200
        result, = [hit for hit in response.json() if hit["meeting_id"] == Path(name).stem]
        assert query in result["snippet"]
        opened = client.get("/api/meetings/" + result["meeting_id"])
        assert opened.status_code == 200
        assert opened.json()["title"] == transcript.title
        rows = opened.json()["utterances"]
        assert len(rows) == 2
        assert [(row["speaker"], row["start_seconds"], row["text"]) for row in rows] == [
            (u.speaker, u.start_seconds, u.text) for u in transcript.utterances
        ]
    assert legacy.read_bytes() == b"invalid"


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
    "damage", ["missing_file", "not_database", "missing_version", "missing_meetings", "json_list"]
)
def test_index_unavailable_returns_503(tmp_path, damage):
    index_dir = tmp_path / "index"
    write_damaged_index(index_dir, damage)

    response = TestClient(create_app(index_dir)).get("/api/meetings/x")

    assert response.status_code == 503
    assert response.json() == {"detail": INDEX_UNAVAILABLE}
    assert "Errno" not in response.text
    assert str(tmp_path) not in response.text


@pytest.mark.parametrize(
    "sql",
    [
        "DROP TABLE meetings",
        "CREATE OR REPLACE TABLE meetings AS SELECT * EXCLUDE (meeting_id) FROM meetings",
        "ALTER TABLE meetings ALTER title TYPE INTEGER USING 7",
        "DROP TABLE utterances",
        "ALTER TABLE utterances ALTER start_seconds TYPE VARCHAR USING '1'",
    ],
    ids=["meeting-object", "invalid-id", "invalid-title", "utterance-object", "string-seconds"],
)
def test_index_with_invalid_field_types_returns_503(tmp_path, sql):
    damage_store(tmp_path, sql)
    response = TestClient(create_app(tmp_path)).get("/api/meetings/x")

    assert response.status_code == 503
    assert response.json() == {"detail": INDEX_UNAVAILABLE}


def save_mixed_meeting(index_dir: Path, *, fourth=False) -> None:
    """Build a store with timed and untimed rows, including a missing speaker."""
    source = index_dir.parent / "mixed.txt"
    lines = ["# Mixed", "[00:00:05] Anna: first", "Ben: second", "Omar: third"]
    if fourth:
        lines.append("[00:00:05] Bo: fourth")
    write(source, lines)
    ingest(source, index_dir, "hash")
    with closing(duckdb.connect(str(index_dir / STORE_FILE))) as conn:
        conn.execute("UPDATE utterances SET speaker=NULL WHERE text='second'")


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
    "sql",
    [
        "ALTER TABLE utterances ALTER speaker TYPE INTEGER USING 5",
        "ALTER TABLE utterances ALTER start_seconds TYPE VARCHAR USING '5'",
        "UPDATE utterances SET start_seconds=-1",
        "ALTER TABLE utterances ALTER start_seconds TYPE BOOLEAN USING true",
    ],
    ids=["number-speaker", "string-start", "negative-start", "bool-start"],
)
def test_utterance_with_wrong_speaker_or_start_type_returns_503(tmp_path, sql):
    damage_store(tmp_path / "index", sql)
    response = TestClient(create_app(tmp_path / "index")).get("/api/meetings/x")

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
    ingest(write_speakerless_folder(tmp_path / "t"), tmp_path / "index", "hash")
    client = TestClient(create_app(tmp_path / "index"))

    cue = client.get("/api/search", params={"q": "just text"})
    assert cue.status_code == 200
    assert len(cue.json()) == 2
    assert cue.json()[:1] == [
        {
            "meeting_id": "retro",
            "title": "retro",
            "position": 1,
            "speaker": "Unknown",
            "start_seconds": 5,
            "time": "00:00:05",
            "snippet": "Just text",
        }
    ]

    paragraph = client.get("/api/search", params={"q": "budget"}).json()[0]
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
