"""Tests for ING-002: reading WebVTT transcripts.

The requirement text lives in openspec/specs/ingest/spec.md and, for the readers behind
parse_vtt and read_vtt (35-D09), in
openspec/changes/add-providers-and-readers/specs/sources/spec.md (SRC-005 to SRC-009) and
openspec/changes/add-providers-and-readers/specs/ingest/spec.md (ING-001, ING-002).
"""

import datetime
import time
from pathlib import Path

import pytest

from mnv import search
from mnv.ingest import (
    EmptyTranscriptError,
    ParseReport,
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
    """SRC-008 'Format syntax is not a header': no header, so the title is the meeting id.

    SRC-008 also takes the date from the start of the file name, and SRC-005 reads the cue end
    times.
    """
    path = DATA_DIR / "2026-11-17-incident-retro.vtt"

    transcript = read_vtt(path)

    assert transcript.title == "2026-11-17-incident-retro"
    assert transcript.header == ()
    assert transcript.date == datetime.date(2026, 11, 17)
    assert transcript.utterances[0].speaker == "Priya"
    assert transcript.utterances[0].start_seconds == 4
    assert transcript.utterances == [
        Utterance(
            "Priya",
            4,
            "This is the retro for the outage on November 15th. The API was down for 47 minutes.",
            12.5,
        ),
        Utterance(
            "Omar",
            13,
            "The database ran out of connections. A new batch job opened a connection per row.",
            24.0,
        ),
        Utterance("Priya", 24, "Why did the alert fire so late?", 33.0),
        Utterance(
            "Omar",
            33,
            "The alert watched CPU, not the connection pool."
            " We add a pool usage alert at 80 percent.",
            45.0,
        ),
        Utterance(
            "Anna",
            46,
            "Customers on the status page saw nothing for 20 minutes."
            " We update the status page within 5 minutes next time.",
            58.0,
        ),
        Utterance(
            "Priya",
            58,
            "Action items: Omar fixes the batch job to reuse a pool, adds the alert."
            " Anna owns the status page runbook.",
            70.0,
        ),
    ]
    assert read_vtt(str(path)) == transcript


def test_several_speakers_and_text():
    """SRC-005: the cue end times are read too."""
    vtt = (
        "WEBVTT\n\n"
        "00:00:01.000 --> 00:00:03.000\n<v Anna>Good morning.\n\n"
        "00:00:03.500 --> 00:00:06.000\n<v Marco>Morning, Anna.</v>\n\n"
        "00:00:06.000 --> 00:00:09.000\n<v Lena>Let us start.\n"
    )

    assert parse_vtt(vtt).utterances == [
        Utterance("Anna", 1, "Good morning.", 3.0),
        Utterance("Marco", 3, "Morning, Anna.", 6.0),
        Utterance("Lena", 6, "Let us start.", 9.0),
    ]


def test_cue_without_voice_tag_is_unknown():
    """ING-002: an untagged cue keeps speaker None; only display code shows "Unknown".

    SRC-006: in WebVTT a valid "Name:" prefix gives the speaker when there is no voice tag.
    """
    assert search.UNKNOWN_SPEAKER == "Unknown"
    untagged = parse_vtt("WEBVTT\n\n00:00:05.000 --> 00:00:06.000\nNo voice here\n")
    assert untagged.utterances == [Utterance(None, 5, "No voice here", 6.0)]

    # No carry-over from the previous cue; the "Name:" prefix names the speaker.
    mixed = parse_vtt(
        "WEBVTT\n\n"
        "00:00:01.000 --> 00:00:02.000\n<v Priya>Hi.\n\n"
        "00:00:03.000 --> 00:00:04.000\nOmar: I think so.\n"
    )
    assert mixed.utterances == [
        Utterance("Priya", 1, "Hi.", 2.0),
        Utterance("Omar", 3, "I think so.", 4.0),
    ]


def test_voice_tag_speaker_and_text():
    """SRC-005: the cue end time is read too."""
    closed = parse_vtt("WEBVTT\n\n00:00:01.000 --> 00:00:02.000\n<v Name>text</v>\n")
    unclosed = parse_vtt("WEBVTT\n\n00:00:01.000 --> 00:00:02.000\n<v Name>text\n")

    assert closed.utterances == [Utterance("Name", 1, "text", 2.0)]
    assert unclosed.utterances == [Utterance("Name", 1, "text", 2.0)]


def test_same_shape_as_txt(tmp_path):
    """SRC-005, SRC-008, SRC-009: same speakers, starts, text and title; reader and ends differ."""
    vtt = (
        "WEBVTT\n\n"
        "00:00:04.000 --> 00:00:05.000\n<v Priya>Hi.\n\n"
        "00:01:02.500 --> 00:01:03.000\n<v Omar>Note: colon.\n"
    )
    txt = "[00:00:04] Priya: Hi.\n[00:01:02] Omar: Note: colon.\n"
    expected = [(None, "Priya", 4, "Hi."), (None, "Omar", 62, "Note: colon.")]

    # SRC-009: the report names a different reader, and SRC-005 gives WebVTT cues an end time,
    # so the two transcripts are compared on title, speaker, start and text.
    def shape(transcript):
        return [(transcript.title, u.speaker, u.start_seconds, u.text) for u in transcript.utterances]

    assert shape(parse_vtt(vtt)) == shape(parse_txt(txt)) == expected
    vtt_utterances = [Utterance("Priya", 4, "Hi.", 5.0), Utterance("Omar", 62, "Note: colon.", 63.0)]
    txt_utterances = [Utterance("Priya", 4, "Hi."), Utterance("Omar", 62, "Note: colon.")]
    vtt_report = ParseReport("webvtt", 2, (), 0, 0, 1.0)
    txt_report = ParseReport("speaker-lines", 2, (), 0, 0, 1.0)
    assert parse_vtt(vtt) == Transcript(None, vtt_utterances, (), None, vtt_report)
    assert parse_txt(txt) == Transcript(None, txt_utterances, (), None, txt_report)

    (tmp_path / "meeting.vtt").write_text(vtt, encoding="utf-8")
    (tmp_path / "meeting.txt").write_text(txt, encoding="utf-8")
    from_vtt, from_txt = read_vtt(tmp_path / "meeting.vtt"), read_txt(tmp_path / "meeting.txt")
    assert shape(from_vtt) == shape(from_txt)
    # SRC-008: with no header, both titles are the meeting id from the file name.
    assert from_vtt == Transcript("meeting", vtt_utterances, (), None, vtt_report)
    assert from_txt == Transcript("meeting", txt_utterances, (), None, txt_report)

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
    """ING-002: the untagged cue has speaker None; SRC-005: cue end times are read."""
    assert parse_vtt(SAMPLE).utterances == [
        Utterance("Ann & Bo", 62, "Hi there, y z <ok> second line", 64.0),
        Utterance(None, 5, "No voice here", 6.0),
    ]


def test_header_is_optional():
    """SRC-005: the cue end time is read too."""
    vtt = "00:00:01.000 --> 00:00:02.000\n<v Anna>Hi.\n"

    assert parse_vtt(vtt).utterances == [Utterance("Anna", 1, "Hi.", 2.0)]


def test_header_identifier_and_meta_blocks():
    """SRC-009: a file of only NOTE/STYLE/REGION blocks has zero utterances, which is an error.

    ING-002: untagged cues have speaker None. SRC-005: cue end times are read.
    """
    header_text = (
        "WEBVTT - Demo\nKind: captions\nLanguage: en\n\n00:00:01.000 --> 00:00:02.000\nhi\n"
    )
    assert parse_vtt(header_text).utterances == [Utterance(None, 1, "hi", 2.0)]

    note = (
        "NOTE\n00:00:01.000 --> 00:00:02.000\n<v X>hidden\n\n"
        "00:00:03.000 --> 00:00:04.000\n<v Y>shown\n"
    )
    assert parse_vtt(note).utterances == [Utterance("Y", 3, "shown", 4.0)]

    style_region = (
        "STYLE\n00:00:01.000 --> 00:00:02.000\nx\n\nREGION\n00:00:03.000 --> 00:00:04.000\ny\n"
    )
    with pytest.raises(EmptyTranscriptError):
        parse_vtt(style_region)

    with pytest.raises(EmptyTranscriptError):
        parse_vtt("NOTE\tc\n00:00:01.000 --> 00:00:02.000\nx\n")

    identifiers = (
        "cue-1\n00:00:01.000 --> 00:00:02.000\n<v X>hello\n\n"
        "3f2a-uuid\n00:00:03.000 --> 00:00:04.000\nworld\n"
    )
    assert parse_vtt(identifiers).utterances == [
        Utterance("X", 1, "hello", 2.0),
        Utterance(None, 3, "world", 4.0),
    ]

    # An identifier that only starts with NOTE is not a NOTE block.
    notebook = "NOTEBOOK\n00:00:01.000 --> 00:00:02.000\n<v X>id is NOTEBOOK\n"
    assert parse_vtt(notebook).utterances == [Utterance("X", 1, "id is NOTEBOOK", 2.0)]


def test_whitespace_only_line_separates_cues():
    """SRC-005: the cue end times are read too."""
    # The separator is built here, not typed, so editors cannot strip it.
    for separator in (" " * 3, "\t"):
        vtt = (
            "WEBVTT\n\n"
            "00:00:01.000 --> 00:00:02.000\n<v A>one\n"
            f"{separator}\n"
            "00:00:03.000 --> 00:00:04.000\n<v B>two"
        )

        assert parse_vtt(vtt).utterances == [
            Utterance("A", 1, "one", 2.0),
            Utterance("B", 3, "two", 4.0),
        ]


def test_cue_identifiers_can_start_with_style_or_region():
    """SRC-005: the cue end times are read too."""
    vtt = (
        "WEBVTT\n\n"
        "STYLE review\n00:00:01.000 --> 00:00:02.000\n<v A>one\n\n"
        "REGION\tnotes\n00:00:03.000 --> 00:00:04.000\n<v B>two\n"
    )

    assert parse_vtt(vtt).utterances == [
        Utterance("A", 1, "one", 2.0),
        Utterance("B", 3, "two", 4.0),
    ]


def test_several_voices_in_one_cue_give_one_utterance():
    """SRC-005: the cue end time is read too."""
    vtt = "00:00:01.000 --> 00:00:02.000\n<v A>hi <v B>there\n"

    assert parse_vtt(vtt).utterances == [Utterance("A", 1, "hi there", 2.0)]


def test_multiline_text_and_settings():
    """ING-002: the untagged cue has speaker None; SRC-005: cue end times are read."""
    settings = (
        "00:00:01.000 --> 00:00:02.000 align:start position:10%\n"
        "  <v A>first line  \nsecond   line\n"
    )
    assert parse_vtt(settings).utterances == [Utterance("A", 1, "first line second line", 2.0)]

    tabs = "00:00:01.000\t-->\t00:00:02.000\nhi\n"
    assert parse_vtt(tabs).utterances == [Utterance(None, 1, "hi", 2.0)]


def test_empty_cue_skipped_and_nameless_voice():
    """ING-002: a nameless voice gives speaker None; SRC-005: cue end times are read."""
    empty = (
        "WEBVTT\n\n"
        "00:00:01.000 --> 00:00:02.000\n\n"
        "00:00:03.000 --> 00:00:04.000\n<v Zed></v>\n\n"
        "00:00:05.000 --> 00:00:06.000\n<b> </b>\n\n"
        "00:00:07.000 --> 00:00:08.000\n<v Ok>kept\n"
    )
    assert parse_vtt(empty).utterances == [Utterance("Ok", 7, "kept", 8.0)]

    nameless = (
        "00:00:01.000 --> 00:00:02.000\n<v>nospace\n\n"
        "00:00:03.000 --> 00:00:04.000\n<v >x\n\n"
        "00:00:05.000 --> 00:00:06.000\n<v   Lena   Ko  >y\n"
    )
    assert parse_vtt(nameless).utterances == [
        Utterance(None, 1, "nospace", 2.0),
        Utterance(None, 3, "x", 4.0),
        Utterance("Lena Ko", 5, "y", 6.0),
    ]


def test_timestamp_not_range_checked():
    utterances = parse_vtt("00:99:99.000 --> 01:00:00.000\nx\n").utterances

    assert [u.start_seconds for u in utterances] == [6039]


def test_classes_and_inline_tags():
    """SRC-005: the cue end time is read too."""
    vtt = (
        "00:00:01.000 --> 00:00:02.000\n"
        "<v.a.b Name>Hi <i>a</i> <u>b</u> <ruby>c<rt>d</rt></ruby> <lang en>e</lang>"
        " <c.x.y>f</c> <00:00:01.500>g\n"
    )

    assert parse_vtt(vtt).utterances == [Utterance("Name", 1, "Hi a b cd e f g", 2.0)]


def test_entities_decoded_after_tag_strip():
    """ING-002: the untagged cue has speaker None; SRC-005: cue end times are read."""
    tags_first = "00:00:01.000 --> 00:00:02.000\n<b>a</b> &lt;ok&gt; &amp; b\n"
    assert parse_vtt(tags_first).utterances == [Utterance(None, 1, "a <ok> & b", 2.0)]

    in_speaker = (
        "00:00:01.000 --> 00:00:02.000\n"
        "<v Ann &amp; Bo>a &lt;b&gt;c&lt;/b&gt; &#39;q&#39; R&D 1 < 2 > 0\n"
    )
    assert parse_vtt(in_speaker).utterances == [
        Utterance("Ann & Bo", 1, "a <b>c</b> 'q' R&D 1 < 2 > 0", 2.0)
    ]


def test_cue_order_kept_and_equal_starts():
    """SRC-005: the cue end times are read too."""
    assert parse_vtt(ORDERED).utterances == [
        Utterance("A", 10, "later", 11.0),
        Utterance("B", 2, "earlier", 3.0),
        Utterance("C", 2, "same start", 4.0),
    ]


def test_line_endings_crlf_and_cr():
    expected = parse_vtt(ORDERED)

    assert parse_vtt(ORDERED.replace("\n", "\r\n")) == expected
    assert parse_vtt(ORDERED.replace("\n", "\r")) == expected
    assert len(expected.utterances) == 3


def test_unicode_separators_do_not_end_cue():
    """SRC-005: the cue end time is read too."""
    vtt = (
        "WEBVTT\n\n"
        "00:00:01.000 --> 00:00:02.000\n<v A>first\u2028\u2028second\n"
        "\u2029\nthird\n"
    )

    assert parse_vtt(vtt).utterances == [Utterance("A", 1, "first second third", 2.0)]


def test_adjacent_cues_stay_separate():
    """SRC-007: same-speaker cues under 2 seconds apart merge; a gap of exactly 2 s does not."""
    vtt = (
        "WEBVTT\n\n"
        "00:00:01.000 --> 00:00:02.000\n<v A>one\n\n"
        "00:00:02.000 --> 00:00:03.000\n<v A>two\n"
    )

    assert parse_vtt(vtt).utterances == [Utterance("A", 1, "one two", 3.0)]

    two_seconds = (
        "WEBVTT\n\n"
        "00:00:01.000 --> 00:00:02.000\n<v A>one\n\n"
        "00:00:04.000 --> 00:00:05.000\n<v A>two\n"
    )

    assert parse_vtt(two_seconds).utterances == [
        Utterance("A", 1, "one", 2.0),
        Utterance("A", 4, "two", 5.0),
    ]


def test_empty_and_header_only_input():
    """SRC-009: zero utterances is an error, not an empty transcript.

    SRC-008: a WebVTT file has no header, and a string read without a file name has no
    meeting id, so the title is None (35-D10). SRC-009: the transcript carries its report.
    """
    for text in ("", "WEBVTT\n", "WEBVTT - Title\n\nNOTE only a note\n", "\n\n  \n"):
        with pytest.raises(EmptyTranscriptError):
            parse_vtt(text)

    single = "WEBVTT\n\n00:00:01.000 --> 00:00:02.000\n<v A>only\n"
    assert parse_vtt(single) == Transcript(
        None,
        [Utterance("A", 1, "only", 2.0)],
        (),
        None,
        ParseReport("webvtt", 1, (), 0, 0, 1.0),
    )


def test_malformed_cue_skipped():
    """SRC-007: the text of a malformed cue is kept and its lines are reported as appended.

    35-D15: a line holding --> that is not a valid timing line is dropped as syntax; the
    voice tags are removed with the other caption tags. The text before the first valid cue
    becomes one speakerless, untimed utterance (lines 3-4, then 7, 10, 12, 13, 16 and 19).
    """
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

    transcript = parse_vtt(vtt)

    assert transcript.utterances == [
        Utterance(
            None,
            None,
            "one-digit hour no fraction comma 00:00:01.000 00:00:02.000 no arrow no end"
            " one-digit minute",
        ),
        Utterance("G", 9, "valid", 10.0),
    ]
    assert transcript.report.appended_lines == (7, 10, 12, 13, 16, 19)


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
    """ING-002: none of these payloads has a voice tag, so the speaker is None."""
    vtt = "WEBVTT\n\n00:00:01.000 --> 00:00:02.000\n" + payload + "\n"

    started = time.perf_counter()
    utterances = parse_vtt(vtt).utterances
    elapsed = time.perf_counter() - started

    assert [(u.speaker, u.start_seconds) for u in utterances] == [(None, 1)]
    assert elapsed < 1.0


def test_long_timing_lines_are_fast():
    """ING-002: speaker None. SRC-007: a block that is not a cue is kept as untimed text."""
    cases = [
        (
            "00:00:01.000" + " " * 20000 + "--> 00:00:02.000" + "\nhello\n",
            [Utterance(None, 1, "hello", 2.0)],
        ),
        (
            "00:00:01.000" + " " * 20000 + "\nhello\n",
            [Utterance(None, None, "00:00:01.000 hello")],
        ),
        ("0" * 20000 + "\nhello\n", [Utterance(None, None, "0" * 20000 + " hello")]),
    ]
    for vtt, expected in cases:
        started = time.perf_counter()
        utterances = parse_vtt(vtt).utterances
        elapsed = time.perf_counter() - started

        assert utterances == expected
        assert elapsed < 1.0


def test_bom_is_stripped(tmp_path):
    """SRC-005: read_vtt chooses the reader by content (35-D09); SRC-007: the BOM is removed.

    Without a WEBVTT first line the file is not WebVTT. It has no speaker line, so it is read
    as one paragraph; a BOM left in place would show as U+FEFF at the start of the text.
    """
    path = tmp_path / "bom.vtt"
    path.write_text("00:00:01.000 --> 00:00:02.000\n<v Anna>Hi.\n", encoding="utf-8-sig")

    assert read_vtt(path) == Transcript(
        "bom",
        [Utterance(None, None, "00:00:01.000 --> 00:00:02.000 <v Anna>Hi.")],
        (),
        None,
        ParseReport("paragraphs", 1, (), 1, 1, 0.0),
    )

    # With a WEBVTT first line the BOM must be removed, or the signature would not match.
    headed = tmp_path / "headed.vtt"
    headed.write_text(
        "WEBVTT\n\n00:00:01.000 --> 00:00:02.000\n<v Anna>Hi.\n", encoding="utf-8-sig"
    )

    assert read_vtt(headed).report.reader == "webvtt"
    assert read_vtt(headed).utterances == [Utterance("Anna", 1, "Hi.", 2.0)]


def test_invalid_utf8_raises(tmp_path):
    path = tmp_path / "bad.vtt"
    path.write_bytes(b"WEBVTT\n\n00:00:01.000 --> 00:00:02.000\n<v Anna>\xff\n")

    with pytest.raises(UnicodeDecodeError):
        read_vtt(path)
