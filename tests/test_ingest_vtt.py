"""Tests for ING-002: reading WebVTT transcripts.

The requirement text lives in openspec/changes/add-search-core/specs/ingest/spec.md.
"""

from pathlib import Path

from mnv.ingest import (
    UNKNOWN_SPEAKER,
    Transcript,
    Utterance,
    parse_txt,
    parse_vtt,
    read_txt,
    read_vtt,
)

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def test_incident_retro_scenario():
    path = DATA_DIR / "2026-11-17-incident-retro.vtt"

    transcript = read_vtt(path)

    assert transcript.title is None
    assert transcript.utterances[0].speaker == "Priya"
    assert transcript.utterances[0].start_seconds == 4
    assert transcript.utterances == [
        Utterance(
            "Priya",
            4,
            "This is the retro for the outage on November 15th. The API was down for 47 minutes.",
        ),
        Utterance(
            "Omar",
            13,
            "The database ran out of connections. A new batch job opened a connection per row.",
        ),
        Utterance("Priya", 24, "Why did the alert fire so late?"),
        Utterance(
            "Omar",
            33,
            "The alert watched CPU, not the connection pool."
            " We add a pool usage alert at 80 percent.",
        ),
        Utterance(
            "Anna",
            46,
            "Customers on the status page saw nothing for 20 minutes."
            " We update the status page within 5 minutes next time.",
        ),
        Utterance(
            "Priya",
            58,
            "Action items: Omar fixes the batch job to reuse a pool, adds the alert."
            " Anna owns the status page runbook.",
        ),
    ]
    assert read_vtt(str(path)) == transcript


def test_several_speakers_and_text():
    vtt = (
        "WEBVTT\n\n"
        "00:00:01.000 --> 00:00:03.000\n<v Anna>Good morning.\n\n"
        "00:00:03.500 --> 00:00:06.000\n<v Marco>Morning, Anna.</v>\n\n"
        "00:00:06.000 --> 00:00:09.000\n<v Lena>Let us start.\n"
    )

    assert parse_vtt(vtt).utterances == [
        Utterance("Anna", 1, "Good morning."),
        Utterance("Marco", 3, "Morning, Anna."),
        Utterance("Lena", 6, "Let us start."),
    ]


def test_cue_without_voice_tag_is_unknown():
    assert UNKNOWN_SPEAKER == "Unknown"
    untagged = parse_vtt("WEBVTT\n\n00:00:05.000 --> 00:00:06.000\nNo voice here\n")
    assert untagged.utterances == [Utterance("Unknown", 5, "No voice here")]

    # No carry-over from the previous cue and no guess from a "Name:" prefix in the text.
    mixed = parse_vtt(
        "WEBVTT\n\n"
        "00:00:01.000 --> 00:00:02.000\n<v Priya>Hi.\n\n"
        "00:00:03.000 --> 00:00:04.000\nOmar: I think so.\n"
    )
    assert mixed.utterances == [
        Utterance("Priya", 1, "Hi."),
        Utterance("Unknown", 3, "Omar: I think so."),
    ]


def test_voice_tag_speaker_and_text():
    closed = parse_vtt("WEBVTT\n\n00:00:01.000 --> 00:00:02.000\n<v Name>text</v>\n")
    unclosed = parse_vtt("WEBVTT\n\n00:00:01.000 --> 00:00:02.000\n<v Name>text\n")

    assert closed.utterances == [Utterance("Name", 1, "text")]
    assert unclosed.utterances == [Utterance("Name", 1, "text")]


def test_same_shape_as_txt(tmp_path):
    vtt = (
        "WEBVTT\n\n"
        "00:00:04.000 --> 00:00:05.000\n<v Priya>Hi.\n\n"
        "00:01:02.500 --> 00:01:03.000\n<v Omar>Note: colon.\n"
    )
    txt = "[00:00:04] Priya: Hi.\n[00:01:02] Omar: Note: colon.\n"
    expected = Transcript(
        None, [Utterance("Priya", 4, "Hi."), Utterance("Omar", 62, "Note: colon.")]
    )

    assert parse_vtt(vtt) == parse_txt(txt) == expected

    (tmp_path / "meeting.vtt").write_text(vtt, encoding="utf-8")
    (tmp_path / "meeting.txt").write_text(txt, encoding="utf-8")
    assert read_vtt(tmp_path / "meeting.vtt") == read_txt(tmp_path / "meeting.txt")

    transcript = read_vtt(DATA_DIR / "2026-11-17-incident-retro.vtt")
    assert isinstance(transcript, Transcript)
    for utterance in transcript.utterances:
        assert isinstance(utterance, Utterance)
        assert type(utterance.start_seconds) is int
        assert isinstance(utterance.speaker, str) and utterance.speaker
        assert isinstance(utterance.text, str) and utterance.text


def test_start_time_truncates_and_short_form():
    timings = [
        "00:00:04.000 --> 00:00:05.000",
        "01:02.500 --> 01:04.000",
        "01:00:00.000 --> 01:00:01.000",
        "00:00:24.999 --> 00:00:25.000",
        "100:00:01.250 --> 100:00:02.000",
    ]
    vtt = "\n\n".join(timing + "\nx" for timing in timings) + "\n"

    utterances = parse_vtt(vtt).utterances

    assert [u.start_seconds for u in utterances] == [4, 62, 3600, 24, 360001]
    assert all(type(u.start_seconds) is int for u in utterances)
