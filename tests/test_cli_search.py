"""Tests for SRCH-001: the mnv search command.

The requirement text lives in openspec/changes/add-search-core/specs/search/spec.md.
"""

import shutil
from pathlib import Path

import pytest

from mnv.cli import main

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
