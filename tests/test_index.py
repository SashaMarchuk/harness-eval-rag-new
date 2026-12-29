"""Tests for IDX-001: BM25 statistics, tokenizer and file selection.

The requirement text lives in openspec/specs/index/spec.md.
"""

import os
import re
from contextlib import closing
from pathlib import Path

import pytest

from mnv.chunking import Chunk, chunk_utterances
from mnv.index import build_index, collect_transcripts, tokenize
from mnv.ingest import read_transcript
from mnv.store import StoreError, ingest, open_store_reader, store_file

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


def test_params_record_bm25_settings():
    index = build_index([("a.txt", A), ("b.vtt", B)])
    expected = {"b": 0.75, "k1": 1.5, "tokenizer": "lower-unicode-alnum-v1"}

    assert index["params"] == expected
    assert index["version"] == 2


def _memory_index(folder):
    meetings = []
    titles = {}
    utterances = {}
    for path in collect_transcripts(folder):
        transcript = read_transcript(path, meeting_id=path.stem)
        titles[path.name] = transcript.title
        utterances[path.name] = transcript.utterances
        meetings.append((path.name, chunk_utterances(transcript.utterances, path.stem)))
    return build_index(meetings, titles, utterances)


def test_meeting_rows_carry_title_and_utterances_in_reader_order(tmp_path):
    folder = tmp_path / "t"
    folder.mkdir()
    write_txt(
        folder / "a.txt",
        ["# Meeting a", "[00:00:30] Ann: Late by clock", "[00:00:10] Bo: Early by clock"],
    )
    write_vtt(folder / "c.vtt", "Cy", "Hello from the vtt file")

    index = _memory_index(folder)
    rows = {row["file"]: row for row in index["meetings"]}

    assert rows["a.txt"]["title"] == "Meeting a"
    assert rows["a.txt"]["utterances"] == [
        {"speaker": "Ann", "start_seconds": 30, "text": "Late by clock"},
        {"speaker": "Bo", "start_seconds": 10, "text": "Early by clock"},
    ]
    # SRC-008: the reader receives the meeting id, so a file without a title stores it.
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


def test_store_preserves_unicode(tmp_path):
    source = tmp_path / "ü.txt"
    write_txt(source, ["[00:00:00] Олена: Привіт світе"])
    directory = tmp_path / "out"
    ingest(source, directory, "hash")
    with closing(open_store_reader(directory, guarded=True)) as conn:
        assert conn.execute("SELECT meeting_id, speaker, text FROM utterances").fetchall() == [
            ("ü", "Олена", "Привіт світе")
        ]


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
    with pytest.raises(StoreError, match=re.escape("cannot read b.txt: no utterances")):
        ingest(folder, tmp_path / "out", "hash")
    assert not store_file(tmp_path / "out").exists()

    (folder / "b.txt").unlink()
    index = _memory_index(folder)

    assert [m["file"] for m in index["meetings"]] == ["a.txt", "c.vtt"]
    assert [m["chunks"] for m in index["meetings"]] == [1, 1]
    assert index["num_meetings"] == 2
    assert index["num_chunks"] == 2
    ingest(folder, tmp_path / "out", "hash")
    with closing(open_store_reader(tmp_path / "out", guarded=True)) as conn:
        assert conn.execute("SELECT meeting_id FROM windows ORDER BY meeting_id").fetchall() == [
            ("a",), ("c",)
        ]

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

    index = _memory_index(folder)
    assert [m["file"] for m in index["meetings"]] == ["a.txt", "b.vtt"]
    assert [m["chunks"] for m in index["meetings"]] == [1, 1]


def test_files_are_ordered_by_name(tmp_path):
    folder = tmp_path / "in"
    folder.mkdir()
    write_txt(folder / "a.txt", ["[00:00:01] Ann: Plain name"])
    write_txt(folder / "a-b.txt", ["[00:00:01] Bo: Hyphen name"])
    write_vtt(folder / "a0.vtt", "Cy", "Digit name")

    index = _memory_index(folder)

    # "-" (0x2D) sorts before "." (0x2E), and "." before "0" (0x30); by stem a.txt would lead.
    assert [m["file"] for m in index["meetings"]] == ["a-b.txt", "a.txt", "a0.vtt"]
    assert [chunk["meeting_id"] for chunk in index["chunks"]] == ["a-b", "a", "a0"]


def test_failed_publication_cleans_up_staging(tmp_path, monkeypatch):
    source = tmp_path / "a.txt"
    write_txt(source, ["[00:00:01] Ann: Hello"])
    directory = tmp_path / "idx"

    def fail_link(src, dst):
        raise OSError("simulated failure")

    monkeypatch.setattr(os, "link", fail_link)
    with pytest.raises(StoreError, match="cannot save"):
        ingest(source, directory, "hash")
    assert not list(directory.iterdir())


def test_failed_update_rolls_back(tmp_path):
    source = tmp_path / "a.txt"
    write_txt(source, ["[00:00:01] Ann: Original"])
    directory = tmp_path / "idx"
    ingest(source, directory, "hash")
    write_txt(source, ["[00:00:01] Ann: Replacement"])
    write_txt(tmp_path / "b.txt", ["# Title only"])

    with pytest.raises(StoreError, match="cannot read b.txt: no utterances"):
        ingest(tmp_path, directory, "hash")
    with closing(open_store_reader(directory, guarded=True)) as conn:
        assert conn.execute("SELECT meeting_id, text FROM utterances").fetchall() == [
            ("a", "Original")
        ]
    assert list(directory.iterdir()) == [store_file(directory)]


def test_overlapping_saves_use_separate_staging_files(tmp_path, monkeypatch):
    first = tmp_path / "a.txt"
    second = tmp_path / "b.txt"
    write_txt(first, ["[00:00:01] Ann: First"])
    write_txt(second, ["[00:00:02] Bo: Second"])
    directory = tmp_path / "idx"
    link = os.link
    staged_paths = []

    def interleaved_link(src, dst):
        staged_paths.append(src)
        if len(staged_paths) == 1:
            ingest(second, directory, "hash")
            assert src.is_file()
        link(src, dst)

    monkeypatch.setattr(os, "link", interleaved_link)
    with pytest.raises(StoreError, match="destination already exists"):
        ingest(first, directory, "hash")
    assert len(set(staged_paths)) == 2
    assert list(directory.iterdir()) == [store_file(directory)]
    with closing(open_store_reader(directory, guarded=True)) as conn:
        assert conn.execute("SELECT meeting_id FROM meetings").fetchall() == [("b",)]


def test_invalid_source_is_rejected_before_creating_output(tmp_path):
    directory = tmp_path / "idx"
    with pytest.raises(StoreError, match="not found"):
        ingest(tmp_path / "missing.txt", directory, "hash")
    assert not directory.exists()


def test_meeting_rows_carry_given_titles():
    index = build_index([("a.txt", A), ("b.vtt", B)], {"a.txt": "Meeting a", "b.vtt": None})

    assert index["meetings"] == [
        {"chunks": 2, "file": "a.txt", "meeting_id": "a", "title": "Meeting a", "utterances": []},
        {"chunks": 1, "file": "b.vtt", "meeting_id": "b", "title": None, "utterances": []},
    ]


def test_store_saves_transcript_titles(tmp_path):
    folder = tmp_path / "in"
    folder.mkdir()
    write_txt(folder / "a.txt", ["# Meeting a", "[00:00:01] Ann: Hello there"])
    write_txt(folder / "b.txt", ["#", "[00:00:02] Bo: Bare heading"])
    write_txt(folder / "c.txt", ["[00:00:03] Cy: No heading"])
    write_vtt(folder / "d.vtt", "Dee", "From the vtt file")

    directory = tmp_path / "out"
    ingest(folder, directory, "hash")
    with closing(open_store_reader(directory, guarded=True)) as conn:
        assert conn.execute("SELECT title FROM meetings ORDER BY meeting_id").fetchall() == [
            ("Meeting a",), ("b",), ("c",), ("d",)
        ]


def test_file_of_only_unicode_whitespace_is_not_an_empty_meeting(tmp_path):
    """WR-03, SRC-009: a file holding only NBSP and U+3000 is refused, not indexed."""
    folder = tmp_path / "in"
    folder.mkdir()
    write_txt(folder / "a.txt", ["[00:00:01] Ann: Hello there"])
    (folder / "b.txt").write_text(" \n　\n", encoding="utf-8")

    with pytest.raises(StoreError, match=re.escape("cannot read b.txt: no utterances")):
        ingest(folder, tmp_path / "out", "hash")
    assert not store_file(tmp_path / "out").exists()
