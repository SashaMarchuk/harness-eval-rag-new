"""Preconditions of the three-topic fixture tests/fixtures/topics.txt.

LAY-006 "Three topics" (openspec/changes/add-collections-and-hybrid-search/specs/layers/spec.md)
needs three topics with disjoint vocabularies, each long enough for 8 windows. Phase 38 D-08
uses the same text for the MCP fetch checks that need a meeting with several segments.

The expectations are written by hand from the fixture text; none comes from a layer build.
"""

from pathlib import Path

from mnv.embeddings import STOP_WORDS
from mnv.index import tokenize
from mnv.ingest import read_transcript

TOPICS = Path(__file__).resolve().parent / "fixtures" / "topics.txt"


def test_topics_fixture_has_three_disjoint_topics():
    utterances = read_transcript(TOPICS).utterances
    assert len(utterances) == 24
    assert all(utterance.speaker is None for utterance in utterances)
    assert all(utterance.start_seconds is None for utterance in utterances)

    gardening, ships, music = (
        set().union(*(tokenize(utterance.text) for utterance in utterances[start : start + 8]))
        - STOP_WORDS
        for start in (0, 8, 16)
    )
    assert "gardener" in gardening and "captain" in ships and "pianist" in music
    assert gardening & ships == set()
    assert gardening & music == set()
    assert ships & music == set()


def test_topics_paragraphs_fit_one_window_each():
    """More than 100 tokens, so two paragraphs never share a 200-token window (LAY-004).

    At most 200, so no paragraph is split. The fixture has no CJK text, so the tokenize
    count equals the LAY-004 token count.
    """
    utterances = read_transcript(TOPICS).utterances
    assert len(utterances) == 24
    for utterance in utterances:
        assert 101 <= len(tokenize(utterance.text)) <= 200, utterance.text
