"""Replace a store while another program has it open (COL-006). CI runs this file on Windows too."""

import os
import subprocess
import sys
from contextlib import closing, contextmanager
from pathlib import Path

import duckdb
import pytest

from mnv import file_swap, translation
from mnv.cli import main
from mnv.store import STORE_FILE

READER = """
import sys, duckdb
conn = duckdb.connect(sys.argv[1], read_only=True)
for _ in range(2):
    print(conn.execute("SELECT count(*) FROM utterances").fetchone()[0], flush=True)
    sys.stdin.readline()
"""


@contextmanager
def reader(path):
    """Another process that reads the store now and again at the end, on one connection."""
    with subprocess.Popen(
        [sys.executable, "-c", READER, str(path)], text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE
    ) as process:
        try:
            before = process.stdout.readline()
            assert before.strip().isdigit()
            yield
            print(file=process.stdin, flush=True)
            assert process.stdout.readline() == before
        finally:
            process.kill()


def count(path):
    with closing(duckdb.connect(str(path), read_only=True)) as conn:
        return conn.execute("SELECT count(*) FROM utterances").fetchone()[0]


@pytest.fixture
def notes(tmp_path):
    folder = tmp_path / "notes"
    folder.mkdir()
    for name in ("one", "two"):
        (folder / f"{name}.txt").write_text("[00:00:01] Ada: billing\n")
    assert main(["ingest", str(folder), "--store", str(tmp_path / "store"), "--embedder", "hash"]) == 0
    return folder


def test_commands_replace_a_store_that_another_process_reads(notes, capsys):
    store = notes.parent / "store"
    path = store / STORE_FILE
    (notes / "one.txt").write_text("[00:00:01] Ada: billing\n[00:00:02] Bob: release\n")
    with reader(path):
        assert main(["ingest", str(notes), "--store", str(store), "--embedder", "hash"]) == 0
        assert count(path) == 3
    with reader(path):
        assert main(["remove", "two", "--store", str(store), "--yes"]) == 0
        assert count(path) == 2
    assert capsys.readouterr().err == ""


def test_import_without_changes_leaves_the_file_alone(notes):
    store = notes.parent / "store"
    before = (store / STORE_FILE).stat()
    with reader(store / STORE_FILE):
        assert main(["ingest", str(notes), "--store", str(store), "--embedder", "hash"]) == 0
    after = (store / STORE_FILE).stat()
    assert (after.st_ino, after.st_mtime_ns) == (before.st_ino, before.st_mtime_ns)


def test_failed_import_keeps_the_store(notes, monkeypatch, capsys):
    store = notes.parent / "store"
    before = (store / STORE_FILE).read_bytes()
    (notes / "one.txt").write_text("[00:00:01] Ada: release\n")
    monkeypatch.setattr("mnv.store.insert_meeting", lambda *args, **options: 1 / 0)
    with pytest.raises(ZeroDivisionError):
        main(["ingest", str(notes), "--store", str(store), "--embedder", "hash"])
    assert (store / STORE_FILE).read_bytes() == before
    assert [path.name for path in store.iterdir() if "staging" in path.name or "tmp" in path.name] == []


def test_read_only_store_is_not_replaced(notes, capsys):
    path = notes.parent / "store" / STORE_FILE
    before = path.read_bytes()
    (notes / "one.txt").write_text("[00:00:01] Ada: release\n")
    capsys.readouterr()
    path.chmod(0o444)
    try:
        assert main(["ingest", str(notes), "--store", str(path.parent), "--embedder", "hash"]) == 1
    finally:
        path.chmod(0o644)
    (line,) = capsys.readouterr().err.splitlines()
    assert "the file is read-only" in line
    assert path.read_bytes() == before


@pytest.mark.skipif(sys.platform == "win32", reason="Windows has no os.chown")
def test_store_of_another_owner_names_the_cause(notes, monkeypatch, capsys):
    path = notes.parent / "store" / STORE_FILE
    before = path.read_bytes()
    (notes / "one.txt").write_text("[00:00:01] Ada: release\n")
    capsys.readouterr()
    stat = Path.stat

    def other_group(self, **options):
        result = stat(self, **options)
        if self != path:
            return result
        fields = list(result)
        fields[5] += 1
        return os.stat_result(fields)

    def refuse(*args):
        raise PermissionError(1, "Operation not permitted")

    with monkeypatch.context() as patch:
        patch.setattr(Path, "stat", other_group)
        patch.setattr(os, "chown", refuse)
        assert main(["ingest", str(notes), "--store", str(path.parent), "--embedder", "hash"]) == 1
    (line,) = capsys.readouterr().err.splitlines()
    assert "the store belongs to another user or group" in line
    assert path.read_bytes() == before


def test_import_writes_a_missing_source_path_back(notes):
    path = notes.parent / "store" / STORE_FILE
    query = "SELECT key, value FROM store_info WHERE starts_with(key, 'ingest_source:') ORDER BY key"
    with closing(duckdb.connect(str(path))) as conn:
        before = conn.execute(query).fetchall()
        conn.execute("DELETE FROM store_info WHERE starts_with(key, 'ingest_source:')")
    assert len(before) == 2
    assert main(["ingest", str(notes), "--store", str(path.parent), "--embedder", "hash"]) == 0
    with closing(duckdb.connect(str(path), read_only=True)) as conn:
        assert conn.execute(query).fetchall() == before


def test_failed_translation_save_leaves_no_file(tmp_path, monkeypatch):
    def refuse(source, target):
        raise PermissionError(13, "Access is denied")

    monkeypatch.setattr(translation.os, "replace", refuse)
    with pytest.raises(PermissionError):
        translation._save(tmp_path / "cache" / "reply", "text")
    assert list((tmp_path / "cache").iterdir()) == []


@pytest.mark.skipif(sys.platform != "win32", reason="only Windows refuses to replace an open file")
def test_program_that_blocks_the_replacement(notes, capsys):
    store = notes.parent / "store"
    path = store / STORE_FILE
    before = path.read_bytes()
    (notes / "one.txt").write_text("[00:00:01] Ada: release\n")
    capsys.readouterr()
    command = ["ingest", str(notes), "--store", str(store), "--embedder", "hash"]
    with path.open("rb"):
        assert main(command) == 1
    (line,) = capsys.readouterr().err.splitlines()
    assert "Close the programs that have it open and repeat the command" in line
    assert path.read_bytes() == before
    assert main(command) == 0


@pytest.fixture
def refusing_windows(monkeypatch):
    """Windows as seen by `publish`, where both ways to replace fail as often as told."""
    calls = []

    def replace(source, target):
        calls.append("replace")
        if len(calls) < replace.refusals:
            raise PermissionError(13, "Access is denied")

    def rename(source, target):
        raise OSError("not supported")

    monkeypatch.setattr(file_swap, "WAIT_SECONDS", 0.2)
    monkeypatch.setattr(file_swap, "_posix_rename", rename)
    monkeypatch.setattr(file_swap.sys, "platform", "win32")
    monkeypatch.setattr(file_swap.os, "replace", replace)
    replace.calls = calls
    return replace


def test_short_block_is_waited_out(tmp_path, refusing_windows):
    refusing_windows.refusals = 3
    file_swap.publish(tmp_path / "new", tmp_path / "store")
    assert len(refusing_windows.calls) == 3


def test_long_block_ends_with_one_clear_error(tmp_path, refusing_windows):
    refusing_windows.refusals = 1000
    with pytest.raises(PermissionError) as caught:
        file_swap.publish(tmp_path / "new", tmp_path / "store")
    assert 2 <= len(refusing_windows.calls) < 20
    assert "Close the programs that have it open" in caught.value.strerror
