"""Tests for SRC-005 to SRC-009 and ING-001: the speaker-lines and paragraphs text readers.

The requirement text lives in openspec/changes/add-providers-and-readers/specs/sources/spec.md
(SRC-005 to SRC-009) and openspec/changes/add-providers-and-readers/specs/ingest/spec.md
(ING-001). The fixtures in tests/fixtures/formats/ are synthetic, and each *.expected.json
oracle was written by hand from its fixture, never computed with ingest code.
"""

import codecs
import dataclasses
import json
from pathlib import Path

import pytest

from mnv import ingest

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "formats"
DATA_DIR = Path(__file__).resolve().parent.parent / "data"
WEEKLY_SYNC = DATA_DIR / "2026-11-03-weekly-sync.txt"


def _read(*lines, **kwargs):
    kwargs.setdefault("filename", "sample.txt")
    return ingest.parse_transcript_bytes("\n".join(lines).encode("utf-8"), **kwargs)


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


def test_turns_fixture_matches_its_hand_written_oracle():
    """SRC-005, SRC-006, SRC-007, SRC-008, SRC-009: turns.txt read from bytes matches its oracle."""
    expected = json.loads((FIXTURES / "turns.expected.json").read_text(encoding="utf-8"))
    raw = (FIXTURES / "turns.txt").read_bytes()

    transcript = ingest.parse_transcript_bytes(raw, filename="turns.txt")

    report = transcript.report
    assert report.reader == expected["reader"]
    assert report.utterance_count == expected["utterance_count"] == len(transcript.utterances)
    assert transcript.utterances[0].speaker == expected["first_speaker"]
    assert transcript.utterances[0].start_seconds == expected["first_start_seconds"]
    assert [u.speaker for u in transcript.utterances] == expected["speakers"]
    assert [u.start_seconds for u in transcript.utterances] == expected["starts"]
    assert transcript.title == expected["title"]
    assert transcript.date.isoformat() == expected["date"]
    assert transcript.header == tuple(expected["header"])
    assert report.appended_lines == tuple(expected["appended_lines"])
    assert report.missing_speaker == expected["missing_speaker"]
    assert report.missing_time == expected["missing_time"]
    assert _words(transcript) == expected["words"]
    assert ingest.format_parse_report(report) == _expected_summary(expected)


def test_weekly_sync_is_read_through_the_byte_entry_point():
    """ING-001 scenario 1: first speaker Anna, start 5, and the # title line."""
    transcript = ingest.parse_transcript_bytes(WEEKLY_SYNC.read_bytes(), filename=WEEKLY_SYNC.name)

    assert transcript.utterances[0].speaker == "Anna"
    assert transcript.utterances[0].start_seconds == 5
    assert transcript.title == "Weekly sync — 2026-11-03"
    assert transcript.report.reader == "speaker-lines"
    assert transcript.report.utterance_count == 13
    assert transcript.report.appended_lines == ()


def test_stray_line_ends_the_previous_utterance_and_is_reported():
    """ING-001 scenario 2, SRC-007, SRC-009: a stray line is appended and its number reported."""
    raw = b"[00:00:01] Anna: Hi.\nand one more thing\n[00:00:02] Omar: Bye.\n"

    transcript = ingest.parse_transcript_bytes(raw, filename="stray.txt")

    assert transcript.utterances == [
        ingest.Utterance("Anna", 1, "Hi. and one more thing"),
        ingest.Utterance("Omar", 2, "Bye."),
    ]
    assert transcript.report.appended_lines == (2,)


def test_file_of_only_blank_lines_is_an_error():
    """SRC-009 scenario: a .txt with only blank lines fails and gives no transcript."""
    with pytest.raises(ingest.EmptyTranscriptError, match="transcript contains no utterances"):
        ingest.parse_transcript_bytes(b"\n\n   \n\t\n", filename="blank.txt")
    assert issubclass(ingest.EmptyTranscriptError, ValueError)


def test_src006_label_styles():
    """SRC-006 scenario: three label styles are speakers; "Action items:" is text."""
    transcript = _read(
        "[SPEAKER_00]: hello",
        "[Anna 0:05] hi",
        "(01:02) Marco: ok",
        "Action items: Omar fixes the alert",
    )

    assert [(u.speaker, u.start_seconds) for u in transcript.utterances] == [
        ("SPEAKER_00", None),
        ("Anna", 5),
        ("Marco", 62),
    ]
    assert transcript.utterances[2].text == "ok Action items: Omar fixes the alert"
    assert transcript.report.appended_lines == (4,)


RESERVED_WORDS = [
    "note",
    "notes",
    "agenda",
    "summary",
    "action items",
    "duration",
    "date",
    "time",
    "title",
    "attendees",
    "participants",
]


def _alternating_case(word):
    return "".join(c.upper() if i % 2 else c.lower() for i, c in enumerate(word))


@pytest.mark.parametrize("case", [str.lower, str.upper, _alternating_case])
@pytest.mark.parametrize("word", RESERVED_WORDS)
@pytest.mark.parametrize("template", ["{word}: text", "Weekly {word}: text"])
def test_reserved_word_is_refused_as_name_and_as_last_word(template, word, case):
    """SRC-006 reserved words: refused alone and as the last word, in any case (casefold)."""
    label_line = template.format(word=case(word))

    transcript = _read("Anna: hi", label_line)

    assert transcript.utterances == [ingest.Utterance("Anna", None, f"hi {label_line}")]
    assert transcript.report.appended_lines == (2,)


@pytest.mark.parametrize(
    "line, speaker, text",
    [
        ("Keynote: words", "Keynote", "words"),
        ("Sedate: words", "Sedate", "words"),
        ("Overtime: words", "Overtime", "words"),
        ("Meeting notes taker: words", "Meeting notes taker", "words"),
        ("Speaker 1: words", "Speaker 1", "words"),
        ("Олена Коваль: привіт", "Олена Коваль", "привіт"),
        ("Rene\u0301 Dupont: words", "Rene\u0301 Dupont", "words"),
        ("Mary-Jane O’Neil Jr.: words", "Mary-Jane O’Neil Jr.", "words"),
        ("Ann Bo Cy Di: words", "Ann Bo Cy Di", "words"),
        ("A" * 40 + ": words", "A" * 40, "words"),
        ("[Anna]: words", "Anna", "words"),
        ("[00:00:07]Anna: words", "Anna", "words"),
        ("[00:01:02]   Marco  :   words  ", "Marco", "words"),
    ],
)
def test_valid_speaker_names(line, speaker, text):
    """SRC-006 name rule (35-D05): reserved words are whole words; digits and marks allowed."""
    transcript = _read("Zed: first", line)

    assert [u.speaker for u in transcript.utterances] == ["Zed", speaker]
    assert transcript.utterances[1].text == text
    assert transcript.report.appended_lines == ()


@pytest.mark.parametrize(
    "line",
    [
        "12: words",
        "One Two Three Four Five: words",
        "A" * 41 + ": words",
        "[Sam]:hello",
        "Anna:",
        "Anna: ",
        ": text",
        "at 10:30: done",
        "Meet at 12:30 tomorrow",
        "see https://example.test/a: b",
    ],
)
def test_lines_that_are_not_speaker_lines_stay_text(line):
    """SRC-006, SRC-007: a refused label is text, appended to the previous utterance."""
    transcript = _read("Zed: first", line)

    assert [u.speaker for u in transcript.utterances] == ["Zed"]
    assert transcript.utterances[0].text.split() == ["first", *line.split()]
    assert transcript.report.appended_lines == (2,)


def test_inline_clock_is_never_a_speaker_and_never_cuts_text():
    """SRC-006, SRC-007: "12:30" inside text keeps every word and the right line count."""
    transcript = _read("Sam: See you soon", "Meet at 12:30 tomorrow", "Jo: Thanks")

    assert transcript.utterances == [
        ingest.Utterance("Sam", None, "See you soon Meet at 12:30 tomorrow"),
        ingest.Utterance("Jo", None, "Thanks"),
    ]
    assert transcript.report.appended_lines == (2,)
    assert transcript.report.utterance_count == 2


def test_clock_at_the_start_of_a_continuation_line_is_appended():
    """SRC-006, SRC-007: "12:30 tomorrow" after "Sam: Meet at" is appended text."""
    transcript = _read("Sam: Meet at", "12:30 tomorrow")

    assert transcript.utterances == [ingest.Utterance("Sam", None, "Meet at 12:30 tomorrow")]
    assert transcript.report.appended_lines == (2,)


def _encodings(text):
    return {
        "utf-8": text.encode("utf-8"),
        "utf-8-bom": codecs.BOM_UTF8 + text.encode("utf-8"),
        "utf-16-le-bom": codecs.BOM_UTF16_LE + text.encode("utf-16-le"),
        "utf-16-be-bom": codecs.BOM_UTF16_BE + text.encode("utf-16-be"),
        "crlf": text.replace("\n", "\r\n").encode("utf-8"),
        "cr": text.replace("\n", "\r").encode("utf-8"),
        "utf-16-bom-crlf": codecs.BOM_UTF16_LE + text.replace("\n", "\r\n").encode("utf-16-le"),
    }


@pytest.mark.parametrize("path", [WEEKLY_SYNC, FIXTURES / "turns.txt"], ids=["weekly", "turns"])
def test_every_encoding_gives_an_equal_transcript(path):
    """SRC-005, SRC-007, ING-001 encodings: UTF-8, BOMs, UTF-16 LE/BE, CRLF and CR read equal."""
    text = path.read_bytes().decode("utf-8")
    assert "\r" not in text
    plain = ingest.parse_transcript_bytes(text.encode("utf-8"), filename=path.name)

    for name, raw in _encodings(text).items():
        assert ingest.parse_transcript_bytes(raw, filename=path.name) == plain, name
    assert plain.report.reader == "speaker-lines"


def test_unicode_separators_inside_a_line_do_not_split_it():
    """SRC-007: U+2028, U+0085 and form feed stay inside the line and keep line numbers."""
    first = "one\u2028two\u0085three\x0cfour"

    transcript = _read(f"Anna: {first}", "stray", "Omar: ok")

    assert transcript.utterances[0] == ingest.Utterance("Anna", None, f"{first} stray")
    assert transcript.report.appended_lines == (2,)
    assert transcript.report.utterance_count == 2


def test_invalid_utf8_without_bom_is_an_error():
    """SRC-005, SRC-007: bytes that are not UTF-8 and have no BOM raise ValueError."""
    with pytest.raises(ValueError):
        ingest.parse_transcript_bytes(b"Anna: caf\xe9 ok\n", filename="latin1.txt")


def test_line_of_only_spaces_and_tabs_is_blank():
    """SRC-007: a line of spaces and tabs is never appended and never numbered as stray."""
    transcript = _read("Anna: hi", " \t  \t", "Omar: ok")

    assert [u.text for u in transcript.utterances] == ["hi", "ok"]
    assert transcript.report.appended_lines == ()


def test_ukrainian_fixture_keeps_all_300_words():
    """SRC-007 scenario: 300 unpunctuated Ukrainian words, read as paragraphs, all kept."""
    expected = json.loads((FIXTURES / "ukrainian.expected.json").read_text(encoding="utf-8"))
    raw = (FIXTURES / "ukrainian.txt").read_bytes()
    file_words = raw.decode("utf-8").split()

    transcript = ingest.parse_transcript_bytes(raw, filename="ukrainian.txt")

    report = transcript.report
    assert len(file_words) == 300
    assert expected["words"] == file_words
    assert _words(transcript) == file_words
    assert report.reader == expected["reader"] == "paragraphs"
    assert report.utterance_count == expected["utterance_count"] == len(transcript.utterances)
    assert transcript.utterances[0].speaker is expected["first_speaker"] is None
    assert transcript.utterances[0].start_seconds is expected["first_start_seconds"] is None
    assert all(u.speaker is None and u.start_seconds is None for u in transcript.utterances)
    assert transcript.title == expected["title"]
    assert transcript.date is expected["date"] is None
    assert transcript.header == tuple(expected["header"])
    assert report.appended_lines == tuple(expected["appended_lines"])
    assert report.missing_speaker == expected["missing_speaker"]
    assert report.missing_time == expected["missing_time"]
    assert report.timed_share == 0.0


def test_exactly_half_speaker_lines_selects_speaker_lines():
    """SRC-005 threshold (35-D12): 2 of 4 non-blank lines selects speaker-lines."""
    transcript = _read("# Notes", "plain text", "Anna: hi", "Omar: ok")

    assert transcript.report.reader == "speaker-lines"
    assert transcript.header == ("# Notes", "plain text")


def test_one_speaker_line_fewer_selects_paragraphs():
    """SRC-005 threshold (35-D12): 1 of 4 non-blank lines selects paragraphs."""
    transcript = _read("# Notes", "plain text", "Anna: hi", "more text")

    assert transcript.report.reader == "paragraphs"
    assert transcript.title == "Notes"
    assert transcript.utterances == [ingest.Utterance(None, None, "plain text Anna: hi more text")]


def test_explicit_reader_wins_over_detection():
    """SRC-005: an explicit format is honoured (ticket comment 4 point 1)."""
    raw = (FIXTURES / "turns.txt").read_bytes()

    transcript = ingest.parse_transcript_bytes(raw, filename="turns.txt", format="paragraphs")

    assert transcript.report.reader == "paragraphs"
    assert transcript.header == ()
    assert transcript.title == "turns"
    assert len(transcript.utterances) == 1
    assert transcript.utterances[0].speaker is None
    assert transcript.utterances[0].text.split() == raw.decode("utf-8").split()


def test_unknown_reader_name_is_refused():
    """SRC-005: an unknown reader name raises ValueError naming the valid readers.

    35-D02 (plan 35-07): READERS now starts with docx, the first reader in the SRC-005 order.
    """
    assert ingest.READERS == ("docx", "whisper", "webvtt", "srt", "speaker-lines", "paragraphs")
    with pytest.raises(ValueError, match="speaker-lines, paragraphs"):
        ingest.parse_transcript_bytes(b"Anna: hi", filename="a.txt", format="nope")


def test_paragraphs_take_only_a_first_hash_line_as_title():
    """SRC-008, 35-D19: in paragraphs only a first # line is header; later # lines are text."""
    transcript = _read(
        "",
        "# Planning notes",
        "first block line",
        "second line",
        "",
        "# not a title",
        "more",
        format="paragraphs",
    )

    assert transcript.title == "Planning notes"
    assert transcript.header == ("# Planning notes",)
    assert transcript.utterances == [
        ingest.Utterance(None, None, "first block line second line"),
        ingest.Utterance(None, None, "# not a title more"),
    ]
    assert transcript.report.appended_lines == ()


@pytest.mark.parametrize("reader", ["speaker-lines", "paragraphs"])
def test_character_references_stay_as_typed(reader):
    """SRC-007 no lost text (35-D18): text readers never decode &amp;, &lt; or &copy."""
    text = "Tom &amp; Jerry &lt;b&gt; https://example.test/?a=1&copy=2"

    transcript = _read(f"Anna: {text}", format=reader)

    expected = text if reader == "speaker-lines" else f"Anna: {text}"
    assert transcript.utterances[0].text == expected


def test_reading_twice_is_equal_and_results_are_frozen():
    """SRC-006 idempotency: equal results; Utterance, ParseReport and Transcript are frozen."""
    raw = (FIXTURES / "turns.txt").read_bytes()
    first = ingest.parse_transcript_bytes(raw, filename="turns.txt")
    second = ingest.parse_transcript_bytes(raw, filename="turns.txt")

    assert first == second
    with pytest.raises(dataclasses.FrozenInstanceError):
        first.utterances[0].speaker = "X"
    with pytest.raises(dataclasses.FrozenInstanceError):
        first.report.reader = "X"
    with pytest.raises(dataclasses.FrozenInstanceError):
        first.title = "X"


def test_same_speaker_on_consecutive_lines_stays_two_utterances():
    """ING-001 adjacency: the under-2-second merge is for captions only, not TXT lines."""
    transcript = _read("[00:00:01] Anna: One.", "[00:00:02] Anna: Two.")

    assert transcript.utterances == [
        ingest.Utterance("Anna", 1, "One."),
        ingest.Utterance("Anna", 2, "Two."),
    ]


def test_backwards_times_keep_file_order():
    """ING-001 ordering: utterances keep file order even when times go backwards."""
    transcript = _read("[00:01:02] Anna: Later.", "[00:00:05] Omar: Earlier.")

    assert [u.start_seconds for u in transcript.utterances] == [62, 5]


@pytest.mark.parametrize(
    "text",
    [" \n", "　\n", " \n \n　\n", " Anna: 　\n"],
    ids=["nbsp", "ideographic-space", "mixed", "speaker-with-blank-text"],
)
def test_file_of_only_unicode_whitespace_is_an_error(text):
    """WR-03, SRC-009: NBSP and other Unicode whitespace are blank, so no meeting is empty."""
    with pytest.raises(ingest.EmptyTranscriptError):
        ingest.parse_transcript_bytes(text.encode("utf-8"), filename="blank.txt")


def test_line_of_only_unicode_whitespace_is_blank():
    """WR-03, SRC-007: a line of NBSP or U+3000 is never appended and never numbered as stray."""
    transcript = _read("Anna: hi", " ", "Omar: ok", "　  ", "Anna: bye")

    assert [u.text for u in transcript.utterances] == ["hi", "ok", "bye"]
    assert transcript.report.appended_lines == ()


@pytest.mark.parametrize(
    "line",
    [
        "\xa0Anna: again",
        "\u3000Anna: again",
        "[\xa0Anna\xa0]: again",
        "Anna\u3000\xa0: again",
        "(00:05) \xa0Anna: again",
        "Anna\xa0Smith: again",
    ],
    ids=[
        "leading-nbsp",
        "leading-ideographic-space",
        "nbsp-in-brackets",
        "trailing-mixed",
        "after-time-mark",
        "nbsp-inside",
    ],
)
def test_unicode_whitespace_in_a_speaker_name_is_not_a_new_speaker(line):
    """IN-02 (review iteration 2), SRC-006: NBSP or U+3000 in a name is a plain space.

    Runs of spaces and tabs inside a name stay as typed; test_web_meeting pins "Ann  Lee".
    """
    speaker = "Anna Smith" if "Smith" in line else "Anna"
    transcript = _read(f"{speaker}: hi", line)

    assert [u.speaker for u in transcript.utterances] == [speaker, speaker]
    assert [u.text for u in transcript.utterances] == ["hi", "again"]
    assert transcript.report.appended_lines == ()


@pytest.mark.parametrize(
    "raw",
    [
        codecs.BOM_UTF32_LE + "Anna: hi\n".encode("utf-32-le"),
        codecs.BOM_UTF32_BE + "Anna: hi\n".encode("utf-32-be"),
    ],
    ids=["utf-32-le", "utf-32-be"],
)
def test_utf32_with_bom_is_an_error_not_utf16_text(raw):
    """IN-01, SRC-007: a UTF-32 BOM is not a UTF-16 BOM; such bytes are not strict UTF-8."""
    with pytest.raises(UnicodeDecodeError):
        ingest.parse_transcript_bytes(raw, filename="utf32.txt")
