"""`mnv sync` over folder sources (SRC-001, SRC-002, SRC-003).

Requirement text: openspec/changes/add-providers-and-readers/specs/sources/spec.md
"""

import errno
import hashlib
import os
import pathlib
import sqlite3
import stat
from contextlib import contextmanager
from pathlib import Path

import mnv.sources
from mnv.cli import main

MANIFEST_COLUMNS = (
    "source",
    "source_file_id",
    "name",
    "modified_time",
    "size",
    "sha256",
    "first_sync",
    "last_sync",
    "status",
    "meeting_id",
)


def _write_config(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "mnv.yaml"
    path.write_text(text, encoding="utf-8")
    return path


def _sync(capsys, *args: str) -> tuple[int, list[str], list[str]]:
    code = main(["sync", *args])
    captured = capsys.readouterr()
    return code, captured.out.splitlines(), captured.err.splitlines()


def _rows(tmp_path: Path, data_dir: str = ".mnv") -> list[sqlite3.Row]:
    conn = sqlite3.connect(tmp_path / data_dir / "manifest.sqlite")
    try:
        conn.row_factory = sqlite3.Row
        return conn.execute("SELECT * FROM files ORDER BY source, source_file_id").fetchall()
    finally:
        conn.close()


@contextmanager
def _unreadable(path: Path, monkeypatch):
    """Make one file unreadable; chmod is ignored by root, so patch the read there."""
    mode = stat.S_IMODE(path.stat().st_mode)
    path.chmod(0)
    try:
        if os.access(path, os.R_OK):
            real_read_bytes = pathlib.Path.read_bytes
            target = path.resolve()

            def read_bytes(self):
                if self.resolve() == target:
                    raise PermissionError(errno.EACCES, "Permission denied")
                return real_read_bytes(self)

            monkeypatch.setattr(pathlib.Path, "read_bytes", read_bytes)
        yield
    finally:
        path.chmod(mode)


def _snapshot(root: Path) -> dict[str, tuple[bytes | None, int, int]]:
    """Every entry under root with its bytes (files only), mtime and mode."""
    entries = {}
    for path in sorted(root.rglob("*")):
        info = path.lstat()
        content = path.read_bytes() if path.is_file() else None
        entries[path.relative_to(root).as_posix()] = (content, info.st_mtime_ns, info.st_mode)
    return entries


def _team_source(tmp_path: Path, monkeypatch) -> Path:
    monkeypatch.chdir(tmp_path)
    _write_config(tmp_path, "sources:\n  team:\n    type: folder\n    path: src\n")
    source = tmp_path / "src"
    source.mkdir()
    return source


def test_sync_twice_reports_new_then_unchanged(tmp_path, monkeypatch, capsys):
    source = _team_source(tmp_path, monkeypatch)
    (source / "Weekly Sync.txt").write_text("Anna: hello\n", encoding="utf-8")
    (source / "sub").mkdir()
    (source / "sub" / "Retro.vtt").write_text("WEBVTT\n\n00:01.000 --> 00:02.000\nhi\n", encoding="utf-8")

    code, out, err = _sync(capsys)
    assert code == 0
    assert err == []
    assert out == [
        "new\tteam\tWeekly Sync.txt\tweekly-sync",
        "new\tteam\tsub/Retro.vtt\tretro",
    ]

    code, out, err = _sync(capsys)
    assert code == 0
    assert err == []
    assert out == [
        "unchanged\tteam\tWeekly Sync.txt\tweekly-sync",
        "unchanged\tteam\tsub/Retro.vtt\tretro",
    ]

    rows = _rows(tmp_path)
    assert len(rows) == 2
    assert [row["source_file_id"] for row in rows] == ["Weekly Sync.txt", "sub/Retro.vtt"]
    for row in rows:
        for column in MANIFEST_COLUMNS:
            assert row[column] is not None, column
        content = (source / row["source_file_id"]).read_bytes()
        assert row["source"] == "team"
        assert row["size"] == len(content)
        assert row["sha256"] == hashlib.sha256(content).hexdigest()
        assert row["status"] == "unchanged"
        assert row["first_sync"] <= row["last_sync"]
        assert (tmp_path / ".mnv" / row["cache_path"]).read_bytes() == content
        assert Path(row["cache_path"]).parent.as_posix() == "cache/team"

    conn = sqlite3.connect(tmp_path / ".mnv" / "manifest.sqlite")
    try:
        assert conn.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
    finally:
        conn.close()


def test_sync_reports_changed_and_removed(tmp_path, monkeypatch, capsys):
    source = _team_source(tmp_path, monkeypatch)
    (source / "a.txt").write_text("first\n", encoding="utf-8")
    (source / "b.txt").write_text("second\n", encoding="utf-8")
    assert _sync(capsys)[0] == 0
    removed_cache = tmp_path / ".mnv" / _rows(tmp_path)[1]["cache_path"]
    assert removed_cache.is_file()

    (source / "a.txt").write_text("first, edited\n", encoding="utf-8")
    (source / "b.txt").unlink()
    code, out, err = _sync(capsys)

    assert code == 0
    assert err == []
    assert out == ["changed\tteam\ta.txt\ta", "removed\tteam\tb.txt\tb"]
    changed, removed = _rows(tmp_path)
    assert changed["status"] == "changed"
    assert changed["sha256"] == hashlib.sha256(b"first, edited\n").hexdigest()
    assert (tmp_path / ".mnv" / changed["cache_path"]).read_bytes() == b"first, edited\n"
    assert removed["status"] == "removed"
    assert removed["meeting_id"] == "b"
    assert removed["cache_path"] is None
    assert not removed_cache.exists()


def test_sync_detects_a_same_size_change(tmp_path, monkeypatch, capsys):
    source = _team_source(tmp_path, monkeypatch)
    path = source / "a.txt"
    path.write_bytes(b"aaaa\n")
    assert _sync(capsys)[0] == 0
    before = path.stat()

    path.write_bytes(b"bbbb\n")
    os.utime(path, ns=(before.st_atime_ns, before.st_mtime_ns))
    assert path.stat().st_size == before.st_size
    assert path.stat().st_mtime_ns == before.st_mtime_ns
    code, out, _ = _sync(capsys)

    assert code == 0
    assert out == ["changed\tteam\ta.txt\ta"]
    assert _rows(tmp_path)[0]["sha256"] == hashlib.sha256(b"bbbb\n").hexdigest()


def test_sync_unreadable_file_is_an_error_line(tmp_path, monkeypatch, capsys):
    source = _team_source(tmp_path, monkeypatch)
    (source / "good.txt").write_text("Anna: hello\n", encoding="utf-8")
    bad = source / "bad.txt"
    bad.write_text("Marco: hi\n", encoding="utf-8")

    with _unreadable(bad, monkeypatch):
        code, out, err = _sync(capsys)

    assert code == 1
    assert err == []
    assert out == ["error\tteam\tbad.txt\tPermission denied", "new\tteam\tgood.txt\tgood"]
    rows = _rows(tmp_path)
    assert [row["source_file_id"] for row in rows] == ["good.txt"]
    assert (tmp_path / ".mnv" / rows[0]["cache_path"]).read_bytes() == b"Anna: hello\n"


def test_sync_error_keeps_the_existing_row(tmp_path, monkeypatch, capsys):
    source = _team_source(tmp_path, monkeypatch)
    (source / "good.txt").write_text("Anna: hello\n", encoding="utf-8")
    bad = source / "bad.txt"
    bad.write_text("Marco: hi\n", encoding="utf-8")
    assert _sync(capsys)[0] == 0
    synced = _rows(tmp_path)[0]

    with _unreadable(bad, monkeypatch):
        code, out, _ = _sync(capsys)

    assert code == 1
    assert out == ["error\tteam\tbad.txt\tPermission denied", "unchanged\tteam\tgood.txt\tgood"]
    row = _rows(tmp_path)[0]
    assert row["status"] == "error"
    assert row["last_sync"] >= synced["last_sync"]
    for column in ("meeting_id", "sha256", "cache_path", "first_sync"):
        assert row[column] == synced[column]
    assert (tmp_path / ".mnv" / row["cache_path"]).read_bytes() == b"Marco: hi\n"


def test_sync_missing_root_removes_nothing(tmp_path, monkeypatch, capsys):
    source = _team_source(tmp_path, monkeypatch)
    (source / "a.txt").write_text("first\n", encoding="utf-8")
    (source / "sub").mkdir()
    (source / "sub" / "b.txt").write_text("second\n", encoding="utf-8")
    assert _sync(capsys)[0] == 0
    rows_before = [dict(row) for row in _rows(tmp_path)]
    cache_before = _snapshot(tmp_path / ".mnv" / "cache")

    source.rename(tmp_path / "moved-away")
    code, out, err = _sync(capsys)

    assert code == 1
    assert out == []
    assert len(err) == 1
    assert err[0].startswith("mnv: error: source team: ")
    assert [dict(row) for row in _rows(tmp_path)] == rows_before
    assert _snapshot(tmp_path / ".mnv" / "cache") == cache_before


def test_sync_unreadable_subfolder_removes_nothing(tmp_path, monkeypatch, capsys):
    source = _team_source(tmp_path, monkeypatch)
    (source / "a.txt").write_text("first\n", encoding="utf-8")
    (source / "sub").mkdir()
    (source / "sub" / "b.txt").write_text("second\n", encoding="utf-8")
    assert _sync(capsys)[0] == 0
    sub_before = dict(_rows(tmp_path)[1])
    assert sub_before["source_file_id"] == "sub/b.txt"

    real_scandir = os.scandir
    blocked = (source / "sub").resolve()

    def scandir(path):
        if Path(path).resolve() == blocked:
            raise PermissionError(errno.EACCES, "Permission denied", os.fspath(path))
        return real_scandir(path)

    monkeypatch.setattr(mnv.sources.os, "scandir", scandir)
    code, out, err = _sync(capsys)

    assert code == 1
    assert out == ["unchanged\tteam\ta.txt\ta"]
    assert len(err) == 1
    assert err[0].startswith("mnv: error: source team: ")
    assert "sub" in err[0]
    assert dict(_rows(tmp_path)[1]) == sub_before
    assert (tmp_path / ".mnv" / sub_before["cache_path"]).read_bytes() == b"second\n"


def test_sync_removes_every_file_of_an_emptied_folder(tmp_path, monkeypatch, capsys):
    source = _team_source(tmp_path, monkeypatch)
    (source / "a.txt").write_text("first\n", encoding="utf-8")
    (source / "b.txt").write_text("second\n", encoding="utf-8")
    assert _sync(capsys)[0] == 0

    (source / "a.txt").unlink()
    (source / "b.txt").unlink()
    code, out, err = _sync(capsys)

    assert code == 0
    assert err == []
    assert out == ["removed\tteam\ta.txt\ta", "removed\tteam\tb.txt\tb"]
    assert [row["status"] for row in _rows(tmp_path)] == ["removed", "removed"]
    assert list((tmp_path / ".mnv" / "cache" / "team").iterdir()) == []


def test_sync_empty_folder_prints_nothing(tmp_path, monkeypatch, capsys):
    _team_source(tmp_path, monkeypatch)

    assert _sync(capsys) == (0, [], [])
    assert _rows(tmp_path) == []


def test_sync_source_option_selects_one_source(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    _write_config(
        tmp_path,
        "sources:\n"
        "  b:\n    type: folder\n    path: src-b\n"
        "  a:\n    type: folder\n    path: src-a\n",
    )
    for name, file_name in (("a", "one.txt"), ("b", "two.txt")):
        (tmp_path / f"src-{name}").mkdir()
        (tmp_path / f"src-{name}" / file_name).write_text(f"{name}\n", encoding="utf-8")

    assert _sync(capsys) == (0, ["new\ta\tone.txt\tone", "new\tb\ttwo.txt\ttwo"], [])
    assert _sync(capsys) == (
        0, ["unchanged\ta\tone.txt\tone", "unchanged\tb\ttwo.txt\ttwo"], []
    )
    assert _sync(capsys, "--source", "b") == (0, ["unchanged\tb\ttwo.txt\ttwo"], [])
    assert _sync(capsys, "--source", "zzz") == (1, [], ["mnv: error: unknown source zzz"])


def test_sync_without_sources_is_an_error(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)

    assert _sync(capsys) == (1, [], ["mnv: error: no sources configured"])
    assert not (tmp_path / ".mnv").exists()


def test_sync_control_characters_in_names(tmp_path, monkeypatch, capsys):
    source = _team_source(tmp_path, monkeypatch)
    (source / "a\tb.txt").write_text("hello\n", encoding="utf-8")

    code, out, err = _sync(capsys)

    assert code == 0
    assert err == []
    assert out == ["new\tteam\ta b.txt\ta-b"]
    row = _rows(tmp_path)[0]
    assert row["source_file_id"] == "a\tb.txt"
    assert row["name"] == "a\tb.txt"


def test_sync_lists_removed_lines_last(tmp_path, monkeypatch, capsys):
    source = _team_source(tmp_path, monkeypatch)
    for name in ("a.txt", "c.txt", "d.txt"):
        (source / name).write_text(f"{name}\n", encoding="utf-8")
    (source / "sub").mkdir()
    (source / "sub" / "x.txt").write_text("x\n", encoding="utf-8")
    assert _sync(capsys)[0] == 0

    (source / "d.txt").unlink()
    (source / "a.txt").unlink()
    (source / "b.txt").write_text("b\n", encoding="utf-8")
    (source / "sub.txt").write_text("sub\n", encoding="utf-8")
    code, out, _ = _sync(capsys)

    assert code == 0
    assert out == [
        "new\tteam\tb.txt\tb",
        "unchanged\tteam\tc.txt\tc",
        "new\tteam\tsub.txt\tsub",
        "unchanged\tteam\tsub/x.txt\tx",
        "removed\tteam\ta.txt\ta",
        "removed\tteam\td.txt\td",
    ]


def test_sync_never_writes_to_the_source_folder(tmp_path, monkeypatch, capsys):
    source = _team_source(tmp_path, monkeypatch)
    (source / "a.txt").write_text("first\n", encoding="utf-8")
    (source / "gone.txt").write_text("soon removed\n", encoding="utf-8")
    (source / "notes.pdf").write_bytes(b"%PDF")
    (source / ".hidden").mkdir()
    (source / ".hidden" / "h.txt").write_text("hidden\n", encoding="utf-8")
    (source / "sub").mkdir()
    (source / "sub" / "b.vtt").write_text("WEBVTT\n", encoding="utf-8")

    before = _snapshot(source)
    assert _sync(capsys)[0] == 0
    assert _snapshot(source) == before

    (source / "gone.txt").unlink()
    before = _snapshot(source)
    code, out, _ = _sync(capsys)
    assert code == 0
    assert "removed\tteam\tgone.txt\tgone" in out
    assert _snapshot(source) == before
