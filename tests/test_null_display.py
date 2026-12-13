"""Tests for ING-002: a null speaker shows as Unknown and a null time as --:--:--.

The requirement text lives in openspec/changes/add-providers-and-readers/specs/ingest/spec.md.
Every output that shows a speaker or a time (here `mnv search`, the HTTP API and the web page)
shows a missing value with the display text only; the data keeps null. A missing time is
never shown or served as 0, 00:00:00 or a #t-0 link, which would be a false citation.

The indexes are built by hand with build_index and save_index, so no reader is involved.
"""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import mnv.search as search_module
from mnv.api import create_app
from mnv.chunking import Chunk
from mnv.cli import main
from mnv.index import build_index, save_index
from mnv.ingest import Utterance


def save_meeting(
    index_dir: Path,
    speakers: list,
    start,
    text: str = "zebra crossing notes",
    meeting_id: str = "m",
) -> None:
    """Save an index with one meeting (title M), one chunk and one matching utterance."""
    file_name = f"{meeting_id}.txt"
    chunk = Chunk(meeting_id, speakers, start, text)
    index = build_index(
        [(file_name, [chunk])],
        {file_name: "M"},
        {file_name: [Utterance(speakers[0], start, text)]},
    )
    save_index(index, index_dir)


@pytest.fixture
def null_index(tmp_path) -> Path:
    """A working folder whose ./index holds one speakerless, untimed chunk of meeting m."""
    save_meeting(tmp_path / "index", [None], None)
    return tmp_path


def test_format_time_shows_a_missing_time_as_dashes():
    """ING-002: a null time is shown as --:--:--; a real time keeps hh:mm:ss."""
    assert search_module.format_time(None) == "--:--:--"
    assert search_module.format_time(3723) == "01:02:03"
    assert search_module.NO_TIME == "--:--:--"


def test_display_speaker_shows_a_missing_speaker_as_unknown():
    """ING-002: a null speaker is shown as Unknown; a name is shown unchanged."""
    assert search_module.display_speaker(None) == "Unknown"
    assert search_module.display_speaker("Anna") == "Anna"
    assert search_module.UNKNOWN_SPEAKER == "Unknown"


def test_cli_search_shows_unknown_and_dashes(null_index, monkeypatch, capsys):
    """ING-002: mnv search cites a speakerless, untimed hit as Unknown, --:--:--."""
    monkeypatch.chdir(null_index)

    assert main(["search", "zebra"]) == 0
    captured = capsys.readouterr()

    assert captured.out == "1. m, Unknown, --:--:--\n   zebra crossing notes\n"
    assert "00:00:00" not in captured.out
    assert captured.err == ""


def test_api_search_keeps_null_start_and_shows_display_text(null_index):
    """ING-002: /api/search returns Unknown, a JSON null start and --:--:--, never 0."""
    client = TestClient(create_app(null_index / "index"))

    response = client.get("/api/search", params={"q": "zebra"})

    assert response.status_code == 200
    assert response.json() == [
        {
            "meeting_id": "m",
            "title": "M",
            "speaker": "Unknown",
            "start_seconds": None,
            "time": "--:--:--",
            "snippet": "zebra crossing notes",
        }
    ]
    assert '"start_seconds":null' in response.text.replace(" ", "")
    assert "00:00:00" not in response.text


def test_search_page_links_an_untimed_hit_without_fragment(null_index):
    """ING-002: the search page shows Unknown and --:--:-- and links without a #t- fragment."""
    client = TestClient(create_app(null_index / "index"))

    response = client.get("/", params={"q": "zebra"})

    assert response.status_code == 200
    body = response.text
    assert '<span class="speaker">Unknown</span>' in body
    assert '<span class="time">--:--:--</span>' in body
    assert 'href="/meetings/m"' in body
    assert "#t-" not in body
    assert "00:00:00" not in body


def test_first_named_speaker_is_cited_even_with_a_null_after_it(tmp_path, monkeypatch, capsys):
    """ING-002: a chunk whose speakers list starts with a name cites that name."""
    save_meeting(tmp_path / "index", ["Anna", None], 7)
    monkeypatch.chdir(tmp_path)
    client = TestClient(create_app(tmp_path / "index"))

    assert main(["search", "zebra"]) == 0
    assert capsys.readouterr().out.splitlines()[0] == "1. m, Anna, 00:00:07"
    result = client.get("/api/search", params={"q": "zebra"}).json()[0]
    assert (result["speaker"], result["start_seconds"], result["time"]) == ("Anna", 7, "00:00:07")
    page = client.get("/", params={"q": "zebra"}).text
    assert '<span class="speaker">Anna</span>' in page
    assert 'href="/meetings/m#t-7"' in page
