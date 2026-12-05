"""Tests for ING-002: reading WebVTT transcripts.

The requirement text lives in openspec/changes/add-search-core/specs/ingest/spec.md.
"""

import time
from pathlib import Path

import pytest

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

# Built from explicit pieces so editors cannot change it. The timing line inside the NOTE block
# must not become a cue, and the last cue is empty after tag removal.
SAMPLE = (
    "WEBVTT - Demo\n"
    "Kind: captions\n"
    "\n"
    "STYLE\n"
    "::cue { color: red }\n"
    "\n"
    "NOTE this is a comment\n"
    "00:00:01.000 --> 00:00:02.000\n"
    "\n"
    "REGION\n"
    "id:fred width:40%\n"
    "\n"
    "cue-1\n"
    "01:02.500 --> 01:04.000 align:start position:10%\n"
    "<v.loud Ann &amp; Bo>Hi <b>there</b>, <c.y>y</c> <00:00:03.000>z &lt;ok&gt;\n"
    "second line\n"
    "\n"
    "00:00:05.000 --> 00:00:06.000\n"
    "No voice here\n"
    "\n"
    "00:00:07.000 --> 00:00:08.000\n"
    "<v Zed></v>"
)

ORDERED = (
    "WEBVTT\n\n"
    "00:00:10.000 --> 00:00:11.000\n<v A>later\n\n"
    "00:00:02.000 --> 00:00:03.000\n<v B>earlier\n\n"
    "00:00:02.000 --> 00:00:04.000\n<v C>same start\n"
)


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


def test_full_sample_gives_expected_utterances():
    assert parse_vtt(SAMPLE).utterances == [
        Utterance("Ann & Bo", 62, "Hi there, y z <ok> second line"),
        Utterance("Unknown", 5, "No voice here"),
    ]


def test_header_is_optional():
    vtt = "00:00:01.000 --> 00:00:02.000\n<v Anna>Hi.\n"

    assert parse_vtt(vtt).utterances == [Utterance("Anna", 1, "Hi.")]


def test_header_identifier_and_meta_blocks():
    header_text = (
        "WEBVTT - Demo\nKind: captions\nLanguage: en\n\n00:00:01.000 --> 00:00:02.000\nhi\n"
    )
    assert parse_vtt(header_text).utterances == [Utterance("Unknown", 1, "hi")]

    note = (
        "NOTE\n00:00:01.000 --> 00:00:02.000\n<v X>hidden\n\n"
        "00:00:03.000 --> 00:00:04.000\n<v Y>shown\n"
    )
    assert parse_vtt(note).utterances == [Utterance("Y", 3, "shown")]

    style_region = (
        "STYLE\n00:00:01.000 --> 00:00:02.000\nx\n\nREGION\n00:00:03.000 --> 00:00:04.000\ny\n"
    )
    assert parse_vtt(style_region).utterances == []

    assert parse_vtt("NOTE\tc\n00:00:01.000 --> 00:00:02.000\nx\n").utterances == []

    identifiers = (
        "cue-1\n00:00:01.000 --> 00:00:02.000\n<v X>hello\n\n"
        "3f2a-uuid\n00:00:03.000 --> 00:00:04.000\nworld\n"
    )
    assert parse_vtt(identifiers).utterances == [
        Utterance("X", 1, "hello"),
        Utterance("Unknown", 3, "world"),
    ]

    # An identifier that only starts with NOTE is not a NOTE block.
    notebook = "NOTEBOOK\n00:00:01.000 --> 00:00:02.000\n<v X>id is NOTEBOOK\n"
    assert parse_vtt(notebook).utterances == [Utterance("X", 1, "id is NOTEBOOK")]


def test_whitespace_only_line_separates_cues():
    # The separator is built here, not typed, so editors cannot strip it.
    for separator in (" " * 3, "\t"):
        vtt = (
            "WEBVTT\n\n"
            "00:00:01.000 --> 00:00:02.000\n<v A>one\n"
            f"{separator}\n"
            "00:00:03.000 --> 00:00:04.000\n<v B>two"
        )

        assert parse_vtt(vtt).utterances == [Utterance("A", 1, "one"), Utterance("B", 3, "two")]


def test_cue_identifiers_can_start_with_style_or_region():
    vtt = (
        "WEBVTT\n\n"
        "STYLE review\n00:00:01.000 --> 00:00:02.000\n<v A>one\n\n"
        "REGION\tnotes\n00:00:03.000 --> 00:00:04.000\n<v B>two\n"
    )

    assert parse_vtt(vtt).utterances == [Utterance("A", 1, "one"), Utterance("B", 3, "two")]


def test_several_voices_in_one_cue_give_one_utterance():
    vtt = "00:00:01.000 --> 00:00:02.000\n<v A>hi <v B>there\n"

    assert parse_vtt(vtt).utterances == [Utterance("A", 1, "hi there")]


def test_multiline_text_and_settings():
    settings = (
        "00:00:01.000 --> 00:00:02.000 align:start position:10%\n"
        "  <v A>first line  \nsecond   line\n"
    )
    assert parse_vtt(settings).utterances == [Utterance("A", 1, "first line second line")]

    tabs = "00:00:01.000\t-->\t00:00:02.000\nhi\n"
    assert parse_vtt(tabs).utterances == [Utterance("Unknown", 1, "hi")]


def test_empty_cue_skipped_and_nameless_voice():
    empty = (
        "WEBVTT\n\n"
        "00:00:01.000 --> 00:00:02.000\n\n"
        "00:00:03.000 --> 00:00:04.000\n<v Zed></v>\n\n"
        "00:00:05.000 --> 00:00:06.000\n<b> </b>\n\n"
        "00:00:07.000 --> 00:00:08.000\n<v Ok>kept\n"
    )
    assert parse_vtt(empty).utterances == [Utterance("Ok", 7, "kept")]

    nameless = (
        "00:00:01.000 --> 00:00:02.000\n<v>nospace\n\n"
        "00:00:03.000 --> 00:00:04.000\n<v >x\n\n"
        "00:00:05.000 --> 00:00:06.000\n<v   Lena   Ko  >y\n"
    )
    assert parse_vtt(nameless).utterances == [
        Utterance("Unknown", 1, "nospace"),
        Utterance("Unknown", 3, "x"),
        Utterance("Lena Ko", 5, "y"),
    ]


def test_timestamp_not_range_checked():
    utterances = parse_vtt("00:99:99.000 --> 01:00:00.000\nx\n").utterances

    assert [u.start_seconds for u in utterances] == [6039]


def test_classes_and_inline_tags():
    vtt = (
        "00:00:01.000 --> 00:00:02.000\n"
        "<v.a.b Name>Hi <i>a</i> <u>b</u> <ruby>c<rt>d</rt></ruby> <lang en>e</lang>"
        " <c.x.y>f</c> <00:00:01.500>g\n"
    )

    assert parse_vtt(vtt).utterances == [Utterance("Name", 1, "Hi a b cd e f g")]


def test_entities_decoded_after_tag_strip():
    tags_first = "00:00:01.000 --> 00:00:02.000\n<b>a</b> &lt;ok&gt; &amp; b\n"
    assert parse_vtt(tags_first).utterances == [Utterance("Unknown", 1, "a <ok> & b")]

    in_speaker = (
        "00:00:01.000 --> 00:00:02.000\n"
        "<v Ann &amp; Bo>a &lt;b&gt;c&lt;/b&gt; &#39;q&#39; R&D 1 < 2 > 0\n"
    )
    assert parse_vtt(in_speaker).utterances == [
        Utterance("Ann & Bo", 1, "a <b>c</b> 'q' R&D 1 < 2 > 0")
    ]


def test_cue_order_kept_and_equal_starts():
    assert parse_vtt(ORDERED).utterances == [
        Utterance("A", 10, "later"),
        Utterance("B", 2, "earlier"),
        Utterance("C", 2, "same start"),
    ]


def test_line_endings_crlf_and_cr():
    expected = parse_vtt(ORDERED)

    assert parse_vtt(ORDERED.replace("\n", "\r\n")) == expected
    assert parse_vtt(ORDERED.replace("\n", "\r")) == expected
    assert len(expected.utterances) == 3


def test_unicode_separators_do_not_end_cue():
    vtt = (
        "WEBVTT\n\n"
        "00:00:01.000 --> 00:00:02.000\n<v A>first\u2028\u2028second\n"
        "\u2029\nthird\n"
    )

    assert parse_vtt(vtt).utterances == [Utterance("A", 1, "first second third")]


def test_adjacent_cues_stay_separate():
    vtt = (
        "WEBVTT\n\n"
        "00:00:01.000 --> 00:00:02.000\n<v A>one\n\n"
        "00:00:02.000 --> 00:00:03.000\n<v A>two\n"
    )

    assert parse_vtt(vtt).utterances == [Utterance("A", 1, "one"), Utterance("A", 2, "two")]


def test_empty_and_header_only_input():
    for text in ("", "WEBVTT\n", "WEBVTT - Title\n\nNOTE only a note\n", "\n\n  \n"):
        assert parse_vtt(text) == Transcript(None, [])

    single = "WEBVTT\n\n00:00:01.000 --> 00:00:02.000\n<v A>only\n"
    assert parse_vtt(single) == Transcript(None, [Utterance("A", 1, "only")])


def test_malformed_cue_skipped():
    vtt = (
        "WEBVTT\n\n"
        "1:00:00.000 --> 1:00:01.000\n<v A>one-digit hour\n\n"
        "00:00:01 --> 00:00:02\n<v B>no fraction\n\n"
        "00:00:01,000 --> 00:00:02,000\n<v C>comma\n\n"
        "00:00:01.000 00:00:02.000\n<v D>no arrow\n\n"
        "00:00:01.000 -->\n<v E>no end\n\n"
        "0:01.000 --> 0:02.000\n<v F>one-digit minute\n\n"
        "00:00:09.000 --> 00:00:10.000\n<v G>valid\n"
    )

    assert parse_vtt(vtt).utterances == [Utterance("G", 9, "valid")]


# The inputs are crafted to catch a voice-tag regex that backtracks. "v_spaces" ends in "x"
# because parse_vtt strips each line, so trailing spaces alone would vanish.
@pytest.mark.parametrize(
    "payload",
    [
        "<v" + "." * 20000,
        "<v" + " " * 30000 + "x",
        "<v." + "a" * 20000 + " " * 20000 + "x",
        "<v " * 10000,
        "<a " * 20000,
        "<" * 20000,
        "&" * 20000,
        "-->" * 10000,
    ],
    ids=[
        "v_dots",
        "v_spaces",
        "v_class_spaces",
        "v_repeated",
        "a_repeated",
        "lt_repeated",
        "amp_repeated",
        "arrow_repeated",
    ],
)
def test_adversarial_lines_are_fast(payload):
    vtt = "WEBVTT\n\n00:00:01.000 --> 00:00:02.000\n" + payload + "\n"

    started = time.perf_counter()
    utterances = parse_vtt(vtt).utterances
    elapsed = time.perf_counter() - started

    assert [(u.speaker, u.start_seconds) for u in utterances] == [("Unknown", 1)]
    assert elapsed < 1.0


def test_long_timing_lines_are_fast():
    cases = [
        (
            "00:00:01.000" + " " * 20000 + "--> 00:00:02.000" + "\nhello\n",
            [Utterance("Unknown", 1, "hello")],
        ),
        ("00:00:01.000" + " " * 20000 + "\nhello\n", []),
        ("0" * 20000 + "\nhello\n", []),
    ]
    for vtt, expected in cases:
        started = time.perf_counter()
        utterances = parse_vtt(vtt).utterances
        elapsed = time.perf_counter() - started

        assert utterances == expected
        assert elapsed < 1.0


def test_bom_is_stripped(tmp_path):
    # No WEBVTT header on purpose: with a header first, the BOM would sit in the skipped header
    # block and the test would pass even without utf-8-sig.
    path = tmp_path / "bom.vtt"
    path.write_text("00:00:01.000 --> 00:00:02.000\n<v Anna>Hi.\n", encoding="utf-8-sig")

    assert read_vtt(path) == Transcript(None, [Utterance("Anna", 1, "Hi.")])


def test_invalid_utf8_raises(tmp_path):
    path = tmp_path / "bad.vtt"
    path.write_bytes(b"WEBVTT\n\n00:00:01.000 --> 00:00:02.000\n<v Anna>\xff\n")

    with pytest.raises(UnicodeDecodeError):
        read_vtt(path)
