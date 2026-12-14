"""Utterance.source_line for every reader (D-02, D-14 of phase 38; STO-001 utterances.source_line).

The requirement text lives in openspec/changes/add-collections-and-hybrid-search/specs/store/spec.md
(STO-001) and openspec/changes/add-collections-and-hybrid-search/specs/layers/spec.md (LAY-001).
source_line is the 1-based physical line, in the decoded file, where an utterance starts. Every
expected line number below was written by hand from the fixture text, never computed by a reader.
"""

from pathlib import Path

import pytest

from mnv.ingest import Utterance, parse_transcript_bytes, read_transcript

ROOT = Path(__file__).resolve().parent.parent
FORMATS = ROOT / "tests" / "fixtures" / "formats"


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        # Header lines 1-3; speaker lines 4, 5, 6, 8, 9; line 7 is appended to line 6.
        (FORMATS / "turns.txt", [4, 5, 6, 8, 9]),
        # No speaker line: eight paragraph blocks, each starting after a blank line.
        (FORMATS / "ukrainian.txt", [1, 5, 9, 13, 17, 21, 26, 31]),
        # Paragraphs: 1-3 header, 4 Anna (a soft break makes line 5), 6 empty paragraph,
        # 7 appended to Anna, 8 Omar.
        (FORMATS / "document.docx", [4, 8]),
        # Line 1 is the # title; one speaker line per line from 2 to 14.
        (ROOT / "data" / "2026-11-03-weekly-sync.txt", list(range(2, 15))),
    ],
    ids=["turns", "ukrainian", "docx", "weekly-sync"],
)
def test_text_readers_record_start_lines(path, expected):
    transcript = read_transcript(path)
    assert [utterance.source_line for utterance in transcript.utterances] == expected


def test_paragraph_block_after_header_starts_at_its_first_line():
    # The # header line still counts as line 1 of the decoded file.
    text = "# Title\nfirst block one\nfirst block two\n\n\nsecond block\n"
    transcript = parse_transcript_bytes(text.encode("utf-8"), filename="meeting.txt")
    assert [utterance.text for utterance in transcript.utterances] == [
        "first block one first block two",
        "second block",
    ]
    assert [utterance.source_line for utterance in transcript.utterances] == [2, 6]


def test_source_line_is_not_part_of_equality():
    assert Utterance("A", 1, "x", source_line=3) == Utterance("A", 1, "x")
    assert Utterance("A", 1, "x", source_line=3).source_line == 3
    assert Utterance("A", 1, "x").source_line is None

