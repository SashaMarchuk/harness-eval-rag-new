"""Read DOCX bytes as numbered text lines (SRC-005: "paragraphs read as text lines").

The requirement text lives in openspec/changes/add-providers-and-readers/specs/sources/spec.md.

This is the only module that imports python-docx. It reads bytes only: no path, no file
write and no network. python-docx parses its XML with ``resolve_entities=False``, so
external entities in a document are never resolved.

Known limitation (35-D16): only body paragraphs are read, as ``Document.paragraphs`` returns
them. Text in table cells and in tracked changes (``w:ins`` / ``w:del``) is not read.
"""

import io
import lzma
import zipfile
import zlib

import docx
from docx.opc.exceptions import PackageNotFoundError
from lxml import etree

from mnv.diagnostics import Diagnostic

_NOT_DOCX = Diagnostic("cannot read the file as DOCX")


def docx_lines(raw: bytes) -> list[str]:
    """Return the document's paragraphs in order, one text line each.

    A soft line break inside a paragraph starts a new line, and an empty paragraph gives an
    empty line, so line numbers stay physical. Bytes that are not a readable DOCX package
    raise ``ValueError("cannot read the file as DOCX")``.
    """
    try:
        document = docx.Document(io.BytesIO(raw))
        paragraphs = [paragraph.text for paragraph in document.paragraphs]
    except (
        zipfile.BadZipFile,
        KeyError,
        ValueError,
        # python-docx raises these on well-formed XML with the wrong structure, such as a
        # w:document without a w:body or a root element that is not w:document.
        AttributeError,
        TypeError,
        # zipfile raises these while it reads a damaged entry: RuntimeError for an encrypted
        # entry (NotImplementedError, a subclass, for an unknown compression method),
        # zlib.error, OSError and lzma.LZMAError for a damaged deflate, bzip2 or LZMA stream,
        # and EOFError when a damaged header points an entry's data past the end of the bytes.
        # The input is bytes in memory, so an OSError here never comes from a real file.
        RuntimeError,
        EOFError,
        zlib.error,
        OSError,
        lzma.LZMAError,
        etree.XMLSyntaxError,
        PackageNotFoundError,
    ) as error:
        raise ValueError(_NOT_DOCX) from error
    lines: list[str] = []
    for text in paragraphs:
        lines.extend(text.split("\n"))
    return lines
