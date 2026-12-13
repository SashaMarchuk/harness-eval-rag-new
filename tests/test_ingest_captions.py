"""Tests for SRC-005 to SRC-009 and ING-002: the WebVTT and SRT caption readers.

The requirement text lives in openspec/changes/add-providers-and-readers/specs/sources/spec.md
(SRC-005 to SRC-009) and openspec/changes/add-providers-and-readers/specs/ingest/spec.md
(ING-002). The fixtures in tests/fixtures/formats/ are synthetic, and each *.expected.json
oracle was written by hand from its fixture, never computed with ingest code.
"""

import json
from pathlib import Path

from mnv import ingest
from mnv.ingest import Utterance

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "formats"
DATA_DIR = Path(__file__).resolve().parent.parent / "data"
INCIDENT_RETRO = DATA_DIR / "2026-11-17-incident-retro.vtt"


def _read(text, **kwargs):
    kwargs.setdefault("filename", "sample.vtt")
    return ingest.parse_transcript_bytes(text.encode("utf-8"), **kwargs)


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


def _assert_matches_oracle(transcript, expected):
    report = transcript.report
    assert report.reader == expected["reader"]
    assert report.utterance_count == expected["utterance_count"] == len(transcript.utterances)
    first = transcript.utterances[0]
    assert first.speaker == expected["first_speaker"]
    assert first.start_seconds == expected["first_start_seconds"]
    assert first.end_seconds == expected["first_end_seconds"]
    assert [u.speaker for u in transcript.utterances] == expected["speakers"]
    assert [u.start_seconds for u in transcript.utterances] == expected["starts"]
    assert [u.end_seconds for u in transcript.utterances] == expected["ends"]
    assert transcript.title == expected["title"]
    assert transcript.date == expected["date"]
    assert transcript.header == tuple(expected["header"])
    assert report.appended_lines == tuple(expected["appended_lines"])
    assert report.missing_speaker == expected["missing_speaker"]
    assert report.missing_time == expected["missing_time"]
    assert _words(transcript) == expected["words"]
    assert ingest.format_parse_report(report) == _expected_summary(expected)


def test_teams_fixture_matches_its_hand_written_oracle():
    """SRC-005 'WebVTT and SRT shapes', SRC-007, SRC-009: teams.vtt matches its oracle.

    Non-numeric cue ids, times without hours, <v Name>text</v> cues, a NOTE block, a merged
    same-speaker pair, a Name: prefix and a cue with no speaker.
    """
    expected = json.loads((FIXTURES / "teams.expected.json").read_text(encoding="utf-8"))
    raw = (FIXTURES / "teams.vtt").read_bytes()

    transcript = ingest.parse_transcript_bytes(raw, filename="teams.vtt")

    _assert_matches_oracle(transcript, expected)


def test_incident_retro_is_read_through_the_byte_entry_point():
    """ING-002 scenario 1, SRC-008 'Format syntax is not a header'."""
    transcript = ingest.parse_transcript_bytes(
        INCIDENT_RETRO.read_bytes(), filename=INCIDENT_RETRO.name
    )

    assert transcript.report.reader == "webvtt"
    assert transcript.report.utterance_count == 6
    assert transcript.utterances[0] == Utterance(
        "Priya",
        4,
        "This is the retro for the outage on November 15th. The API was down for 47 minutes.",
        12.5,
    )
    assert transcript.header == ()
    assert transcript.title == "2026-11-17-incident-retro"
    # A voice tag wins over a Name: prefix, so "Action items:" stays text.
    assert transcript.utterances[-1].speaker == "Priya"
    assert transcript.utterances[-1].text.startswith("Action items: Omar fixes")


def test_cue_without_voice_tag_or_prefix_has_no_speaker():
    """ING-002 scenario 2: a cue 'Just text' has speaker None, never the string Unknown."""
    transcript = _read("WEBVTT\n\n00:00:05.000 --> 00:00:06.000\nJust text\n")

    assert transcript.utterances == [Utterance(None, 5, "Just text", 6.0)]
    assert transcript.report.missing_speaker == 1


def test_name_prefix_gives_the_speaker_of_an_untagged_cue():
    """SRC-006: without a voice tag, a valid Name: prefix on the first payload line is used."""
    transcript = _read(
        "WEBVTT\n\n"
        "00:00:01.000 --> 00:00:02.000\n<v Priya>Hi.\n\n"
        "00:00:05.000 --> 00:00:06.000\nOmar: I think so.\n"
    )

    assert transcript.utterances == [
        Utterance("Priya", 1, "Hi.", 2.0),
        Utterance("Omar", 5, "I think so.", 6.0),
    ]


def test_same_speaker_cues_under_two_seconds_apart_merge():
    """SRC-007: same non-null speaker and next start minus previous end under 2 s."""
    transcript = _read(
        "WEBVTT\n\n00:00:01.000 --> 00:00:02.000\n<v A>one\n\n00:00:02.000 --> 00:00:03.000\n<v A>two\n"
    )

    assert transcript.utterances == [Utterance("A", 1, "one two", 3.0)]
