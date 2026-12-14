"""`mnv build` against other processes (COL-006, D-15, D-16, design D2).

Requirement text: openspec/changes/add-collections-and-hybrid-search/specs/collections/spec.md,
scenarios "Readers are never blocked" and "One build at a time".

A reader that holds a read-only connection keeps the old store while a build swaps in a new
one with `os.replace`; a second build stops at the lock on `<index_dir>/.build.lock` and
changes nothing. Every helper process has a timeout and is ended in `finally`. The test
process opens no DuckDB connection to a live store: DuckDB keeps one instance per path in a
process, so an open connection would hide the swapped file (39-RESEARCH Pitfall 1).
"""

import select
import subprocess
import sys
from pathlib import Path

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
