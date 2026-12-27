"""CLI batch diagnostics for ONB-003, SRC-003, COL-006 and ENR-002."""

import sqlite3
from contextlib import closing

import duckdb
import pytest
from test_build import ENG_IDS, FINANCE_IDS, _ids, _meetings, _store
from test_cli_sync import SPEAKER_ONE, _file_error, _rows, _source_error, _team_source
from test_enrich_cli import REPLIES, setup_project

import mnv.enrich
from mnv.cli import main
from mnv.providers import ProviderError


@pytest.fixture(params=[False, True], ids=["default", "debug"])
def run_batch(request, capsys):
    def run(command, errors, warnings=()):
        assert main(["--debug", command] if request.param else [command]) == 1
        output = capsys.readouterr()
        lines = output.err.splitlines()
        assert [line for line in lines if line.startswith("mnv: warning:")] == list(warnings)
        assert [line for line in lines if line.startswith("mnv: error:")] == errors
        if request.param:
            assert output.err.count("CLI handling point") == len(errors)
            assert output.err.count("Traceback (most recent call last):") == len(errors)
            assert output.err.count("in _trace") == len(errors)
        else:
            assert output.err == "".join(f"{line}\n" for line in [*warnings, *errors])
            assert "Traceback" not in output.err
        return output.out.splitlines()

    return run


@pytest.mark.parametrize("files,missing", [(True, False), (False, True), (True, True)])
def test_sync_reports_each_failure(tmp_path, monkeypatch, run_batch, files, missing):
    source = _team_source(tmp_path, monkeypatch)
    (source / "good.txt").write_text("Anna: hello\n")
    errors = []
    expected = []
    if files:
        for name in ("a.txt", "b.txt"):
            (source / name).write_bytes(b"")
            reason = "transcript contains no utterances"
            errors.append(_file_error(name, reason))
            expected.append(f"error\tteam\t{name}\t{reason}")
    if missing:
        with (tmp_path / "mnv.yaml").open("a") as config:
            config.write("  absent:\n    type: folder\n    path: missing\n")
        errors.append(_source_error("source absent: folder missing is not a readable directory"))
    expected.extend(["new\tteam\tgood.txt\tgood", f"parsed\tteam\tgood.txt\t{SPEAKER_ONE}"])
    assert run_batch("sync", errors) == expected
    assert [row["meeting_id"] for row in _rows(tmp_path)] == ["good"]


@pytest.mark.parametrize("command", ["route", "build"])
def test_unreadable_meetings_preserve_other_work(tmp_path, monkeypatch, capsys, run_batch, command):
    _meetings(tmp_path, monkeypatch)
    assert main(["sync"]) == 0
    assert capsys.readouterr().err == ""
    for row in _rows(tmp_path):
        if row["meeting_id"] in ENG_IDS:
            (tmp_path / ".mnv" / row["cache_path"]).unlink()
    errors = [
        f"mnv: error: cannot read {name}: No such file or directory. Check the meeting and configuration."
        for name in sorted(ENG_IDS)
    ]
    (tmp_path / "index" / "old").mkdir(parents=True)
    if command == "build":
        out = run_batch(
            command, errors, ["mnv: warning: index/old is not a configured collection; ignored"]
        )
        assert "saved: index/finance/layers.duckdb" in out
        assert _ids(_store(tmp_path, "finance"))["meetings"] == FINANCE_IDS
    else:
        assert run_batch(command, errors) == ["2026-01-07-budget-review\tfinance\trule 2"]
    with closing(sqlite3.connect(tmp_path / ".mnv" / "manifest.sqlite")) as conn:
        assert conn.execute("SELECT meeting_id, collection FROM routing").fetchall() == [
            ("2026-01-07-budget-review", "finance")
        ]


def test_enrich_reports_each_failed_meeting(tmp_path, monkeypatch, capsys, run_batch, offline_network):
    store = setup_project(
        tmp_path, monkeypatch, capsys,
        {"a.txt": "Anna: First.\n", "b.txt": "Ben: Second.\n", "c.txt": "Cole: Third.\n"},
        [REPLIES["segment"], REPLIES["meeting"]],
    )
    summarize = mnv.enrich._summarize

    def fail_two(config, budget, prompt, schema, check):
        if "First." in str(prompt) or "Second." in str(prompt):
            raise ProviderError("summary unavailable")
        return summarize(config, budget, prompt, schema, check)

    monkeypatch.setattr(mnv.enrich, "_summarize", fail_two)
    errors = [
        f"mnv: error: {name}: {name}#s01: summary unavailable. Check the meeting and configuration."
        for name in ("a", "b")
    ]
    assert "c: enriched" in run_batch("enrich", errors)
    with closing(duckdb.connect(str(store), read_only=True)) as conn:
        assert conn.execute("SELECT meeting_id FROM meeting_notes").fetchall() == [("c",)]
