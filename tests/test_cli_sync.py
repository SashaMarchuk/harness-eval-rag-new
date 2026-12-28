"""`mnv sync` over folder sources (SRC-001, SRC-002, SRC-003).

Requirement text: openspec/changes/add-providers-and-readers/specs/sources/spec.md
"""

import errno
import hashlib
import json
import multiprocessing
import os
import pathlib
import shutil
import sqlite3
import stat
from contextlib import closing, contextmanager, nullcontext
from pathlib import Path

import pytest

import mnv.sources
from mnv.cli import main
from mnv.manifest import open_manifest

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
FORMATS = Path(__file__).resolve().parent / "fixtures" / "formats"
# Hand-written parse summaries (SRC-009), one per kind of input bytes.
SPEAKER_ONE = "reader=speaker-lines utterances=1 appended=none no_speaker=0 no_time=1 timed=0/1"
PARAGRAPH_ONE = "reader=paragraphs utterances=1 appended=none no_speaker=1 no_time=1 timed=0/1"
WEBVTT_ONE = "reader=webvtt utterances=1 appended=none no_speaker=1 no_time=0 timed=1/1"
FIXTURE_SUMMARIES = {
    "document.docx": "reader=docx utterances=2 appended=5,7 no_speaker=0 no_time=1 timed=1/2",
    "numbered.srt": "reader=srt utterances=4 appended=none no_speaker=2 no_time=0 timed=4/4",
    "teams.vtt": "reader=webvtt utterances=5 appended=none no_speaker=1 no_time=0 timed=5/5",
    "turns.txt": "reader=speaker-lines utterances=5 appended=7 no_speaker=0 no_time=2 timed=3/5",
    "ukrainian.txt": "reader=paragraphs utterances=8 appended=none no_speaker=8 no_time=8 timed=0/8",
    "whisper.json": "reader=whisper utterances=3 appended=none no_speaker=0 no_time=0 timed=3/3",
}


def _write_config(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "mnv.yaml"
    path.write_text(text, encoding="utf-8")
    return path


def _sync(capsys, *args: str) -> tuple[int, list[str], list[str]]:
    code = main(["sync", *args])
    captured = capsys.readouterr()
    return code, captured.out.splitlines(), captured.err.splitlines()


def _file_error(name: str, reason: str) -> str:
    return f"mnv: error: source team: {name}: {reason}. Check the source file and retry."


def _source_error(message: str) -> str:
    return f"mnv: error: {message}. Check the source settings and access."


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
            real_read_bytes = mnv.sources.read_bytes
            target = path.resolve()

            def read_bytes(self, limits):
                if self.resolve() == target:
                    raise PermissionError(errno.EACCES, "Permission denied")
                return real_read_bytes(self, limits)

            monkeypatch.setattr(mnv.sources, "read_bytes", read_bytes)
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


def _first_syncs(source, directories, start):
    # Align the processes after CLI imports and config loading on every fresh database.
    def open_together(data_dir):
        start.wait(timeout=30)
        return open_manifest(data_dir)

    mnv.sources.open_manifest = open_together
    for directory in directories:
        os.chdir(directory)
        code = main(["sync", "--source", source])
        if code:
            start.abort()
            raise SystemExit(code)


def test_concurrent_first_syncs(tmp_path, offline_network):
    sources = ("a", "b")
    expected = {}
    for source in sources:
        folder = tmp_path / source
        folder.mkdir()
        for index in range(10):
            name = f"{index}.txt"
            content = f"Anna: {source} {index}\n".encode()
            (folder / name).write_bytes(content)
            expected[source, name] = content

    config = "sources:\n" + "".join(
        f"  {source}:\n    type: folder\n    path: ../{source}\n" for source in sources
    )
    directories = []
    for index in range(8):
        directory = tmp_path / f"round-{index}"
        directory.mkdir()
        _write_config(directory, config)
        directories.append(directory)

    ctx = multiprocessing.get_context("spawn")
    start = ctx.Barrier(len(sources))
    workers = [ctx.Process(target=_first_syncs, args=(s, directories, start)) for s in sources]
    try:
        for worker in workers:
            worker.start()
        for worker in workers:
            worker.join(timeout=45)
            assert worker.exitcode == 0
    finally:
        for worker in workers:
            if worker.is_alive():
                worker.terminate()
                worker.join()

    for directory in directories:
        data = directory / ".mnv"
        rows = _rows(directory)
        assert {(row["source"], row["source_file_id"]) for row in rows} == expected.keys()
        for row in rows:
            assert (data / row["cache_path"]).read_bytes() == expected[row["source"], row["source_file_id"]]
        with closing(sqlite3.connect(data / "manifest.sqlite")) as conn:
            assert conn.execute("PRAGMA integrity_check").fetchall() == [("ok",)]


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
        f"parsed\tteam\tWeekly Sync.txt\t{SPEAKER_ONE}",
        "new\tteam\tsub/Retro.vtt\tretro",
        f"parsed\tteam\tsub/Retro.vtt\t{WEBVTT_ONE}",
    ]

    code, out, err = _sync(capsys)
    assert code == 0
    assert err == []
    assert out == [
        "unchanged\tteam\tWeekly Sync.txt\tweekly-sync",
        f"parsed\tteam\tWeekly Sync.txt\t{SPEAKER_ONE}",
        "unchanged\tteam\tsub/Retro.vtt\tretro",
        f"parsed\tteam\tsub/Retro.vtt\t{WEBVTT_ONE}",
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
    assert out == [
        "changed\tteam\ta.txt\ta",
        f"parsed\tteam\ta.txt\t{PARAGRAPH_ONE}",
        "removed\tteam\tb.txt\tb",
    ]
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
    assert out == ["changed\tteam\ta.txt\ta", f"parsed\tteam\ta.txt\t{PARAGRAPH_ONE}"]
    assert _rows(tmp_path)[0]["sha256"] == hashlib.sha256(b"bbbb\n").hexdigest()


def test_sync_unreadable_file_is_an_error_line(tmp_path, monkeypatch, capsys):
    source = _team_source(tmp_path, monkeypatch)
    (source / "good.txt").write_text("Anna: hello\n", encoding="utf-8")
    bad = source / "bad.txt"
    bad.write_text("Marco: hi\n", encoding="utf-8")

    with _unreadable(bad, monkeypatch):
        code, out, err = _sync(capsys)

    assert code == 1
    assert err == [_file_error("bad.txt", "Permission denied")]
    assert out == [
        "error\tteam\tbad.txt\tPermission denied",
        "new\tteam\tgood.txt\tgood",
        f"parsed\tteam\tgood.txt\t{SPEAKER_ONE}",
    ]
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
        code, out, err = _sync(capsys)

    assert code == 1
    assert err == [_file_error("bad.txt", "Permission denied")]
    assert out == [
        "error\tteam\tbad.txt\tPermission denied",
        "unchanged\tteam\tgood.txt\tgood",
        f"parsed\tteam\tgood.txt\t{SPEAKER_ONE}",
    ]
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
    assert out == ["unchanged\tteam\ta.txt\ta", f"parsed\tteam\ta.txt\t{PARAGRAPH_ONE}"]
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

    assert _sync(capsys) == (
        0,
        [
            "new\ta\tone.txt\tone",
            f"parsed\ta\tone.txt\t{PARAGRAPH_ONE}",
            "new\tb\ttwo.txt\ttwo",
            f"parsed\tb\ttwo.txt\t{PARAGRAPH_ONE}",
        ],
        [],
    )
    assert _sync(capsys) == (
        0,
        [
            "unchanged\ta\tone.txt\tone",
            f"parsed\ta\tone.txt\t{PARAGRAPH_ONE}",
            "unchanged\tb\ttwo.txt\ttwo",
            f"parsed\tb\ttwo.txt\t{PARAGRAPH_ONE}",
        ],
        [],
    )
    assert _sync(capsys, "--source", "b") == (
        0, ["unchanged\tb\ttwo.txt\ttwo", f"parsed\tb\ttwo.txt\t{PARAGRAPH_ONE}"], []
    )
    assert _sync(capsys, "--source", "zzz") == (1, [], [_source_error("unknown source zzz")])


def test_sync_without_sources_is_an_error(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)

    assert _sync(capsys) == (1, [], [_source_error("no sources configured")])
    assert not (tmp_path / ".mnv").exists()


def test_sync_control_characters_in_names(tmp_path, monkeypatch, capsys):
    source = _team_source(tmp_path, monkeypatch)
    (source / "a\tb.txt").write_text("hello\n", encoding="utf-8")

    code, out, err = _sync(capsys)

    assert code == 0
    assert err == []
    assert out == ["new\tteam\ta b.txt\ta-b", f"parsed\tteam\ta b.txt\t{PARAGRAPH_ONE}"]
    row = _rows(tmp_path)[0]
    assert row["source_file_id"] == "a\tb.txt"
    assert row["name"] == "a\tb.txt"


def test_sync_unicode_line_separators_in_names(tmp_path, monkeypatch, capsys):
    source = _team_source(tmp_path, monkeypatch)
    (source / "a b c.txt").write_text("hello\n", encoding="utf-8")

    code, out, err = _sync(capsys)

    assert code == 0
    assert err == []
    assert out == ["new\tteam\ta b c.txt\ta-b-c", f"parsed\tteam\ta b c.txt\t{PARAGRAPH_ONE}"]
    assert _rows(tmp_path)[0]["name"] == "a b c.txt"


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
        f"parsed\tteam\tb.txt\t{PARAGRAPH_ONE}",
        "unchanged\tteam\tc.txt\tc",
        f"parsed\tteam\tc.txt\t{PARAGRAPH_ONE}",
        "new\tteam\tsub.txt\tsub",
        f"parsed\tteam\tsub.txt\t{PARAGRAPH_ONE}",
        "unchanged\tteam\tsub/x.txt\tx",
        f"parsed\tteam\tsub/x.txt\t{PARAGRAPH_ONE}",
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
    (source / "sub" / "b.vtt").write_text(
        "WEBVTT\n\n00:01.000 --> 00:02.000\nhi\n", encoding="utf-8"
    )

    before = _snapshot(source)
    assert _sync(capsys)[0] == 0
    assert _snapshot(source) == before

    (source / "gone.txt").unlink()
    before = _snapshot(source)
    code, out, _ = _sync(capsys)
    assert code == 0
    assert "removed\tteam\tgone.txt\tgone" in out
    assert _snapshot(source) == before


TEAM_CONFIG = "sources:\n  team:\n    type: folder\n    path: src\n"


def _cache_files(tmp_path: Path, data_dir: str = ".mnv") -> list[Path]:
    cache = tmp_path / data_dir / "cache"
    return sorted(path for path in cache.rglob("*") if path.is_file()) if cache.exists() else []


def _not_accepted_folder(tmp_path: Path, monkeypatch) -> Path:
    source = _team_source(tmp_path, monkeypatch)
    (source / "a.txt").write_text("Anna: hello\n", encoding="utf-8")
    (source / "README.md").write_text("# Notes\nfirst point\n", encoding="utf-8")
    (source / ".DS_Store").write_bytes(b"\x00\x00\x00\x01Bud1")
    (source / "notes.pdf").write_bytes(b"%PDF-1.4\n")
    return source


def test_sync_skips_files_that_are_not_accepted(tmp_path, monkeypatch, capsys):
    _not_accepted_folder(tmp_path, monkeypatch)
    _write_config(tmp_path, TEAM_CONFIG + "    suffixes: [.txt]\n")

    code, out, err = _sync(capsys)
    assert code == 0
    assert err == []
    assert out == [
        "skipped\tteam\t.DS_Store",
        "skipped\tteam\tREADME.md",
        "new\tteam\ta.txt\ta",
        f"parsed\tteam\ta.txt\t{SPEAKER_ONE}",
        "skipped\tteam\tnotes.pdf",
    ]
    rows = _rows(tmp_path)
    assert [row["source_file_id"] for row in rows] == ["a.txt"]
    assert [path.read_bytes() for path in _cache_files(tmp_path)] == [b"Anna: hello\n"]

    _write_config(tmp_path, TEAM_CONFIG + "    suffixes: [.txt, .md]\n")
    code, out, err = _sync(capsys)
    assert code == 0
    assert err == []
    assert out == [
        "skipped\tteam\t.DS_Store",
        "new\tteam\tREADME.md\treadme",
        f"parsed\tteam\tREADME.md\t{PARAGRAPH_ONE}",
        "unchanged\tteam\ta.txt\ta",
        f"parsed\tteam\ta.txt\t{SPEAKER_ONE}",
        "skipped\tteam\tnotes.pdf",
    ]
    rows = _rows(tmp_path)
    assert [row["source_file_id"] for row in rows] == ["README.md", "a.txt"]
    assert len(_cache_files(tmp_path)) == 2


def test_sync_no_longer_accepted_file_is_removed(tmp_path, monkeypatch, capsys):
    _not_accepted_folder(tmp_path, monkeypatch)
    _write_config(tmp_path, TEAM_CONFIG + "    suffixes: [.txt, .md]\n")
    assert _sync(capsys)[0] == 0
    readme_cache = tmp_path / ".mnv" / _rows(tmp_path)[0]["cache_path"]
    assert readme_cache.read_bytes() == b"# Notes\nfirst point\n"

    _write_config(tmp_path, TEAM_CONFIG + "    suffixes: [.txt]\n")
    code, out, err = _sync(capsys)

    assert code == 0
    assert err == []
    assert out == [
        "skipped\tteam\t.DS_Store",
        "skipped\tteam\tREADME.md",
        "unchanged\tteam\ta.txt\ta",
        f"parsed\tteam\ta.txt\t{SPEAKER_ONE}",
        "skipped\tteam\tnotes.pdf",
        "removed\tteam\tREADME.md\treadme",
    ]
    readme = _rows(tmp_path)[0]
    assert readme["status"] == "removed"
    assert readme["meeting_id"] == "readme"
    assert readme["cache_path"] is None
    assert not readme_cache.exists()


def test_sync_skips_symlinks_without_reading_targets(tmp_path, monkeypatch, capsys):
    source = _team_source(tmp_path, monkeypatch)
    secret = b"TOP-SECRET-7f3a91\n"
    dir_secret = b"DIR-SECRET-c2d804\n"
    (tmp_path / "outside" / "dir").mkdir(parents=True)
    (tmp_path / "outside" / "secret.txt").write_bytes(secret)
    (tmp_path / "outside" / "dir" / "x.txt").write_bytes(dir_secret)
    os.symlink("../outside/secret.txt", source / "link.txt")
    os.symlink("../outside/dir", source / "linkdir", target_is_directory=True)
    (source / "real.txt").write_text("Anna: hello\n", encoding="utf-8")

    code, out, err = _sync(capsys)

    assert code == 0
    assert err == []
    assert out == [
        "skipped\tteam\tlink.txt",
        "skipped\tteam\tlinkdir",
        "new\tteam\treal.txt\treal",
        f"parsed\tteam\treal.txt\t{SPEAKER_ONE}",
    ]
    assert [row["source_file_id"] for row in _rows(tmp_path)] == ["real.txt"]
    cached = _cache_files(tmp_path)
    assert len(cached) == 1
    for path in cached:
        content = path.read_bytes()
        assert secret not in content
        assert dir_secret not in content


def test_sync_skips_dot_folders_and_special_files(tmp_path, monkeypatch, capsys):
    source = _team_source(tmp_path, monkeypatch)
    (source / ".git").mkdir()
    (source / ".git" / "config.txt").write_text("[core]\n", encoding="utf-8")
    pipe = source / "pipe.txt"
    os.mkfifo(pipe)

    # Reading a FIFO with no writer blocks, so fail loudly instead of hanging.
    real_read_bytes = mnv.sources.read_bytes
    read = []

    def read_bytes(self, limits):
        read.append(self.name)
        if self.name in ("pipe.txt", "config.txt"):
            raise AssertionError(f"sync opened {self}")
        return real_read_bytes(self, limits)

    monkeypatch.setattr(mnv.sources, "read_bytes", read_bytes)
    code, out, err = _sync(capsys)

    assert code == 0
    assert err == []
    assert out == ["skipped\tteam\t.git/", "skipped\tteam\tpipe.txt"]
    assert read == []
    assert _rows(tmp_path) == []


def test_sync_skips_the_data_dir_inside_a_source(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    _write_config(tmp_path, "data_dir: src/store\n" + TEAM_CONFIG)
    source = tmp_path / "src"
    source.mkdir()
    (source / "a.txt").write_text("Anna: hello\n", encoding="utf-8")

    assert _sync(capsys) == (
        0, ["new\tteam\ta.txt\ta", f"parsed\tteam\ta.txt\t{SPEAKER_ONE}", "skipped\tteam\tstore/"], []
    )
    assert _sync(capsys) == (
        0,
        ["unchanged\tteam\ta.txt\ta", f"parsed\tteam\ta.txt\t{SPEAKER_ONE}", "skipped\tteam\tstore/"],
        [],
    )

    rows = _rows(tmp_path, "src/store")
    assert [row["source_file_id"] for row in rows] == ["a.txt"]
    assert [path.read_bytes() for path in _cache_files(tmp_path, "src/store")] == [
        b"Anna: hello\n"
    ]


def test_sync_suffix_edges(tmp_path, monkeypatch, capsys):
    source = _team_source(tmp_path, monkeypatch)
    (source / ".txt").write_text("dot name\n", encoding="utf-8")
    (source / "a.tar.txt").write_text("Anna: hello\n", encoding="utf-8")
    (source / "README").write_text("no suffix\n", encoding="utf-8")
    (source / "empty.txt").write_bytes(b"")

    code, out, err = _sync(capsys)

    # SRC-009: an accepted file with zero utterances is an error line, never an empty
    # meeting. The old expectation, an empty meeting, is what SRC-009 forbids (D-03).
    assert code == 1
    assert err == [_file_error("empty.txt", "transcript contains no utterances")]
    assert out == [
        "skipped\tteam\t.txt",
        "skipped\tteam\tREADME",
        "new\tteam\ta.tar.txt\ta-tar",
        f"parsed\tteam\ta.tar.txt\t{SPEAKER_ONE}",
        "error\tteam\tempty.txt\ttranscript contains no utterances",
    ]
    assert [row["source_file_id"] for row in _rows(tmp_path)] == ["a.tar.txt"]
    assert [path.read_bytes() for path in _cache_files(tmp_path)] == [b"Anna: hello\n"]


def test_sync_suffix_case_is_exact(tmp_path, monkeypatch, capsys):
    source = _team_source(tmp_path, monkeypatch)
    (source / "MEETING.TXT").write_text("Anna: hello\n", encoding="utf-8")

    assert _sync(capsys) == (0, ["skipped\tteam\tMEETING.TXT"], [])
    assert _rows(tmp_path) == []

    _write_config(tmp_path, TEAM_CONFIG + "    suffixes: [.TXT]\n")
    assert _sync(capsys) == (
        0, ["new\tteam\tMEETING.TXT\tmeeting", f"parsed\tteam\tMEETING.TXT\t{SPEAKER_ONE}"], []
    )


def test_sync_id_clash_across_two_sources(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    _write_config(
        tmp_path,
        "sources:\n"
        "  a:\n    type: folder\n    path: one\n"
        "  b:\n    type: folder\n    path: two\n",
    )
    for folder in ("one", "two"):
        (tmp_path / folder).mkdir()
        (tmp_path / folder / "Weekly Sync.txt").write_text(f"{folder}\n", encoding="utf-8")

    assert _sync(capsys, "--source", "a") == (
        0,
        ["new\ta\tWeekly Sync.txt\tweekly-sync", f"parsed\ta\tWeekly Sync.txt\t{PARAGRAPH_ONE}"],
        [],
    )
    code, out, err = _sync(capsys, "--source", "b")

    second = "weekly-sync-" + hashlib.sha256(b"b\nWeekly Sync.txt").hexdigest()[:8]
    assert second == "weekly-sync-57ea6b9d"
    assert (code, out, err) == (
        0,
        [
            "new\tb\tWeekly Sync.txt\tweekly-sync-57ea6b9d",
            f"parsed\tb\tWeekly Sync.txt\t{PARAGRAPH_ONE}",
        ],
        [],
    )
    assert [(row["source"], row["meeting_id"]) for row in _rows(tmp_path)] == [
        ("a", "weekly-sync"),
        ("b", "weekly-sync-57ea6b9d"),
    ]


def test_sync_folder_move_gets_new_key_and_clash_id(tmp_path, monkeypatch, capsys):
    source = _team_source(tmp_path, monkeypatch)
    (source / "a").mkdir()
    (source / "b").mkdir()
    (source / "a" / "Weekly Sync.txt").write_text("Anna: hello\n", encoding="utf-8")
    assert _sync(capsys) == (
        0,
        ["new\tteam\ta/Weekly Sync.txt\tweekly-sync", f"parsed\tteam\ta/Weekly Sync.txt\t{SPEAKER_ONE}"],
        [],
    )

    (source / "a" / "Weekly Sync.txt").rename(source / "b" / "Weekly Sync.txt")
    code, out, err = _sync(capsys)

    assert code == 0
    assert err == []
    assert out == [
        "new\tteam\tb/Weekly Sync.txt\tweekly-sync-c77a0954",
        f"parsed\tteam\tb/Weekly Sync.txt\t{SPEAKER_ONE}",
        "removed\tteam\ta/Weekly Sync.txt\tweekly-sync",
    ]
    old, new = _rows(tmp_path)
    assert (old["source_file_id"], old["status"], old["meeting_id"]) == (
        "a/Weekly Sync.txt", "removed", "weekly-sync"
    )
    assert (new["source_file_id"], new["status"], new["meeting_id"]) == (
        "b/Weekly Sync.txt", "new", "weekly-sync-c77a0954"
    )


def test_sync_reappearing_file_keeps_its_id(tmp_path, monkeypatch, capsys):
    source = _team_source(tmp_path, monkeypatch)
    clock = iter(f"2026-01-01T00:00:{second:02d}+00:00" for second in range(60))
    monkeypatch.setattr(mnv.sources, "now_utc", lambda: next(clock))
    (source / "a.txt").write_text("first\n", encoding="utf-8")
    assert _sync(capsys) == (0, ["new\tteam\ta.txt\ta", f"parsed\tteam\ta.txt\t{PARAGRAPH_ONE}"], [])
    first_sync = _rows(tmp_path)[0]["first_sync"]

    (source / "a.txt").unlink()
    assert _sync(capsys) == (0, ["removed\tteam\ta.txt\ta"], [])

    (source / "a.txt").write_text("first, back again\n", encoding="utf-8")
    assert _sync(capsys) == (0, ["new\tteam\ta.txt\ta", f"parsed\tteam\ta.txt\t{PARAGRAPH_ONE}"], [])

    rows = _rows(tmp_path)
    assert len(rows) == 1
    row = rows[0]
    assert (row["status"], row["meeting_id"], row["first_sync"]) == ("new", "a", first_sync)
    assert row["last_sync"] > first_sync
    assert (tmp_path / ".mnv" / row["cache_path"]).read_bytes() == b"first, back again\n"


def test_sync_identical_files_get_two_ids(tmp_path, monkeypatch, capsys):
    source = _team_source(tmp_path, monkeypatch)
    (source / "one.txt").write_text("same words\n", encoding="utf-8")
    (source / "two.txt").write_text("same words\n", encoding="utf-8")

    assert _sync(capsys) == (
        0,
        [
            "new\tteam\tone.txt\tone",
            f"parsed\tteam\tone.txt\t{PARAGRAPH_ONE}",
            "new\tteam\ttwo.txt\ttwo",
            f"parsed\tteam\ttwo.txt\t{PARAGRAPH_ONE}",
        ],
        [],
    )
    rows = _rows(tmp_path)
    assert [row["meeting_id"] for row in rows] == ["one", "two"]
    assert rows[0]["sha256"] == rows[1]["sha256"]
    assert rows[0]["cache_path"] != rows[1]["cache_path"]


def test_sync_unicode_names_keep_letters(tmp_path, monkeypatch, capsys):
    source = _team_source(tmp_path, monkeypatch)
    (source / "Нарада.txt").write_text("Анна: привіт\n", encoding="utf-8")

    assert _sync(capsys) == (
        0, ["new\tteam\tНарада.txt\tнарада", f"parsed\tteam\tНарада.txt\t{SPEAKER_ONE}"], []
    )
    assert _rows(tmp_path)[0]["meeting_id"] == "нарада"


def test_sync_stores_source_format(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    config = (
        "sources:\n"
        "  team:\n    type: folder\n    path: src\n    format: {format}\n"
        "  plain:\n    type: folder\n    path: plain\n"
    )
    _write_config(tmp_path, config.format(format="webvtt"))
    for folder, name in (("src", "a.txt"), ("plain", "b.txt")):
        (tmp_path / folder).mkdir()
        (tmp_path / folder / name).write_text(f"{name}\n", encoding="utf-8")

    webvtt_a = "reader=webvtt utterances=1 appended=none no_speaker=1 no_time=1 timed=0/1"
    assert _sync(capsys) == (
        0,
        [
            "new\tplain\tb.txt\tb",
            f"parsed\tplain\tb.txt\t{PARAGRAPH_ONE}",
            "new\tteam\ta.txt\ta",
            f"parsed\tteam\ta.txt\t{webvtt_a}",
        ],
        [],
    )
    assert [(row["source"], row["format"]) for row in _rows(tmp_path)] == [
        ("plain", None),
        ("team", "webvtt"),
    ]

    # The bytes are unchanged; only the configured format moves.
    _write_config(tmp_path, config.format(format="srt"))
    srt_a = "reader=srt utterances=1 appended=none no_speaker=1 no_time=1 timed=0/1"
    assert _sync(capsys) == (
        0,
        [
            "unchanged\tplain\tb.txt\tb",
            f"parsed\tplain\tb.txt\t{PARAGRAPH_ONE}",
            "unchanged\tteam\ta.txt\ta",
            f"parsed\tteam\ta.txt\t{srt_a}",
        ],
        [],
    )
    assert [(row["source"], row["format"]) for row in _rows(tmp_path)] == [
        ("plain", None),
        ("team", "srt"),
    ]

    # An unknown reader name is a config error before any file is read (D-05).
    # The old expectation, an unknown name accepted and stored, is what D-05 forbids;
    # exact exit code, exact stderr and unchanged rows are at least as strict (D-03 rule).
    before = [tuple(row) for row in _rows(tmp_path)]
    _write_config(tmp_path, config.format(format="no-such-reader"))
    message = (
        "mnv: error: sources.team.format has an invalid value: expected one of"
        " docx, whisper, webvtt, srt, speaker-lines, paragraphs"
        ". Check mnv.yaml and retry."
    )
    assert _sync(capsys) == (1, [], [message])
    assert [tuple(row) for row in _rows(tmp_path)] == before
    assert [(row["source"], row["format"]) for row in _rows(tmp_path)] == [
        ("plain", None),
        ("team", "srt"),
    ]


def test_sync_source_format_chooses_the_reader(tmp_path, monkeypatch, capsys):
    # SRC-005: the source `format` names the reader; without it, the detection order runs.
    source = _team_source(tmp_path, monkeypatch)
    _write_config(tmp_path, TEAM_CONFIG + "    format: paragraphs\n")
    shutil.copy(FORMATS / "turns.txt", source / "turns.txt")

    assert _sync(capsys) == (
        0, ["new\tteam\tturns.txt\tturns", f"parsed\tteam\tturns.txt\t{PARAGRAPH_ONE}"], []
    )
    assert [row["format"] for row in _rows(tmp_path)] == ["paragraphs"]

    _write_config(tmp_path, TEAM_CONFIG)
    code, out, err = _sync(capsys)

    detected = FIXTURE_SUMMARIES["turns.txt"]
    assert (code, out, err) == (
        0, ["unchanged\tteam\tturns.txt\tturns", f"parsed\tteam\tturns.txt\t{detected}"], []
    )
    oracle = json.loads((FORMATS / "turns.expected.json").read_text(encoding="utf-8"))
    assert out[1].split("\t")[3].split()[0] == f"reader={oracle['reader']}"
    assert [row["format"] for row in _rows(tmp_path)] == [None]


def test_sync_reads_each_fixture_with_the_detected_reader(tmp_path, monkeypatch, capsys):
    # SRC-005 without a source `format`: DOCX by name, then the content order.
    # Only the fixtures are copied: an `*.expected.json` oracle would be read as a file.
    source = _team_source(tmp_path, monkeypatch)
    for file_name in FIXTURE_SUMMARIES:
        shutil.copy(FORMATS / file_name, source / file_name)

    code, out, err = _sync(capsys)

    expected = []
    for file_name, summary in FIXTURE_SUMMARIES.items():
        meeting_id = file_name.split(".")[0]
        expected += [
            f"new\tteam\t{file_name}\t{meeting_id}",
            f"parsed\tteam\t{file_name}\t{summary}",
        ]
    assert (code, out, err) == (0, expected, [])
    assert len(out) == 12
    for file_name, line in zip(FIXTURE_SUMMARIES, out[1::2], strict=True):
        oracle_path = FORMATS / (file_name.split(".")[0] + ".expected.json")
        oracle = json.loads(oracle_path.read_text(encoding="utf-8"))
        assert line.split("\t")[3].split()[0] == f"reader={oracle['reader']}", file_name


def test_sync_file_that_becomes_empty_keeps_its_row(tmp_path, monkeypatch, capsys):
    # SRC-009: a file that now fails to read is never removed and keeps its meeting.
    source = _team_source(tmp_path, monkeypatch)
    path = source / "a.txt"
    path.write_bytes(b"Anna: hello\n")
    assert _sync(capsys)[0] == 0
    synced = _rows(tmp_path)[0]

    path.write_bytes(b"")
    code, out, err = _sync(capsys)

    assert (code, out, err) == (
        1,
        ["error\tteam\ta.txt\ttranscript contains no utterances"],
        [_file_error("a.txt", "transcript contains no utterances")],
    )
    assert not any(line.startswith("removed") for line in out)
    rows = _rows(tmp_path)
    assert len(rows) == 1
    row = rows[0]
    assert row["status"] == "error"
    for column in ("sha256", "meeting_id", "cache_path", "first_sync"):
        assert row[column] == synced[column], column
    assert (tmp_path / ".mnv" / row["cache_path"]).read_bytes() == b"Anna: hello\n"

    path.write_bytes(b"Anna: hello\n")
    assert _sync(capsys) == (
        0, ["unchanged\tteam\ta.txt\ta", f"parsed\tteam\ta.txt\t{SPEAKER_ONE}"], []
    )


def test_sync_undecodable_file_is_an_error_line(tmp_path, monkeypatch, capsys):
    source = _team_source(tmp_path, monkeypatch)
    (source / "bad.txt").write_bytes(b"caf\xe9\n")
    (source / "good.txt").write_bytes(b"Anna: hello\n")

    assert _sync(capsys) == (
        1,
        [
            "error\tteam\tbad.txt\tcannot decode the file as UTF-8 or UTF-16",
            "new\tteam\tgood.txt\tgood",
            f"parsed\tteam\tgood.txt\t{SPEAKER_ONE}",
        ],
        [_file_error("bad.txt", "cannot decode the file as UTF-8 or UTF-16")],
    )
    assert [row["source_file_id"] for row in _rows(tmp_path)] == ["good.txt"]
    assert len(_cache_files(tmp_path)) == 1


def test_sync_damaged_docx_is_an_error_line(tmp_path, monkeypatch, capsys, eof_docx):
    # CR-01 (37-REVIEW): zipfile raises EOFError on these bytes. The file is one error
    # line and the sync goes on with the next file (SRC-003).
    source = _team_source(tmp_path, monkeypatch)
    (source / "bad.docx").write_bytes(eof_docx)
    (source / "good.txt").write_bytes(b"Anna: hello\n")

    assert _sync(capsys) == (
        1,
        [
            "error\tteam\tbad.docx\tcannot read the file as DOCX",
            "new\tteam\tgood.txt\tgood",
            f"parsed\tteam\tgood.txt\t{SPEAKER_ONE}",
        ],
        [_file_error("bad.docx", "cannot read the file as DOCX")],
    )
    assert [row["source_file_id"] for row in _rows(tmp_path)] == ["good.txt"]
    assert len(_cache_files(tmp_path)) == 1


def test_sync_docx_format_on_a_text_file_is_an_error_line(tmp_path, monkeypatch, capsys):
    # An explicit format wins over the name: the `.docx` file is still read as DOCX,
    # and the text file is refused by the DOCX reader.
    source = _team_source(tmp_path, monkeypatch)
    _write_config(tmp_path, TEAM_CONFIG + "    format: docx\n")
    (source / "a.txt").write_bytes(b"Anna: hello\n")
    shutil.copy(FORMATS / "document.docx", source / "document.docx")

    docx = FIXTURE_SUMMARIES["document.docx"]
    assert _sync(capsys) == (
        1,
        [
            "error\tteam\ta.txt\tcannot read the file as DOCX",
            "new\tteam\tdocument.docx\tdocument",
            f"parsed\tteam\tdocument.docx\t{docx}",
        ],
        [_file_error("a.txt", "cannot read the file as DOCX")],
    )
    assert [row["source_file_id"] for row in _rows(tmp_path)] == ["document.docx"]


def _fail_cache_write(monkeypatch, content: bytes) -> None:
    """Make the cache write of one file's content fail as a full disk would."""
    real_write_cache = mnv.sources.write_cache

    def write_cache(path, data):
        if data == content:
            raise OSError(errno.ENOSPC, "No space left on device")
        real_write_cache(path, data)

    monkeypatch.setattr(mnv.sources, "write_cache", write_cache)


def test_sync_cache_write_failure_does_not_stop_the_others(tmp_path, monkeypatch, capsys):
    source = _team_source(tmp_path, monkeypatch)
    (source / "a.txt").write_text("first\n", encoding="utf-8")
    (source / "b.txt").write_text("second\n", encoding="utf-8")
    (source / "c.txt").write_text("third\n", encoding="utf-8")
    _fail_cache_write(monkeypatch, b"second\n")

    code, out, err = _sync(capsys)

    assert code == 1
    assert err == [_file_error("b.txt", "No space left on device")]
    assert out == [
        "new\tteam\ta.txt\ta",
        f"parsed\tteam\ta.txt\t{PARAGRAPH_ONE}",
        "error\tteam\tb.txt\tNo space left on device",
        "new\tteam\tc.txt\tc",
        f"parsed\tteam\tc.txt\t{PARAGRAPH_ONE}",
    ]
    assert [row["source_file_id"] for row in _rows(tmp_path)] == ["a.txt", "c.txt"]

    monkeypatch.undo()
    monkeypatch.chdir(tmp_path)
    assert _sync(capsys) == (
        0,
        [
            "unchanged\tteam\ta.txt\ta",
            f"parsed\tteam\ta.txt\t{PARAGRAPH_ONE}",
            "new\tteam\tb.txt\tb",
            f"parsed\tteam\tb.txt\t{PARAGRAPH_ONE}",
            "unchanged\tteam\tc.txt\tc",
            f"parsed\tteam\tc.txt\t{PARAGRAPH_ONE}",
        ],
        [],
    )


def test_sync_cache_delete_failure_keeps_the_row_for_the_next_sync(
    tmp_path, monkeypatch, capsys
):
    source = _team_source(tmp_path, monkeypatch)
    (source / "a.txt").write_text("first\n", encoding="utf-8")
    (source / "b.txt").write_text("second\n", encoding="utf-8")
    assert _sync(capsys)[0] == 0
    cache = tmp_path / ".mnv" / _rows(tmp_path)[1]["cache_path"]
    (source / "b.txt").unlink()
    real_unlink = pathlib.Path.unlink

    def unlink(self, missing_ok=False):
        if self.resolve() == cache.resolve():
            raise PermissionError(errno.EACCES, "Permission denied")
        real_unlink(self, missing_ok=missing_ok)

    monkeypatch.setattr(pathlib.Path, "unlink", unlink)
    code, out, err = _sync(capsys)

    assert code == 1
    assert err == [_file_error("b.txt", "Permission denied")]
    assert out == [
        "unchanged\tteam\ta.txt\ta",
        f"parsed\tteam\ta.txt\t{PARAGRAPH_ONE}",
        "error\tteam\tb.txt\tPermission denied",
    ]
    assert cache.is_file()
    assert _rows(tmp_path)[1]["status"] != "removed"

    monkeypatch.setattr(pathlib.Path, "unlink", real_unlink)
    assert _sync(capsys) == (
        0,
        ["unchanged\tteam\ta.txt\ta", f"parsed\tteam\ta.txt\t{PARAGRAPH_ONE}", "removed\tteam\tb.txt\tb"],
        [],
    )
    assert not cache.exists()


def test_sync_name_that_is_not_utf8_gets_a_safe_label(tmp_path, monkeypatch, capsys):
    """Linux hands such a name over with surrogate escapes; APFS refuses it, so fake it."""
    source = _team_source(tmp_path, monkeypatch)
    (source / "cafe.txt").write_text("Anna: hi\n", encoding="utf-8")
    (source / "cafe.pdf").write_text("# notes\n", encoding="utf-8")
    real_scandir = os.scandir

    class Renamed:
        def __init__(self, entry):
            self._entry = entry
            self.name = entry.name.replace("cafe", "caf\udce9")
            self.path = entry.path

        def __getattr__(self, attribute):
            return getattr(self._entry, attribute)

    def scandir(directory):
        if Path(directory) != Path("src"):
            return real_scandir(directory)
        with real_scandir(directory) as scanned:
            entries = [Renamed(entry) for entry in scanned]
        return nullcontext(entries)

    monkeypatch.setattr(mnv.sources.os, "scandir", scandir)
    code, out, err = _sync(capsys)

    assert code == 0
    assert err == []
    assert out == [
        "skipped\tteam\tcaf\\xe9.pdf",
        "new\tteam\tcaf\\xe9.txt\tcaf-xe9",
        f"parsed\tteam\tcaf\\xe9.txt\t{SPEAKER_ONE}",
    ]
    assert [row["source_file_id"] for row in _rows(tmp_path)] == ["caf\\xe9.txt"]


def test_sync_restores_a_missing_cache_copy_of_an_unchanged_file(tmp_path, monkeypatch, capsys):
    source = _team_source(tmp_path, monkeypatch)
    (source / "a.txt").write_text("Anna: hello\n", encoding="utf-8")
    assert _sync(capsys)[0] == 0
    cache = tmp_path / ".mnv" / _rows(tmp_path)[0]["cache_path"]
    cache.unlink()

    assert _sync(capsys) == (
        0, ["unchanged\tteam\ta.txt\ta", f"parsed\tteam\ta.txt\t{SPEAKER_ONE}"], []
    )
    assert cache.read_bytes() == b"Anna: hello\n"
    assert tmp_path / ".mnv" / _rows(tmp_path)[0]["cache_path"] == cache


@pytest.mark.parametrize("folder", [".mnv", ".mnv/cache", ".mnv/cache/team", "./.mnv/../.mnv"])
def test_sync_refuses_a_source_folder_inside_the_data_dir(tmp_path, monkeypatch, capsys, folder):
    monkeypatch.chdir(tmp_path)
    _write_config(tmp_path, f"sources:\n  team:\n    type: folder\n    path: {folder}\n")
    (tmp_path / ".mnv" / "cache").mkdir(parents=True)
    (tmp_path / ".mnv" / "cache" / "a.txt").write_text("Anna: hello\n", encoding="utf-8")

    for _ in range(2):
        assert _sync(capsys) == (
            1, [], [_source_error(f"source team: folder {folder} lies inside data_dir")]
        )
    assert _cache_files(tmp_path) == [tmp_path / ".mnv" / "cache" / "a.txt"]


def test_sync_refuses_a_source_folder_that_is_the_cache_through_a_link(
    tmp_path, monkeypatch, capsys
):
    # The paths differ as text, but name one folder: the cache must not be read.
    monkeypatch.chdir(tmp_path)
    _write_config(tmp_path, "sources:\n  team:\n    type: folder\n    path: big\n")
    (tmp_path / "big").mkdir()
    (tmp_path / "big" / "a.txt").write_text("Anna: hello\n", encoding="utf-8")
    (tmp_path / ".mnv").mkdir()
    (tmp_path / ".mnv" / "cache").symlink_to(Path("..") / "big")

    for _ in range(2):
        assert _sync(capsys) == (
            1, [], [_source_error("source team: folder big lies inside data_dir")]
        )
    assert sorted(p.name for p in (tmp_path / "big").rglob("*")) == ["a.txt"]


def test_sync_never_enters_the_cache_through_a_linked_folder(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    _write_config(tmp_path, "sources:\n  team:\n    type: folder\n    path: .\n")
    (tmp_path / "a.txt").write_text("Anna: hello\n", encoding="utf-8")
    (tmp_path / "store").mkdir()
    (tmp_path / ".mnv").mkdir()
    (tmp_path / ".mnv" / "cache").symlink_to(Path("..") / "store")

    # An external cache link must fail before it can write to the linked folder.
    assert _sync(capsys) == (1, [], [_source_error("source team: path outside allowed folder")])
    assert not list((tmp_path / "store").iterdir())
    assert not _rows(tmp_path)

    # A link inside data_dir still supports sync without re-importing cached files.
    cache = tmp_path / ".mnv" / "cache"
    cache.unlink()
    (cache.parent / "store").mkdir()
    cache.symlink_to("store", target_is_directory=True)
    first = _sync(capsys)
    assert first[0] == 0
    assert "new\tteam\ta.txt\ta" in first[1]
    second = _sync(capsys)
    assert second[0] == 0
    assert "unchanged\tteam\ta.txt\ta" in second[1]
    assert not any(line.startswith("new") for line in second[1]), second[1]
    assert len([row for row in _rows(tmp_path) if row["status"] != "skipped"]) == 1


def test_sync_reads_a_source_folder_beside_the_cache_in_the_data_dir(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    _write_config(tmp_path, "data_dir: meetings\nsources:\n  team:\n    type: folder\n    path: meetings/raw\n")
    (tmp_path / "meetings" / "raw").mkdir(parents=True)
    (tmp_path / "meetings" / "raw" / "a.txt").write_text("Anna: hello\n", encoding="utf-8")

    assert _sync(capsys) == (0, ["new\tteam\ta.txt\ta", f"parsed\tteam\ta.txt\t{SPEAKER_ONE}"], [])
    assert _sync(capsys) == (
        0, ["unchanged\tteam\ta.txt\ta", f"parsed\tteam\ta.txt\t{SPEAKER_ONE}"], []
    )
    assert len(_rows(tmp_path, "meetings")) == 1


def test_sync_source_option_checks_only_that_source(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    _write_config(
        tmp_path, "sources:\n  a:\n    type: folder\n    path: src\n  b:\n    type: folder\n"
    )
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "x.txt").write_text("Anna: hello\n", encoding="utf-8")

    assert _sync(capsys, "--source", "a") == (
        0, ["new\ta\tx.txt\tx", f"parsed\ta\tx.txt\t{SPEAKER_ONE}"], []
    )
    assert _sync(capsys) == (
        1, [], ["mnv: error: missing required key sources.b.path. Check mnv.yaml and retry."]
    )


class _FailingCommit:
    """A manifest connection whose COMMIT fails; sqlite3.Connection cannot be patched."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn

    def execute(self, sql, *args):
        if sql == "COMMIT":
            raise sqlite3.OperationalError("disk I/O error")
        return self._conn.execute(sql, *args)

    @property
    def in_transaction(self) -> bool:
        return self._conn.in_transaction


def test_failed_commit_keeps_the_committed_cache_copy(tmp_path):
    data_dir = tmp_path / ".mnv"
    fields = {
        "source": "team", "key": "a.txt", "name": "a.txt", "modified_time": None,
        "origin": "sync", "format": None, "cache_suffix": ".txt",
    }
    with closing(open_manifest(data_dir)) as conn:
        assert mnv.sources.record_entry(conn, data_dir, content=b"first\n", **fields) == (
            "new", "a"
        )
        with pytest.raises(sqlite3.OperationalError):
            mnv.sources.record_entry(
                _FailingCommit(conn), data_dir, content=b"second\n", **fields
            )
        row = conn.execute("SELECT sha256, cache_path FROM files").fetchone()

    assert row["sha256"] == hashlib.sha256(b"first\n").hexdigest()
    assert (data_dir / row["cache_path"]).read_bytes() == b"first\n"


def test_sync_manifest_failure_on_a_read_error_does_not_stop_the_others(
    tmp_path, monkeypatch, capsys
):
    source = _team_source(tmp_path, monkeypatch)
    (source / "good.txt").write_text("Anna: hello\n", encoding="utf-8")
    bad = source / "bad.txt"
    bad.write_text("Marco: hi\n", encoding="utf-8")

    def mark_error(conn, source, key):
        raise sqlite3.OperationalError("database is locked")

    monkeypatch.setattr(mnv.sources, "_mark_error", mark_error)
    with _unreadable(bad, monkeypatch):
        code, out, err = _sync(capsys)

    assert code == 1
    assert err == [_file_error("bad.txt", "Permission denied")]
    assert out == [
        "error\tteam\tbad.txt\tPermission denied",
        "new\tteam\tgood.txt\tgood",
        f"parsed\tteam\tgood.txt\t{SPEAKER_ONE}",
    ]


def test_sync_manifest_failure_in_one_source_keeps_lines_and_other_sources(
    tmp_path, monkeypatch, capsys
):
    monkeypatch.chdir(tmp_path)
    _write_config(
        tmp_path,
        "sources:\n  a:\n    type: folder\n    path: src-a\n"
        "  b:\n    type: folder\n    path: src-b\n",
    )
    for name in ("a", "b"):
        (tmp_path / f"src-{name}").mkdir()
        (tmp_path / f"src-{name}" / f"{name}.txt").write_text(f"{name}\n", encoding="utf-8")
    real_remove_missing = mnv.sources._remove_missing

    def remove_missing(conn, data_dir, source, present, **kwargs):
        if source == "a":
            raise sqlite3.OperationalError("database is locked")
        return real_remove_missing(conn, data_dir, source, present, **kwargs)

    monkeypatch.setattr(mnv.sources, "_remove_missing", remove_missing)

    assert _sync(capsys) == (
        1,
        [
            "new\ta\ta.txt\ta",
            f"parsed\ta\ta.txt\t{PARAGRAPH_ONE}",
            "new\tb\tb.txt\tb",
            f"parsed\tb\tb.txt\t{PARAGRAPH_ONE}",
        ],
        [_source_error("source a: database is locked")],
    )


def test_sync_source_path_in_a_symlink_loop_is_one_error(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    _write_config(tmp_path, "sources:\n  team:\n    type: folder\n    path: loop\n")
    (tmp_path / "loop").symlink_to("loop")

    assert _sync(capsys) == (
        1, [], [_source_error("source team: folder loop is not a readable directory")]
    )


@pytest.mark.parametrize("restricted", [False, True])
def test_sync_mixed_markdown_folder(tmp_path, monkeypatch, capsys, restricted):
    source = _not_accepted_folder(tmp_path, monkeypatch)
    (source / "README.md").rename(source / "notes.md")
    if not restricted:
        _write_config(tmp_path, TEAM_CONFIG + "    suffixes: [.txt, .md]\n")

    code, out, err = _sync(capsys)
    assert (code, err) == (0, [])
    assert out[:3] == [
        "skipped\tteam\t.DS_Store",
        "new\tteam\ta.txt\ta",
        f"parsed\tteam\ta.txt\t{SPEAKER_ONE}",
    ]
    names = ["a.txt"]
    if restricted:
        assert out[3:] == ["skipped\tteam\tnotes.md", "skipped\tteam\tnotes.pdf"]
    else:
        assert out[3:] == [
            "new\tteam\tnotes.md\tnotes",
            f"parsed\tteam\tnotes.md\t{PARAGRAPH_ONE}",
            "skipped\tteam\tnotes.pdf",
        ]
        names.append("notes.md")
    rows = _rows(tmp_path)
    assert [row["source_file_id"] for row in rows] == names
    assert len(_cache_files(tmp_path)) == len(names)
    for row in rows:
        assert row["status"] == "new"
        cached = tmp_path / ".mnv" / row["cache_path"]
        assert cached.read_bytes() == (source / row["source_file_id"]).read_bytes()


def test_sync_markdown_speakers_with_explicit_suffix(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    source = tmp_path / "src"
    source.mkdir()
    (source / "notes.md").write_text(
        "---\ntitle: Weekly sync\ndate: 2026-11-03\n---\n# Notes\nAna: hello\nBen: hi\n"
    )
    _write_config(tmp_path, TEAM_CONFIG + "    suffixes: [.md]\n")
    code, out, err = _sync(capsys)
    assert (code, err) == (0, [])
    assert out == [
        "new\tteam\tnotes.md\tnotes",
        (
            "parsed\tteam\tnotes.md\treader=speaker-lines utterances=2 appended=none "
            "no_speaker=0 no_time=2 timed=0/2"
        ),
    ]
