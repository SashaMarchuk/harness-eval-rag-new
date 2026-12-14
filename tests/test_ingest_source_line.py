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


def _lines(*lines):
    """Join lines with newlines; line k of the text is the k-th argument (1-based)."""
    return "\n".join(lines)


# Built line by line, so each line number can be counted by hand.
INLINE_WEBVTT = _lines(
    "WEBVTT",  # 1
    "",  # 2
    "00:00 --> broken",  # 3: broken timing line, dropped as syntax
    "Stray words before any cue.",  # 4: first kept line of the stray utterance
    "",  # 5
    "intro",  # 6: cue identifier
    "00:00:01.000 --> 00:00:02.000",  # 7
    "<v Ana>Hello there.</v>",  # 8
    "",  # 9
    "00:00:03.000 --> 00:00:04.000",  # 10: cue without identifier
    "<v Ben>First part.</v>",  # 11
    "",  # 12
    "00:00:04.500 --> 00:00:05.000",  # 13: merged into the cue at line 10
    "<v Ben>Second part.</v>",  # 14
    "",  # 15
    "00:00:08.000 --> 00:00:09.000",  # 16
    "Closing words.",  # 17
    "",  # 18
    "(applause)",  # 19: stray text appended to the cue at line 16
)

# The timing line shares the WEBVTT header block, so the cue starts at the timing line.
WEBVTT_HEADER_CUE = _lines(
    "WEBVTT",  # 1
    "00:00:01.000 --> 00:00:02.000",  # 2
    "<v Ana>No blank line after the header.</v>",  # 3
)

# One SRT block with three timing lines. Line 4 is the next cue number (2), so cue 2 starts
# there; line 7 is not the next number (3), so it stays text of cue 2 and cue 3 starts at
# its timing line 8.
INLINE_SRT = _lines(
    "1",  # 1
    "00:00:01,000 --> 00:00:02,000",  # 2
    "Ana: One.",  # 3
    "2",  # 4
    "00:00:05,000 --> 00:00:06,000",  # 5
    "Ben: Two.",  # 6
    "7",  # 7
    "00:00:09,000 --> 00:00:10,000",  # 8
    "Ana: Three.",  # 9
)

# A stray line sits above the cue number in the same block. It is appended to the previous
# cue, and the cue starts at its number line 6, not at the block's first line 5.
SRT_STRAY_BEFORE_NUMBER = _lines(
    "1",  # 1
    "00:00:01,000 --> 00:00:02,000",  # 2
    "Ana: One.",  # 3
    "",  # 4
    "Loose words.",  # 5: appended to the cue at line 1
    "2",  # 6: cue number
    "00:00:05,000 --> 00:00:06,000",  # 7
    "Ben: Two.",  # 8
)


@pytest.mark.parametrize(
    ("source", "filename", "expected"),
    [
        # Cue numbers at lines 1, 5, 9, 13, 17; the two Jonas cues (13, 17) are 0.2 s apart
        # and merge, keeping line 13.
        (FORMATS / "numbered.srt", None, [(None, 1), ("Mira", 5), (None, 9), ("Jonas", 13)]),
        # Identifiers at 3, 7, 13, 17, 21, 25; the two Lena Ortiz cues (3, 7) merge.
        (
            FORMATS / "teams.vtt",
            None,
            [("Lena Ortiz", 3), ("Tomas Berg", 13), ("Ravi", 17), (None, 21), ("Tomas Berg", 25)],
        ),
        (INLINE_WEBVTT, "sample.vtt", [(None, 4), ("Ana", 6), ("Ben", 10), (None, 16)]),
        (WEBVTT_HEADER_CUE, "sample.vtt", [("Ana", 2)]),
        (INLINE_SRT, "sample.srt", [("Ana", 1), ("Ben", 4), ("Ana", 8)]),
        (SRT_STRAY_BEFORE_NUMBER, "sample.srt", [("Ana", 1), ("Ben", 6)]),
    ],
    ids=[
        "numbered-srt",
        "teams-vtt",
        "inline-webvtt",
        "webvtt-header-cue",
        "inline-srt",
        "srt-stray-before-number",
    ],
)
def test_caption_readers_record_cue_lines(source, filename, expected):
    if isinstance(source, Path):
        transcript = read_transcript(source)
    else:
        transcript = parse_transcript_bytes(source.encode("utf-8"), filename=filename)
    assert [(u.speaker, u.source_line) for u in transcript.utterances] == expected


def test_inline_captions_keep_their_text():
    # Pins the cue structure the line numbers above rely on.
    webvtt = parse_transcript_bytes(INLINE_WEBVTT.encode("utf-8"), filename="sample.vtt")
    assert [u.text for u in webvtt.utterances] == [
        "Stray words before any cue.",
        "Hello there.",
        "First part. Second part.",
        "Closing words. (applause)",
    ]
    srt = parse_transcript_bytes(INLINE_SRT.encode("utf-8"), filename="sample.srt")
    assert [u.text for u in srt.utterances] == ["One.", "Two. 7", "Three."]
    stray = parse_transcript_bytes(SRT_STRAY_BEFORE_NUMBER.encode("utf-8"), filename="sample.srt")
    assert [u.text for u in stray.utterances] == ["One. Loose words.", "Two."]
    assert stray.report.appended_lines == (5,)


def test_whisper_has_no_source_line():
    transcript = read_transcript(FORMATS / "whisper.json")
    assert len(transcript.utterances) == 3
    assert [u.source_line for u in transcript.utterances] == [None, None, None]
