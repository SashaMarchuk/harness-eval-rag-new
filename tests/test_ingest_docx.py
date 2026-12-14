"""Tests for the DOCX reader of parse_transcript_bytes (SRC-005, SRC-007, SRC-008, SRC-009).

The requirement text lives in openspec/changes/add-providers-and-readers/specs/sources/spec.md.
SRC-005: ".docx gives DOCX (paragraphs read as text lines)", chosen first and by the name.
SRC-007: every word of the text after the header is kept, in order.
SRC-008: in the DOCX reader the lines before the first speaker line are the header.
35-D13: a DOCX with no speaker line is read with the paragraphs rule and keeps reader docx.
"""

import datetime
import io
import json
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

from mnv import ingest
from mnv.ingest import EmptyTranscriptError, ParseReport, Utterance

FORMATS = Path(__file__).resolve().parent / "fixtures" / "formats"
FIXTURE = FORMATS / "document.docx"
ORACLE = json.loads((FORMATS / "document.expected.json").read_text(encoding="utf-8"))

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
NOT_DOCX = "cannot read the file as DOCX"


def _docx(*paragraphs: str) -> bytes:
    """A minimal DOCX package with one w:p per paragraph; an empty string is an empty paragraph."""
    body = "".join(
        f"<w:p><w:r><w:t>{text}</w:t></w:r></w:p>" if text else "<w:p/>" for text in paragraphs
    )
    members = {
        "[Content_Types].xml": (
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" '
            'ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/word/document.xml" ContentType="application/'
            'vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
            "</Types>"
        ),
        "_rels/.rels": (
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/'
            '2006/relationships/officeDocument" Target="word/document.xml"/>'
            "</Relationships>"
        ),
        "word/document.xml": f'<w:document xmlns:w="{W_NS}"><w:body>{body}</w:body></w:document>',
    }
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, text in members.items():
            archive.writestr(name, text.encode("utf-8"))
    return buffer.getvalue()


def _words(transcript: ingest.Transcript) -> list[str]:
    return [word for utterance in transcript.utterances for word in utterance.text.split()]


def test_docx_fixture_matches_its_oracle_through_read_transcript():
    """SRC-005, SRC-007, SRC-008: the fixture gives every value of its hand-written oracle."""
    transcript = ingest.read_transcript(FIXTURE)

    assert transcript.report.reader == ORACLE["reader"]
    assert len(transcript.utterances) == ORACLE["utterance_count"]
    assert transcript.utterances[0].speaker == ORACLE["first_speaker"]
    assert transcript.utterances[0].start_seconds == ORACLE["first_start_seconds"]
    assert transcript.title == ORACLE["title"]
    assert transcript.date == datetime.date.fromisoformat(ORACLE["date"])
    assert list(transcript.header) == ORACLE["header"]
    assert list(transcript.report.appended_lines) == ORACLE["appended_lines"]
    assert transcript.report.missing_speaker == ORACLE["missing_speaker"]
    assert transcript.report.missing_time == ORACLE["missing_time"]
    assert _words(transcript) == ORACLE["words"]
    # Hand-written from the fixture lines: Anna at [0:05] with lines 5 and 7 appended; Omar
    # has no time mark.
    assert transcript.utterances == [
        Utterance("Anna", 5, "Починаємо зустріч. Check the notes. Keep this reminder."),
        Utterance("Omar", None, "I will send the draft."),
    ]
    assert transcript.report == ParseReport("docx", 2, (5, 7), 0, 1, 0.5)


def test_docx_fixture_bytes_give_the_same_result_as_the_path():
    """SRC-005: parse_transcript_bytes with the file name equals read_transcript."""
    raw = FIXTURE.read_bytes()

    assert ingest.parse_transcript_bytes(raw, filename="document.docx") == ingest.read_transcript(
        FIXTURE
    )


def test_title_does_not_depend_on_the_meeting_id():
    """SRC-008: the first header line that is not a date or duration is the title."""
    transcript = ingest.read_transcript(FIXTURE, meeting_id="another-id")

    assert transcript.title == "Planning sync"


def test_docx_suffix_is_compared_without_case():
    """SRC-005, 35-D13: a .DOCX name is a DOCX file too."""
    raw = FIXTURE.read_bytes()

    transcript = ingest.parse_transcript_bytes(raw, filename="DOCUMENT.DOCX")

    assert transcript.report.reader == "docx"
    assert transcript.utterances[0].speaker == "Anna"


def test_explicit_docx_format_reads_docx_bytes_without_a_name():
    """SRC-005: format="docx" chooses the DOCX reader when there is no file name."""
    transcript = ingest.parse_transcript_bytes(FIXTURE.read_bytes(), format="docx")

    assert transcript.report.reader == "docx"
    assert len(transcript.utterances) == 2


def test_docx_without_speaker_lines_uses_the_paragraphs_rule():
    """35-D13: no speaker line, so paragraph blocks split at empty paragraphs; reader docx."""
    raw = _docx("First block line", "still the first block", "", "Second block")

    transcript = ingest.parse_transcript_bytes(raw, filename="notes.docx")

    assert transcript.report.reader == "docx"
    assert transcript.utterances == [
        Utterance(None, None, "First block line still the first block"),
        Utterance(None, None, "Second block"),
    ]
    assert transcript.header == ()
    assert transcript.title == "notes"
    assert transcript.report == ParseReport("docx", 2, (), 2, 2, 0.0)


def test_docx_with_only_empty_paragraphs_is_an_error():
    """SRC-009: a DOCX with no text has zero utterances, which is an error."""
    with pytest.raises(EmptyTranscriptError):
        ingest.parse_transcript_bytes(_docx("", "", ""), filename="empty.docx")


@pytest.mark.parametrize(
    "raw",
    [b"", b"Anna: hello\nOmar: hi\n"],
    ids=["empty-bytes", "text-bytes"],
)
def test_docx_name_with_bytes_that_are_not_docx_is_refused(raw):
    """SRC-005: a .docx name wins over the content; bytes that are not DOCX are an error."""
    with pytest.raises(ValueError, match=f"^{NOT_DOCX}$"):
        ingest.parse_transcript_bytes(raw, filename="x.docx")


def test_docx_with_a_damaged_zip_header_is_refused(eof_docx):
    """CR-01 (37-REVIEW): zipfile's EOFError reaches the caller as the same ValueError."""
    with pytest.raises(ValueError, match=f"^{NOT_DOCX}$"):
        ingest.parse_transcript_bytes(eof_docx, filename="bad.docx")


def test_readers_hold_the_six_ids_in_the_src005_order():
    """SRC-005, 35-D02: the final reader ids, in choice order."""
    assert ingest.READERS == ("docx", "whisper", "webvtt", "srt", "speaker-lines", "paragraphs")


def test_importing_ingest_does_not_load_python_docx():
    """T-35-16: python-docx is imported only when a DOCX file is read."""
    result = subprocess.run(
        [sys.executable, "-c", "import sys, mnv.ingest; print('docx' in sys.modules)"],
        capture_output=True,
        text=True,
        check=True,
    )

    assert result.stdout.strip() == "False"
