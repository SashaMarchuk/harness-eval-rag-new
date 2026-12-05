"""Tests for read_transcript: one entry point for .txt and .vtt transcripts (ticket #3)."""

from pathlib import Path

import pytest

from mnv.ingest import Transcript, Utterance, read_transcript, read_txt, read_vtt

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def test_txt_suffix_uses_txt_reader():
    path = DATA_DIR / "2026-11-03-weekly-sync.txt"
    assert read_transcript(path) == read_txt(path)


def test_vtt_suffix_uses_vtt_reader():
    path = DATA_DIR / "2026-11-17-incident-retro.vtt"
    assert read_transcript(path) == read_vtt(path)


def test_unknown_suffix_raises(tmp_path):
    path = tmp_path / "meeting.srt"
    path.write_text("[00:00:04] Priya: Hi.\n", encoding="utf-8")
    with pytest.raises(ValueError, match=r"\.srt"):
        read_transcript(path)


def test_txt_and_vtt_give_the_same_shape(tmp_path):
    (tmp_path / "meeting.vtt").write_text(
        "WEBVTT\n\n"
        "00:00:04.000 --> 00:00:05.000\n<v Priya>Hi.\n\n"
        "00:01:02.500 --> 00:01:03.000\n<v Omar>Note: colon.\n",
        encoding="utf-8",
    )
    (tmp_path / "meeting.txt").write_text(
        "[00:00:04] Priya: Hi.\n[00:01:02] Omar: Note: colon.\n", encoding="utf-8"
    )
    expected = Transcript(
        None, [Utterance("Priya", 4, "Hi."), Utterance("Omar", 62, "Note: colon.")]
    )
    assert read_transcript(tmp_path / "meeting.vtt") == expected
    assert read_transcript(tmp_path / "meeting.txt") == expected
