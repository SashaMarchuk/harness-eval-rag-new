"""Persist linked transcript layers in a local DuckDB database."""

import os
from contextlib import closing
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

import duckdb

from mnv.embeddings import (
    HashEmbedder,
    Model2VecEmbedder,
    ModelLoadError,
    get_embedder,
    select_embedder,
)
from mnv.index import TRANSCRIPT_SUFFIXES, collect_transcripts
from mnv.ingest import parse_txt, parse_vtt
from mnv.layers import build_meeting_layers

STORE_FILE = "layers.duckdb"
FORMAT_VERSION = "1"


class StoreError(Exception):
    """An ingest error safe to report at the command line."""


def open_read_store(store_dir: Path, *, guarded: bool = True) -> duckdb.DuckDBPyConnection:
    """Open a layer reader with consistent settings across overlapping tool calls."""
    return duckdb.connect(
        str(store_dir / STORE_FILE),
        read_only=True,
        config={
            "enable_external_access": "false",
            "lock_configuration": "true",
        }
        if guarded
        else {},
    )


def _create_schema(conn: duckdb.DuckDBPyConnection, name: str, dimension: int) -> None:
    conn.execute(f"""
        CREATE TABLE store_info (key VARCHAR PRIMARY KEY, value VARCHAR NOT NULL);
        CREATE TABLE meetings (
            meeting_id VARCHAR PRIMARY KEY,
            title VARCHAR NOT NULL,
            date VARCHAR,
            participants VARCHAR[] NOT NULL,
            duration_seconds BIGINT NOT NULL,
            summary VARCHAR NOT NULL,
            segment_ids VARCHAR[] NOT NULL,
            source_file VARCHAR NOT NULL,
            source_sha256 VARCHAR NOT NULL,
            embedding FLOAT[{dimension}] NOT NULL
        );
        CREATE TABLE segments (
            segment_id VARCHAR PRIMARY KEY,
            meeting_id VARCHAR NOT NULL,
            position INTEGER NOT NULL,
            start_seconds BIGINT NOT NULL,
            last_start_seconds BIGINT NOT NULL,
            speakers VARCHAR[] NOT NULL,
            utterance_ids VARCHAR[] NOT NULL,
            text VARCHAR NOT NULL,
            embedding FLOAT[{dimension}] NOT NULL
        );
        CREATE TABLE utterances (
            utterance_id VARCHAR PRIMARY KEY,
            meeting_id VARCHAR NOT NULL,
            segment_id VARCHAR NOT NULL,
            position INTEGER NOT NULL,
            speaker VARCHAR NOT NULL,
            start_seconds BIGINT NOT NULL,
            text VARCHAR NOT NULL,
            embedding FLOAT[{dimension}] NOT NULL
        );
    """)
    conn.executemany(
        "INSERT INTO store_info VALUES (?, ?)",
        [
            ("format_version", FORMAT_VERSION),
            ("embedder", name),
            ("dimension", str(dimension)),
        ],
    )


def _insert_transcript(
    conn: duckdb.DuckDBPyConnection,
    source: Path,
    raw: bytes,
    digest: str,
    embedder: HashEmbedder | Model2VecEmbedder,
) -> str:
    parse = parse_txt if source.suffix == ".txt" else parse_vtt
    try:
        transcript = parse(raw.decode("utf-8-sig"))
    except UnicodeError as exc:
        raise StoreError(f"cannot read {source.name}: invalid UTF-8") from exc
    except ValueError as exc:
        raise StoreError(f"cannot read {source.name}: invalid transcript data") from exc

    try:
        utterances, segments, meeting = build_meeting_layers(source.stem, transcript, embedder)
    except (ValueError, RuntimeError) as exc:
        detail = "cannot build layers" if transcript.utterances else "no nonblank utterances"
        raise StoreError(f"{source.name}: {detail}") from exc

    conn.execute(
        "INSERT INTO meetings VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        [
            meeting.meeting_id,
            meeting.title,
            meeting.date,
            meeting.participants,
            meeting.duration_seconds,
            meeting.summary,
            meeting.segment_ids,
            source.name,
            digest,
            meeting.embedding.tolist(),
        ],
    )
    conn.executemany(
        "INSERT INTO segments VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        [
            (
                item.segment_id,
                item.meeting_id,
                item.position,
                item.start_seconds,
                item.last_start_seconds,
                item.speakers,
                item.utterance_ids,
                item.text,
                item.embedding.tolist(),
            )
            for item in segments
        ],
    )
    conn.executemany(
        "INSERT INTO utterances VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        [
            (
                item.utterance_id,
                item.meeting_id,
                item.segment_id,
                item.position,
                item.speaker,
                item.start_seconds,
                item.text,
                item.embedding.tolist(),
            )
            for item in utterances
        ],
    )
    return f"{meeting.meeting_id}: {len(utterances)} utterances, {len(segments)} segments"


def _find_sources(path: Path) -> list[Path]:
    try:
        if path.is_dir():
            sources = collect_transcripts(path)
            if not sources:
                raise StoreError(f"no .txt or .vtt transcripts in {path}")
            seen = set()
            for source in sources:
                if source.stem in seen:
                    raise StoreError(f"duplicate meeting id: {source.stem}")
                seen.add(source.stem)
            return sources
        if path.is_file():
            if path.suffix not in TRANSCRIPT_SUFFIXES:
                raise StoreError(f"expected a .txt or .vtt transcript: {path}")
            return [path]
    except OSError as exc:
        raise StoreError(f"cannot access transcripts at {path}: {exc.strerror}") from exc
    raise StoreError(f"transcript file or directory not found: {path}")


def _write_store(
    database: Path,
    sources: list[Path],
    embedder_name: str | None,
    *,
    initialize: bool,
) -> list[str]:
    try:
        alias, backend = select_embedder(embedder_name)
    except ValueError as exc:
        raise StoreError(str(exc)) from exc
    # Closing the connection rolls back any unfinished transaction.
    with closing(duckdb.connect(str(database))) as conn:
        conn.begin()
        if initialize:
            _create_schema(conn, backend.name, backend.dimension)
        else:
            metadata = dict(conn.execute("SELECT key, value FROM store_info").fetchall())
            stored_name = metadata.get("embedder", "unknown")
            if stored_name != backend.name:
                raise StoreError(
                    f"store uses {stored_name}, but selected {backend.name}. "
                    "delete the store to rebuild"
                )
            if metadata.get("format_version") != FORMAT_VERSION:
                raise StoreError("unsupported layer store format version")
            if metadata.get("dimension") != str(backend.dimension):
                raise StoreError(f"cannot add layers for {backend.name} to this store")

        lines = []
        embedder = None
        for source in sources:
            meeting_id = source.stem
            try:
                raw = source.read_bytes()
            except OSError as exc:
                raise StoreError(f"cannot read {source.name}: {exc.strerror}") from exc
            digest = sha256(raw).hexdigest()
            previous = conn.execute(
                "SELECT source_sha256 FROM meetings WHERE meeting_id = ?", [meeting_id]
            ).fetchone()
            if previous == (digest,):
                lines.append(f"{meeting_id}: unchanged")
                continue
            if embedder is None:
                embedder = get_embedder(alias)
            if previous is not None:
                conn.execute("DELETE FROM utterances WHERE meeting_id = ?", [meeting_id])
                conn.execute("DELETE FROM segments WHERE meeting_id = ?", [meeting_id])
                conn.execute("DELETE FROM meetings WHERE meeting_id = ?", [meeting_id])
            lines.append(_insert_transcript(conn, source, raw, digest, embedder))
        conn.commit()
    return lines


def ingest(path: Path, store_dir: Path, embedder_name: str | None = None) -> list[str]:
    sources = _find_sources(path)
    destination = store_dir / STORE_FILE
    try:
        store_dir.mkdir(parents=True, exist_ok=True)
        if destination.exists():
            lines = _write_store(destination, sources, embedder_name, initialize=False)
        else:
            with TemporaryDirectory(prefix=".layers-", dir=store_dir) as private_dir:
                staged = Path(private_dir) / STORE_FILE
                lines = _write_store(staged, sources, embedder_name, initialize=True)
                # A hard link publishes without overwriting a competing import.
                try:
                    os.link(staged, destination)
                except FileExistsError as exc:
                    raise StoreError(
                        f"cannot publish {destination}: destination already exists"
                    ) from exc
    except ModelLoadError as exc:
        raise StoreError(str(exc)) from exc
    except OSError as exc:
        raise StoreError(f"cannot save {destination}: {exc.strerror}") from exc
    except duckdb.Error as exc:
        raise StoreError(f"cannot write layer store {destination}") from exc

    return [*lines, f"saved: {destination.as_posix()}"]
