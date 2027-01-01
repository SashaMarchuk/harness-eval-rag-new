"""`mnv build` against other processes (COL-006, D-15, D-16, design D2).

Requirement text: openspec/changes/add-collections-and-hybrid-search/specs/collections/spec.md,
scenarios "Readers are never blocked" and "One build at a time".

A reader that holds a read-only connection keeps the old store while a build swaps in a new
one with `os.replace`; a second build stops at the lock on `<index_dir>/.build.lock` and
changes nothing. Every helper process has a timeout and is ended in `finally`. The test
process opens no DuckDB connection to a live store: DuckDB keeps one instance per path in a
process, so an open connection would hide the swapped file (39-RESEARCH Pitfall 1).
"""

import os
import select
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

from mnv import build
from mnv.cli import main

TIMEOUT = 60
CONFIG = """sources:
  team:
    type: folder
    path: meetings
collections:
  eng: {}
routing:
  rules:
    - folder: "eng/"
      collection: eng
"""
FIRST = (
    "2026-01-05 eng standup.txt",
    "Anna: The deploy pipeline is green again.\nBohdan: I fixed the flaky integration test.\n",
)
SECOND = (
    "2026-01-12 eng retro.txt",
    "Chen: The release slipped by two days.\nDana: We need better staging data.\n",
)
# Opens the store read-only, prints the meeting count, waits for one stdin line, then
# prints the count again on the same connection.
HOLDER_SRC = """
import sys
import duckdb

conn = duckdb.connect(sys.argv[1], read_only=True)
print(conn.execute("SELECT count(*) FROM meetings").fetchone()[0], flush=True)
sys.stdin.readline()
print(conn.execute("SELECT count(*) FROM meetings").fetchone()[0], flush=True)
conn.close()
"""
# Holds the build lock (D-15) until one stdin line arrives.
LOCKER_SRC = """
import fcntl
import os
import sys

fd = os.open(sys.argv[1], os.O_RDWR | os.O_CREAT, 0o644)
fcntl.flock(fd, fcntl.LOCK_EX)
print("locked", flush=True)
sys.stdin.readline()
"""
COUNT_SRC = """
import sys
import duckdb

conn = duckdb.connect(sys.argv[1], read_only=True)
print(conn.execute("SELECT count(*) FROM meetings").fetchone()[0])
conn.close()
"""


def _setup(tmp_path: Path, monkeypatch) -> Path:
    """Write the config and the first eng meeting; return the eng folder."""
    monkeypatch.chdir(tmp_path)
    (tmp_path / "mnv.yaml").write_text(CONFIG, encoding="utf-8")
    eng = tmp_path / "meetings" / "eng"
    eng.mkdir(parents=True)
    _add(eng, FIRST)
    return eng


def _add(folder: Path, meeting: tuple[str, str]) -> None:
    name, text = meeting
    (folder / name).write_text(text, encoding="utf-8")


def _run(capsys, *args: str) -> tuple[int, list[str], list[str]]:
    code = main(list(args))
    captured = capsys.readouterr()
    return code, captured.out.splitlines(), captured.err.splitlines()


def _sync_and_build(capsys) -> None:
    code, _, err = _run(capsys, "sync")
    assert (code, err) == (0, [])
    code, _, err = _run(capsys, "build")
    assert (code, err) == (0, [])


def _store(tmp_path: Path) -> Path:
    return tmp_path / "index" / "eng" / "layers.duckdb"


def _routing(tmp_path: Path) -> list[tuple]:
    conn = sqlite3.connect(tmp_path / ".mnv" / "manifest.sqlite")
    try:
        return sorted(conn.execute("SELECT * FROM routing").fetchall())
    finally:
        conn.close()


def _readline(process: subprocess.Popen) -> str:
    """One stdout line of a helper process, or fail after TIMEOUT seconds."""
    ready, _, _ = select.select([process.stdout], [], [], TIMEOUT)
    assert ready, "helper process printed nothing in time"
    return process.stdout.readline().strip()


def _end(process: subprocess.Popen) -> None:
    """Stop this exact helper process if it still runs, and reap it."""
    if process.poll() is None:
        process.kill()
    process.wait(timeout=TIMEOUT)
    for stream in (process.stdin, process.stdout, process.stderr):
        if stream is not None:
            stream.close()


def test_reader_keeps_old_store_while_build_swaps(tmp_path, monkeypatch, capsys):
    eng = _setup(tmp_path, monkeypatch)
    _sync_and_build(capsys)
    store = _store(tmp_path)
    holder = subprocess.Popen(
        [sys.executable, "-c", HOLDER_SRC, str(store)],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
    )
    try:
        assert _readline(holder) == "1"
        _add(eng, SECOND)
        _sync_and_build(capsys)
        # The open read-only connection still reads the old store after the swap.
        out, err = holder.communicate("\n", timeout=TIMEOUT)
        assert (holder.returncode, out.strip(), err) == (0, "1", "")
    finally:
        _end(holder)
    fresh = subprocess.run(
        [sys.executable, "-c", COUNT_SRC, str(store)],
        capture_output=True, text=True, timeout=TIMEOUT, check=False,
    )
    # A new connection in a new process reads the new store.
    assert (fresh.returncode, fresh.stdout.strip(), fresh.stderr) == (0, "2", "")


def test_second_build_exits_while_first_holds_the_lock(tmp_path, monkeypatch, capsys):
    eng = _setup(tmp_path, monkeypatch)
    _sync_and_build(capsys)
    _add(eng, SECOND)
    code, _, err = _run(capsys, "sync")
    assert (code, err) == (0, [])
    store = _store(tmp_path)
    real_replace = os.replace
    seen = []

    def replace(src, dst, *args, **kwargs):
        # Only records: build.py turns an OSError here into a StoreError.
        if not seen and Path(dst).name == "layers.duckdb":
            before = (_routing(tmp_path), store.read_bytes())
            second = subprocess.run(
                [Path(sys.executable).with_name("mnv"), "build"],
                cwd=tmp_path, capture_output=True, text=True, timeout=TIMEOUT, check=False,
            )
            seen.append((second, before, (_routing(tmp_path), store.read_bytes())))
        return real_replace(src, dst, *args, **kwargs)

    monkeypatch.setattr(os, "replace", replace)
    code, _, err = _run(capsys, "build")
    assert (code, err) == (0, [])
    assert len(seen) == 1
    second, before, after = seen[0]
    assert second.returncode == 1
    assert second.stderr.splitlines() == ["mnv: error: a build is running. Wait for it to finish and retry."]
    assert second.stdout == ""
    assert before[0], "the first build saved routing rows before its swap"
    assert after == before


def test_build_refuses_while_lock_file_is_held(tmp_path, monkeypatch, capsys):
    _setup(tmp_path, monkeypatch)
    code, _, err = _run(capsys, "sync")
    assert (code, err) == (0, [])
    index = tmp_path / "index"
    index.mkdir()
    locker = subprocess.Popen(
        [sys.executable, "-c", LOCKER_SRC, str(index / ".build.lock")],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
    )
    try:
        assert _readline(locker) == "locked"
        code, out, err = _run(capsys, "build")
        assert (code, out, err) == (1, [], ["mnv: error: a build is running. Wait for it to finish and retry."])
        assert _routing(tmp_path) == []
        assert not (index / "eng").exists()
        # The lock ends with its process (D-15), so the next build runs.
        locker.communicate("\n", timeout=TIMEOUT)
        assert locker.returncode == 0
    finally:
        _end(locker)
    code, _, err = _run(capsys, "build")
    assert (code, err) == (0, [])
    assert [row[0] for row in _routing(tmp_path)] == ["2026-01-05-eng-standup"]
    assert _store(tmp_path).exists()


# A system without fcntl, with the msvcrt call that the lock uses. Windows raises
# PermissionError for a range that another handle has locked.
NO_FCNTL_SRC = """
import asyncio  # The standard library picks its own system calls before the swap.
import sys
import types
from pathlib import Path

held = set()

def locking(fd, mode, size):
    assert (mode, size) == (2, 1)
    if held:
        raise PermissionError(13, "Permission denied")
    held.add(fd)

sys.modules["fcntl"] = None
sys.modules["msvcrt"] = types.SimpleNamespace(LK_NBLCK=2, locking=locking)
import mnv.cli
from mnv.build import BuildError, build_lock

with build_lock(Path(sys.argv[1])):
    try:
        with build_lock(Path(sys.argv[1])):
            print("locked twice")
    except BuildError as exc:
        print(exc)
"""


def test_build_lock_without_fcntl(tmp_path):
    result = subprocess.run(
        [sys.executable, "-c", NO_FCNTL_SRC, str(tmp_path)],
        capture_output=True, text=True, timeout=TIMEOUT, check=False,
    )
    assert (result.returncode, result.stdout) == (0, "a build is running\n"), result.stderr


def test_refused_lock_on_unix_is_not_a_running_build(tmp_path, monkeypatch):
    def refuse(fd, operation):
        raise PermissionError(13, "Permission denied")

    monkeypatch.setattr(build.fcntl, "flock", refuse)
    with pytest.raises(PermissionError), build.build_lock(tmp_path):
        pass
