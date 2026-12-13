"""Tests for read_transcript: the path wrapper of parse_transcript_bytes (ticket #3, #76).

The requirement text lives in openspec/changes/add-providers-and-readers/specs/sources/spec.md
(SRC-005, SRC-008) and openspec/changes/add-providers-and-readers/specs/ingest/spec.md
(ING-001, ING-002). SRC-005 chooses the reader by content, not by the file suffix, so the
suffix tests now compare read_transcript with parse_transcript_bytes on the same bytes.
"""

from pathlib import Path

import pytest

from mnv.ingest import Utterance, parse_transcript_bytes, read_transcript

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def test_txt_suffix_uses_txt_reader():
    # SRC-005: read_transcript reads the bytes through parse_transcript_bytes (ING-001 example).
    path = DATA_DIR / "2026-11-03-weekly-sync.txt"
    transcript = read_transcript(path)
    assert transcript == parse_transcript_bytes(path.read_bytes(), filename=path.name)
    assert transcript.report.reader == "speaker-lines"
    assert transcript.title == "Weekly sync — 2026-11-03"
    assert (transcript.utterances[0].speaker, transcript.utterances[0].start_seconds) == (
        "Anna",
        5,
    )


def test_vtt_suffix_uses_vtt_reader():
    # SRC-005 and SRC-008: WebVTT by content; no header title, so the meeting id (ING-002 example).
    path = DATA_DIR / "2026-11-17-incident-retro.vtt"
    transcript = read_transcript(path)
    assert transcript == parse_transcript_bytes(path.read_bytes(), filename=path.name)
    assert transcript.report.reader == "webvtt"
    assert transcript.title == "2026-11-17-incident-retro"
    assert (transcript.utterances[0].speaker, transcript.utterances[0].start_seconds) == (
        "Priya",
        4,
    )


def test_unknown_suffix_raises(tmp_path):
    # SRC-005 replaces the old suffix rule: the reader is chosen by content, so speaker lines
    # in a file named meeting.srt are read, not refused. Only an unknown reader name raises.
    path = tmp_path / "meeting.srt"
    path.write_text("[00:00:04] Priya: Hi.\n", encoding="utf-8")

    transcript = read_transcript(path)
    assert transcript.report.reader == "speaker-lines"
    assert transcript.utterances == [Utterance("Priya", 4, "Hi.")]

    with pytest.raises(ValueError, match="unknown reader 'nope'"):
        read_transcript(path, format="nope")


def test_read_transcript_passes_meeting_id_and_format(tmp_path):
    # SRC-008: the caller's meeting id is the fallback title; SRC-005: an explicit format wins.
    path = tmp_path / "c.vtt"
    path.write_text(
        "WEBVTT\n\n00:00:01.000 --> 00:00:03.000\n<v Cy>Hello from the vtt file\n",
        encoding="utf-8",
    )
    assert read_transcript(path, meeting_id="meeting-c").title == "meeting-c"
    assert read_transcript(path).title == "c"

    lines = tmp_path / "lines.vtt"
    lines.write_text("[00:00:04] Priya: Hi.\n", encoding="utf-8")
    assert read_transcript(lines).report.reader == "speaker-lines"
    forced = read_transcript(lines, format="paragraphs")
    assert forced.report.reader == "paragraphs"
    assert forced.utterances == [Utterance(None, None, "[00:00:04] Priya: Hi.")]


def test_txt_and_vtt_give_the_same_shape(tmp_path):
    # SRC-007 and SRC-008: both readers give the same utterances; WebVTT adds cue end times and
    # both titles fall back to the meeting id taken from the file name.
    (tmp_path / "meeting.vtt").write_text(
        "WEBVTT\n\n"
        "00:00:04.000 --> 00:00:05.000\n<v Priya>Hi.\n\n"
        "00:01:02.500 --> 00:01:03.000\n<v Omar>Note: colon.\n",
        encoding="utf-8",
    )
    (tmp_path / "meeting.txt").write_text(
        "[00:00:04] Priya: Hi.\n[00:01:02] Omar: Note: colon.\n", encoding="utf-8"
    )

    vtt = read_transcript(tmp_path / "meeting.vtt")
    txt = read_transcript(tmp_path / "meeting.txt")

    assert vtt.title == txt.title == "meeting"
    assert vtt.utterances == [
        Utterance("Priya", 4, "Hi.", 5.0),
        Utterance("Omar", 62, "Note: colon.", 63.0),
    ]
    assert txt.utterances == [Utterance("Priya", 4, "Hi."), Utterance("Omar", 62, "Note: colon.")]
    assert (vtt.report.reader, txt.report.reader) == ("webvtt", "speaker-lines")
