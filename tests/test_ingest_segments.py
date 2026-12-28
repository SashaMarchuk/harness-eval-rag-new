"""Tests for SRC-005, SRC-007 and SRC-009: the Whisper/WhisperX JSON segments reader.

The requirement text lives in openspec/changes/add-providers-and-readers/specs/sources/spec.md.
The fixture tests/fixtures/formats/whisper.json is synthetic, and whisper.expected.json was
written by hand from it, never computed with ingest code.
"""

import codecs
import json
import time
from pathlib import Path

import pytest

from mnv import ingest
from mnv.ingest import Utterance

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "formats"


def _segments(*segments, **kwargs):
    kwargs.setdefault("filename", "meeting.json")
    raw = json.dumps({"segments": list(segments)}).encode("utf-8")
    return ingest.parse_transcript_bytes(raw, **kwargs)


def _segment(start, end, text, **extra):
    return {"start": start, "end": end, "text": text, **extra}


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
    words = [word for utterance in transcript.utterances for word in utterance.text.split()]
    assert words == expected["words"]
    assert ingest.format_parse_report(report) == _expected_summary(expected)


def test_whisperx_fixture_matches_its_hand_written_oracle():
    """SRC-005, SRC-007, SRC-009: whisper.json is chosen as whisper and matches its oracle."""
    expected = json.loads((FIXTURES / "whisper.expected.json").read_text(encoding="utf-8"))
    raw = (FIXTURES / "whisper.json").read_bytes()

    transcript = ingest.parse_transcript_bytes(raw, filename="whisper.json")

    _assert_matches_oracle(transcript, expected)


def test_json_content_wins_over_a_txt_file_name():
    """SRC-005: a JSON object with a segments list is whisper even when named notes.txt."""
    expected = json.loads((FIXTURES / "whisper.expected.json").read_text(encoding="utf-8"))
    raw = (FIXTURES / "whisper.json").read_bytes()

    transcript = ingest.parse_transcript_bytes(raw, filename="notes.txt", meeting_id="whisper")

    _assert_matches_oracle(transcript, expected)


def test_openai_whisper_without_speakers_gives_none_and_no_merges():
    """SRC-007: OpenAI Whisper JSON has no speaker keys, so nothing merges."""
    transcript = _segments(_segment(0.0, 1.0, " one"), _segment(1.5, 2.0, " two"))

    assert transcript.report.reader == "whisper"
    assert transcript.utterances == [Utterance(None, 0, "one", 1.0), Utterance(None, 1, "two", 2.0)]
    assert transcript.report.missing_speaker == 2


@pytest.mark.parametrize(("next_start", "merged"), [(3.999, True), (4.0, False)])
def test_merge_boundary_is_strictly_under_two_seconds(next_start, merged):
    """SRC-007, 35-D03: 1.999 s merges and 2.000 s does not, in integer milliseconds."""
    transcript = _segments(
        _segment(1.0, 2.0, "one", speaker="A"), _segment(next_start, 5.0, "two", speaker="A")
    )

    if merged:
        assert transcript.utterances == [Utterance("A", 1, "one two", 5.0)]
    else:
        assert transcript.utterances == [
            Utterance("A", 1, "one", 2.0),
            Utterance("A", 4, "two", 5.0),
        ]


@pytest.mark.parametrize(
    "bad",
    ["missing", "1", True, -1, float("inf"), float("nan"), 1e306, 10**400],
    ids=["missing", "string", "bool", "negative", "infinity", "nan", "overflow", "huge_int"],
)
def test_bad_times_keep_the_text_without_a_time(bad):
    """35-D06: a bad start keeps the text with start and end None; such a segment never merges."""
    first = _segment(1.0, 2.0, "kept text", speaker="A")
    if bad == "missing":
        del first["start"]
    else:
        first["start"] = bad
    transcript = _segments(first, _segment(2.5, 3.0, "next", speaker="A"))

    assert transcript.utterances == [
        Utterance("A", None, "kept text"),
        Utterance("A", 2, "next", 3.0),
    ]
    assert transcript.report.missing_time == 1


def test_bad_end_also_drops_the_start():
    """35-D06: a bad end gives start and end None."""
    transcript = _segments(_segment(1.0, "2", "text"))

    assert transcript.utterances == [Utterance(None, None, "text")]


def test_infinity_read_from_json_text_is_a_bad_time():
    """35-D06: json reads Infinity as a float; it is not finite, so the time is None."""
    raw = b'{"segments": [{"start": Infinity, "end": 2.0, "text": "kept"}]}'

    transcript = ingest.parse_transcript_bytes(raw, filename="meeting.json")

    assert transcript.utterances == [Utterance(None, None, "kept")]


@pytest.mark.parametrize(
    "segments",
    [
        [_segment(0, 1, "ok"), "not an object"],
        [_segment(0, 1, "ok"), {"start": 1, "end": 2}],
        [_segment(0, 1, "ok"), _segment(1, 2, 5)],
    ],
    ids=["not_object", "no_text", "text_not_string"],
)
def test_unreadable_segment_raises_naming_its_index(segments):
    """35-D06: a segment that is not an object, or whose text is not a string, is an error."""
    raw = json.dumps({"segments": segments}).encode("utf-8")

    with pytest.raises(ValueError, match="segment 1"):
        ingest.parse_transcript_bytes(raw, filename="meeting.json")


def test_speaker_must_be_a_string_null_or_absent():
    """35-D06: speaker 5 raises; an empty speaker gives None; null gives None."""
    with pytest.raises(ValueError, match="segment 0"):
        _segments(_segment(0, 1, "x", speaker=5))

    transcript = _segments(_segment(0, 1, "a", speaker=""), _segment(1, 2, "b", speaker=None))

    assert [u.speaker for u in transcript.utterances] == [None, None]


def test_empty_text_segments_are_skipped():
    """35-D06: a segment whose text is empty after stripping gives no utterance."""
    transcript = _segments(_segment(0, 1, "  "), _segment(1, 2, " kept "))

    assert transcript.utterances == [Utterance(None, 1, "kept", 2.0)]


def test_only_empty_texts_is_an_empty_transcript():
    """SRC-009: a segments list with only empty texts has zero utterances, an error."""
    with pytest.raises(ingest.EmptyTranscriptError):
        _segments(_segment(0, 1, ""), _segment(1, 2, "   "))


@pytest.mark.parametrize("raw", [b'{"a": 1}', b'[{"segments": []}]', b'{"segments": "x"}'])
def test_other_json_falls_through_to_the_text_readers(raw):
    """SRC-005: JSON without a segments list is not whisper; its text is kept."""
    transcript = ingest.parse_transcript_bytes(raw, filename="data.json")

    assert transcript.report.reader == "paragraphs"
    assert transcript.utterances[0].text == raw.decode("utf-8")


def test_deeply_nested_json_neither_raises_nor_hangs():
    """T-35-10: a 100,000-deep nested array is not whisper and is read as text."""
    raw = ('{"a": ' + "[" * 100000 + "]" * 100000 + "}").encode("utf-8")

    started = time.perf_counter()
    transcript = ingest.parse_transcript_bytes(
        raw, filename="deep.json", limits=ingest.Limits(max_line_chars=len(raw), max_json_depth=100001)
    )
    elapsed = time.perf_counter() - started

    assert elapsed < 1.0
    assert transcript.report.reader == "paragraphs"


def test_explicit_whisper_on_other_text_raises():
    """SRC-005: format='whisper' on text that is not Whisper JSON is an error."""
    for raw in (b"Anna: hello", b'{"a": 1}', b"{not json"):
        with pytest.raises(ValueError, match="cannot read the file as Whisper JSON"):
            ingest.parse_transcript_bytes(raw, filename="notes.txt", format="whisper")


def test_explicit_other_reader_wins_over_json_content():
    """SRC-005: an explicit reader is used even when the content is Whisper JSON."""
    raw = (FIXTURES / "whisper.json").read_bytes()

    transcript = ingest.parse_transcript_bytes(raw, filename="whisper.json", format="paragraphs")

    assert transcript.report.reader == "paragraphs"


def test_utf8_bom_json_is_still_whisper():
    """SRC-005 encoding edge: a UTF-8 byte-order mark in front of the JSON is accepted."""
    raw = (FIXTURES / "whisper.json").read_bytes()

    plain = ingest.parse_transcript_bytes(raw, filename="whisper.json")
    with_bom = ingest.parse_transcript_bytes(codecs.BOM_UTF8 + raw, filename="whisper.json")

    assert with_bom.report.reader == "whisper"
    assert with_bom == plain


def test_readers_follow_the_src005_order():
    """SRC-005: the reader ids in choice order; docx comes first (35-D02, plan 35-07)."""
    assert ingest.READERS == ("docx", "whisper", "webvtt", "srt", "speaker-lines", "paragraphs")


# The caption readers allow at most 9 hour digits, so 999,999,999 hours is the largest time.
MAX_SECONDS = 999_999_999 * 3600


@pytest.mark.parametrize("bad", [1e300, MAX_SECONDS + 1, MAX_SECONDS + 0.5])
def test_times_above_the_caption_hour_bound_are_bad_times(bad):
    """WR-05, 35-D06: a time past 999,999,999 hours keeps the text with no time."""
    transcript = _segments(_segment(bad, bad, "hello there"))

    assert transcript.utterances == [Utterance(None, None, "hello there")]


def test_a_time_at_the_caption_hour_bound_is_kept():
    """WR-05: the largest time a caption reader accepts is also a good Whisper time."""
    transcript = _segments(_segment(MAX_SECONDS, MAX_SECONDS, "hello there"))

    assert transcript.utterances == [
        Utterance(None, MAX_SECONDS, "hello there", float(MAX_SECONDS))
    ]
