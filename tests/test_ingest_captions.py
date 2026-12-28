"""Tests for SRC-005 to SRC-009 and ING-002: the WebVTT and SRT caption readers.

The requirement text lives in openspec/changes/add-providers-and-readers/specs/sources/spec.md
(SRC-005 to SRC-009) and openspec/changes/add-providers-and-readers/specs/ingest/spec.md
(ING-002). The fixtures in tests/fixtures/formats/ are synthetic, and each *.expected.json
oracle was written by hand from its fixture, never computed with ingest code.
"""

import codecs
import json
import time
from pathlib import Path

import pytest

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


FORMATS = ["webvtt", "srt"]


def _timestamp(ms, format):
    hours, rest = divmod(ms, 3_600_000)
    minutes, rest = divmod(rest, 60_000)
    seconds, fraction = divmod(rest, 1000)
    separator = "." if format == "webvtt" else ","
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}{separator}{fraction:03d}"


def _caption_file(format, *cues):
    """Build a caption file from (start_ms, end_ms, payload) cues, with ids or cue numbers."""
    blocks = []
    for number, (start, end, payload) in enumerate(cues, start=1):
        timing = f"{_timestamp(start, format)} --> {_timestamp(end, format)}"
        first = str(number) if format == "srt" else f"cue-{number}"
        blocks.append(f"{first}\n{timing}\n{payload}\n")
    return ("WEBVTT\n\n" if format == "webvtt" else "") + "\n".join(blocks)


def _said(format, speaker, text):
    return f"<v {speaker}>{text}" if format == "webvtt" else f"{speaker}: {text}"


def test_numbered_srt_fixture_matches_its_hand_written_oracle():
    """SRC-005 'WebVTT and SRT shapes', SRC-006, SRC-007: numbered.srt matches its oracle.

    Cue numbers, hh:mm:ss,mmm times, <i>/<b>/<font> tags, Name: prefixes, speakerless cues and
    a merged same-speaker pair.
    """
    expected = json.loads((FIXTURES / "numbered.expected.json").read_text(encoding="utf-8"))
    raw = (FIXTURES / "numbered.srt").read_bytes()

    transcript = ingest.parse_transcript_bytes(raw, filename="numbered.srt")

    _assert_matches_oracle(transcript, expected)


@pytest.mark.parametrize("identifier", ["Date: cue-one", "#cue-one"])
def test_webvtt_cue_identifier_is_never_header_title_text_or_speaker(identifier):
    """Ticket comment 11: the line right before a timing line is the cue identifier."""
    transcript = _read(
        f"WEBVTT\n\n{identifier}\n00:00:01.000 --> 00:00:02.000\n<v Sam>Hello\n",
        meeting_id="meeting-76",
    )

    assert transcript.report.reader == "webvtt"
    assert transcript.utterances == [Utterance("Sam", 1, "Hello", 2.0)]
    assert transcript.header == ()
    assert transcript.title == "meeting-76"


def test_genuine_title_and_stray_text_around_a_cue_are_kept():
    """Ticket comment 11, SRC-008, SRC-009: a # title block, leading and trailing stray text."""
    transcript = _read(
        "WEBVTT\n"  # line 1
        "\n"
        "# Retro\n"  # line 3
        "\n"
        "Leading words here\n"  # line 5
        "\n"
        "cue-1\n"
        "00:00:01.000 --> 00:00:02.000\n"
        "<v Sam>Hello\n"  # line 9
        "\n"
        "Trailing stray\n",  # line 11
        meeting_id="meeting-76",
    )

    assert transcript.title == "Retro"
    assert transcript.header == ("# Retro",)
    assert transcript.utterances == [
        Utterance(None, None, "Leading words here"),
        Utterance("Sam", 1, "Hello Trailing stray", 2.0),
    ]
    assert transcript.report.appended_lines == (11,)


@pytest.mark.parametrize(
    ("raw", "reader", "appended"),
    [
        ("WEBVTT\n\n00:01.000 --> 00:02.000\n<v Sam>Hello\n\nMoved to\n10:00 11:00\n", "webvtt", (6, 7)),
        ("1\n00:00:01,000 --> 00:00:02,000\nSam: Hello\n\nMoved to\n10:00 11:00\n", "srt", (5, 6)),
    ],
)
def test_stray_lines_after_a_cue_are_appended_and_reported(raw, reader, appended):
    """SRC-007, SRC-009: every stray line after a cue is appended and its line number listed."""
    transcript = _read(raw)

    assert transcript.report.reader == reader
    assert transcript.utterances == [Utterance("Sam", 1, "Hello Moved to 10:00 11:00", 2.0)]
    assert transcript.report.appended_lines == appended


@pytest.mark.parametrize("format", FORMATS)
def test_literal_url_query_text_is_kept(format):
    """SRC-007, earlier verify failure (literal URL query text): only complete references decode.

    "&parameters=all&copy=2" has no semicolons, so it stays exactly as typed.
    """
    url = "https://example.test/?id=1&parameters=all&copy=2"
    payload = f"Open {url} <i>&amp;</i> &lt;b&gt; &#39; &#x41; &parameters;"

    transcript = _read(_caption_file(format, (1000, 2000, _said(format, "Sam", payload))))

    assert transcript.report.reader == format
    assert transcript.utterances == [
        Utterance("Sam", 1, f"Open {url} & <b> ' A &parameters;", 2.0)
    ]


@pytest.mark.parametrize("format", FORMATS)
@pytest.mark.parametrize("payload", ["Both 1<2 and 5>3 hold.", "See <https://example.test/a> now"])
def test_unknown_angle_bracket_text_is_kept(format, payload):
    """SRC-007, 35-D15: comparisons and autolinks are not caption tags."""
    transcript = _read(_caption_file(format, (1000, 2000, payload)))

    assert transcript.utterances == [Utterance(None, 1, payload, 2.0)]


@pytest.mark.parametrize("format", FORMATS)
@pytest.mark.parametrize(
    "payload",
    ["12:30 tomorrow", "Meet at 12:30 tomorrow", "https://example.org/meeting", "at 10:30: done"],
)
def test_inline_clock_is_never_a_speaker_and_never_cuts_text(format, payload):
    """SRC-006, earlier verify failure (inline clock): no speaker and the full text."""
    transcript = _read(_caption_file(format, (1000, 2000, payload)))

    assert transcript.report.reader == format
    assert transcript.utterances == [Utterance(None, 1, payload, 2.0)]


@pytest.mark.parametrize("format", FORMATS)
def test_name_prefix_cannot_reach_a_later_payload_line(format):
    """SRC-006: the Name: prefix is read on the first payload line only."""
    transcript = _read(_caption_file(format, (1000, 2000, "We agreed\nAnna: next steps")))

    assert transcript.utterances == [Utterance(None, 1, "We agreed Anna: next steps", 2.0)]


@pytest.mark.parametrize("format", FORMATS)
def test_reserved_word_prefix_stays_text(format):
    """SRC-006: 'Action items:' is not a name, so the cue has no speaker."""
    transcript = _read(_caption_file(format, (1000, 2000, "Action items: x")))

    assert transcript.utterances == [Utterance(None, 1, "Action items: x", 2.0)]


def test_voice_tag_wins_over_a_reserved_word_prefix():
    """ING-002, SRC-006: <v Priya>Action items: x keeps Priya and the whole text."""
    transcript = _read(_caption_file("webvtt", (1000, 2000, "<v Priya>Action items: x")))

    assert transcript.utterances == [Utterance("Priya", 1, "Action items: x", 2.0)]


def test_voice_name_references_are_decoded():
    """ING-002 encoding edge: <v Ann &amp; Bo> gives the speaker 'Ann & Bo'."""
    transcript = _read(_caption_file("webvtt", (1000, 2000, "<v Ann &amp; Bo>hi")))

    assert transcript.utterances == [Utterance("Ann & Bo", 1, "hi", 2.0)]


def test_only_complete_bounded_references_are_decoded():
    """35-D18: a reference needs its semicolon, a known name and an allowed code point."""
    payload = (
        "&amp &amp; &nosuch; &#0; &#xD800; &#x110000; &#12345678; &#" + "1" * 50 + "; &#65;"
    )

    transcript = _read(_caption_file("webvtt", (1000, 2000, payload)))

    assert transcript.utterances[0].text == (
        "&amp & &nosuch; &#0; &#xD800; &#x110000; &#12345678; &#" + "1" * 50 + "; A"
    )


def test_note_style_and_region_blocks_are_dropped_and_notebook_is_an_identifier():
    """SRC-008: NOTE, STYLE and REGION blocks are syntax; NOTEBOOK is a cue identifier."""
    transcript = _read(
        "WEBVTT\n\n"
        "NOTE\n00:00:01.000 --> 00:00:02.000\n<v X>hidden note\n\n"
        "STYLE\n::cue { color: red }\n\n"
        "REGION\nid:fred width:40%\n\n"
        "NOTEBOOK\n00:00:03.000 --> 00:00:04.000\n<v Y>shown\n"
    )

    assert transcript.utterances == [Utterance("Y", 3, "shown", 4.0)]
    assert transcript.header == ()


def test_malformed_timing_line_is_dropped_and_its_payload_kept_as_stray_text():
    """SRC-007 empty edge, 35-D15: the broken --> line is syntax; its payload words stay."""
    transcript = _read(
        "WEBVTT\n\n"
        "00:01 --> 00:02\n<v A>before any cue\n\n"  # lines 3-4
        "00:00:03.000 --> 00:00:04.000\n<v B>valid\n\n"  # lines 6-7
        "x\n00:00:05,000 --> 00:00:06,000\n<v C>after a cue\n"  # lines 9-11
    )

    assert transcript.utterances == [
        Utterance(None, None, "before any cue"),
        Utterance("B", 3, "valid x after a cue", 4.0),
    ]
    assert transcript.report.appended_lines == (9, 11)


def test_classes_inline_tags_and_timestamp_tags_are_removed():
    """35-D15: WebVTT tags with classes and annotations, and timestamp tags, are syntax."""
    payload = (
        "<v.a.b Name>Hi <i>a</i> <u>b</u> <ruby>c<rt>d</rt></ruby> <lang en>e</lang>"
        " <c.x.y>f</c> <00:00:01.500>g <b>h</b>"
    )

    transcript = _read(_caption_file("webvtt", (1000, 2000, payload)))

    assert transcript.utterances == [Utterance("Name", 1, "Hi a b cd e f g h", 2.0)]


@pytest.mark.parametrize("format", FORMATS)
@pytest.mark.parametrize(("next_start", "merged"), [(3999, True), (4000, False)])
def test_merge_boundary_is_strictly_under_two_seconds(format, next_start, merged):
    """SRC-007: a 1.999 s gap merges and a 2.000 s gap does not."""
    transcript = _read(
        _caption_file(
            format,
            (1000, 2000, _said(format, "A", "one")),
            (next_start, 5000, _said(format, "A", "two")),
        )
    )

    if merged:
        assert transcript.utterances == [Utterance("A", 1, "one two", 5.0)]
    else:
        assert transcript.utterances == [
            Utterance("A", 1, "one", 2.0),
            Utterance("A", next_start // 1000, "two", 5.0),
        ]


@pytest.mark.parametrize("format", FORMATS)
def test_different_or_missing_speakers_never_merge(format):
    """ING-002 adjacency edge: different speakers and two speakerless cues stay separate."""
    transcript = _read(
        _caption_file(
            format,
            (1000, 2000, _said(format, "A", "one")),
            (2000, 3000, _said(format, "B", "two")),
            (3000, 4000, "three"),
            (4000, 5000, "four"),
        )
    )

    assert transcript.utterances == [
        Utterance("A", 1, "one", 2.0),
        Utterance("B", 2, "two", 3.0),
        Utterance(None, 3, "three", 4.0),
        Utterance(None, 4, "four", 5.0),
    ]


@pytest.mark.parametrize("format", FORMATS)
def test_utterances_follow_cue_order_even_when_a_later_cue_starts_earlier(format):
    """ING-002 ordering edge: cue order is kept; nothing is sorted by time."""
    transcript = _read(
        _caption_file(
            format,
            (10000, 11000, _said(format, "A", "later")),
            (2000, 3000, _said(format, "B", "earlier")),
        )
    )

    assert transcript.utterances == [
        Utterance("A", 10, "later", 11.0),
        Utterance("B", 2, "earlier", 3.0),
    ]


def test_empty_payload_gives_no_utterance_and_empty_voice_name_no_speaker():
    """ING-002 empty edge: an empty cue after tag removal is dropped; <v > has no speaker."""
    transcript = _read(
        "WEBVTT\n\n"
        "00:00:01.000 --> 00:00:02.000\n<v Zed></v>\n\n"
        "00:00:03.000 --> 00:00:04.000\n<b> </b>\n\n"
        "00:00:05.000 --> 00:00:06.000\n<v >x\n\n"
        "00:00:07.000 --> 00:00:08.000\n<v>nospace\n"
    )

    assert transcript.utterances == [
        Utterance(None, 5, "x", 6.0),
        Utterance(None, 7, "nospace", 8.0),
    ]


def test_srt_is_chosen_by_a_number_line_then_a_timing_line():
    """SRC-005: the first block is <n> then hh:mm:ss,mmm --> gives srt."""
    srt = _read("7\n00:00:01,000 --> 00:00:02,000 X1:10\nSam: Hello\n", filename="notes.txt")
    split = _read("1\n\n00:00:01,000 --> 00:00:02,000\nHello\n", filename="notes.srt")
    dotted = _read("1\n00:00:01.000 --> 00:00:02.000\nHello\n", filename="notes.srt")

    assert srt.report.reader == "srt"
    assert srt.utterances == [Utterance("Sam", 1, "Hello", 2.0)]
    assert split.report.reader != "srt"
    assert dotted.report.reader != "srt"


def test_srt_drops_the_cue_number_and_keeps_other_lines_before_the_timing_line():
    """SRC-007: a digits-only line before the timing line is the cue number; others are text."""
    transcript = _read(
        "1\n00:00:01,000 --> 00:00:02,000\nSam: Hello\n\n"
        "note to self\n00:00:03,000 --> 00:00:04,000\nJo: Bye\n"
    )

    assert transcript.report.reader == "srt"
    assert transcript.utterances == [
        Utterance("Sam", 1, "Hello note to self", 2.0),
        Utterance("Jo", 3, "Bye", 4.0),
    ]
    assert transcript.report.appended_lines == (5,)


@pytest.mark.parametrize(
    ("raw", "start"),
    [
        ("WEBVTT\n\n00:99:99.000 --> 01:00:00.000\nx\n", 6039),
        ("1\n00:99:99,000 --> 01:00:00,000\nx\n", 6039),
        ("WEBVTT\n\n100:00:01.250 --> 100:00:02.000\nx\n", 360001),
    ],
)
def test_timestamps_are_not_range_checked(raw, start):
    """35-D15: timestamps are not range-checked in either format."""
    assert _read(raw).utterances[0].start_seconds == start


def test_utf16_webvtt_is_chosen_and_equal_to_the_utf8_read():
    """ING-002 encoding edge, SRC-007: UTF-16 with a BOM and CRLF give the same transcript."""
    text = (FIXTURES / "teams.vtt").read_text(encoding="utf-8")
    utf8 = ingest.parse_transcript_bytes(text.encode("utf-8"), filename="teams.vtt")

    for raw in (
        codecs.BOM_UTF16_LE + text.encode("utf-16-le"),
        codecs.BOM_UTF16_BE + text.encode("utf-16-be"),
        codecs.BOM_UTF8 + text.replace("\n", "\r\n").encode("utf-8"),
    ):
        assert ingest.parse_transcript_bytes(raw, filename="teams.vtt") == utf8
    assert utf8.report.reader == "webvtt"


@pytest.mark.parametrize("format", FORMATS)
@pytest.mark.parametrize(
    "payload",
    ["<" * 100000, "<v " * 50000, "&#" + "1" * 100000, "&" + "a" * 100000],
    ids=["lt", "voice", "numeric_reference", "named_reference"],
)
def test_long_crafted_payloads_parse_fast(format, payload):
    """T-35-08: 100,000-character payloads parse in under one second."""
    raw = _caption_file(format, (1000, 2000, payload)).encode("utf-8")

    started = time.perf_counter()
    transcript = ingest.parse_transcript_bytes(raw, filename="long", limits=ingest.Limits(max_line_chars=len(raw)))
    elapsed = time.perf_counter() - started

    assert elapsed < 1.0
    assert transcript.report.reader == format
    assert transcript.utterances[0].text.replace(" ", "") == payload.replace(" ", "")


def test_timing_line_with_thousands_of_hour_digits_is_kept_as_text():
    """T-35-08: a huge hour count is not a timing line, so int() never sees it."""
    raw = "WEBVTT\n\n" + "1" * 5000 + ":00:00.000 --> 00:00:01.000\nkept words\n"

    transcript = _read(raw)

    assert transcript.utterances == [Utterance(None, None, "kept words")]


@pytest.mark.parametrize(
    "raw",
    [
        (
            "WEBVTT\n\n00:01.000 --> 00:02.000\nAnna: Hello\nagain\n"
            "00:03.000 --> 00:04.000\nBob: World\n"
        ),
        (
            "1\n00:00:01,000 --> 00:00:02,000\nAnna: Hello\nagain\n"
            "2\n00:00:03,000 --> 00:00:04,000\nBob: World\n"
        ),
    ],
    ids=["webvtt", "srt"],
)
def test_a_cue_without_a_blank_line_before_it_starts_a_new_cue(raw):
    """WR-01, SRC-006, ING-002: every valid timing line in a block starts its own cue.

    The second cue keeps its own speaker and times. In SRT the digits-only line before the
    second timing line is that cue's number, not text of the first cue.
    """
    transcript = _read(raw)

    assert transcript.utterances == [
        Utterance("Anna", 1, "Hello again", 2.0),
        Utterance("Bob", 3, "World", 4.0),
    ]
    assert transcript.report.appended_lines == ()


@pytest.mark.parametrize(
    ("raw", "utterances", "appended"),
    [
        (
            (
                "1\n00:00:01,000 --> 00:00:02,000\nAnna: The answer is\n42\n"
                "00:00:03,000 --> 00:00:04,000\nBob: World\n"
            ),
            [Utterance("Anna", 1, "The answer is 42", 2.0), Utterance("Bob", 3, "World", 4.0)],
            (4,),
        ),
        (
            # The second cue shows no number, so it counts as cue 2 and "3" is cue 3's number.
            (
                "1\n00:00:01,000 --> 00:00:02,000\nAnna: The answer is\n42\n"
                "00:00:03,000 --> 00:00:04,000\nBob: World\n3\n"
                "00:00:05,000 --> 00:00:06,000\nCara: Done\n"
            ),
            [
                Utterance("Anna", 1, "The answer is 42", 2.0),
                Utterance("Bob", 3, "World", 4.0),
                Utterance("Cara", 5, "Done", 6.0),
            ],
            (4,),
        ),
        (
            # The block's first cue has no number, so no later digits-only line is a number.
            (
                "1\n00:00:01,000 --> 00:00:02,000\nhi\n\n"
                "00:00:03,000 --> 00:00:04,000\nAnna: Room\n3\n"
                "00:00:05,000 --> 00:00:06,000\nBob: World\n"
            ),
            [
                Utterance(None, 1, "hi", 2.0),
                Utterance("Anna", 3, "Room 3", 4.0),
                Utterance("Bob", 5, "World", 6.0),
            ],
            (7,),
        ),
        (
            (
                "1\n00:00:01,000 --> 00:00:02,000\nAnna: one\n2\n"
                "00:00:03,000 --> 00:00:04,000\nBob: two\n3\n"
                "00:00:05,000 --> 00:00:06,000\nCara: three\n"
            ),
            [
                Utterance("Anna", 1, "one", 2.0),
                Utterance("Bob", 3, "two", 4.0),
                Utterance("Cara", 5, "three", 6.0),
            ],
            (),
        ),
        (
            # A number longer than 9 digits is never compared, so it stays text.
            (
                "1\n00:00:01,000 --> 00:00:02,000\nAnna: Call\n"
                + "2" * 5000
                + "\n00:00:03,000 --> 00:00:04,000\nBob: World\n"
            ),
            [
                Utterance("Anna", 1, "Call " + "2" * 5000, 2.0),
                Utterance("Bob", 3, "World", 4.0),
            ],
            (4,),
        ),
    ],
    ids=[
        "not-the-next-number",
        "count-continues-past-a-missing-number",
        "no-first-number",
        "chain",
        "huge-number",
    ],
)
def test_srt_drops_a_digits_only_line_before_a_timing_line_only_as_the_next_cue_number(
    raw, utterances, appended
):
    """WR-02 (review iteration 2), SRC-007, SRC-009: a digits-only line right before a later
    timing line is the cue number only when it is the previous cue's number + 1.

    Any other digits-only line is text of the previous cue, and its line number is reported,
    because the reader cannot tell a wrong cue number from a spoken number.
    """
    transcript = _read(raw)

    assert transcript.utterances == utterances
    assert transcript.report.appended_lines == appended


@pytest.mark.parametrize(
    ("raw", "line"),
    [
        ("WEBVTT\n\n00:01.000 --> 00:02.000\nhi\n\nprices --> up today\n", 6),
        ("1\n00:00:01,000 --> 00:00:02,000\nhi\n\nprices --> up today\n", 5),
    ],
    ids=["webvtt", "srt"],
)
def test_a_prose_line_with_an_arrow_is_kept_and_reported(raw, line):
    """WR-02, SRC-007, SRC-009: only timing-shaped --> lines are syntax; prose is appended."""
    transcript = _read(raw)

    assert transcript.utterances == [Utterance(None, 1, "hi prices --> up today", 2.0)]
    assert transcript.report.appended_lines == (line,)


@pytest.mark.parametrize(
    ("raw", "text", "appended"),
    [
        ("WEBVTT\n\n00:01.000 --> 00:02.000\nhi\n\n--> 00:02.000\n", "hi", ()),
        (
            "1\n00:00:01,000 --> 00:00:02,000\nhi\n\n--> 00:00:02,000 align:start\n",
            "hi",
            (),
        ),
        (
            "WEBVTT\n\n00:01.000 --> 00:02.000\nhi\n\n--> 3 people left\n",
            "hi --> 3 people left",
            (6,),
        ),
        (
            "WEBVTT\n\n00:01.000 --> 00:02.000\nhi\n\n--> 00:02.000 then Bob left\n",
            "hi --> 00:02.000 then Bob left",
            (6,),
        ),
        (
            "WEBVTT\n\n00:01.000 --> 00:02.000\nhi\n\n--> 00:02.000 align:start line:0\n",
            "hi",
            (),
        ),
    ],
    ids=[
        "webvtt-end-only",
        "srt-end-only-with-settings",
        "prose-after-arrow",
        "prose-after-clock",
        "webvtt-end-only-with-settings",
    ],
)
def test_a_timing_line_without_a_start_time_is_dropped_but_prose_is_kept(raw, text, appended):
    """IN-01 (review iteration 2), 35-D15: an arrow followed by a full clock is broken timing.

    An arrow followed by anything else is prose, which is kept and reported (SRC-007, SRC-009).
    """
    transcript = _read(raw)

    assert transcript.utterances == [Utterance(None, 1, text, 2.0)]
    assert transcript.report.appended_lines == appended


@pytest.mark.parametrize(
    ("payload", "text"),
    [
        ("x <i love you> y", "x <i love you> y"),
        ("<b careful here> now", "<b careful here> now"),
        ("<u turn> ahead", "<u turn> ahead"),
        ("<font size up> please", "<font size up> please"),
        ("<i>a</i> <b>b</b> <u>c</u>", "a b c"),
        ('<font color="#ffcc00">d</font> <font face=Arial size="2">e</font>', "d e"),
    ],
)
def test_srt_removes_only_tag_shaped_text(payload, text):
    """IN-02, SRC-007: SRT does not escape <, so <i words> stays as typed; real tags go."""
    transcript = _read(_caption_file("srt", (1000, 2000, payload)))

    assert transcript.report.reader == "srt"
    assert transcript.utterances == [Utterance(None, 1, text, 2.0)]
