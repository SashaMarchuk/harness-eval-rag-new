import sqlite3
from contextlib import closing

import pytest

from mnv.cli import main
from mnv.config import load_config


@pytest.mark.parametrize(("key", "default"), [
    ("max_file_mb", 50), ("max_unpacked_mb", 200),
    ("max_json_depth", 64), ("max_line_chars", 100000),
])
def test_config(tmp_path, monkeypatch, key, default):
    monkeypatch.chdir(tmp_path)
    assert getattr(load_config(environ={}).limits, key) == default
    (tmp_path / "mnv.yaml").write_text(f"limits: {{{key}: 2}}")
    assert getattr(load_config(environ={}).limits, key) == 2
    env = {f"MNV_LIMITS__{key.upper()}": "3"}
    assert getattr(load_config(environ=env).limits, key) == 3


def test_oversized(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "mnv.yaml").write_text(
        "sources: {team: {type: folder, path: src}}\nlimits: {max_file_mb: 1}"
    )
    folder = tmp_path / "src"
    folder.mkdir()
    (folder / "big.vtt").write_bytes(b"x" * (2 << 20))
    (folder / "good.txt").write_text("Hello")
    for status in ("new", "unchanged"):
        assert main(["sync"]) == 0
        output = capsys.readouterr()
        assert "refused\tteam\tbig.vtt" in output.out
        assert f"{status}\tteam\tgood.txt" in output.out
        assert output.err.startswith("mnv: error:")
        assert output.err.count("limits.max_file_mb") == 1
        assert len(output.err.splitlines()) == 1
        with closing(sqlite3.connect(".mnv/manifest.sqlite")) as db:
            assert db.execute("SELECT status, cache_path FROM files WHERE name='big.vtt'").fetchone() == (
                "refused", None
            )
    (folder / "big.vtt").unlink()
    assert main(["sync"]) == 0
    assert "removed\tteam\tbig.vtt" in capsys.readouterr().out


@pytest.mark.parametrize("content", ["first", "second"])
def test_removed_file_returns_after_refusal(tmp_path, monkeypatch, capsys, content):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "mnv.yaml").write_text(
        "sources: {team: {type: folder, path: src}}\nlimits: {max_line_chars: 6}"
    )
    (tmp_path / "src").mkdir()
    path = tmp_path / "src/a.txt"
    path.write_text("first")
    assert main(["sync"]) == 0
    assert "new\tteam\ta.txt\ta" in capsys.readouterr().out
    path.unlink()
    assert main(["sync"]) == 0
    assert "removed\tteam\ta.txt\ta" in capsys.readouterr().out
    path.write_text("too long")
    assert main(["sync"]) == 0
    assert "limits.max_line_chars" in capsys.readouterr().err
    path.write_text(content)
    assert main(["sync"]) == 0
    assert "new\tteam\ta.txt\ta" in capsys.readouterr().out


def test_existing_manifest(tmp_path, monkeypatch, capsys):
    from mnv.manifest import SCHEMA

    monkeypatch.chdir(tmp_path)
    (tmp_path / "mnv.yaml").write_text("sources: {team: {type: folder, path: src}}")
    folder = tmp_path / "src"
    folder.mkdir()
    (folder / "old.txt").write_text("Hello")
    (tmp_path / ".mnv").mkdir()
    with closing(sqlite3.connect(".mnv/manifest.sqlite")) as db:
        db.executescript(SCHEMA.replace(", 'refused'", ""))
        db.execute("PRAGMA user_version = 2")
        db.execute(
            "INSERT INTO files (source, source_file_id, name, size, sha256, first_sync,"
            " last_sync, status, meeting_id, origin) VALUES "
            "('team','old.txt','old.txt',5,'hash','first','last','new','old-id','sync')"
        )
        db.commit()
    monkeypatch.setenv("MNV_LIMITS__MAX_FILE_MB", "1")
    (folder / "old.txt").write_bytes(b"x" * (2 << 20))
    assert main(["sync"]) == 0
    assert "limits.max_file_mb" in capsys.readouterr().err
    with closing(sqlite3.connect(".mnv/manifest.sqlite")) as db:
        assert db.execute("SELECT status, meeting_id, sha256 FROM files").fetchone() == (
            "refused", "old-id", "hash"
        )


@pytest.mark.parametrize("reader", ["docx", "whisper", "webvtt", "srt", "speaker-lines", "paragraphs", None])
def test_line_length(reader):
    from mnv.config import Limits
    from mnv.ingest import parse_transcript_bytes, transcript_text

    raw = "éééé".encode()
    if reader == "docx":
        raw = document_bytes("éééé")
    for parse in (parse_transcript_bytes, transcript_text):
        with pytest.raises(ValueError, match="limits.max_line_chars"):
            parse(raw, format=reader, limits=Limits(max_line_chars=3))
    assert parse_transcript_bytes(raw, filename="a.md" if reader is None else None,
                                 format="docx" if reader == "docx" else "paragraphs",
                                 limits=Limits(max_line_chars=4)).utterances


def document_bytes(text):
    from io import BytesIO

    import docx

    document = docx.Document()
    document.add_paragraph(text)
    stream = BytesIO()
    document.save(stream)
    return stream.getvalue()


def test_non_json_heading_preserves_speaker_lines():
    from mnv.ingest import parse_transcript_bytes

    speech = "[" * 65 + "hello"
    raw = f"{{Agenda}}\nAlice: {speech}".encode()
    transcript = parse_transcript_bytes(raw, filename="a.txt")
    assert len(transcript.utterances) == 1
    assert transcript.utterances[0].text == speech


@pytest.mark.parametrize("format", [None, "whisper"])
def test_deep_json(format):
    import sys

    from mnv.config import Limits
    from mnv.ingest import parse_transcript_bytes, transcript_text

    raw = b'{"segments":' + b'[' * 999 + b']' * 999 + b'}'
    digits = b"1" * (sys.get_int_max_str_digits() + 1)
    nested = b'{"segments":[{"text":"hello","extra":' + b'[' * 65 + digits + b']' * 65 + b'}]}'
    for parse in (parse_transcript_bytes, transcript_text):
        with pytest.raises(ValueError, match="limits.max_json_depth"):
            parse(raw, format=format)
        with pytest.raises(ValueError, match="limits.max_json_depth"):
            parse(nested, format=format)
        data = br'{"segments":[{"text":"escaped \" [[{{ \\"}]}'
        assert parse(data, format=format, limits=Limits(max_json_depth=3))
        with pytest.raises(ValueError, match="limits.max_json_depth"):
            parse(data, format=format, limits=Limits(max_json_depth=2))


def test_bomb(tmp_path, monkeypatch):
    import time
    import zipfile

    from mnv.ingest import read_transcript

    path = tmp_path / "bomb.docx"
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        for name in ("first", "second"):
            with archive.open(name, "w") as entry:
                chunk = b"x" * (1 << 20)
                for _ in range(101):
                    entry.write(chunk)
    assert path.stat().st_size < 1 << 20
    unpacked = 0
    original = zipfile.ZipExtFile.read

    def count(self, *args):
        nonlocal unpacked
        data = original(self, *args)
        unpacked += len(data)
        return data

    monkeypatch.setattr(zipfile.ZipExtFile, "read", count)
    start = time.monotonic()
    with pytest.raises(ValueError, match="limits.max_unpacked_mb"):
        read_transcript(path)
    elapsed = time.monotonic() - start
    print(f"unpacked={unpacked} elapsed={elapsed:.6f}s")
    assert elapsed < 5
    assert unpacked == 0


def test_large_file_limit(tmp_path):
    from mnv.config import Limits
    from mnv.ingest import read_bytes

    path = tmp_path / "small.txt"
    path.write_bytes(b"Hello")
    assert read_bytes(path, Limits(max_file_mb=10**14)) == b"Hello"


def test_file_boundary():
    from mnv.config import Limits
    from mnv.ingest import parse_transcript_bytes

    raw = b"Hello\n".ljust(1 << 20, b"\n")
    limits = Limits(max_file_mb=1)
    assert parse_transcript_bytes(raw, limits=limits).utterances
    with pytest.raises(ValueError, match="limits.max_file_mb"):
        parse_transcript_bytes(raw + b"\n", limits=limits)


def test_exact_budget_with_empty_deflate_blocks(monkeypatch):
    import io
    import zipfile
    import zlib

    from mnv.config import Limits
    from mnv.ingest import parse_transcript_bytes

    class PaddedDeflate:
        def __init__(self):
            self.stream = zlib.compressobj(wbits=-zlib.MAX_WBITS)

        def compress(self, data):
            return self.stream.compress(data)

        def flush(self):
            # Place the end marker beyond the first compressed input chunk.
            empty_block = b"\x00\x00\x00\xff\xff"
            return self.stream.flush(zlib.Z_SYNC_FLUSH) + empty_block * 14000 + self.stream.flush()

    raw = io.BytesIO(document_bytes("Hello"))
    with zipfile.ZipFile(raw, "a", zipfile.ZIP_DEFLATED) as archive:
        spare = (1 << 20) - sum(info.file_size for info in archive.infolist())
        monkeypatch.setattr(zipfile, "_get_compressor", lambda *args: PaddedDeflate())
        archive.writestr("pad", b"x" * spare)
    with zipfile.ZipFile(raw) as archive:
        assert archive.read("pad") == b"x" * spare
    limits = Limits(max_unpacked_mb=1)
    assert parse_transcript_bytes(raw.getvalue(), format="docx", limits=limits).utterances


@pytest.mark.parametrize("forged", [False, True])
def test_archive_boundary(forged, monkeypatch):
    import io
    import time
    import zipfile
    import zlib

    from mnv.config import Limits
    from mnv.ingest import parse_transcript_bytes

    raw = io.BytesIO(document_bytes("Hello"))
    with zipfile.ZipFile(raw, "a", zipfile.ZIP_DEFLATED) as archive:
        budget = (200 if forged else 1) << 20
        spare = budget - sum(info.file_size for info in archive.infolist())
        with archive.open("pad", "w") as entry:
            chunk = b"x" * (1 << 20)
            size = 201 << 20 if forged else spare
            for _ in range(size // len(chunk)):
                entry.write(chunk)
            entry.write(chunk[:size % len(chunk)])
        if not forged:
            archive.writestr("empty", b"")
    data = bytearray(raw.getvalue())
    if forged:
        offset = data.rindex(b"PK\x01\x02") + 24
        data[offset:offset + 4] = (1).to_bytes(4, "little")
        assert len(data) < 1 << 20
        unpacked = 0
        original = zlib.decompressobj

        class CountingDecoder:
            def __init__(self, *args):
                self.decoder = original(*args)

            def __getattr__(self, name):
                return getattr(self.decoder, name)

            def decompress(self, *args):
                nonlocal unpacked
                output = self.decoder.decompress(*args)
                unpacked += len(output)
                return output

        monkeypatch.setattr(zlib, "decompressobj", CountingDecoder)
        start = time.monotonic()
        with pytest.raises(ValueError, match="limits.max_unpacked_mb"):
            parse_transcript_bytes(bytes(data), format="docx")
        assert time.monotonic() - start < 5
        assert unpacked <= budget
    else:
        limits = Limits(max_unpacked_mb=1)
        assert parse_transcript_bytes(bytes(data), format="docx", limits=limits).utterances


def test_mixed_batch(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "mnv.yaml").write_text("sources: {team: {type: folder, path: src, suffixes: [.txt, .json, .md]}}")
    folder = tmp_path / "src"
    folder.mkdir()
    (folder / "depth.json").write_text('{"segments":' + "[" * 999 + "]" * 999 + "}")
    (folder / "line.md").write_text("x" * 100001)
    (folder / "good.txt").write_text("Hello")
    assert main(["sync"]) == 0
    output = capsys.readouterr()
    assert output.out.count("refused") == 2
    assert "new\tteam\tgood.txt" in output.out
    assert len(output.err.splitlines()) == 2
    assert "limits.max_json_depth" in output.err
    assert "limits.max_line_chars" in output.err


@pytest.mark.parametrize("args", [
    ["add", "src/file.txt"], ["ingest", "src", "--embedder", "hash"], ["index", "src"],
])
def test_direct_commands(tmp_path, monkeypatch, capsys, args):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "src").mkdir()
    (tmp_path / "src/file.txt").write_text("Hello")
    monkeypatch.setenv("MNV_LIMITS__MAX_LINE_CHARS", "4")
    assert main(args) == 1
    error = capsys.readouterr().err
    assert error.startswith("mnv: error:")
    assert error.count("limits.max_line_chars") == 1
    assert len(error.splitlines()) == 1


def test_cached_route(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "mnv.yaml").write_text(
        "sources: {team: {type: folder, path: src}}\ncollections: {eng: {}}"
    )
    (tmp_path / "src").mkdir()
    (tmp_path / "src/file.txt").write_text("Hello")
    assert main(["sync"]) == 0
    capsys.readouterr()
    monkeypatch.setenv("MNV_LIMITS__MAX_LINE_CHARS", "4")
    assert main(["route"]) == 1
    error = capsys.readouterr().err
    assert error.startswith("mnv: error:")
    assert error.count("limits.max_line_chars") == 1
    assert len(error.splitlines()) == 1


def test_wrappers(tmp_path):
    from mnv import ingest
    from mnv.config import Limits

    path = tmp_path / "file.txt"
    path.write_text("Hello")
    for read, value in [
        (ingest.read_txt_dir, tmp_path), (ingest.read_transcript, path),
        (ingest.read_txt, path), (ingest.read_vtt, path),
        (ingest.parse_txt, "Hello"), (ingest.parse_vtt, "WEBVTT"),
    ]:
        with pytest.raises(ValueError, match="limits.max_line_chars"):
            read(value, limits=Limits(max_line_chars=4))


def test_one_line_whisper(tmp_path, monkeypatch, capsys):
    import json

    from mnv.ingest import transcript_text

    monkeypatch.chdir(tmp_path)
    (tmp_path / "mnv.yaml").write_text(
        "sources: {team: {type: folder, path: src, suffixes: [.json]}}\ncollections: {eng: {}}"
    )
    folder = tmp_path / "src"
    folder.mkdir()
    texts = [f"Segment {i} " + "ordinary words " * 10 + "end" for i in range(720)]
    segments = [
        {"start": i * 5, "end": i * 5 + 5, "text": line}
        for i, line in enumerate(texts)
    ]
    document = json.dumps({"segments": segments})
    raw = document.encode()
    assert len(document) > 100000
    assert len(raw) < 50 * 1024**2
    assert len(document.splitlines()) == 1
    assert all(len(line) <= 100000 for line in texts)
    (folder / "file.json").write_bytes(raw)

    # Check content detection through the compatibility command.
    index_input = tmp_path / "index_input"
    index_input.mkdir()
    (index_input / "copy.txt").write_bytes(raw)
    assert main(["index", "index_input"]) == 0
    assert "meetings: 1" in capsys.readouterr().out
    from mnv.store import open_store_reader

    with closing(open_store_reader(tmp_path / "index", guarded=False)) as conn:
        assert conn.execute("SELECT text FROM utterances ORDER BY position DESC LIMIT 1").fetchone() == (texts[-1],)

    for args in (["ingest", "src", "--embedder", "hash"],
                 ["add", "src/file.json"], ["sync"]):
        assert main(args) == 0
        output = capsys.readouterr()
        expected = "720 utterances" if args[0] == "ingest" else "utterances=720"
        assert expected in output.out
    assert "new\tteam\tfile.json" in output.out
    with closing(sqlite3.connect(".mnv/manifest.sqlite")) as db:
        assert db.execute("SELECT status FROM files WHERE name='file.json'").fetchone() == ("new",)
    assert main(["route"]) == 0
    for reader in (None, "whisper"):
        assert transcript_text(raw, format=reader) == "\n".join(texts)


@pytest.mark.parametrize(("raw", "reader"), [
    (b'{"segments":[{"text":"abcde"}]}', None),
    (b'{"segments":[{"text":"abcde"}]}', "whisper"),
    (b"abcde", None),
    (b"{abcd", None),
    (b'{"key":1}', None),
    (b'{"key":1}', "whisper"),
    (b'{"segments":[{"text":"ok"}]}', "paragraphs"),
])
def test_line_limit_after_reader_selection(raw, reader):
    from mnv.config import Limits
    from mnv.ingest import parse_transcript_bytes, transcript_text

    for read in (parse_transcript_bytes, transcript_text):
        with pytest.raises(ValueError, match=r"limits\.max_line_chars"):
            read(raw, format=reader, limits=Limits(max_line_chars=4))
