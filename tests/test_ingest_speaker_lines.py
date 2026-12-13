"""Tests for SRC-005 to SRC-009 and ING-001: the speaker-lines and paragraphs text readers.

The requirement text lives in openspec/changes/add-providers-and-readers/specs/sources/spec.md
(SRC-005 to SRC-009) and openspec/changes/add-providers-and-readers/specs/ingest/spec.md
(ING-001). The fixtures in tests/fixtures/formats/ are synthetic, and each *.expected.json
oracle was written by hand from its fixture, never computed with ingest code.
"""

import json
from pathlib import Path

import pytest

import mnv.ingest as ingest

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "formats"
DATA_DIR = Path(__file__).resolve().parent.parent / "data"
WEEKLY_SYNC = DATA_DIR / "2026-11-03-weekly-sync.txt"


def _words(transcript):
    return [word for utterance in transcript.utterances for word in utterance.text.split()]


def _expected_summary(expected):
    appended = ",".join(str(n) for n in expected["appended_lines"]) or "none"
    count = expected["utterance_count"]
    timed = count - expected["missing_time"]
    return (
        f"reader={expected['reader']} utterances={count} appended={appended}"
        f" no_speaker={expected['missing_speaker']} no_time={expected['missing_time']}"
        f" timed={timed}/{count}"
    )


def test_turns_fixture_matches_its_hand_written_oracle():
    """SRC-005, SRC-006, SRC-007, SRC-008, SRC-009: turns.txt read from bytes matches its oracle."""
    expected = json.loads((FIXTURES / "turns.expected.json").read_text(encoding="utf-8"))
    raw = (FIXTURES / "turns.txt").read_bytes()

    transcript = ingest.parse_transcript_bytes(raw, filename="turns.txt")

    report = transcript.report
    assert report.reader == expected["reader"]
    assert report.utterance_count == expected["utterance_count"] == len(transcript.utterances)
    assert transcript.utterances[0].speaker == expected["first_speaker"]
    assert transcript.utterances[0].start_seconds == expected["first_start_seconds"]
    assert [u.speaker for u in transcript.utterances] == expected["speakers"]
    assert [u.start_seconds for u in transcript.utterances] == expected["starts"]
    assert transcript.title == expected["title"]
    assert transcript.date.isoformat() == expected["date"]
    assert transcript.header == tuple(expected["header"])
    assert report.appended_lines == tuple(expected["appended_lines"])
    assert report.missing_speaker == expected["missing_speaker"]
    assert report.missing_time == expected["missing_time"]
    assert _words(transcript) == expected["words"]
    assert ingest.format_parse_report(report) == _expected_summary(expected)


def test_weekly_sync_is_read_through_the_byte_entry_point():
    """ING-001 scenario 1: first speaker Anna, start 5, and the # title line."""
    transcript = ingest.parse_transcript_bytes(
        WEEKLY_SYNC.read_bytes(), filename=WEEKLY_SYNC.name
    )

    assert transcript.utterances[0].speaker == "Anna"
    assert transcript.utterances[0].start_seconds == 5
    assert transcript.title == "Weekly sync — 2026-11-03"
    assert transcript.report.reader == "speaker-lines"
    assert transcript.report.utterance_count == 13
    assert transcript.report.appended_lines == ()


def test_stray_line_ends_the_previous_utterance_and_is_reported():
    """ING-001 scenario 2, SRC-007, SRC-009: a stray line is appended and its number reported."""
    raw = b"[00:00:01] Anna: Hi.\nand one more thing\n[00:00:02] Omar: Bye.\n"

    transcript = ingest.parse_transcript_bytes(raw, filename="stray.txt")

    assert transcript.utterances == [
        ingest.Utterance("Anna", 1, "Hi. and one more thing"),
        ingest.Utterance("Omar", 2, "Bye."),
    ]
    assert transcript.report.appended_lines == (2,)


def test_file_of_only_blank_lines_is_an_error():
    """SRC-009 scenario: a .txt with only blank lines fails and gives no transcript."""
    with pytest.raises(ingest.EmptyTranscriptError, match="transcript contains no utterances"):
        ingest.parse_transcript_bytes(b"\n\n   \n\t\n", filename="blank.txt")
    assert issubclass(ingest.EmptyTranscriptError, ValueError)
