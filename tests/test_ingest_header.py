"""Tests for SRC-008: header, title and date of the text readers.

The requirement text lives in openspec/changes/add-providers-and-readers/specs/sources/spec.md
(SRC-008). Which header lines are "a date or duration" is closed by ticket #76 comment 78
(numbers and units only, English only). Plan 35-02 decision 35-D11 records the locked
outcomes: A1, the ISO 8601 `T` and `Z` inside one date-time token are separators, so
`2026-11-10T14:00:00Z` is never the title; A2, `and` is not in the list, so `1 hr and 30` may
be the title.
"""

import codecs
import datetime
import time

import pytest

from mnv import ingest


def _read(*lines, **kwargs):
    return ingest.parse_transcript_bytes("\n".join(lines).encode("utf-8"), **kwargs)


# Comment 78 examples, the SRC-008 labels with and without colon (A3), and the locked A1
# ISO 8601 date-time tokens.
DATE_OR_DURATION_LINES = [
    "45-min",
    "1,5 h",
    "10-Nov-2026",
    "about 45 minutes",
    "an hour",
    "1h30",
    "1 hr 30",
    "42 min.",
    "1.5 hrs.",
    "2026-11-10 14:00",
    "Duration: 42 min",
    "Approx. 42 min",
    "approx 42 min",
    "1 h, 30",
    "Date: 2026-11-10",
    "Time: 10:00",
    "Duration 42 min",
    "2026-11-10T14:00:00Z",
    "2026-11-10T14:00+02:00",
    "2026-11-10T14:00:00.123456789-0330",
    "a 2026-11-10T14:00Z",
    "#",
    "## ",
    "١٠-١١-٢٠٢٦",
]

TITLE_LINES = [
    "Meeting 2026-11-10",
    "Meeting at 10:00",
    "noon",
    "1 hr and 30",
    "Нарада 2026-11-10",
    "2026-11-10t14:00:00z",
    "2026-11-10T14:00:00Zulu",
]


@pytest.mark.parametrize("candidate", DATE_OR_DURATION_LINES)
def test_date_or_duration_line_is_never_the_title(candidate):
    """SRC-008, comment 78, locked A1 and A3: a date or duration header line is skipped."""
    transcript = _read(candidate, "Product sync", "Anna: hi", "Omar: ok", filename="m.txt")

    assert transcript.report.reader == "speaker-lines"
    assert transcript.header == (candidate.strip(" \t"), "Product sync")
    assert transcript.title == "Product sync"


@pytest.mark.parametrize("candidate", TITLE_LINES)
def test_line_with_a_real_word_may_be_the_title(candidate):
    """SRC-008, comment 78, locked A2: a line with a word outside the list is the title."""
    transcript = _read(candidate, "Product sync", "Anna: hi", "Omar: ok", filename="m.txt")

    assert transcript.report.reader == "speaker-lines"
    assert transcript.title == candidate


def test_src008_header_block():
    """SRC-008 scenario: title, date, three header lines, first utterance is a speaker line."""
    transcript = _read(
        "Product sync",
        "2026-11-10",
        "Duration: 42 min",
        "Anna: Welcome.",
        "Omar: Thanks.",
        "Lena: Let us start.",
        filename="product.txt",
    )

    assert transcript.title == "Product sync"
    assert transcript.date == datetime.date(2026, 11, 10)
    assert transcript.header == ("Product sync", "2026-11-10", "Duration: 42 min")
    assert transcript.utterances[0] == ingest.Utterance("Anna", None, "Welcome.")


def test_hash_line_after_a_plain_header_line_is_the_title():
    """SRC-008: any # line in a speaker-lines header is the title, before plain lines."""
    transcript = _read("Plain intro", "# Real title", "Anna: hi", "Omar: ok", "Lena: bye")

    assert transcript.title == "Real title"
    assert transcript.header == ("Plain intro", "# Real title")


def test_hash_line_after_the_first_speaker_line_is_appended_text():
    """SRC-007, SRC-008, SRC-009: after the first speaker line, a # line is a stray line."""
    transcript = _read("Anna: hi", "# Later", "Omar: ok", meeting_id="m-1")

    assert transcript.title == "m-1"
    assert transcript.header == ()
    assert transcript.utterances[0].text == "hi # Later"
    assert transcript.report.appended_lines == (2,)


def test_empty_hash_lines_are_not_a_title():
    """SRC-008 empty edge: "#" and "##" carry no title text; the meeting id is used."""
    transcript = _read("#", "##", "Anna: hi", "Omar: ok", meeting_id="meeting-76")

    assert transcript.title == "meeting-76"


def test_invalid_iso_date_is_skipped_for_the_next_valid_one():
    """SRC-008: 2026-02-30 is not a date, so the next valid ISO date in the header is used."""
    transcript = _read(
        "Sync 2026-02-30 moved to 2026-11-12",
        "2026-11-13",
        "Anna: hi",
        "Omar: ok",
        filename="2026-11-03-weekly-sync.txt",
    )

    assert transcript.date == datetime.date(2026, 11, 12)


def test_date_from_the_file_name():
    """SRC-008 scenario: no header date, so the date comes from the file name start."""
    transcript = _read("Weekly sync", "Anna: hi", "Omar: ok", filename="2026-11-03-weekly-sync.txt")

    assert transcript.date == datetime.date(2026, 11, 3)


def test_file_name_date_wins_over_drive_time():
    """SRC-008 order: the file name date comes before the Drive created time."""
    drive = datetime.datetime(2026, 1, 1, 12, 0, tzinfo=datetime.UTC)

    transcript = _read("Anna: hi", filename="2026-11-03-weekly-sync.txt", drive_created_time=drive)

    assert transcript.date == datetime.date(2026, 11, 3)


def test_aware_drive_time_is_converted_to_utc():
    """SRC-008, 35-D10: 2026-11-09T23:30-05:00 is 2026-11-10 in UTC."""
    drive = datetime.datetime.fromisoformat("2026-11-09T23:30:00-05:00")

    transcript = _read("Anna: hi", filename="notes.txt", drive_created_time=drive)

    assert transcript.date == datetime.date(2026, 11, 10)


def test_naive_drive_time_is_taken_as_utc():
    """SRC-008, 35-D10: a naive Drive time is already UTC, so 23:30 stays on 2026-11-09."""
    drive = datetime.datetime(2026, 11, 9, 23, 30)

    transcript = _read("Anna: hi", filename="notes.txt", drive_created_time=drive)

    assert transcript.date == datetime.date(2026, 11, 9)


def test_no_date_anywhere_gives_none():
    """SRC-008 empty edge: no header date, no file-name date and no Drive time give None."""
    assert _read("Weekly sync", "Anna: hi", "Omar: ok", filename="notes.txt").date is None


def test_arabic_indic_digits_are_not_an_iso_date():
    """SRC-008 encoding edge: only ASCII digits form an ISO date."""
    transcript = _read("٢٠٢٦-١١-١٠", "Anna: hi", "Omar: ok", filename="notes.txt")

    assert transcript.date is None
    assert transcript.title == "notes"


def test_title_falls_back_to_the_meeting_id():
    """SRC-008, 35-D10: the meeting_id argument, else the SRC-004 id of the file name."""
    assert _read("Anna: hi", meeting_id="x").title == "x"
    assert _read("Anna: hi", filename="notes/Weekly Sync.txt").title == "weekly-sync"
    assert _read("Anna: hi", meeting_id="x", filename="Weekly Sync.txt").title == "x"


def test_no_meeting_id_and_no_file_name_gives_no_title():
    """SRC-008 empty edge: without meeting_id and filename the title is None."""
    assert _read("Anna: hi", "Omar: ok").title is None


@pytest.mark.parametrize(
    "name, meeting_id",
    [
        ("Weekly Sync.txt", "weekly-sync"),
        ("notes/Weekly Sync.txt", "weekly-sync"),
        ("2026-11-03-weekly-sync.txt", "2026-11-03-weekly-sync"),
        ("  Q4 -- plan__v2!.vtt", "q4----plan-v2"),
        ("Нарада.txt", "нарада"),
        ("!!!.txt", "meeting"),
        ("", "meeting"),
    ],
)
def test_meeting_id_from_name(name, meeting_id):
    """SRC-004 id rule: stem, lower-case, other character runs become "-", trimmed."""
    assert ingest.meeting_id_from_name(name) == meeting_id


def test_bom_never_becomes_part_of_the_title_or_header():
    """SRC-008 encoding edge: a UTF-8 or UTF-16 BOM gives the same title and header."""
    text = "Product sync\n2026-11-10\nAnna: hi\nOmar: ok\n"
    plain = ingest.parse_transcript_bytes(text.encode("utf-8"), filename="p.txt")

    for raw in (
        codecs.BOM_UTF8 + text.encode("utf-8"),
        codecs.BOM_UTF16_LE + text.encode("utf-16-le"),
    ):
        transcript = ingest.parse_transcript_bytes(raw, filename="p.txt")
        assert transcript.title == plain.title == "Product sync"
        assert transcript.header == plain.header == ("Product sync", "2026-11-10")


@pytest.mark.parametrize(
    "line",
    [
        "1h" * 50000 + "x",
        "2026-11-10T14:00:00" * 5000 + "x",
        "about " * 20000 + "noon",
        "[" * 100000,
        "a " * 50000 + ":",
        "(" + "1:" * 50000,
        "Anna" + " x" * 50000 + ": y",
        "[" + "a" * 100000 + "] text",
        "[00:00:01]" * 10000 + " Anna: x",
    ],
    ids=lambda line: repr(line[:12]),
)
def test_long_adversarial_lines_parse_in_linear_time(line):
    """T-35-04 ReDoS guard: SRC-006 and comment-78 scans finish under 1 s on 100k lines."""
    raw = f"{line}\nAnna: hi\nOmar: ok".encode()

    started = time.perf_counter()
    transcript = ingest.parse_transcript_bytes(raw, filename="long.txt", limits=ingest.Limits(max_line_chars=len(raw)))
    elapsed = time.perf_counter() - started

    assert elapsed < 1.0
    assert transcript.report.reader == "speaker-lines"
