"""Tests for ING-001: reading plain-text transcripts.

The requirement text lives in openspec/changes/add-search-core/specs/ingest/spec.md.
"""

from pathlib import Path

from mnv.ingest import Transcript, Utterance, parse_txt, read_txt, read_txt_dir

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def test_weekly_sync_scenario():
    transcript = read_txt(DATA_DIR / "2026-11-03-weekly-sync.txt")

    assert transcript.title == "Weekly sync — 2026-11-03"
    assert transcript.utterances[0] == Utterance(
        "Anna",
        5,
        "Morning everyone. Three items today: the onboarding flow, the billing bug"
        " and the Q4 hiring plan.",
    )
    assert len(transcript.utterances) == 13
    for utterance in transcript.utterances:
        assert not utterance.speaker.startswith("#")
        assert not utterance.text.startswith("#")


def test_marco_line_gives_62_seconds():
    transcript = read_txt(DATA_DIR / "2026-11-03-weekly-sync.txt")

    assert transcript.utterances[3] == Utterance(
        "Marco",
        62,
        "Two users said the link expired too fast. It is valid for 15 minutes now."
        " I suggest 24 hours.",
    )
    assert parse_txt("[00:01:02] Marco: Hello.").utterances == [Utterance("Marco", 62, "Hello.")]


def test_data_dir_returns_utterances():
    results = read_txt_dir(DATA_DIR)

    by_name = {path.name: transcript for path, transcript in results}
    assert "2026-11-03-weekly-sync.txt" in by_name
    assert "2026-11-10-product-review.txt" in by_name
    assert not any(name.endswith(".vtt") for name in by_name)
    assert len(by_name["2026-11-03-weekly-sync.txt"].utterances) == 13
    assert len(by_name["2026-11-10-product-review.txt"].utterances) == 9
    assert by_name["2026-11-10-product-review.txt"].title == "Product review — 2026-11-10"
    for _, transcript in results:
        assert isinstance(transcript, Transcript)
        for utterance in transcript.utterances:
            assert isinstance(utterance.speaker, str) and utterance.speaker
            assert type(utterance.start_seconds) is int
            assert isinstance(utterance.text, str) and utterance.text
