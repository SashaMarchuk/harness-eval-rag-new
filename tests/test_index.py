"""Tests for IDX-001: BM25 statistics, tokenizer and file selection.

The requirement text lives in openspec/specs/index/spec.md.
"""

import json
import os
import re
from pathlib import Path

import pytest

from mnv.chunking import Chunk
from mnv.index import (
    IndexBuildError,
    build_index,
    collect_transcripts,
    index_folder,
    save_index,
    serialize,
    tokenize,
)

# Hand-built chunks, so the statistics need no reader. The expected values below were
# computed by hand.
A = [
    Chunk("a", ["Ann"], 0, "Database database outage"),
    Chunk("a", ["Ann", "Bo"], 30, "The outage, the fix!"),
]
B = [Chunk("b", ["Cy"], 5, "Fix-it: DB_pool 80%")]


def write_txt(path: Path, lines: list[str]) -> None:
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_vtt(path: Path, speaker: str, text: str) -> None:
    # A minimal WebVTT file with one cue that starts at 1 second (ING-002).
    content = f"WEBVTT\n\n00:00:01.000 --> 00:00:03.000\n<v {speaker}>{text}\n"
    path.write_text(content, encoding="utf-8")


def test_tokenizer_lowercases_and_splits_on_non_alphanumerics():
    assert tokenize("Fix-it: DB_pool 80%") == ["fix", "it", "db", "pool", "80"]
    assert tokenize("The outage, the fix!") == ["the", "outage", "the", "fix"]
    assert tokenize("Привіт, Світе!") == ["привіт", "світе"]
    assert tokenize("  ... ") == []


def test_statistics_match_hand_computation():
    index = build_index([("a.txt", A), ("b.vtt", B)])

    assert index["num_meetings"] == 2
    assert index["num_chunks"] == 3
    assert [chunk["length"] for chunk in index["chunks"]] == [3, 4, 5]
    assert index["total_length"] == 12
    assert index["total_length"] / index["num_chunks"] == 4.0

    postings = index["postings"]
    assert {term: len(p) for term, p in postings.items()} == {
        "80": 1,
        "database": 1,
        "db": 1,
        "fix": 2,
        "it": 1,
        "outage": 2,
        "pool": 1,
        "the": 1,
    }
    assert postings["database"] == [[0, 2]]
    assert postings["the"] == [[1, 2]]
    assert postings["outage"] == [[0, 1], [1, 1]]
    assert postings["fix"] == [[1, 1], [2, 1]]

    assert index["meetings"] == [
        {"chunks": 2, "file": "a.txt", "meeting_id": "a", "title": None, "utterances": []},
        {"chunks": 1, "file": "b.vtt", "meeting_id": "b", "title": None, "utterances": []},
    ]


def test_params_record_bm25_settings(tmp_path):
    index = build_index([("a.txt", A), ("b.vtt", B)])
    expected = {"b": 0.75, "k1": 1.5, "tokenizer": "lower-unicode-alnum-v1"}

    assert index["params"] == expected
    assert index["version"] == 2

    path = save_index(index, tmp_path / "idx")
    saved = json.loads(path.read_text(encoding="utf-8"))
    assert saved["params"] == expected
    assert saved["version"] == 2


def test_meeting_rows_carry_title_and_utterances_in_reader_order(tmp_path):
    folder = tmp_path / "t"
    folder.mkdir()
    write_txt(
        folder / "a.txt",
        ["# Meeting a", "[00:00:30] Ann: Late by clock", "[00:00:10] Bo: Early by clock"],
    )
    write_vtt(folder / "c.vtt", "Cy", "Hello from the vtt file")

    index = index_folder(folder, tmp_path / "idx")
    rows = {row["file"]: row for row in index["meetings"]}

    assert rows["a.txt"]["title"] == "Meeting a"
    assert rows["a.txt"]["utterances"] == [
        {"speaker": "Ann", "start_seconds": 30, "text": "Late by clock"},
        {"speaker": "Bo", "start_seconds": 10, "text": "Early by clock"},
    ]
    # SRC-008: index_folder passes the meeting id, so a file without a title stores it.
    assert rows["c.vtt"]["title"] == "c"
    assert rows["c.vtt"]["utterances"] == [
        {"speaker": "Cy", "start_seconds": 1, "text": "Hello from the vtt file"},
    ]


def test_chunk_rows_carry_citation_fields():
    index = build_index([("a.txt", A), ("b.vtt", B)])

    assert index["chunks"] == [
        {
            "length": 3,
            "meeting_id": "a",
            "speakers": ["Ann"],
            "start_seconds": 0,
            "text": "Database database outage",
        },
        {
            "length": 4,
            "meeting_id": "a",
            "speakers": ["Ann", "Bo"],
            "start_seconds": 30,
            "text": "The outage, the fix!",
        },
        {
            "length": 5,
            "meeting_id": "b",
            "speakers": ["Cy"],
            "start_seconds": 5,
            "text": "Fix-it: DB_pool 80%",
        },
    ]


def test_serialize_is_compact_sorted_utf8():
    data = serialize(build_index([("ü.txt", [Chunk("ü", ["Олена"], 0, "Привіт світе")])]))

    assert data.endswith(b"\n")
    assert data.count(b"\n") == 1
    assert "Привіт".encode() in data  # str.encode defaults to UTF-8
    assert b"\\u" not in data
    assert serialize(json.loads(data)) == data


def test_every_transcript_represented(tmp_path):
    folder = tmp_path / "in"
    folder.mkdir()
    write_txt(
        folder / "a.txt",
        ["# Meeting a", "[00:00:01] Ann: Hello there", "[00:00:05] Bo: General Kenobi"],
    )
    write_txt(folder / "b.txt", ["# Title only"])
    write_vtt(folder / "c.vtt", "Cy", "Hello from the vtt file")

    # SRC-009: a title-only file has zero utterances, which is an error, not an empty meeting.
    with pytest.raises(IndexBuildError, match=re.escape("cannot read b.txt: no utterances")):
        index_folder(folder, tmp_path / "out")
    assert not (tmp_path / "out").exists()

    (folder / "b.txt").unlink()
    index = index_folder(folder, tmp_path / "out")

    assert [m["file"] for m in index["meetings"]] == ["a.txt", "c.vtt"]
    assert [m["chunks"] for m in index["meetings"]] == [1, 1]
    assert index["num_meetings"] == 2
    assert index["num_chunks"] == 2
    assert (tmp_path / "out" / "index.json").is_file()

    (c_chunk,) = [chunk for chunk in index["chunks"] if chunk["meeting_id"] == "c"]
    assert c_chunk["speakers"] == ["Cy"]
    assert c_chunk["start_seconds"] == 1


def test_only_top_level_lowercase_suffixes(tmp_path):
    folder = tmp_path / "in"
    folder.mkdir()
    write_txt(folder / "a.txt", ["[00:00:01] Ann: Hello there"])
    write_vtt(folder / "b.vtt", "Cy", "Hello from the vtt file")
    write_txt(folder / "C.TXT", ["[00:00:01] Cas: Upper case suffix"])
    (folder / "notes.md").write_text("# Notes\n", encoding="utf-8")
    (folder / "sub").mkdir()
    write_txt(folder / "sub" / "d.txt", ["[00:00:01] Dee: In a subfolder"])
    (folder / "e.txt").mkdir()

    assert [p.name for p in collect_transcripts(folder)] == ["a.txt", "b.vtt"]

    index = index_folder(folder, tmp_path / "out")
    assert [m["file"] for m in index["meetings"]] == ["a.txt", "b.vtt"]
    assert [m["chunks"] for m in index["meetings"]] == [1, 1]


def test_files_are_ordered_by_name(tmp_path):
    folder = tmp_path / "in"
    folder.mkdir()
    write_txt(folder / "a.txt", ["[00:00:01] Ann: Plain name"])
    write_txt(folder / "a-b.txt", ["[00:00:01] Bo: Hyphen name"])
    write_vtt(folder / "a0.vtt", "Cy", "Digit name")

    index = index_folder(folder, tmp_path / "out")

    # "-" (0x2D) sorts before "." (0x2E), and "." before "0" (0x30); by stem a.txt would lead.
    assert [m["file"] for m in index["meetings"]] == ["a-b.txt", "a.txt", "a0.vtt"]
    assert [chunk["meeting_id"] for chunk in index["chunks"]] == ["a-b", "a", "a0"]


def test_save_is_atomic(tmp_path, monkeypatch):
    directory = tmp_path / "idx"
    path = save_index(build_index([("a.txt", A)]), directory)
    first = path.read_bytes()

    def failing_replace(src, dst):
        raise OSError("simulated failure")

    monkeypatch.setattr(os, "replace", failing_replace)
    with pytest.raises(IndexBuildError):
        save_index(build_index([("a.txt", A), ("b.vtt", B)]), directory)

    assert path.read_bytes() == first
    assert sorted(os.listdir(directory)) == ["index.json"]


def test_overlapping_saves_use_separate_staging_files(tmp_path, monkeypatch):
    first = build_index([("a.txt", A)])
    second = build_index([("b.vtt", B)])
    replace = os.replace
    staged_paths = []

    def interleaved_replace(src, dst):
        staged_paths.append(src)
        if len(staged_paths) == 1:
            assert save_index(second, tmp_path).read_bytes() == serialize(second)
            assert src.read_bytes() == serialize(first)
        replace(src, dst)

    monkeypatch.setattr(os, "replace", interleaved_replace)
    assert save_index(first, tmp_path).read_bytes() == serialize(first)
    assert len(set(staged_paths)) == 2
    assert sorted(os.listdir(tmp_path)) == ["index.json"]


def test_invalid_index_is_rejected_before_creating_output(tmp_path):
    directory = tmp_path / "idx"

    with pytest.raises(IndexBuildError, match="cannot encode the index"):
        save_index({"invalid": float("nan")}, directory)

    assert not directory.exists()


def test_meeting_rows_carry_given_titles():
    index = build_index([("a.txt", A), ("b.vtt", B)], {"a.txt": "Meeting a", "b.vtt": None})

    assert index["meetings"] == [
        {"chunks": 2, "file": "a.txt", "meeting_id": "a", "title": "Meeting a", "utterances": []},
        {"chunks": 1, "file": "b.vtt", "meeting_id": "b", "title": None, "utterances": []},
    ]


def test_index_folder_saves_transcript_titles(tmp_path):
    folder = tmp_path / "in"
    folder.mkdir()
    write_txt(folder / "a.txt", ["# Meeting a", "[00:00:01] Ann: Hello there"])
    write_txt(folder / "b.txt", ["#", "[00:00:02] Bo: Bare heading"])
    write_txt(folder / "c.txt", ["[00:00:03] Cy: No heading"])
    write_vtt(folder / "d.vtt", "Dee", "From the vtt file")

    index_folder(folder, tmp_path / "out")

    saved = json.loads((tmp_path / "out" / "index.json").read_text(encoding="utf-8"))
    assert saved["version"] == 2
    # SRC-008: an empty "#" line is not a title, and a file without a title falls back to
    # its meeting id (the file stem that index_folder passes).
    assert [m["title"] for m in saved["meetings"]] == ["Meeting a", "b", "c", "d"]


def test_file_of_only_unicode_whitespace_is_not_an_empty_meeting(tmp_path):
    """WR-03, SRC-009: a file holding only NBSP and U+3000 is refused, not indexed."""
    folder = tmp_path / "in"
    folder.mkdir()
    write_txt(folder / "a.txt", ["[00:00:01] Ann: Hello there"])
    (folder / "b.txt").write_text(" \n　\n", encoding="utf-8")

    with pytest.raises(IndexBuildError, match=re.escape("cannot read b.txt: no utterances")):
        index_folder(folder, tmp_path / "out")
    assert not (tmp_path / "out").exists()
