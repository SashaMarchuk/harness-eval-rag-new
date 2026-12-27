"""Markdown transcripts (SRC-010)."""

from datetime import date, datetime

import pytest

from mnv.ingest import parse_transcript_bytes, read_transcript


@pytest.mark.parametrize("block", [
    "- Approved launch\n- Set budget",
    "1. Approved launch\n2. Set budget",
    "> Approved launch\n> Set budget",
])
def test_thematic_break_preserves_list_or_quote(block):
    raw = f"# Notes\n{block}\n---\n\nFollow up next week\n".encode()
    meeting = parse_transcript_bytes(raw, filename="notes.md")
    assert meeting.title == "Notes"
    assert [(u.source_line, u.text) for u in meeting.utterances] == [
        (2, block.replace("\n", " ")),
        (6, "Follow up next week"),
    ]


def test_dash_heading_in_separate_block():
    raw = b"Ana: hello\n\nProject: planning\n---\nBen: hi\n"
    meeting = parse_transcript_bytes(raw, filename="notes.md")
    assert [(u.speaker, u.text, u.source_line) for u in meeting.utterances] == [
        ("Ana", "hello", 1),
        ("Ben", "hi", 5),
    ]


def test_scalar_author_without_title_or_date():
    raw = b"---\nauthor: Alice\n---\nFirst paragraph.\n\nSecond paragraph.\n"
    meeting = parse_transcript_bytes(raw, filename="notes.md")
    assert (meeting.title, meeting.date) == ("notes", None)
    assert [(u.speaker, u.text, u.source_line) for u in meeting.utterances] == [
        (None, "First paragraph.", 4),
        (None, "Second paragraph.", 6),
    ]


def test_front_matter_and_speakers(tmp_path):
    path = tmp_path / "notes.md"
    path.write_text(
        "---\ntitle: Weekly sync\ndate: 2026-11-03\n---\n# Notes\nAna: hello\nBen: hi\n"
    )
    meeting = read_transcript(path)
    assert (meeting.title, meeting.date) == ("Weekly sync", date(2026, 11, 3))
    assert meeting.report.reader == "speaker-lines"
    assert [(u.speaker, u.text, u.source_line) for u in meeting.utterances] == [
        ("Ana", "hello", 6),
        ("Ben", "hi", 7),
    ]


def test_no_front_matter(tmp_path):
    path = tmp_path / "Weekly notes.md"
    path.write_text("First paragraph.\n\nSecond paragraph.\n")
    meeting = read_transcript(path)
    assert (meeting.title, meeting.date) == ("weekly-notes", None)
    assert meeting.report.reader == "paragraphs"
    assert [(u.speaker, u.text) for u in meeting.utterances] == [
        (None, "First paragraph."),
        (None, "Second paragraph."),
    ]


@pytest.mark.parametrize(
    ("metadata", "name", "title", "day"),
    [
        ("title: Sync", "2026-11-03-notes.md", "Sync", date(2026, 11, 3)),
        ("title: Sync", "notes.md", "Sync", date(2026, 10, 1)),
        ('date: "2026-11-03"', "notes.md", "Planning", date(2026, 11, 3)),
    ],
)
def test_independent_fallbacks(tmp_path, metadata, name, title, day):
    path = tmp_path / name
    path.write_text(f"---\n{metadata}\n---\n# Planning\nFirst point\n")
    meeting = read_transcript(path, drive_created_time=datetime(2026, 10, 1))
    assert (meeting.title, meeting.date) == (title, day)
    assert [u.text for u in meeting.utterances] == ["First point"]


@pytest.mark.parametrize("underline", ["===", "---"])
def test_multiline_heading_preserves_paragraph_lines(tmp_path, underline):
    path = tmp_path / "notes.md"
    path.write_text(f"Weekly\nplanning\n{underline}\nFirst point\n\nSecond point\n")
    meeting = read_transcript(path)
    assert meeting.title == "Weekly planning"
    assert [(u.text, u.source_line) for u in meeting.utterances] == [
        ("First point", 4),
        ("Second point", 6),
    ]


def test_multiline_heading_between_speakers(tmp_path):
    path = tmp_path / "notes.md"
    path.write_text("Ana: hello\n\nNext\nsteps\n===\nBen: hi\n")
    meeting = read_transcript(path)
    assert [(u.text, u.source_line) for u in meeting.utterances] == [("hello", 1), ("hi", 6)]


def test_structured_metadata_without_title_or_date(tmp_path):
    path = tmp_path / "notes.md"
    path.write_text("---\ntags: [work]\n---\nFirst point\n")
    meeting = read_transcript(path)
    assert (meeting.title, meeting.date) == ("notes", None)
    assert [(u.speaker, u.text) for u in meeting.utterances] == [(None, "First point")]


def test_paragraph_between_thematic_breaks(tmp_path):
    path = tmp_path / "notes.md"
    path.write_text("---\n\nFirst point\n\n---\n\nSecond point\n")
    meeting = read_transcript(path)
    assert [u.text for u in meeting.utterances] == ["First point", "Second point"]


@pytest.mark.parametrize("metadata", ["author: Alice", "tags: [work]"])
def test_blank_before_metadata(metadata):
    raw = f"---\n\n{metadata}\n---\nFirst point\n".encode()
    meeting = parse_transcript_bytes(raw, filename="notes.md")
    assert [(u.speaker, u.text, u.source_line) for u in meeting.utterances] == [
        (None, "First point", 5)
    ]


def test_colon_in_setext_heading(tmp_path):
    path = tmp_path / "notes.md"
    path.write_text("Project: planning\n===\nAna: hello\n\nProject: review\n===\nBen: hi\n")
    meeting = read_transcript(path)
    assert meeting.title == "Project: planning"
    assert [(u.speaker, u.text) for u in meeting.utterances] == [("Ana", "hello"), ("Ben", "hi")]


def test_leading_separator_before_speaker(tmp_path):
    path = tmp_path / "notes.md"
    path.write_text("---\nAna: hello\n---\nBen: hi\n")
    meeting = read_transcript(path)
    assert [(u.speaker, u.text, u.source_line) for u in meeting.utterances] == [
        ("Ana", "hello", 2),
        ("Ben", "hi", 4),
    ]


def test_sparse_speaker_and_headings_keep_line_numbers(tmp_path):
    path = tmp_path / "notes.md"
    path.write_text("# Planning\nContext\nAna: hello\n## Next\nmore\ntext\n")
    meeting = read_transcript(path)
    assert meeting.title == "Planning"
    assert meeting.header == ("# Planning", "Context")
    assert meeting.report.reader == "speaker-lines"
    assert meeting.report.appended_lines == (5, 6)
    assert [u.text for u in meeting.utterances] == ["hello more text"]
    assert read_transcript(path, format="paragraphs").report.reader == "paragraphs"


@pytest.mark.parametrize("reply", ["hello", "yes", "42"])
def test_thematic_breaks_preserve_speakers(tmp_path, reply):
    path = tmp_path / "notes.md"
    path.write_text(f"---\n\nAna: {reply}\n\n---\n\nBen: hi\n")
    meeting = read_transcript(path)
    assert [(u.speaker, u.text, u.source_line) for u in meeting.utterances] == [
        ("Ana", reply, 3),
        ("Ben", "hi", 7),
    ]


def test_colon_in_speech_between_thematic_breaks():
    raw = b"---\n\nAna: status: ok\n\n---\n\nBen: hi\n"
    meeting = parse_transcript_bytes(raw, filename="notes.md")
    assert [(u.speaker, u.text, u.source_line) for u in meeting.utterances] == [
        ("Ana", "status: ok", 3),
        ("Ben", "hi", 7),
    ]


@pytest.mark.parametrize("reply", ["hello", "status: ok"])
def test_heading_before_speech_between_thematic_breaks(reply):
    raw = f"---\n\n# Notes\n\nAna: {reply}\n\n---\n\nBen: hi\n".encode()
    meeting = parse_transcript_bytes(raw, filename="notes.md")
    assert meeting.title == "Notes"
    assert [(u.speaker, u.text, u.source_line) for u in meeting.utterances] == [
        ("Ana", reply, 5),
        ("Ben", "hi", 9),
    ]


def test_explicit_metadata_with_invalid_yaml():
    raw = b"---\n\nAna: status: ok\ntitle: Weekly\n---\nBen: hi\n"
    with pytest.raises(ValueError, match="^invalid Markdown front matter$"):
        parse_transcript_bytes(raw, filename="notes.md")


def test_leading_hashtag_is_paragraph_text(tmp_path):
    path = tmp_path / "notes.md"
    path.write_text("#topic\n\nFirst point\n")
    meeting = read_transcript(path)
    assert meeting.title == "notes"
    assert [u.text for u in meeting.utterances] == ["#topic", "First point"]


def test_paragraph_headings(tmp_path):
    path = tmp_path / "notes.md"
    path.write_text("Planning\n========\nFirst point\n## Next\nSecond point\n")
    meeting = read_transcript(path)
    assert meeting.title == "Planning"
    assert [u.text for u in meeting.utterances] == ["First point", "Second point"]


@pytest.mark.parametrize(
    "metadata", ["[a, b]", "title: 42", "date: invalid", "title: !!python/name:builtins.str"]
)
def test_invalid_front_matter(tmp_path, metadata):
    path = tmp_path / "notes.md"
    path.write_text(f"---\n{metadata}\n---\nAna: hello\n")
    with pytest.raises(ValueError, match="^invalid Markdown front matter$"):
        read_transcript(path)


def test_fenced_decisions_before_literal_separator():
    raw = b"# Notes\n\n```text\nApproved launch\nSet budget\n---\n```\n\nFollow up next week\n"
    meeting = parse_transcript_bytes(raw, filename="notes.md")
    assert [(u.source_line, u.text) for u in meeting.utterances] == [
        (4, "Approved launch Set budget ---"),
        (9, "Follow up next week"),
    ]


@pytest.mark.parametrize("fence", ["```", "~~~"])
def test_literal_headings_with_front_matter(fence):
    raw = (
        "---\ntitle: Weekly\ndate: 2026-11-03\n---\n"
        "# Outside\nSection\n===\n"
        f"{fence}\n# Inside\nDecision\n---\n{fence}\n"
        "## Outside again\nFollow up\n"
    ).encode()
    meeting = parse_transcript_bytes(raw, filename="notes.md")
    assert (meeting.title, meeting.date) == ("Weekly", date(2026, 11, 3))
    assert [(u.source_line, u.text) for u in meeting.utterances] == [
        (9, "# Inside Decision ---"),
        (14, "Follow up"),
    ]


def test_indented_code_preserves_heading_markers():
    raw = b"# Notes\n\n    # Inside\n    Decision\n    ===\n\nNext step\n"
    meeting = parse_transcript_bytes(raw, filename="notes.md")
    assert [(u.source_line, u.text) for u in meeting.utterances] == [
        (3, "# Inside Decision ==="),
        (7, "Next step"),
    ]


@pytest.mark.parametrize("ending", ["\n```\n", ""])
def test_unicode_separator_inside_fence_stays_on_one_physical_line(ending):
    raw = f"# Notes\n\n```text\nAlpha\u2028Beta{ending}".encode()
    meeting = parse_transcript_bytes(raw, filename="notes.md")
    assert [(u.source_line, u.text) for u in meeting.utterances] == [(4, "Alpha\u2028Beta")]


def test_unclosed_fence_keeps_last_line_without_newline():
    raw = b"# Notes\n\n```text\nApproved launch\nSet budget"
    meeting = parse_transcript_bytes(raw, filename="notes.md")
    assert [(u.source_line, u.text) for u in meeting.utterances] == [
        (4, "Approved launch Set budget")
    ]


def test_speech_after_heading_and_literal_code():
    raw = b"# Notes\nAna: hello\n```\n# Inside\n---\n```\n## Next\nBen: hi\n"
    meeting = parse_transcript_bytes(raw, filename="notes.md")
    assert [(u.speaker, u.text, u.source_line) for u in meeting.utterances] == [
        ("Ana", "hello # Inside ---", 2),
        ("Ben", "hi", 8),
    ]
    assert meeting.report.appended_lines == (4, 5)


@pytest.mark.parametrize("label", ["Ben", "[Ben]"])
def test_bracketed_speakers(label):
    raw = f"# Notes\n[Ana]: hello\n{label}: hi".encode()
    meeting = parse_transcript_bytes(raw, filename="notes.md")
    assert [(u.speaker, u.text, u.source_line) for u in meeting.utterances] == [
        ("Ana", "hello", 2),
        ("Ben", "hi", 3),
    ]


@pytest.mark.parametrize("blank", ["", "\n"])
def test_speaker_rule_after_heading_keeps_later_setext_heading_out(blank):
    raw = f"---\n\n# Notes\n\nAna: hello\n{blank}---\nBen: hi\n\nNext\n---\n".encode()
    meeting = parse_transcript_bytes(raw, filename="notes.md")
    assert meeting.title == "Notes"
    assert [(u.speaker, u.text, u.source_line) for u in meeting.utterances] == [
        ("Ana", "hello", 5),
        ("Ben", "hi", 7 + len(blank)),
    ]


@pytest.mark.parametrize("fence", ["```", "~~~"])
def test_leading_rule_before_fenced_separator(fence):
    raw = f"---\n\n{fence}\nApproved\n---\n{fence}\nDone".encode()
    meeting = parse_transcript_bytes(raw, filename="notes.md")
    assert [(u.text, u.source_line) for u in meeting.utterances] == [
        ("Approved ---", 4),
        ("Done", 7),
    ]


def test_deep_quotes_never_return_partial_transcript():
    quote = " >" * 19 + "Important"
    meeting = parse_transcript_bytes(f"A\n\n{quote}".encode(), filename="notes.md")
    assert [(u.text, u.source_line) for u in meeting.utterances] == [
        ("A", 1),
        (quote.strip(), 3),
    ]
    with pytest.raises(ValueError, match="Markdown nesting too deep at line 3"):
        parse_transcript_bytes(f"A\n\n >{quote}".encode(), filename="notes.md")


def test_literal_heading_and_label_in_speaker_transcript():
    raw = b"```\n# Inside\n2026-11-03\n```\nAna: hello\n~~~\nStatus: pending\n~~~"
    meeting = parse_transcript_bytes(raw, filename="notes.md")
    assert (meeting.title, meeting.date) == ("notes", None)
    assert [(u.speaker, u.text, u.source_line) for u in meeting.utterances] == [
        (None, "# Inside 2026-11-03", 2),
        ("Ana", "hello Status: pending", 5)
    ]
    assert meeting.report.appended_lines == (7,)


def test_literal_label_alone_stays_in_paragraph():
    meeting = parse_transcript_bytes(b"    Status: pending", filename="notes.md")
    assert [(u.speaker, u.text) for u in meeting.utterances] == [(None, "Status: pending")]


@pytest.mark.parametrize("fence", ["```", "~~~"])
def test_fenced_metadata_after_speech_between_rules(fence):
    raw = f"---\n\nAna: hello\n{fence}\ntitle: private\n---\n{fence}\nBen: hi".encode()
    meeting = parse_transcript_bytes(raw, filename="notes.md")
    assert meeting.title == "notes"
    assert [(u.speaker, u.text, u.source_line) for u in meeting.utterances] == [
        ("Ana", "hello title: private ---", 3),
        ("Ben", "hi", 8),
    ]


def test_invalid_metadata_before_fence_still_fails():
    raw = b"---\ntitle: 42\n~~~\n---\n~~~\nAna: hello"
    with pytest.raises(ValueError, match="^invalid Markdown front matter$"):
        parse_transcript_bytes(raw, filename="notes.md")
