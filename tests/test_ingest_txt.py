"""Tests for ING-001: reading plain-text transcripts.

The requirement text lives in openspec/specs/ingest/spec.md and, for the readers behind
parse_txt, read_txt and read_txt_dir (35-D09), in
openspec/changes/add-providers-and-readers/specs/sources/spec.md (SRC-005 to SRC-009) and
openspec/changes/add-providers-and-readers/specs/ingest/spec.md (ING-001, ING-002).
"""

import time
from pathlib import Path

import pytest

from mnv.ingest import ParseReport, Transcript, Utterance, parse_txt, read_txt, read_txt_dir

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

# Built from explicit pieces so the trailing spaces on line 3 and the whitespace-only line 5
# survive editors.
SAMPLE = "\n".join(
    [
        "# Demo meeting — 2026-01-01",
        "",
        "[00:01:02] Marco: Note: the link is valid for 15 minutes." + "   ",
        "this line is junk",
        "   ",
        "[00:00:05] Anna: Hello.",
        "[bad] Nobody: skipped",
        "[0:01:02] Short: one-digit hour is skipped",
        "[00:00:09] no colon after the speaker",
        "[01:02:03] Lena: Over an hour in.",
    ]
)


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


def test_title_not_utterance():
    transcript = parse_txt(SAMPLE)

    assert transcript.title == "Demo meeting — 2026-01-01"
    for utterance in transcript.utterances:
        assert not utterance.speaker.startswith("#")
        assert "Demo meeting" not in utterance.text


def test_timestamp_and_speaker():
    """SRC-007: the junk line after Marco's line is appended to his text, not dropped."""
    utterances = parse_txt(SAMPLE).utterances

    assert utterances[0] == Utterance(
        "Marco", 62, "Note: the link is valid for 15 minutes. this line is junk"
    )
    assert utterances[-1].speaker == "Lena"
    assert utterances[-1].start_seconds == 3723


def test_non_matching_lines_skipped():
    """SRC-006, SRC-007, SRC-009: lines that are not speaker lines are appended and reported.

    SRC-006 accepts a one-digit hour, so "[0:01:02] Short:" is a speaker line. SAMPLE then has
    4 speaker lines among 8 non-blank lines, which meets the SRC-005 threshold.
    """
    transcript = parse_txt(SAMPLE)

    assert transcript.utterances == [
        Utterance("Marco", 62, "Note: the link is valid for 15 minutes. this line is junk"),
        Utterance("Anna", 5, "Hello. [bad] Nobody: skipped"),
        Utterance("Short", 62, "one-digit hour is skipped [00:00:09] no colon after the speaker"),
        Utterance("Lena", 3723, "Over an hour in."),
    ]
    assert transcript.report == ParseReport("speaker-lines", 4, (4, 7, 9), 0, 0, 1.0)


def test_file_order():
    """SRC-006: the one-digit-hour line is now a speaker line, so it keeps its place."""
    assert [u.start_seconds for u in parse_txt(SAMPLE).utterances] == [62, 5, 62, 3723]


def test_no_title():
    """SRC-008: every line before the first speaker line is header, so a later # line is the title.

    A string read without a file name has no meeting id, so with no header the title is None
    (35-D10).
    """
    first = parse_txt("[00:00:01] Anna: Hi.")
    assert first.title is None
    assert first.utterances == [Utterance("Anna", 1, "Hi.")]

    late = parse_txt("\n# Late title\n[00:00:01] Anna: Hi.")
    assert late.title == "Late title"
    assert late.header == ("# Late title",)
    assert late.utterances == [Utterance("Anna", 1, "Hi.")]


def test_later_hash_line_is_skipped():
    """SRC-005, SRC-007: a later # line is text, never dropped.

    With 1 speaker line among 3 non-blank lines the SRC-005 threshold fails, so the paragraphs
    reader keeps the first # line as title and both other lines as one block. With enough
    speaker lines, the later # line is appended to the previous utterance and reported.
    """
    transcript = parse_txt("# Title\n[00:00:01] Anna: Hi.\n# Not a title\n")

    assert transcript.title == "Title"
    assert transcript.report.reader == "paragraphs"
    assert transcript.utterances == [Utterance(None, None, "[00:00:01] Anna: Hi. # Not a title")]

    turns = parse_txt("# Title\n[00:00:01] Anna: Hi.\n# Not a title\n[00:00:02] Omar: Bye.\n")

    assert turns.title == "Title"
    assert turns.utterances == [
        Utterance("Anna", 1, "Hi. # Not a title"),
        Utterance("Omar", 2, "Bye."),
    ]
    assert turns.report.appended_lines == (3,)


def test_empty_speaker_or_text_skipped():
    """SRC-006, SRC-007: lines with an empty speaker or text are kept as text, not dropped."""
    text = "\n".join(
        [
            "[00:00:05] Anna:",
            "[00:00:05] Anna:" + " " * 4,
            "[00:00:05] : hello",
            "[00:00:05]    : hello",
        ]
    )

    # SRC-006: an empty name or empty text is not a speaker line. SRC-007: such lines are kept as
    # text. No line qualifies, so the paragraphs reader keeps the four lines as one block.
    assert parse_txt(text).utterances == [
        Utterance(
            None,
            None,
            "[00:00:05] Anna: [00:00:05] Anna: [00:00:05] : hello [00:00:05]    : hello",
        )
    ]


def test_timestamp_not_range_checked():
    assert parse_txt("[00:99:99] Anna: x").utterances[0].start_seconds == 6039


def test_spacing_after_timestamp_is_lenient():
    assert parse_txt("[00:01:02]Marco: x").utterances == [Utterance("Marco", 62, "x")]
    assert parse_txt("[00:01:02]   Marco  :   x  ").utterances == [Utterance("Marco", 62, "x")]


def test_long_line_without_colon_is_skipped():
    """SRC-007: the long line without a colon keeps its text, and reading it stays fast."""
    line = "[00:00:01] " + " " * 2000 + "x"

    started = time.perf_counter()
    utterances = parse_txt(line).utterances
    elapsed = time.perf_counter() - started

    assert utterances == [Utterance(None, None, "[00:00:01]" + " " * 2001 + "x")]
    assert elapsed < 1.0


def test_dir_reads_only_txt(tmp_path):
    """35-D09: the old file selection stays; SRC-008, SRC-009 add the header and report."""
    (tmp_path / "b.txt").write_text("# B\n[00:00:02] Bea: Two.\n", encoding="utf-8")
    (tmp_path / "a.txt").write_text("# A\n[00:00:01] Al: One.\n", encoding="utf-8")
    for name in ["c.vtt", "notes.md", "NOTES.TXT"]:
        (tmp_path / name).write_text("[00:00:03] Cy: Three.\n", encoding="utf-8")
    nested = tmp_path / "x.txt"
    nested.mkdir()
    (nested / "inner.txt").write_text("[00:00:03] Cy: Three.\n", encoding="utf-8")

    results = read_txt_dir(tmp_path)

    assert [path.name for path, _ in results] == ["a.txt", "b.txt"]
    assert all(isinstance(path, Path) for path, _ in results)
    # SRC-008, SRC-009: the transcript now carries its header and parse report.
    assert results[0][1] == Transcript(
        "A",
        [Utterance("Al", 1, "One.")],
        ("# A",),
        None,
        ParseReport("speaker-lines", 1, (), 0, 0, 1.0),
    )


def test_dir_ignores_non_txt_entries_without_checking_file_type(tmp_path, monkeypatch):
    """35-D09: the old file selection stays; SRC-008 gives the meeting-id title, SRC-009 a report."""
    transcript_path = tmp_path / "meeting.txt"
    transcript_path.write_text("[00:00:01] Anna: Hi.\n", encoding="utf-8")
    ignored_path = tmp_path / "ignored.vtt"
    ignored_path.touch()
    original_is_file = Path.is_file

    def is_file(path):
        if path == ignored_path:
            raise PermissionError(path)
        return original_is_file(path)

    monkeypatch.setattr(Path, "is_file", is_file)

    # SRC-008: with no header the title is the meeting id from the file name. SRC-009: report.
    expected = Transcript(
        "meeting",
        [Utterance("Anna", 1, "Hi.")],
        (),
        None,
        ParseReport("speaker-lines", 1, (), 0, 0, 1.0),
    )
    assert read_txt_dir(tmp_path) == [(transcript_path, expected)]


def test_bom_is_stripped(tmp_path):
    path = tmp_path / "bom.txt"
    path.write_text("# Title\n[00:00:01] Anna: Hi.\n", encoding="utf-8-sig")

    transcript = read_txt(path)

    assert transcript.title == "Title"
    assert transcript.utterances == [Utterance("Anna", 1, "Hi.")]


def test_invalid_utf8_raises(tmp_path):
    (tmp_path / "bad.txt").write_bytes(b"# Title\n[00:00:01] Anna: \xff\n")

    with pytest.raises(UnicodeDecodeError):
        read_txt(tmp_path / "bad.txt")
    with pytest.raises(UnicodeDecodeError):
        read_txt_dir(tmp_path)
