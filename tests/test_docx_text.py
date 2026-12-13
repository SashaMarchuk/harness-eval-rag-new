"""Tests for mnv.docx_text, the DOCX paragraph adapter (SRC-005, SRC-007).

The requirement text lives in openspec/changes/add-providers-and-readers/specs/sources/spec.md.
SRC-005: ".docx gives DOCX (paragraphs read as text lines)".
SRC-007: Ukrainian text in a DOCX paragraph comes back unchanged.
"""

import io
import json
import zipfile
from pathlib import Path

import docx
import pytest

from mnv.docx_text import docx_lines

NOT_DOCX = "cannot read the file as DOCX"

FORMATS = Path(__file__).resolve().parent / "fixtures" / "formats"
FIXTURE = FORMATS / "document.docx"
ORACLE = FORMATS / "document.expected.json"

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"

CONTENT_TYPES_XML = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
    '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
    '<Default Extension="rels" '
    'ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
    '<Default Extension="xml" ContentType="application/xml"/>'
    '<Override PartName="/word/document.xml" ContentType="application/'
    'vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
    "</Types>"
)

RELS_XML = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
    '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/'
    '2006/relationships/officeDocument" Target="word/document.xml"/>'
    "</Relationships>"
)


def _stored_zip(members: list[tuple[str, bytes]]) -> bytes:
    """Write stored members in the given order with fixed metadata (35-D21)."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_STORED) as archive:
        for name, data in members:
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_STORED
            info.create_system = 3
            info.external_attr = 0o644 << 16
            archive.writestr(info, data)
    return buffer.getvalue()


def _build_docx(document_xml: str) -> bytes:
    """Build a minimal DOCX package around the given word/document.xml text."""
    return _stored_zip(
        [
            ("[Content_Types].xml", CONTENT_TYPES_XML.encode("utf-8")),
            ("_rels/.rels", RELS_XML.encode("utf-8")),
            ("word/document.xml", document_xml.encode("utf-8")),
        ]
    )


# Synthetic content for tests/fixtures/formats/document.docx (35-D21). Line 4 holds a soft
# break, so the 7 paragraphs give 8 physical lines.
DOCUMENT_XML = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
    f'<w:document xmlns:w="{W_NS}"><w:body>\n'
    "<w:p><w:r><w:t>Planning sync</w:t></w:r></w:p>\n"
    "<w:p><w:r><w:t>2026-11-10</w:t></w:r></w:p>\n"
    "<w:p><w:r><w:t>Duration: 42 min</w:t></w:r></w:p>\n"
    "<w:p><w:r><w:t>[0:05] Anna: Починаємо зустріч.</w:t><w:br/>"
    "<w:t>Check the notes.</w:t></w:r></w:p>\n"
    "<w:p/>\n"
    "<w:p><w:r><w:t>Keep this reminder.</w:t></w:r></w:p>\n"
    "<w:p><w:r><w:t>Omar: I will send the draft.</w:t></w:r></w:p>\n"
    "</w:body></w:document>\n"
)

FIXTURE_LINES = [
    "Planning sync",
    "2026-11-10",
    "Duration: 42 min",
    "[0:05] Anna: Починаємо зустріч.",
    "Check the notes.",
    "",
    "Keep this reminder.",
    "Omar: I will send the draft.",
]


def _fixture_bytes() -> bytes:
    assert FIXTURE.is_file(), f"missing fixture {FIXTURE.name}"
    return FIXTURE.read_bytes()


def test_paragraphs_become_lines_with_soft_breaks_and_empty_paragraphs():
    document = docx.Document()
    run = document.add_paragraph().add_run("Anna: first")
    run.add_break()
    run.add_text("second line")
    document.add_paragraph("")
    document.add_paragraph("Олена: привіт")
    buffer = io.BytesIO()
    document.save(buffer)

    assert docx_lines(buffer.getvalue()) == [
        "Anna: first",
        "second line",
        "",
        "Олена: привіт",
    ]


@pytest.mark.parametrize(
    "raw",
    [
        b"plain text",
        _stored_zip([("notes.txt", b"hello")]),
        _build_docx(f'<w:document xmlns:w="{W_NS}"><w:body><w:p>'),
        _stored_zip(
            [
                (
                    "[Content_Types].xml",
                    CONTENT_TYPES_XML.replace(
                        "wordprocessingml.document.main+xml",
                        "presentationml.presentation.main+xml",
                    ).encode("utf-8"),
                ),
                ("_rels/.rels", RELS_XML.encode("utf-8")),
                (
                    "word/document.xml",
                    f'<w:document xmlns:w="{W_NS}"><w:body/></w:document>'.encode(),
                ),
            ]
        ),
    ],
    ids=["plain-text", "zip-without-document", "malformed-document-xml", "not-a-word-package"],
)
def test_bytes_that_are_not_a_docx_package_raise_one_clear_error(raw):
    with pytest.raises(ValueError, match=f"^{NOT_DOCX}$"):
        docx_lines(raw)


@pytest.mark.parametrize(
    "document_xml",
    [
        f'<w:document xmlns:w="{W_NS}"/>',
        f'<w:notdocument xmlns:w="{W_NS}"><w:body/></w:notdocument>',
    ],
    ids=["document-without-body", "wrong-root-element"],
)
def test_well_formed_xml_with_the_wrong_structure_raises_the_same_clear_error(document_xml):
    """WR-04: python-docx's AttributeError on a wrong structure becomes the promised error."""
    with pytest.raises(ValueError, match=f"^{NOT_DOCX}$"):
        docx_lines(_build_docx(document_xml))


def test_external_entities_are_not_resolved(tmp_path):
    marker = "XXE-MARKER-5e1f0c"
    secret = tmp_path / "secret.txt"
    secret.write_text(marker, encoding="utf-8")
    document_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        f'<!DOCTYPE w:document [<!ENTITY x SYSTEM "{secret.as_uri()}">]>\n'
        f'<w:document xmlns:w="{W_NS}"><w:body>'
        "<w:p><w:r><w:t>before &x; after</w:t></w:r></w:p>"
        "</w:body></w:document>"
    )

    try:
        lines = docx_lines(_build_docx(document_xml))
    except ValueError as error:
        assert str(error) == NOT_DOCX
    else:
        assert marker not in "\n".join(lines)


def test_fixture_is_rebuilt_byte_for_byte_from_the_xml_in_this_file():
    assert _build_docx(DOCUMENT_XML) == _fixture_bytes()


def test_fixture_reads_as_eight_physical_lines():
    assert docx_lines(_fixture_bytes()) == FIXTURE_LINES


def test_oracle_header_and_appended_lines_point_at_the_fixture_lines():
    # The oracle is hand-written for plan 35-07; this only checks that it names real lines.
    assert ORACLE.is_file(), f"missing oracle {ORACLE.name}"
    oracle = json.loads(ORACLE.read_text(encoding="utf-8"))

    assert oracle["reader"] == "docx"
    assert oracle["header"] == FIXTURE_LINES[:3]
    assert [FIXTURE_LINES[n - 1] for n in oracle["appended_lines"]] == [
        "Check the notes.",
        "Keep this reminder.",
    ]
