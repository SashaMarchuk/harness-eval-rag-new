"""Tests for SRC-009: the parse report, its one-line summary and the empty-file error.

The requirement text lives in openspec/changes/add-providers-and-readers/specs/sources/spec.md
(SRC-009, with the empty cases of SRC-005). The summary format is plan 35-02 decision 35-D08.
"""

import codecs

import pytest

from mnv import ingest


def _read(*lines, **kwargs):
    kwargs.setdefault("filename", "report.txt")
    return ingest.parse_transcript_bytes("\n".join(lines).encode("utf-8"), **kwargs)


TURNS = ["Anna: a", "Omar: b", "Anna: c", "Omar: d", "Anna: e", "Omar: f"]


def test_stray_line_at_line_7_is_reported():
    """SRC-009 scenario: one line that does not parse, at line 7, is listed as appended."""
    transcript = _read(*TURNS, "stray words")

    assert transcript.report.appended_lines == (7,)
    assert transcript.utterances[-1].text == "f stray words"


def test_two_consecutive_stray_lines_go_to_the_same_utterance():
    """SRC-009 adjacency: stray lines 7 and 8 are both appended to utterance 6."""
    transcript = _read(*TURNS, "stray one", "stray two")

    assert transcript.report.appended_lines == (7, 8)
    assert transcript.report.utterance_count == 6
    assert transcript.utterances[-1] == ingest.Utterance("Omar", None, "f stray one stray two")


def test_appended_lines_are_ascending_and_unique():
    """SRC-009 ordering: each appended line number appears once, in ascending order."""
    lines = ("Head", "Anna: a", "x", "", "y", "Omar: b", "z", "", "", "w")
    transcript = _read(*lines, format="speaker-lines")

    appended = transcript.report.appended_lines
    assert appended == (3, 5, 7, 10)
    assert list(appended) == sorted(set(appended))


def test_report_with_no_timed_utterance():
    """SRC-009 boundary: no utterance has a time, so timed_share is 0.0."""
    report = _read("Anna: a", "Omar: b").report

    assert report.missing_speaker == 0
    assert report.missing_time == 2
    assert report.timed_share == 0.0
    assert ingest.format_parse_report(report).endswith(" no_time=2 timed=0/2")


def test_report_with_every_utterance_timed():
    """SRC-009 boundary: every utterance has a time, so timed_share is 1.0."""
    report = _read("[00:00:01] Anna: a", "[00:00:02] Omar: b").report

    assert report.missing_time == 0
    assert report.timed_share == 1.0


def test_report_with_two_of_three_timed_is_exact():
    """SRC-009 precision: timed_share is exactly (n - missing_time) / n, never rounded."""
    report = _read("[00:00:01] Anna: a", "[00:00:02] Omar: b", "Lena: c").report

    assert report.utterance_count == 3
    assert report.missing_time == 1
    assert report.timed_share == 2 / 3
    assert report.timed_share == (report.utterance_count - report.missing_time) / 3
    assert ingest.format_parse_report(report) == (
        "reader=speaker-lines utterances=3 appended=none no_speaker=0 no_time=1 timed=2/3"
    )


def test_report_counts_utterances_without_speaker():
    """SRC-009: paragraphs utterances have no speaker and no time, and are counted."""
    report = _read("one block", "", "two block", "", "three", format="paragraphs").report

    assert report.reader == "paragraphs"
    assert report.utterance_count == 3
    assert report.missing_speaker == 3
    assert report.missing_time == 3


def test_file_with_exactly_one_utterance():
    """SRC-009 boundary: one utterance gives utterance_count 1."""
    report = _read("Anna: only").report

    assert report.utterance_count == 1
    assert report.timed_share == 0.0


def test_format_parse_report_exact_strings():
    """SRC-009, 35-D08: the one-line summary has a fixed field order and appended=none."""
    report = ingest.ParseReport("speaker-lines", 5, (7,), 0, 4, 0.2)
    assert ingest.format_parse_report(report) == (
        "reader=speaker-lines utterances=5 appended=7 no_speaker=0 no_time=4 timed=1/5"
    )

    report = ingest.ParseReport("paragraphs", 2, (), 2, 2, 0.0)
    assert ingest.format_parse_report(report) == (
        "reader=paragraphs utterances=2 appended=none no_speaker=2 no_time=2 timed=0/2"
    )

    report = ingest.ParseReport("speaker-lines", 6, (7, 8), 0, 0, 1.0)
    assert ingest.format_parse_report(report) == (
        "reader=speaker-lines utterances=6 appended=7,8 no_speaker=0 no_time=0 timed=6/6"
    )


EMPTY_INPUTS = {
    "empty": b"",
    "utf8-bom-alone": codecs.BOM_UTF8,
    "utf16-bom-alone": codecs.BOM_UTF16_LE,
    "crlf-only": b"\r\n\r\n\r\n",
    "blank-lines": b"\n  \n\t\n\n",
    "hash-title-only": b"# Title\n",
}


@pytest.mark.parametrize("reader", [None, "speaker-lines", "paragraphs"])
@pytest.mark.parametrize("raw", EMPTY_INPUTS.values(), ids=EMPTY_INPUTS.keys())
def test_file_without_utterances_is_an_error(raw, reader):
    """SRC-005, SRC-009, ING-001 empty edges: no utterances raise EmptyTranscriptError."""
    with pytest.raises(ingest.EmptyTranscriptError, match="transcript contains no utterances"):
        ingest.parse_transcript_bytes(raw, filename="empty.txt", format=reader)
