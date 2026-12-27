"""Tests for SRCH-001: the mnv search command.

The requirement text lives in openspec/specs/search/spec.md.

SRCH-002 (`mnv search --limit N`) is specified in the same file.

ING-002 (openspec/changes/add-providers-and-readers/specs/ingest/spec.md, scenario "A cue
without a speaker"): a transcript without a speaker or time is indexed with JSON null, and
only mnv search shows it as Unknown and --:--:--.
"""

import json
import shutil
import unicodedata
from pathlib import Path

import pytest

from mnv.chunking import Chunk
from mnv.cli import main
from mnv.index import build_index, save_index
from mnv.search import SNIPPET_CHARS

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

SCENARIO_OUTPUT = (
    "1. 2026-11-17-incident-retro, Priya, 00:00:04\n"
    "   This is the retro for the outage on November 15th. The API was down for 47 minutes. "
    "The database ran out of connections. A new batch job opened a connection...\n"
)


def copy_data(root: Path) -> Path:
    return Path(shutil.copytree(DATA_DIR, root / "data"))


def enter_work(tmp_path: Path, monkeypatch) -> Path:
    work = tmp_path / "work"
    work.mkdir()
    monkeypatch.chdir(work)
    return work


def test_search_outage_cites_incident_retro_first(tmp_path, monkeypatch, capsys):
    copy_data(tmp_path)
    monkeypatch.chdir(tmp_path)

    assert main(["index", "data"]) == 0
    capsys.readouterr()

    assert main(["search", "database connections outage"]) == 0
    captured = capsys.readouterr()
    assert captured.out == SCENARIO_OUTPUT
    assert captured.err == ""


def test_search_missing_index_is_a_clear_error(tmp_path, monkeypatch, capsys):
    work = enter_work(tmp_path, monkeypatch)

    assert main(["search", "outage"]) == 1
    captured = capsys.readouterr()
    assert captured.err.startswith("mnv: error:")
    assert captured.err.count("\n") == 1
    assert captured.err.endswith("\n")
    assert "index/index.json" in captured.err
    assert "mnv index" in captured.err
    assert captured.out == ""
    assert not (work / "index").exists()


@pytest.mark.parametrize(
    "kind",
    [
        pytest.param("invalid_json", id="invalid_json"),
        pytest.param("index_path_is_a_folder", id="index_path_is_a_folder"),
    ],
)
def test_search_invalid_index_file_is_a_clear_error(tmp_path, monkeypatch, capsys, kind):
    work = enter_work(tmp_path, monkeypatch)
    target = work / "index" / "index.json"
    if kind == "invalid_json":
        target.parent.mkdir()
        target.write_bytes(b"{not json")
    else:
        # A folder at the path is the portable way to get a read error (chmod is ignored by root).
        target.mkdir(parents=True)

    assert main(["search", "outage"]) == 1
    captured = capsys.readouterr()
    assert captured.err.startswith("mnv: error:")
    assert captured.err.count("\n") == 1
    assert captured.err.endswith("\n")
    assert "index/index.json" in captured.err
    assert captured.out == ""


def test_search_prints_best_first_with_citations(tmp_path, monkeypatch, capsys):
    copy_data(tmp_path)
    monkeypatch.chdir(tmp_path)
    assert main(["index", "data"]) == 0
    capsys.readouterr()

    assert main(["search", "the"]) == 0
    captured = capsys.readouterr()

    lines = captured.out.splitlines()
    assert len(lines) == 8
    assert lines[0::2] == [
        "1. 2026-11-17-incident-retro, Priya, 00:00:04",
        "2. 2026-11-10-product-review, Lena, 00:00:03",
        "3. 2026-11-03-weekly-sync, Anna, 00:00:05",
        "4. 2026-11-03-weekly-sync, Anna, 00:03:01",
    ]
    for snippet_line in lines[1::2]:
        assert snippet_line.startswith("   ")
        assert len(snippet_line) <= 3 + SNIPPET_CHARS
    assert lines[1] == SCENARIO_OUTPUT.splitlines()[1]
    assert captured.err == ""


@pytest.mark.parametrize(
    "query",
    [
        pytest.param("zzzz", id="unknown_word"),
        pytest.param("", id="empty"),
        pytest.param("!!!", id="punctuation"),
    ],
)
def test_search_no_match_prints_message(tmp_path, monkeypatch, capsys, query):
    copy_data(tmp_path)
    monkeypatch.chdir(tmp_path)
    assert main(["index", "data"]) == 0
    capsys.readouterr()

    assert main(["search", query]) == 0
    captured = capsys.readouterr()
    assert captured.out == "no matches found\n"
    assert captured.err == ""


def test_search_output_has_no_control_characters(tmp_path, monkeypatch, capsys):
    # SRC-006: a TXT speaker label must be a name, so "Ann\x1b[31m\x7f:" is no longer a speaker
    # line. The control-character speaker now comes from a WebVTT voice tag, which has no
    # label rule; the expected output is unchanged.
    work = enter_work(tmp_path, monkeypatch)
    data = work / "data"
    data.mkdir()
    (data / "incident retro\x9b31m.vtt").write_text(
        "WEBVTT\n\n00:00:04.000 --> 00:00:05.000\n"
        "<v Ann\x1b[31m\x7f>the \x1b[31m outage\x1b[0m bell\x07 \x9b31m ended\n",
        encoding="utf-8",
    )
    assert main(["index", "data"]) == 0
    capsys.readouterr()

    assert main(["search", "outage"]) == 0
    captured = capsys.readouterr()

    assert captured.out == (
        "1. incident retro 31m, Ann [31m , 00:00:04\n"
        "   the  [31m outage [0m bell   31m ended\n"
    )
    assert not [ch for ch in captured.out.replace("\n", "") if unicodedata.category(ch) == "Cc"]
    assert captured.err == ""


def test_search_limit_one_prints_only_the_first_result(tmp_path, monkeypatch, capsys):
    copy_data(tmp_path)
    monkeypatch.chdir(tmp_path)
    assert main(["index", "data"]) == 0
    capsys.readouterr()

    assert main(["search", "the"]) == 0
    first = capsys.readouterr().out.splitlines()[:2]

    assert main(["search", "the", "--limit", "1"]) == 0
    captured = capsys.readouterr()
    assert captured.out == "\n".join(first) + "\n"
    assert first[0] == "1. 2026-11-17-incident-retro, Priya, 00:00:04"
    assert captured.err == ""


def save_many(root: Path, count: int = 25) -> None:
    # Every chunk matches "alpha", and there are more matches than the largest limit (20).
    chunks = [Chunk("m", ["Ann"], 10 * i, f"alpha {i}") for i in range(count)]
    save_index(build_index([("m.txt", chunks)]), root / "index")


def headers(out: str) -> list[str]:
    return [line for line in out.splitlines() if not line.startswith("   ")]


def test_search_without_limit_prints_5_results(tmp_path, monkeypatch, capsys):
    save_many(tmp_path)
    monkeypatch.chdir(tmp_path)

    assert main(["search", "alpha"]) == 0
    captured = capsys.readouterr()
    assert [h.split(".", 1)[0] for h in headers(captured.out)] == ["1", "2", "3", "4", "5"]
    assert len(captured.out.splitlines()) == 10
    assert captured.err == ""


@pytest.mark.parametrize("n", range(1, 21))
def test_search_limit_prints_at_most_n(tmp_path, monkeypatch, capsys, n):
    save_many(tmp_path)
    monkeypatch.chdir(tmp_path)

    assert main(["search", "alpha", "--limit", str(n)]) == 0
    captured = capsys.readouterr()
    assert [h.split(".", 1)[0] for h in headers(captured.out)] == [
        str(rank) for rank in range(1, n + 1)
    ]
    assert captured.err == ""


def test_search_limit_with_leading_zero_is_accepted(tmp_path, monkeypatch, capsys):
    save_many(tmp_path)
    monkeypatch.chdir(tmp_path)

    assert main(["search", "alpha", "--limit", "05"]) == 0
    captured = capsys.readouterr()
    assert [h.split(".", 1)[0] for h in headers(captured.out)] == ["1", "2", "3", "4", "5"]


@pytest.mark.parametrize(
    "value",
    [
        pytest.param("0", id="zero"),
        pytest.param("21", id="twenty_one"),
        pytest.param("abc", id="abc"),
        pytest.param("2.5", id="two_point_five"),
        pytest.param("-1", id="minus_one"),
        pytest.param("", id="empty"),
        pytest.param("+5", id="plus_sign"),
        pytest.param(" 5", id="leading_space"),
        pytest.param("1_0", id="underscore"),
        pytest.param("٥", id="arabic_indic_digit"),
    ],
)
def test_search_bad_limit_is_a_usage_error(tmp_path, monkeypatch, capsys, value):
    copy_data(tmp_path)
    monkeypatch.chdir(tmp_path)
    assert main(["index", "data"]) == 0
    capsys.readouterr()

    with pytest.raises(SystemExit) as exc:
        main(["search", "the", "--limit", value])
    assert exc.value.code == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "Check mnv search --help." in captured.err
    assert "argument --limit" in captured.err


def test_search_bad_limit_is_checked_before_the_index(tmp_path, monkeypatch, capsys):
    enter_work(tmp_path, monkeypatch)

    with pytest.raises(SystemExit) as exc:
        main(["search", "outage", "--limit", "0"])
    assert exc.value.code == 2
    captured = capsys.readouterr()
    assert "Check mnv search --help." in captured.err
    assert "mnv: error: no index" not in captured.err
    assert captured.out == ""


def write_speakerless_folder(root: Path) -> Path:
    """A WebVTT cue without a voice tag and a TXT file with plain paragraphs (ING-002)."""
    folder = root / "data"
    folder.mkdir()
    (folder / "retro.vtt").write_text(
        "WEBVTT\n\n00:00:05.000 --> 00:00:06.000\nJust text\n", encoding="utf-8"
    )
    (folder / "notes.txt").write_text(
        "The budget review moved to Friday.\n\nWe agreed to ship the dashboard next sprint.\n",
        encoding="utf-8",
    )
    return folder


def test_cue_without_a_speaker_is_indexed_as_null_and_searched_as_unknown(
    tmp_path, monkeypatch, capsys
):
    # ING-002 scenario "A cue without a speaker", end to end through mnv index and mnv search.
    work = enter_work(tmp_path, monkeypatch)
    write_speakerless_folder(work)

    assert main(["index", "data"]) == 0
    captured = capsys.readouterr()
    saved = (work / "index" / "index.json").read_text(encoding="utf-8")
    index = json.loads(saved)
    assert captured.out == (
        f"meetings: 2\nchunks: {index['num_chunks']}\nsaved: index/index.json\n"
    )
    assert captured.err == ""

    # The saved index keeps JSON null; the display word and the fake time are never stored.
    assert "Unknown" not in saved
    assert "--:--:--" not in saved
    rows = {row["meeting_id"]: row for row in index["meetings"]}
    assert rows["retro"]["utterances"] == [
        {"speaker": None, "start_seconds": 5, "text": "Just text"}
    ]
    chunks = {chunk["meeting_id"]: chunk for chunk in index["chunks"]}
    assert chunks["retro"]["speakers"] == [None]
    assert chunks["retro"]["start_seconds"] == 5
    assert chunks["notes"]["speakers"] == [None]
    assert chunks["notes"]["start_seconds"] is None
    assert [u["start_seconds"] for u in rows["notes"]["utterances"]] == [None, None]

    assert main(["search", "just text"]) == 0
    captured = capsys.readouterr()
    assert captured.out == "1. retro, Unknown, 00:00:05\n   Just text\n"
    assert captured.err == ""

    assert main(["search", "budget"]) == 0
    captured = capsys.readouterr()
    assert captured.out.splitlines()[0] == "1. notes, Unknown, --:--:--"
    assert "budget review moved to Friday." in captured.out.splitlines()[1]
    assert captured.err == ""
