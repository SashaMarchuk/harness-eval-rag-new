"""Tests for SRCH-001: the mnv search command.

The requirement text lives in openspec/specs/search/spec.md.

SRCH-002 (`mnv search --limit N`) is specified in the same file.

ING-002 (openspec/changes/add-providers-and-readers/specs/ingest/spec.md, scenario "A cue
without a speaker"): a transcript without a speaker or time is indexed with SQL null, and
only mnv search shows it as Unknown and --:--:--.
"""

import json
import shutil
import unicodedata
from pathlib import Path

import duckdb
import pytest

from mnv.cli import main
from mnv.search import SNIPPET_CHARS

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

SCENARIO_OUTPUT = (
    "1. 2026-11-17-incident-retro, Omar, 00:00:13, position 2\n"
    "   The database ran out of connections. A new batch job opened a connection per row.\n"
)


def copy_data(root: Path) -> Path:
    return Path(shutil.copytree(DATA_DIR, root / "data"))


@pytest.mark.parametrize("length", [160, 161])
def test_citation_starts_with_long_first_word(tmp_path, monkeypatch, capsys, length):
    monkeypatch.chdir(tmp_path)
    word = "a" * length
    Path("sync.txt").write_text(f"[00:00:01] Ada: {word}\n")
    assert main(["ingest", "sync.txt", "--embedder", "hash"]) == 0
    capsys.readouterr()
    assert main(["search", word]) == 0
    snippet = capsys.readouterr().out.splitlines()[1].strip()
    assert len(snippet) == 160
    assert snippet == (word if length == 160 else word[:157] + "...")


def enter_work(tmp_path: Path, monkeypatch) -> Path:
    work = tmp_path / "work"
    work.mkdir()
    monkeypatch.chdir(work)
    return work


@pytest.mark.model
def test_search_outage_cites_incident_retro_first(tmp_path, monkeypatch, capsys, offline_network):
    monkeypatch.delenv("MNV_EMBEDDER", raising=False)
    from mnv import embeddings, semantic, store

    def cached(alias, **kwargs):
        return embeddings.get_embedder(alias, local_files_only=True, quiet=True)

    monkeypatch.setattr(semantic, "get_embedder", cached)
    monkeypatch.setattr(store, "get_embedder", cached)
    copy_data(tmp_path)
    monkeypatch.chdir(tmp_path)

    assert main(["index", "data"]) == 0
    capsys.readouterr()

    assert main(["search", "database connections outage"]) == 0
    captured = capsys.readouterr()
    assert captured.out.startswith(SCENARIO_OUTPUT)
    assert captured.err == ""


def test_cli_search_and_find_accept_long_queries(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    assert main(["ingest", str(DATA_DIR)]) == 0
    query = "status page " + "outage " * 600
    assert len(query) > 4000
    for command in ("find", "search"):
        capsys.readouterr()
        assert main([command, query]) == 0
        assert "2026-11-17-incident-retro" in capsys.readouterr().out


def test_search_matches_find_status(tmp_path, monkeypatch, capsys):
    copy_data(tmp_path)
    monkeypatch.chdir(tmp_path)
    assert main(["ingest", "data", "--store", "index"]) == 0
    legacy = Path("index/index.json")
    legacy.write_bytes(b"invalid")
    capsys.readouterr()
    assert main(["find", "status", "--limit", "5", "--json"]) == 0
    hits = json.loads(capsys.readouterr().out)["results"]
    assert main(["search", "status", "--limit", "5"]) == 0
    output = capsys.readouterr()
    assert output.err == ""
    assert legacy.read_bytes() == b"invalid"
    expected = [(hit["meeting_id"], hit["citation"]["start_seconds"]) for hit in hits]
    actual = []
    for line in headers(output.out):
        meeting, _, time, position = line.split(". ", 1)[1].split(", ")
        assert position == f"position {hits[len(actual)]['citation']['position']}"
        hours, minutes, seconds = map(int, time.split(":"))
        actual.append((meeting, hours * 3600 + minutes * 60 + seconds))
    assert actual == expected
    assert len(actual) == 3


def test_search_reads_configured_store(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    Path("mnv.yaml").write_text("index_dir: custom\n")
    assert main(["ingest", str(DATA_DIR), "--store", "custom"]) == 0
    capsys.readouterr()
    assert main(["search", "status", "--limit", "1"]) == 0
    output = capsys.readouterr()
    assert output.err == ""
    assert len(output.out.splitlines()) == 2
    assert main(["find", "status", "--limit", "1", "--json"]) == 0
    hit, = json.loads(capsys.readouterr().out)["results"]
    assert output.out.startswith(f"1. {hit['meeting_id']}, ")


def test_search_missing_index_is_a_clear_error(tmp_path, monkeypatch, capsys):
    work = enter_work(tmp_path, monkeypatch)

    assert main(["search", "outage"]) == 1
    captured = capsys.readouterr()
    assert captured.err.startswith("mnv: error:")
    assert captured.err.count("\n") == 1
    assert captured.err.endswith("\n")
    assert str(tmp_path / "mnv-home/layers.duckdb") in captured.err
    assert "mnv ingest" in captured.err
    assert captured.out == ""
    assert not (work / "index").exists()
    assert not (tmp_path / "mnv-home").exists()


@pytest.mark.parametrize(
    "kind",
    [
        pytest.param("invalid_database", id="invalid_database"),
        pytest.param("index_path_is_a_folder", id="index_path_is_a_folder"),
    ],
)
def test_search_invalid_index_file_is_a_clear_error(tmp_path, monkeypatch, capsys, kind):
    enter_work(tmp_path, monkeypatch)
    target = tmp_path / "mnv-home" / "layers.duckdb"
    if kind == "invalid_database":
        target.parent.mkdir()
        target.write_bytes(b"not a database")
    else:
        # A folder at the path is the portable way to get a read error (chmod is ignored by root).
        target.mkdir(parents=True)

    assert main(["search", "outage"]) == 1
    captured = capsys.readouterr()
    assert captured.err.startswith("mnv: error:")
    assert captured.err.count("\n") == 1
    assert captured.err.endswith("\n")
    assert str(tmp_path / "mnv-home/layers.duckdb") in captured.err
    assert captured.out == ""


def test_search_prints_best_first_with_citations(tmp_path, monkeypatch, capsys):
    copy_data(tmp_path)
    monkeypatch.chdir(tmp_path)
    assert main(["index", "data"]) == 0
    capsys.readouterr()

    assert main(["search", "the"]) == 0
    captured = capsys.readouterr()

    lines = captured.out.splitlines()
    assert len(lines) == 6
    assert main(["find", "the", "--json"]) == 0
    hits = json.loads(capsys.readouterr().out)["results"]
    assert lines[0::2] == [
        f"{rank}. {hit['meeting_id']}, {hit['citation']['speaker']}, "
        f"{hit['citation']['start_time']}, position {hit['citation']['position']}"
        for rank, hit in enumerate(hits, 1)
    ]
    for snippet_line in lines[1::2]:
        assert snippet_line.startswith("   ")
        assert len(snippet_line) <= 3 + SNIPPET_CHARS
    assert captured.err == ""


@pytest.mark.parametrize(
    "query",
    [
        pytest.param("zzzz", id="unknown_word"),
        pytest.param("", id="empty"),
        pytest.param(" \t ", id="whitespace"),
        pytest.param("!!!", id="punctuation"),
    ],
)
def test_search_no_match_prints_message(tmp_path, monkeypatch, capsys, query):
    copy_data(tmp_path)
    monkeypatch.chdir(tmp_path)
    assert main(["index", "data"]) == 0
    if query.strip():
        with duckdb.connect(str(tmp_path / "mnv-home/layers.duckdb")) as conn:
            conn.execute("DELETE FROM windows")
    else:
        def unexpected_search(*args, **kwargs):
            pytest.fail("Blank queries must bypass ranking")

        monkeypatch.setattr("mnv.cli.search_configured", unexpected_search)
    capsys.readouterr()

    assert main(["search", query]) == 0
    captured = capsys.readouterr()
    assert captured.out == "no matches found\n"
    assert captured.err == ""


def test_search_output_has_no_control_characters(tmp_path, monkeypatch, capsys):
    # SRC-006: a TXT speaker label must be a name, so "Ann\x1b[31m\x7f:" is no longer a speaker
    # line. The control-character speaker now comes from a WebVTT voice tag, which has no
    # label rule.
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
        "1. incident retro 31m, Ann [31m , 00:00:04, position 1\n"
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
    assert first[0].startswith("1. ")
    assert captured.err == ""


def save_many(root: Path, count: int = 25) -> None:
    # Every chunk matches "alpha", and there are more matches than the largest limit (20).
    from mnv.store import ingest

    data = root / "data"
    data.mkdir()
    for i in range(count):
        (data / f"meeting{i}.txt").write_text(f"[00:00:01] Ann: alpha {i}\n")
    ingest(data, root / "index", "hash")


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
    assert captured.out == f"meetings: 2\nchunks: 2\nsaved: {tmp_path / 'mnv-home/layers.duckdb'}\n"
    assert "mnv ingest" in captured.err
    with duckdb.connect(str(tmp_path / "mnv-home/layers.duckdb"), read_only=True) as conn:
        assert conn.execute("SELECT meeting_id, speaker, start_seconds, text FROM utterances ORDER BY meeting_id, position").fetchall() == [
            ("notes", None, None, "The budget review moved to Friday."),
            ("notes", None, None, "We agreed to ship the dashboard next sprint."),
            ("retro", None, 5, "Just text"),
        ]
        assert conn.execute("SELECT meeting_id, speakers, start_seconds FROM windows ORDER BY meeting_id").fetchall() == [
            ("notes", [None], None), ("retro", [None], 5),
        ]

    assert main(["search", "just text"]) == 0
    captured = capsys.readouterr()
    assert captured.out.startswith("1. retro, Unknown, 00:00:05, position 1\n   Just text\n")
    assert captured.err == ""

    assert main(["search", "budget"]) == 0
    captured = capsys.readouterr()
    assert captured.out.splitlines()[0] == "1. notes, Unknown, --:--:--, position 1"
    assert "budget review moved to Friday." in captured.out.splitlines()[1]
    assert captured.err == ""
