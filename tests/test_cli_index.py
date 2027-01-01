"""Tests for IDX-001: the mnv index command on the sample data.

The requirement text lives in openspec/specs/index/spec.md.
"""

import json
import os
import shutil
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

import duckdb
import pytest

from mnv import store
from mnv.cli import main
from mnv.limits import DEFAULT_LIMITS

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def copy_data(root: Path) -> Path:
    return Path(shutil.copytree(DATA_DIR, root / "data"))


NOTICE = "mnv: use mnv ingest instead (each chunk is a search window).\n"


@pytest.mark.parametrize("command", ["index", "ingest", "sync"])
@pytest.mark.parametrize("directory", ["index", "archive"])
def test_reserved_index_in_source(tmp_path, monkeypatch, command, directory):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("MNV_INDEX_DIR")
    config = f"index_dir: {directory}\n"
    if command == "sync":
        config += f"sources:\n  team:\n    type: folder\n    path: {directory}\n"
    if config:
        Path("mnv.yaml").write_text(config)
    root = Path(directory)
    root.mkdir()
    nested = root / "notes"
    nested.mkdir()
    for folder in (root, nested):
        (folder / "index.json").write_text('{"meetings": [], "chunks": []}')
    (root / "alias.json").symlink_to("index.json")
    segments = [
        {"start": i * 5, "end": i * 5 + 5, "text": f"Review delivery milestone {i} with the team."}
        for i in range(720)
    ]
    transcript = root / "review.json"
    transcript.write_text(json.dumps({"segments": segments}))
    original = Path.open

    def guard(path, *args, **kwargs):
        assert path.resolve().name != "index.json"
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, "open", guard)
    if command == "sync":
        assert main(["sync"]) == 0
        assert [p.read_bytes() for p in Path(".mnv/cache/team").iterdir()] == [transcript.read_bytes()]
    else:
        assert main([command, directory]) == 0
        with duckdb.connect(str(root / "layers.duckdb"), read_only=True) as conn:
            assert conn.execute("SELECT source_file FROM meetings").fetchall() == [("review.json",)]
            assert conn.execute("SELECT count(*) FROM utterances").fetchone() == (720,)


@pytest.fixture(autouse=True)
def project_index(monkeypatch):
    monkeypatch.setenv("MNV_INDEX_DIR", "index")


def rows(root):
    with duckdb.connect(str(root / "index/layers.duckdb"), read_only=True) as conn:
        snapshot = {
            table: conn.execute(f"SELECT * FROM {table} ORDER BY ALL").fetchall()
            for table in ("meetings", "windows", "segments", "utterances", "terms", "store_info")
        }
    return snapshot


def check_source_paths(snapshot, source):
    expected = {
        f"ingest_source:{path.stem}": sha256(os.fsencode(path.resolve())).hexdigest()
        for path in source.iterdir()
    }
    info = dict(snapshot["store_info"])
    assert {key: value for key, value in info.items() if key.startswith("ingest_source:")} == expected
    snapshot["store_info"] = [(key, value) for key, value in info.items() if key not in expected]


def test_index_sample_data(tmp_path, monkeypatch, capsys):
    copy_data(tmp_path)
    monkeypatch.chdir(tmp_path)
    assert main(["index", "data"]) == 0
    output = capsys.readouterr()
    assert output.err == NOTICE
    assert not Path("index/index.json").exists()
    with duckdb.connect("index/layers.duckdb", read_only=True) as conn:
        files = conn.execute("SELECT source_file FROM meetings ORDER BY source_file").fetchall()
        assert [name for name, in files] == sorted(p.name for p in DATA_DIR.iterdir() if p.suffix in {".txt", ".vtt"})
        count, = conn.execute("SELECT count(*) FROM windows").fetchone()
        assert output.out == f"meetings: 3\nchunks: {count}\nsaved: index/layers.duckdb\n"
        retro = conn.execute("SELECT start_seconds, speakers[1] FROM windows WHERE meeting_id = '2026-11-17-incident-retro' ORDER BY position").fetchone()
        assert retro == (4, "Priya")


def test_index_help_explains_window_count(capsys):
    with pytest.raises(SystemExit) as exc:
        main(["index", "--help"])
    assert exc.value.code == 0
    assert "Each chunk is a search window." in capsys.readouterr().out


def test_index_then_offline_doctor(tmp_path, monkeypatch, capsys, offline_network):
    copy_data(tmp_path)
    monkeypatch.chdir(tmp_path)
    assert main(["index", "data"]) == 0
    capsys.readouterr()
    assert main(["doctor", "--offline"]) == 0
    output = capsys.readouterr()
    assert output.err == ""
    assert {"ok store", "ok MCP server"} <= set(output.out.splitlines())
    assert "index.json" not in output.out


def test_legacy_file_untouched(tmp_path, monkeypatch, capsys):
    copy_data(tmp_path)
    monkeypatch.chdir(tmp_path)
    legacy = Path("index/index.json")
    legacy.parent.mkdir()
    legacy.write_bytes(b"\xffinvalid")
    original = Path.open

    def guard(path, *args, **kwargs):
        assert path.resolve() != legacy.resolve()
        return original(path, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(Path, "open", guard)
        assert main(["index", "data"]) == 0
        assert main(["doctor", "--offline"]) == 0
    assert legacy.read_bytes() == b"\xffinvalid"
    assert [line for line in capsys.readouterr().out.splitlines() if "index.json" in line] == [
        "info: index.json can be deleted."
    ]


def test_two_builds_have_identical_rows(tmp_path, monkeypatch):
    work = tmp_path / "w"
    work.mkdir()
    copy_data(work)
    monkeypatch.chdir(work)

    assert main(["index", "data"]) == 0
    first = rows(work)
    assert main(["index", "data"]) == 0
    assert rows(work) == first

    # The spelling of the folder path must not change the rows.
    other = tmp_path / "abs"
    other.mkdir()
    monkeypatch.chdir(other)
    assert main(["index", str(DATA_DIR)]) == 0
    second = rows(other)
    check_source_paths(first, work / "data")
    check_source_paths(second, DATA_DIR)
    assert second == first


def test_builds_are_hashseed_independent(tmp_path):
    # Runs main in a fresh interpreter, not the mnv console script (added in Plan 08-03).
    code = "import sys; from mnv.cli import main; sys.exit(main(['index', 'data']))"
    snapshots = []
    for seed in ("1", "2"):
        folder = tmp_path / f"seed{seed}"
        folder.mkdir()
        copy_data(folder)
        result = subprocess.run(
            [sys.executable, "-c", code],
            cwd=folder,
            env={**os.environ, "PYTHONHASHSEED": seed},
            capture_output=True,
            text=True,
            check=False,
        )
        assert result.returncode == 0, result.stderr
        snapshot = rows(folder)
        check_source_paths(snapshot, folder / "data")
        snapshots.append(snapshot)

    assert snapshots[0] == snapshots[1]


def test_index_counts_whole_store(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    Path("x.txt").write_text("[00:00:01] Zed: completely different words here\n")
    assert main(["ingest", "x.txt"]) == 0
    capsys.readouterr()
    for _ in range(2):
        assert main(["index", str(DATA_DIR)]) == 0
        output = capsys.readouterr()
        assert output.err == NOTICE
        saved = rows(tmp_path)
        assert len(saved["meetings"]) == 4
        assert len(saved["windows"]) == 4
        assert output.out == f"meetings: 4\nchunks: {len(saved['windows'])}\nsaved: index/layers.duckdb\n"


def reversed_order(paths: list[Path]) -> list[Path]:
    return paths[::-1]


def rotated_order(paths: list[Path]) -> list[Path]:
    return paths[1:] + paths[:1]


def test_listing_order_does_not_change_output(tmp_path, monkeypatch):
    base = tmp_path / "base"
    base.mkdir()
    monkeypatch.chdir(base)
    assert main(["index", str(DATA_DIR)]) == 0
    baseline = rows(base)

    original = Path.iterdir
    calls = []
    for name, reorder in (("reversed", reversed_order), ("rotated", rotated_order)):

        def iterdir(self, _name=name, _reorder=reorder):
            if Path(self).resolve() == DATA_DIR:
                calls.append(_name)
                return iter(_reorder(sorted(original(self))))
            return original(self)

        monkeypatch.setattr(Path, "iterdir", iterdir)
        folder = tmp_path / name
        folder.mkdir()
        monkeypatch.chdir(folder)
        assert main(["index", str(DATA_DIR)]) == 0
        assert rows(folder) == baseline

    assert sorted(set(calls)) == ["reversed", "rotated"]


def enter_work(tmp_path: Path, monkeypatch) -> Path:
    work = tmp_path / "work"
    work.mkdir()
    monkeypatch.chdir(work)
    return work


def make_folder(tmp_path: Path, name: str = "in") -> Path:
    folder = tmp_path / name
    folder.mkdir()
    return folder


def test_missing_folder_is_a_clear_error(tmp_path, monkeypatch, capsys):
    work = enter_work(tmp_path, monkeypatch)

    assert main(["index", str(tmp_path / "nope")]) == 1
    captured = capsys.readouterr()
    assert captured.err.startswith("mnv: error:")
    assert "nope" in captured.err
    assert captured.out == ""
    assert not (work / "index/layers.duckdb").exists()


def test_folder_argument_that_is_a_file_is_a_clear_error(tmp_path, monkeypatch, capsys):
    work = enter_work(tmp_path, monkeypatch)
    not_a_folder = tmp_path / "t.txt"
    not_a_folder.write_text("[00:00:01] Ann: Hello there\n", encoding="utf-8")

    assert main(["index", str(not_a_folder)]) == 1
    captured = capsys.readouterr()
    assert captured.err.startswith("mnv: error:")
    assert captured.out == ""
    assert not (work / "index/layers.duckdb").exists()


def test_empty_folder_is_a_clear_error(tmp_path, monkeypatch, capsys):
    work = enter_work(tmp_path, monkeypatch)
    folder = make_folder(tmp_path)
    (folder / "notes.unsupported").write_text("# Notes\n", encoding="utf-8")

    assert main(["index", str(folder)]) == 1
    captured = capsys.readouterr()
    assert captured.err.startswith("mnv: error:")
    assert "no transcripts of an accepted type" in captured.err
    assert captured.out == ""
    assert not (work / "index/layers.duckdb").exists()


def test_no_utterances_is_a_clear_error(tmp_path, monkeypatch, capsys):
    work = enter_work(tmp_path, monkeypatch)
    folder = make_folder(tmp_path)
    (folder / "t.txt").write_text("# Title only\n", encoding="utf-8")

    assert main(["index", str(folder)]) == 1
    captured = capsys.readouterr()
    assert captured.err.startswith("mnv: error:")
    assert captured.out == ""
    assert not (work / "index/layers.duckdb").exists()


@pytest.mark.parametrize(
    "contents",
    [pytest.param("\n\n   \n", id="blank_lines"), pytest.param("# Title only\n", id="title_only")],
)
def test_zero_utterance_file_is_refused_by_name(tmp_path, monkeypatch, capsys, contents):
    """SRC-009 (35-D07): a file with zero utterances stops mnv index with one named error."""
    work = enter_work(tmp_path, monkeypatch)
    folder = make_folder(tmp_path)
    (folder / "empty.txt").write_text(contents, encoding="utf-8")

    assert main(["index", str(folder)]) == 1
    captured = capsys.readouterr()
    assert captured.err == "mnv: error: cannot read empty.txt: no utterances. Check the input path and file permissions.\n"
    assert captured.out == ""
    assert not (work / "index/layers.duckdb").exists()


def test_duplicate_meeting_id_is_an_error(tmp_path, monkeypatch, capsys):
    work = enter_work(tmp_path, monkeypatch)
    folder = make_folder(tmp_path)
    (folder / "a.txt").write_text("[00:00:01] Ann: Hello there\n", encoding="utf-8")
    (folder / "a.vtt").write_text(
        "WEBVTT\n\n00:00:01.000 --> 00:00:03.000\n<v Cy>Hello from the vtt file\n",
        encoding="utf-8",
    )

    assert main(["index", str(folder)]) == 1
    captured = capsys.readouterr()
    assert captured.err.startswith("mnv: error:")
    assert "duplicate meeting id: a" in captured.err
    assert captured.out == ""
    assert not (work / "index/layers.duckdb").exists()


def test_unreadable_file_is_a_clear_error(tmp_path, monkeypatch, capsys):
    work = enter_work(tmp_path, monkeypatch)
    folder = make_folder(tmp_path)
    (folder / "bad.txt").write_bytes(b"[00:00:01] Ann: caf\xff\n")

    assert main(["index", str(folder)]) == 1
    captured = capsys.readouterr()
    assert captured.err.startswith("mnv: error:")
    assert "bad.txt" in captured.err
    assert "Ann" not in captured.err
    assert "Traceback" not in captured.err
    assert captured.out == ""
    assert not (work / "index/layers.duckdb").exists()


def test_unreadable_directory_is_a_clear_error(tmp_path, monkeypatch, capsys):
    work = enter_work(tmp_path, monkeypatch)
    folder = make_folder(tmp_path)

    def deny_listing(path):
        assert path == folder
        raise PermissionError("permission denied")

    monkeypatch.setattr(Path, "iterdir", deny_listing)
    assert main(["index", str(folder)]) == 1
    assert "cannot access transcripts" in capsys.readouterr().err
    assert not (work / "index/layers.duckdb").exists()


def test_reader_value_error_is_a_clear_error(tmp_path, monkeypatch, capsys):
    work = enter_work(tmp_path, monkeypatch)
    folder = make_folder(tmp_path)
    transcript = folder / "broken.vtt"
    transcript.touch()

    def reject_transcript(raw, **kwargs):
        assert raw == b""
        assert kwargs == {"filename": "broken.vtt", "meeting_id": "broken", "limits": DEFAULT_LIMITS}
        raise ValueError("private transcript excerpt")

    monkeypatch.setattr(store, "parse_transcript_bytes", reject_transcript)
    assert main(["index", str(folder)]) == 1
    captured = capsys.readouterr()
    assert "cannot read broken.vtt: invalid transcript data" in captured.err
    assert "private transcript excerpt" not in captured.err
    assert not (work / "index/layers.duckdb").exists()


def test_missing_subcommand_is_a_usage_error(tmp_path, monkeypatch, capsys):
    enter_work(tmp_path, monkeypatch)

    with pytest.raises(SystemExit) as exc_info:
        main([])
    assert exc_info.value.code == 2
    assert "Check mnv --help." in capsys.readouterr().err


def test_failed_build_keeps_existing_index(tmp_path, monkeypatch, capsys):
    work = enter_work(tmp_path, monkeypatch)
    assert main(["index", str(DATA_DIR)]) == 0
    before = rows(work)
    empty = make_folder(tmp_path, "empty")
    capsys.readouterr()

    assert main(["index", str(empty)]) == 1
    assert capsys.readouterr().err.startswith("mnv: error:")
    assert rows(work) == before
    assert sorted(os.listdir(work / "index")) == ["layers.duckdb"]


def test_index_path_blocked_by_a_file_is_a_clear_error(tmp_path, monkeypatch, capsys):
    work = enter_work(tmp_path, monkeypatch)
    (work / "index").write_text("not a folder\n", encoding="utf-8")

    assert main(["index", str(DATA_DIR)]) == 1
    captured = capsys.readouterr()
    assert captured.err.startswith("mnv: error:")
    assert captured.out == ""
    assert (work / "index").read_text(encoding="utf-8") == "not a folder\n"


def test_index_validates_config_precedence_before_overwriting_storage(tmp_path):
    data = copy_data(tmp_path)
    cli = str(Path(sys.executable).with_name("mnv"))

    def run_index(*options, env=None):
        return subprocess.run(
            [cli, *options, "index", str(data)],
            cwd=tmp_path,
            env={"MNV_HOME": os.environ["MNV_HOME"], "MNV_INDEX_DIR": "index", "MNV_EMBEDDER": "hash", "HF_HUB_OFFLINE": "1", **(env or {})},
            capture_output=True,
            text=True,
            check=False,
        )

    invalid = {
        "selected.yaml": "explicit_typo",
        "environment.yaml": "environment_typo",
        "mnv.yaml": "default_typo",
    }
    for filename, key in invalid.items():
        (tmp_path / filename).write_text(f"models: {{summarize: {{{key}: 5}}}}", encoding="utf-8")
    (tmp_path / "valid.yaml").write_text(
        "models: {embed: {type: openai, api_key_env: ABSENT_KEY}, "
        "answer: {type: command, argv: [./must-not-run]}}",
        encoding="utf-8",
    )
    script = tmp_path / "must-not-run"
    script.write_text("#!/bin/sh\ntouch provider-ran\n", encoding="utf-8")
    script.chmod(0o700)
    env = {"MNV_CONFIG": "environment.yaml"}

    initial = run_index("--config", "valid.yaml", env=env)
    assert initial.returncode == 0, initial.stderr
    assert initial.stderr == NOTICE
    assert not (tmp_path / "provider-ran").exists()
    index_dir = tmp_path / "index"
    before = {path.name: path.read_bytes() for path in index_dir.iterdir()}
    (data / "extra.txt").write_text("[00:00:01] Ava: New transcript\n", encoding="utf-8")

    for result, key, selected in (
        (run_index("--config", "selected.yaml", env=env), "explicit_typo", "the file selected by --config"),
        (run_index(env=env), "environment_typo", "the file selected by MNV_CONFIG"),
        (run_index(), "default_typo", "mnv.yaml"),
    ):
        assert result.returncode == 1
        assert result.stdout == ""
        assert result.stderr.splitlines() == [f"mnv: error: unknown key models.summarize.{key}. Check {selected} and retry."]

    assert {path.name: path.read_bytes() for path in index_dir.iterdir()} == before
    assert not (tmp_path / "provider-ran").exists()
