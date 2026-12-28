"""Read DOCX bytes as numbered text lines (SRC-005: "paragraphs read as text lines").

The requirement text lives in openspec/changes/add-providers-and-readers/specs/sources/spec.md.

This is the only module that imports python-docx. It reads bytes only: no path, no file
write and no network. python-docx parses its XML with ``resolve_entities=False``, so
external entities in a document are never resolved.

Known limitation (35-D16): only body paragraphs are read, as ``Document.paragraphs`` returns
them. Text in table cells and in tracked changes (``w:ins`` / ``w:del``) is not read.
"""

import bz2
import io
import lzma
import zipfile
import zlib

import docx
from docx.opc.exceptions import PackageNotFoundError
from lxml import etree

from mnv.diagnostics import Diagnostic
from mnv.ingest import ReaderRefusal, check_lines, check_size
from mnv.limits import DEFAULT_LIMITS, Limits

_NOT_DOCX = Diagnostic("cannot read the file as DOCX")


def _check_stream(archive: zipfile.ZipFile, entry: zipfile.ZipInfo, budget: int) -> int:
    remaining = entry.compress_size
    if entry.compress_type == zipfile.ZIP_STORED:
        if remaining != entry.file_size:
            raise zipfile.BadZipFile("invalid stored size")
        return remaining
    if entry.compress_type == zipfile.ZIP_DEFLATED:
        decoder = zlib.decompressobj(-zlib.MAX_WBITS)
    elif entry.compress_type == zipfile.ZIP_BZIP2:
        decoder = bz2.BZ2Decompressor()
    elif entry.compress_type == zipfile.ZIP_LZMA:
        header = archive.fp.read(4)
        size = int.from_bytes(header[2:], "little")
        properties = archive.fp.read(size)
        remaining -= 4 + size
        if size != 5 or int.from_bytes(properties[1:], "little") > 1 << 26:
            raise lzma.LZMAError("invalid LZMA properties")
        decoder = lzma.LZMADecompressor(
            format=lzma.FORMAT_ALONE, memlimit=128 << 20
        )
        decoder.decompress(properties + b"\xff" * 8)
    else:
        raise zipfile.BadZipFile("unsupported DOCX compression")

    # ZipExtFile truncates output to the declared size. Check the actual stream
    # independently, including members that python-docx would never open.
    actual = 0
    block = b""
    while not decoder.eof:
        # Zero means unlimited output for zlib.
        if actual == budget:
            raise ReaderRefusal("max_unpacked_mb")
        if not block and getattr(decoder, "needs_input", True):
            if remaining <= 0 and entry.compress_type != zipfile.ZIP_DEFLATED:
                raise zipfile.BadZipFile("truncated stream")
            block = archive.fp.read(min(remaining, 65536))
            if not block and remaining:
                raise EOFError()
            remaining -= len(block)
        # Give zlib the end marker before the last output buffer fills. Empty
        # blocks can span several reads, and a further output probe would
        # exceed the budget. The compressed input is bounded by max_file_mb.
        if entry.compress_type == zipfile.ZIP_DEFLATED and remaining and budget - actual <= 65536:
            block += archive.fp.read(remaining)
            remaining = 0
        chunk = decoder.decompress(block, min(budget - actual, 65536))
        if not chunk and not block and not decoder.eof:
            raise zipfile.BadZipFile("truncated stream")
        actual += len(chunk)
        block = getattr(decoder, "unconsumed_tail", b"")
    if actual != entry.file_size:
        raise zipfile.BadZipFile("invalid unpacked size")
    return actual


def _check_archive(raw: bytes, budget: int) -> None:
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        entries = archive.infolist()
        if sum(entry.file_size for entry in entries) > budget:
            raise ReaderRefusal("max_unpacked_mb")
        # Validate empty members while the decoder still has a positive allowance.
        for entry in sorted(entries, key=lambda item: item.file_size != 0):
            if entry.header_offset >= len(raw):
                raise EOFError()
            # Opening checks local headers and overlapping members.
            with archive.open(entry):
                budget -= _check_stream(archive, entry, budget)


def docx_lines(raw: bytes, limits: Limits = DEFAULT_LIMITS) -> list[str]:
    """Return the document's paragraphs in order, one text line each.

    A soft line break inside a paragraph starts a new line, and an empty paragraph gives an
    empty line, so line numbers stay physical. Bytes that are not a readable DOCX package
    raise ``ValueError("cannot read the file as DOCX")``.
    """
    check_size(raw, limits)
    try:
        _check_archive(raw, limits.max_unpacked_mb << 20)
        document = docx.Document(io.BytesIO(raw))
        paragraphs = [paragraph.text for paragraph in document.paragraphs]
    except ReaderRefusal:
        raise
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
        check_lines(text, limits)
        lines.extend(text.split("\n"))
    return lines
