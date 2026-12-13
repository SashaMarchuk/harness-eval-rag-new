"""Tests for mnv.docx_text, the DOCX paragraph adapter (SRC-005, SRC-007).

The requirement text lives in openspec/changes/add-providers-and-readers/specs/sources/spec.md.
SRC-005: ".docx gives DOCX (paragraphs read as text lines)".
SRC-007: Ukrainian text in a DOCX paragraph comes back unchanged.
"""

import io
import zipfile

import pytest

NOT_DOCX = "cannot read the file as DOCX"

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


def _docx_lines(raw: bytes) -> list[str]:
    from mnv.docx_text import docx_lines

    return docx_lines(raw)


def test_paragraphs_become_lines_with_soft_breaks_and_empty_paragraphs():
    import docx

    document = docx.Document()
    run = document.add_paragraph().add_run("Anna: first")
    run.add_break()
    run.add_text("second line")
    document.add_paragraph("")
    document.add_paragraph("Олена: привіт")
    buffer = io.BytesIO()
    document.save(buffer)

    assert _docx_lines(buffer.getvalue()) == [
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
        _docx_lines(raw)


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
        lines = _docx_lines(_build_docx(document_xml))
    except ValueError as error:
        assert str(error) == NOT_DOCX
    else:
        assert marker not in "\n".join(lines)
