"""`mnv add` registers one transcript file (SRC-004 Upload, SRC-002 refusals).

Requirement text: openspec/changes/add-providers-and-readers/specs/sources/spec.md
"""

import hashlib
import json
import os
import shutil
import sqlite3
from pathlib import Path

import pytest

from mnv.cli import main

TEAM_CONFIG = "sources:\n  team:\n    type: folder\n    path: src\n"
FORMATS = Path(__file__).resolve().parent / "fixtures" / "formats"

# SRC-009 summary of every one-line `Name: text` input in this file, written by hand.
SPEAKER_ONE = "reader=speaker-lines utterances=1 appended=none no_speaker=0 no_time=1 timed=0/1"
READER_LIST = "docx, whisper, webvtt, srt, speaker-lines, paragraphs"
FORMAT_USAGE_ERROR = f"mnv: error: argument --format: must be one of {READER_LIST}. Check mnv add --help."


def _add(capsys, *args: str) -> tuple[int, list[str], list[str]]:
    code = main(["add", *args])
    captured = capsys.readouterr()
    return code, captured.out.splitlines(), captured.err.splitlines()


def _rows(tmp_path: Path, data_dir: str = ".mnv") -> list[sqlite3.Row]:
    """Manifest rows; none when the manifest was never created."""
    path = tmp_path / data_dir / "manifest.sqlite"
    if not path.exists():
        return []
    conn = sqlite3.connect(path)
    try:
        conn.row_factory = sqlite3.Row
        return conn.execute("SELECT * FROM files ORDER BY source, source_file_id").fetchall()
    finally:
        conn.close()


def _transcript(tmp_path: Path, relative: str, text: str = "Anna: hello\n") -> Path:
    path = tmp_path / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def test_add_upload_registers_weekly_sync(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    path = _transcript(tmp_path, "notes/Weekly Sync.txt")
    resolved = str((tmp_path / "notes" / "Weekly Sync.txt").resolve())

    code, out, err = _add(capsys, "notes/Weekly Sync.txt")

    assert (code, err) == (0, [])
    assert out == [
        f"new\tupload\t{resolved}\tweekly-sync",
        f"parsed\tupload\t{resolved}\t{SPEAKER_ONE}",
    ]
    [row] = _rows(tmp_path)
    assert row["source"] == "upload"
    assert row["source_file_id"] == resolved
    assert row["name"] == "Weekly Sync.txt"
    assert row["origin"] == "add"
    assert row["meeting_id"] == "weekly-sync"
    assert row["status"] == "new"
    assert (tmp_path / ".mnv" / row["cache_path"]).read_bytes() == path.read_bytes()


def _assert_refused(tmp_path: Path, code: int, out: list[str], err: list[str]) -> None:
    assert code == 1
    assert out == []
    assert len(err) == 1, err
    assert err[0].startswith("mnv: error: ")
    assert _rows(tmp_path) == []


def test_add_refuses_configured_source(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "mnv.yaml").write_text(TEAM_CONFIG, encoding="utf-8")
    (tmp_path / "src").mkdir()
    _transcript(tmp_path, "f.txt")

    code, out, err = _add(capsys, "f.txt", "--source", "team")

    _assert_refused(tmp_path, code, out, err)
    assert err[0].startswith("mnv: error: source team is configured")
    assert not (tmp_path / ".mnv").exists()


@pytest.mark.parametrize("name", ["notes.pdf", "README.rst", ".hidden.txt", ".DS_Store", "notes.md"])
def test_add_refuses_unaccepted_or_dot_file(tmp_path, monkeypatch, capsys, name):
    monkeypatch.chdir(tmp_path)
    _transcript(tmp_path, name)

    code, out, err = _add(capsys, name)

    _assert_refused(tmp_path, code, out, err)
    expected = (
        f'mnv: error: {name}: not an accepted file (a name must not start with "." '
        "and its suffix must be one of .txt, .vtt, .srt, .json, .docx). "
        "Check the input path and file permissions."
    )
    assert err == [expected]
    assert not (tmp_path / ".mnv").exists()


def test_add_refuses_missing_file_directory_and_broken_symlinks(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    target = _transcript(tmp_path, "real.txt", "Speaker: synthetic text\n")
    (tmp_path / "folder.txt").mkdir()
    (tmp_path / "link.txt").symlink_to("missing.txt")
    (tmp_path / "dir-link.txt").symlink_to("folder.txt")
    (tmp_path / "loop.txt").symlink_to(tmp_path / "loop.txt")

    for name in ("missing.txt", "folder.txt", "link.txt", "dir-link.txt", "loop.txt"):
        code, out, err = _add(capsys, name)
        _assert_refused(tmp_path, code, out, err)
        assert "not a regular file" in err[0]
    assert not (tmp_path / ".mnv").exists()

    # A direct local path can point to a regular file through a symlink. The link
    # is a second name, so it keeps its own path, as in a direct ingest.
    (tmp_path / "link.txt").unlink()
    (tmp_path / "link.txt").symlink_to(target)
    code, out, err = _add(capsys, "link.txt")
    assert code == 0 and not err
    assert out[0] == f"new\tupload\t{tmp_path.resolve() / 'link.txt'}\tlink"
    row = _rows(tmp_path)[0]
    assert row["source_file_id"] == str(tmp_path.resolve() / "link.txt")
    assert (tmp_path / ".mnv" / row["cache_path"]).read_bytes() == target.read_bytes()


def test_add_refuses_a_path_that_is_not_utf8(tmp_path, monkeypatch, capsys):
    # Linux hands such a name to Python with a surrogate escape; it cannot be
    # hashed, stored or printed as UTF-8, so it is refused before any file access.
    monkeypatch.chdir(tmp_path)

    code, out, err = _add(capsys, "caf\udce9.txt")

    _assert_refused(tmp_path, code, out, err)
    assert err == ["mnv: error: caf\\xe9.txt: the path is not valid UTF-8. Check the input path and file permissions."]
    assert not (tmp_path / ".mnv").exists()


def test_add_refuses_invalid_source_name(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    _transcript(tmp_path, "f.txt")

    for name in ("Bad", "../up", ""):
        code, out, err = _add(capsys, "f.txt", "--source", name)
        _assert_refused(tmp_path, code, out, err)
        assert err[0].startswith("mnv: error: invalid source name")
    assert not (tmp_path / ".mnv").exists()


def test_add_other_source_name(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "mnv.yaml").write_text(TEAM_CONFIG, encoding="utf-8")
    _transcript(tmp_path, "f.txt")
    resolved = str((tmp_path / "f.txt").resolve())

    code, out, err = _add(capsys, "f.txt", "--source", "inbox")

    assert (code, err) == (0, [])
    assert out == [f"new\tinbox\t{resolved}\tf", f"parsed\tinbox\t{resolved}\t{SPEAKER_ONE}"]
    [row] = _rows(tmp_path)
    assert (row["source"], row["origin"]) == ("inbox", "add")
    assert (tmp_path / ".mnv" / row["cache_path"]).is_file()
    assert row["cache_path"].startswith("cache/inbox/")


def test_add_stores_format(tmp_path, monkeypatch, capsys):
    # D-05 (D-03 rule): an unknown reader name used to be stored as given; it is now a
    # usage error that writes nothing, which is at least as strict as the old check.
    monkeypatch.chdir(tmp_path)
    for name in ("a.srt", "b.txt", "c.txt", "d.txt"):
        _transcript(tmp_path, name)

    code, out, err = _add(capsys, "a.srt", "--format", "srt")
    assert (code, err) == (0, [])
    assert out[1].endswith(
        "\treader=srt utterances=1 appended=none no_speaker=1 no_time=1 timed=0/1"
    )
    with pytest.raises(SystemExit) as excinfo:
        main(["add", "b.txt", "--format", "anything-at-all"])
    assert excinfo.value.code == 2
    assert capsys.readouterr().err.splitlines()[-1] == FORMAT_USAGE_ERROR
    assert _add(capsys, "c.txt")[0] == 0
    with pytest.raises(SystemExit) as excinfo:
        main(["add", "d.txt", "--format", ""])
    assert excinfo.value.code == 2
    assert "--format" in capsys.readouterr().err

    formats = {row["name"]: row["format"] for row in _rows(tmp_path)}
    assert formats == {"a.srt": "srt", "c.txt": None}


def test_add_format_chooses_the_reader(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    shutil.copy(FORMATS / "turns.txt", tmp_path / "turns.txt")
    resolved = str((tmp_path / "turns.txt").resolve())

    assert _add(capsys, "turns.txt", "--format", "paragraphs") == (
        0,
        [
            f"new\tupload\t{resolved}\tturns",
            (
                f"parsed\tupload\t{resolved}\treader=paragraphs utterances=1 appended=none"
                " no_speaker=1 no_time=1 timed=0/1"
            ),
        ],
        [],
    )
    [row] = _rows(tmp_path)
    assert row["format"] == "paragraphs"

    code, out, err = _add(capsys, "turns.txt")
    assert (code, out, err) == (
        0,
        [
            f"unchanged\tupload\t{resolved}\tturns",
            (
                f"parsed\tupload\t{resolved}\treader=speaker-lines utterances=5 appended=7"
                " no_speaker=0 no_time=2 timed=3/5"
            ),
        ],
        [],
    )
    [row] = _rows(tmp_path)
    assert row["format"] is None
    expected = json.loads((FORMATS / "turns.expected.json").read_text(encoding="utf-8"))
    assert out[1].split("\t")[3].split()[0] == f"reader={expected['reader']}"


@pytest.mark.parametrize("content", [b"", b"\n \n\t\n"], ids=["empty", "blank-lines"])
def test_add_file_without_utterances_is_refused(tmp_path, monkeypatch, capsys, content):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "empty.txt").write_bytes(content)

    code, out, err = _add(capsys, "empty.txt")

    _assert_refused(tmp_path, code, out, err)
    assert err == ["mnv: error: cannot read empty.txt: transcript contains no utterances. Check the input path and file permissions."]
    assert not (tmp_path / ".mnv").exists()


@pytest.mark.parametrize("name", ["SRT", " srt", "webvtt ", "no-such-reader"])
def test_add_unknown_format_is_a_usage_error(tmp_path, monkeypatch, capsys, name):
    monkeypatch.chdir(tmp_path)
    _transcript(tmp_path, "f.txt")

    with pytest.raises(SystemExit) as excinfo:
        main(["add", "f.txt", "--format", name])

    assert excinfo.value.code == 2
    assert capsys.readouterr().err.splitlines()[-1] == FORMAT_USAGE_ERROR
    assert not (tmp_path / ".mnv").exists()


@pytest.mark.parametrize(
    ("name", "content", "options", "reason"),
    [
        ("bad.txt", b"caf\xe9\n", [], "cannot decode the file as UTF-8 or UTF-16"),
        ("notes.txt", b"Anna: hello\n", ["--format", "docx"], "cannot read the file as DOCX"),
        (
            "notes.json",
            b"Anna: hello\n",
            ["--format", "whisper"],
            "cannot read the file as Whisper JSON",
        ),
    ],
    ids=["undecodable", "docx-on-text", "whisper-on-text"],
)
def test_add_unreadable_bytes_are_refused(
    tmp_path, monkeypatch, capsys, name, content, options, reason
):
    # A named reader never falls back to detection (SRC-005): the file is refused.
    monkeypatch.chdir(tmp_path)
    (tmp_path / name).write_bytes(content)

    code, out, err = _add(capsys, name, *options)

    _assert_refused(tmp_path, code, out, err)
    assert err == [f"mnv: error: cannot read {name}: {reason}. Check the input path and file permissions."]
    assert not (tmp_path / ".mnv").exists()


def test_add_damaged_docx_is_refused(tmp_path, monkeypatch, capsys, eof_docx):
    # CR-01 (37-REVIEW): zipfile raises EOFError on these bytes; `add` refuses the file
    # with an error line, not a traceback.
    monkeypatch.chdir(tmp_path)
    (tmp_path / "bad.docx").write_bytes(eof_docx)

    code, out, err = _add(capsys, "bad.docx")

    _assert_refused(tmp_path, code, out, err)
    assert err == ["mnv: error: cannot read bad.docx: cannot read the file as DOCX. Check the input path and file permissions."]
    assert not (tmp_path / ".mnv").exists()


@pytest.mark.parametrize(
    ("name", "meeting_id", "summary"),
    [
        (
            "document.docx",
            "document",
            "reader=docx utterances=2 appended=5,7 no_speaker=0 no_time=1 timed=1/2",
        ),
        (
            "whisper.json",
            "whisper",
            "reader=whisper utterances=3 appended=none no_speaker=0 no_time=0 timed=3/3",
        ),
    ],
    ids=["document.docx", "whisper.json"],
)
def test_add_without_format_detects_the_reader(
    tmp_path, monkeypatch, capsys, name, meeting_id, summary
):
    # DOCX is chosen by the file name, Whisper by the JSON `segments` content (SRC-005).
    monkeypatch.chdir(tmp_path)
    shutil.copy(FORMATS / name, tmp_path / name)
    resolved = str((tmp_path / name).resolve())

    code, out, err = _add(capsys, name)

    assert (code, out, err) == (
        0,
        [f"new\tupload\t{resolved}\t{meeting_id}", f"parsed\tupload\t{resolved}\t{summary}"],
        [],
    )
    oracle = FORMATS / f"{name.rsplit('.', 1)[0]}.expected.json"
    expected = json.loads(oracle.read_text(encoding="utf-8"))
    assert summary.split()[0] == f"reader={expected['reader']}"


def test_add_twice_is_unchanged(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    path = _transcript(tmp_path, "notes/Weekly Sync.txt")
    resolved = str(path.resolve())

    parsed = f"parsed\tupload\t{resolved}\t{SPEAKER_ONE}"
    assert _add(capsys, str(path)) == (
        0, [f"new\tupload\t{resolved}\tweekly-sync", parsed], []
    )
    assert _add(capsys, "notes/Weekly Sync.txt") == (
        0, [f"unchanged\tupload\t{resolved}\tweekly-sync", parsed], []
    )
    assert len(_rows(tmp_path)) == 1

    path.write_text("Anna: hello again\n", encoding="utf-8")
    assert _add(capsys, "notes/Weekly Sync.txt") == (
        0, [f"changed\tupload\t{resolved}\tweekly-sync", parsed], []
    )
    [row] = _rows(tmp_path)
    assert (row["status"], row["meeting_id"]) == ("changed", "weekly-sync")
    assert (tmp_path / ".mnv" / row["cache_path"]).read_bytes() == path.read_bytes()


def test_added_rows_survive_a_sync_of_a_same_named_source(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    _transcript(tmp_path, "notes/Weekly Sync.txt")
    assert _add(capsys, "notes/Weekly Sync.txt")[0] == 0
    [added] = _rows(tmp_path)

    (tmp_path / "empty").mkdir()
    (tmp_path / "mnv.yaml").write_text(
        "sources:\n  upload:\n    type: folder\n    path: empty\n", encoding="utf-8"
    )
    code = main(["sync"])
    captured = capsys.readouterr()

    assert (code, captured.out, captured.err) == (0, "", "")
    [row] = _rows(tmp_path)
    assert row["status"] == added["status"] == "new"
    assert row["cache_path"] == added["cache_path"]
    assert (tmp_path / ".mnv" / row["cache_path"]).is_file()


def test_add_id_clash_with_a_synced_meeting(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "mnv.yaml").write_text(TEAM_CONFIG, encoding="utf-8")
    _transcript(tmp_path, "src/Weekly Sync.txt")
    assert main(["sync"]) == 0
    assert capsys.readouterr().out.splitlines() == [
        "new\tteam\tWeekly Sync.txt\tweekly-sync",
        f"parsed\tteam\tWeekly Sync.txt\t{SPEAKER_ONE}",
    ]
    _transcript(tmp_path, "other/Weekly Sync.txt", "Marco: a different meeting\n")
    resolved = str((tmp_path / "other" / "Weekly Sync.txt").resolve())
    suffix = hashlib.sha256(f"upload\n{resolved}".encode()).hexdigest()[:8]

    code, out, err = _add(capsys, "other/Weekly Sync.txt")

    assert (code, err) == (0, [])
    assert out == [
        f"new\tupload\t{resolved}\tweekly-sync-{suffix}",
        f"parsed\tupload\t{resolved}\t{SPEAKER_ONE}",
    ]
    ids = {row["source"]: row["meeting_id"] for row in _rows(tmp_path)}
    assert ids == {"team": "weekly-sync", "upload": f"weekly-sync-{suffix}"}


def test_add_never_writes_the_input_file(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    path = _transcript(tmp_path, "notes/Weekly Sync.txt")
    os.utime(path, ns=(1_000_000_000_000_000_000, 1_000_000_000_000_000_000))
    before = (path.read_bytes(), path.stat().st_mtime_ns)

    assert _add(capsys, "notes/Weekly Sync.txt")[0] == 0
    assert _add(capsys, "notes/Weekly Sync.txt")[0] == 0

    assert (path.read_bytes(), path.stat().st_mtime_ns) == before
    [row] = _rows(tmp_path)
    assert row["modified_time"] == "2001-09-09T01:46:40+00:00"
