"""Tests for SRCH-001: the mnv search command.

The requirement text lives in openspec/specs/search/spec.md.

SRCH-002 (`mnv search --limit N`) is specified in openspec/changes/add-search-limit/specs/search/spec.md.
"""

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
    work = enter_work(tmp_path, monkeypatch)
    data = work / "data"
    data.mkdir()
    (data / "incident retro\x9b31m.txt").write_text(
        "[00:00:04] Ann\x1b[31m\x7f: the \x1b[31m outage\x1b[0m bell\x07 \x9b31m ended\n",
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
    assert "usage: mnv search" in captured.err
    assert "argument --limit" in captured.err


def test_search_bad_limit_is_checked_before_the_index(tmp_path, monkeypatch, capsys):
    enter_work(tmp_path, monkeypatch)

    with pytest.raises(SystemExit) as exc:
        main(["search", "outage", "--limit", "0"])
    assert exc.value.code == 2
    captured = capsys.readouterr()
    assert "usage: mnv search" in captured.err
    assert "mnv: error: no index" not in captured.err
    assert captured.out == ""
