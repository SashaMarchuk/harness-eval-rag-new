"""Persist linked transcript layers in a local DuckDB database."""

import os
import shlex
import subprocess
from collections.abc import Collection
from contextlib import ExitStack, closing, nullcontext, suppress
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Lock
from weakref import WeakKeyDictionary, WeakSet

import duckdb

from mnv.config import DEFAULT_SUFFIXES, Config, RoleConfig, provider_fields
from mnv.diagnostics import Diagnostic
from mnv.embeddings import (
    LOCAL_EMBEDDERS,
    HashEmbedder,
    Model2VecEmbedder,
    ModelLoadError,
    MultilingualEmbedder,
    default_embedder,
    get_embedder,
    select_embedder,
)
from mnv.ingest import (
    EmptyTranscriptError,
    ReaderRefusal,
    Transcript,
    discover_files,
    parse_transcript_bytes,
    read_bytes,
    skipped_names,
)
from mnv.layers import (
    DEFAULT_SETTINGS,
    NO_STORED_LAYERS,
    SegmentCountError,
    StoredLayers,
    build_meeting_layers,
)
from mnv.limits import DEFAULT_LIMITS, Limits
from mnv.openai_embeddings import OpenAIEmbedder
from mnv.path_checks import PathError, database_path, source_path
from mnv.providers import ProviderError
from mnv.read_budget import current_budget
from mnv.removal_ids import canonical_key, id_key, remember, removed_sources, stored_sources
from mnv.sources import LEGACY_INDEX_NAME, accepted, cache_roots, check_input, format_line, in_cache
from mnv.translation import Translations
from mnv.windows import LayerSettings

STORE_FILE = "layers.duckdb"
SOURCE_PREFIX = "ingest_source:"
FAILED_PREFIX = "translation_failed:"
POLICY_PREFIX = "translation_policy:"
TRANSLATION_POLICY = "meeting-votes-v1"
ENGLISH_GROUP_SIZE = 32
DOC_DATE_PREFIX = "doc_date:"
FORMAT_VERSION = "2"


class StoreError(Exception):
    """An ingest error safe to report at the command line."""


def store_option(store_dir: Path) -> Diagnostic:
    """The option that selects this folder, quoted for the shell of the system."""
    path = str(store_dir)
    quoted = subprocess.list2cmdline([path]) if os.name == "nt" else shlex.quote(path)
    # A folder that starts with a dash would read as an option.
    return Diagnostic("--store={}" if path.startswith("-") else "--store {}", quoted)


def rebuild_command(store_dir: Path, collection: str | None = None) -> Diagnostic:
    """The command that makes this store again with the configured settings (STO-005)."""
    if collection is not None:
        return Diagnostic("mnv rebuild --collection {}", collection)
    return Diagnostic("mnv rebuild {}", store_option(store_dir))


# The command of each open store. A later check of the connection names its store without help of the caller.
_rebuilds = WeakKeyDictionary()


def stored_rebuild(conn) -> str:
    return _rebuilds.get(conn, Diagnostic("mnv rebuild"))


class StoreMismatch(StoreError):
    """The configuration asks for another embedder, prefix or language mode than the store has."""

    def __init__(self, message: str, *, rebuild: str | None = None) -> None:
        rebuild = Diagnostic("mnv rebuild") if rebuild is None else rebuild
        # Clients of a service see the name of a collection, never a folder.
        self.collection = rebuild if "--collection" in getattr(rebuild, "template", "") else None
        self.detail = message
        super().__init__(Diagnostic("{}. To rebuild it with the configured settings, run {}", message, rebuild))

    def for_clients(self) -> Diagnostic:
        """The same error without the folder of the store."""
        command = self.collection or Diagnostic("mnv rebuild --store <store>")
        return StoreMismatch(self.detail, rebuild=command).args[0]


class ModeMismatch(StoreMismatch):
    """A mode error containing only validated modes and the rebuild command."""


def store_file(directory: Path) -> Path:
    """Check the database and the sidecar files DuckDB can open implicitly."""
    try:
        return database_path(directory, STORE_FILE, ".wal", ".tmp")
    except PathError as exc:
        raise StoreError(Diagnostic("invalid store path: {}", exc)) from exc


def torn_log(store: Path) -> str:
    return f"the last change was not written completely. Move {store}.wal away to open the store without it"


def take_over_log(store: Path) -> None:
    """Move a change that a stopped writer left in the DuckDB log into the store. The caller holds the lock."""
    log = store.with_name(store.name + ".wal")
    if log.exists():
        duckdb.connect(str(store)).close()
        # DuckDB opens the store beside a log that ends inside its first record, and keeps that log.
        if log.exists():
            raise StoreError(Diagnostic("store {}: {}", store, torn_log(store)))


def parse_openai_identity(name: str) -> tuple[str, int] | None:
    """Read the model and dimension from a canonical remote store identity."""
    if not name.startswith("openai:"):
        return None
    model, separator, width = name.removeprefix("openai:").rpartition(":")
    if not model or not separator or not width.isascii() or not width.isdecimal():
        return None
    try:
        dimension = int(width)
    except ValueError:
        return None
    if dimension <= 0 or str(dimension) != width:
        return None
    return model, dimension


def openai_store_dimension(
    name: str, dimension: str | None, role: RoleConfig | None, *, rebuild: str | None = None,
) -> int:
    """Check stored metadata against the configured role without contacting the provider."""
    if role is None or role.provider != "openai":
        raise StoreMismatch(Diagnostic("store requires an openai embed role"), rebuild=rebuild)
    fields = provider_fields("embed", "openai")
    for field in ("model", "base_url"):
        if not fields[field].accepts(role.options.get(field)):
            raise StoreError(Diagnostic("embed configuration: invalid {}", Diagnostic(field)))
    model = role.options["model"]
    stored = parse_openai_identity(name)
    if stored is None or stored[0] != model:
        raise StoreMismatch(
            Diagnostic("store uses {}, but selected openai:{}", name, model), rebuild=rebuild
        )
    stored_width = stored[1]
    if str(stored_width) != dimension:
        raise StoreError(Diagnostic("inconsistent dimension metadata for {}", name))
    requested_width = role.options.get("dimensions")
    if requested_width is not None and requested_width != stored_width:
        raise StoreMismatch(
            Diagnostic("store uses dimension {}, but configuration requests dimension {}", stored_width, requested_width),
            rebuild=rebuild,
        )
    return stored_width


def check_mode(conn, mode, rebuild=None):
    row = conn.execute("SELECT value FROM store_info WHERE key = 'language.mode'").fetchone()
    stored = row[0] if row else "multilingual"
    if stored not in ("english", "multilingual"):
        raise StoreError(Diagnostic("invalid store language mode. Delete the store and import its meetings again"))
    if mode is not None and stored != mode:
        raise ModeMismatch(Diagnostic(
            "store mode {} differs from language.mode {}", stored, mode,
        ), rebuild=rebuild or stored_rebuild(conn))
    return stored


_reader_lock = Lock()
_readers = WeakKeyDictionary()
_isolated = WeakSet()


def _connect_reader(path: Path, guarded: bool) -> duckdb.DuckDBPyConnection:
    # DuckDB shares a database instance by path while a reader is alive. A query
    # that overlaps a swap needs its own instance to read the newly published file.
    with _reader_lock:
        path = path.resolve()
        try:
            info = path.stat()
        except OSError:
            # Preserve DuckDB's diagnostic for a missing or inaccessible store.
            identity = None
        else:
            identity = (info.st_dev, info.st_ino)
        if identity is not None and any(name == path and inode != identity for name, inode in _readers.values()):
            reader = duckdb.connect(":memory:")
            try:
                filename = str(path).replace("'", "''")
                reader.execute(f"ATTACH '{filename}' AS published (READ_ONLY)")
                reader.execute("USE published")
                if guarded:
                    reader.execute("SET enable_external_access = false")
                    reader.execute("SET lock_configuration = true")
            except BaseException:
                reader.close()
                raise
            _isolated.add(reader)
            return reader
        reader = duckdb.connect(
            str(path), read_only=True,
            config={"enable_external_access": "false", "lock_configuration": "true"} if guarded else {},
        )
        _readers[reader] = (path, identity)
        return reader


def reader_cursor(reader: duckdb.DuckDBPyConnection) -> duckdb.DuckDBPyConnection:
    """A new cursor starts in the primary database, even after USE on its parent."""
    cursor = reader.cursor()
    if reader in _isolated:
        try:
            cursor.execute("USE published")
        except BaseException:
            cursor.close()
            raise
    return cursor


def open_store_reader(store_dir: Path, *, guarded: bool, mode=None, rebuild=None) -> duckdb.DuckDBPyConnection:
    """Open compatible read-only connections for overlapping store queries."""
    budget = current_budget.get()
    if budget is not None:
        budget.remaining()
    reader = _connect_reader(store_file(store_dir), guarded)
    _rebuilds[reader] = rebuild or rebuild_command(store_dir)
    if mode is not None:
        try:
            check_mode(reader, mode)
        except Exception:
            reader.close()
            raise
    if budget is not None:
        budget.readers.append(reader)
        try:
            budget.remaining()
        except TimeoutError:
            reader.close()
            raise
    return reader


def _create_schema(
    conn: duckdb.DuckDBPyConnection,
    name: str,
    dimension: int,
    query_prefix: str,
    document_prefix: str,
    mode: str,
) -> None:
    # STO-001 format 2. A missing speaker, time or date is stored as NULL (ING-002); only
    # display code shows Unknown. term_docs holds one keyword length row per item (SEM-002).
    extra = ", text_original VARCHAR NOT NULL, language VARCHAR NOT NULL" if mode == "english" else ""
    conn.execute(f"""
        CREATE TABLE store_info (key VARCHAR PRIMARY KEY, value VARCHAR NOT NULL);
        CREATE TABLE meetings (
            meeting_id VARCHAR PRIMARY KEY,
            title VARCHAR NOT NULL,
            date VARCHAR,
            participants VARCHAR[] NOT NULL,
            duration_seconds BIGINT,
            summary VARCHAR NOT NULL,
            metadata VARCHAR[] NOT NULL,
            segment_ids VARCHAR[] NOT NULL,
            source_file VARCHAR NOT NULL,
            source_sha256 VARCHAR NOT NULL,
            duplicate_of VARCHAR,
            embedding FLOAT[{dimension}] NOT NULL
        );
        CREATE TABLE segments (
            segment_id VARCHAR PRIMARY KEY,
            meeting_id VARCHAR NOT NULL,
            position INTEGER NOT NULL,
            start_seconds BIGINT,
            last_start_seconds BIGINT,
            speakers VARCHAR[] NOT NULL,
            window_ids VARCHAR[] NOT NULL,
            utterance_ids VARCHAR[] NOT NULL,
            text VARCHAR NOT NULL,
            embedding FLOAT[{dimension}] NOT NULL
        );
        CREATE TABLE windows (
            window_id VARCHAR PRIMARY KEY,
            meeting_id VARCHAR NOT NULL,
            segment_id VARCHAR NOT NULL,
            position INTEGER NOT NULL,
            first_utterance VARCHAR NOT NULL,
            last_utterance VARCHAR NOT NULL,
            start_seconds BIGINT,
            speakers VARCHAR[] NOT NULL,
            header VARCHAR NOT NULL,
            text VARCHAR NOT NULL,
            embedding FLOAT[{dimension}] NOT NULL
        );
        CREATE TABLE utterances (
            utterance_id VARCHAR PRIMARY KEY,
            meeting_id VARCHAR NOT NULL,
            segment_id VARCHAR NOT NULL,
            window_ids VARCHAR[] NOT NULL,
            position INTEGER NOT NULL,
            speaker VARCHAR,
            start_seconds BIGINT,
            end_seconds DOUBLE,
            source_line INTEGER,
            text VARCHAR NOT NULL,
            embedding FLOAT[{dimension}] NOT NULL{extra}
        );
        CREATE TABLE terms (
            item_type VARCHAR NOT NULL,
            item_id VARCHAR NOT NULL,
            term VARCHAR NOT NULL,
            tf INTEGER NOT NULL
        );
        CREATE TABLE term_docs (
            item_type VARCHAR NOT NULL,
            item_id VARCHAR NOT NULL,
            meeting_id VARCHAR NOT NULL,
            length INTEGER NOT NULL
        );
    """)
    conn.executemany(
        "INSERT INTO store_info VALUES (?, ?)",
        [
            ("format_version", FORMAT_VERSION),
            ("language.mode", mode),
            ("embedder", name),
            ("dimension", str(dimension)),
            ("query_prefix", query_prefix),
            ("document_prefix", document_prefix),
        ],
    )


Embedder = HashEmbedder | Model2VecEmbedder | OpenAIEmbedder
Backend = type[HashEmbedder] | type[Model2VecEmbedder] | type[OpenAIEmbedder]


def create_store_schema(
    conn: duckdb.DuckDBPyConnection, identity: Embedder | Backend, remote_role: RoleConfig | None, mode="multilingual"
) -> None:
    """Create a format 2 store for one embedder identity (a loaded embedder or a local backend)."""
    prefixes = (
        (
            remote_role.options.get("query_prefix", ""),
            remote_role.options.get("document_prefix", ""),
        )
        if remote_role is not None
        else ("", "")
    )
    _create_schema(conn, identity.name, identity.dimension, *prefixes, mode)


def check_store_identity(
    metadata: dict[str, str],
    label: str,
    backend: Backend,
    remote_role: RoleConfig | None,
    *,
    command: str = "mnv ingest",
    rebuild: str | None = None,
) -> int | None:
    """Refuse a store of another format or embedder; return the stored openai width or None."""
    # STO-001 "An old store": refused before any embedder check or model load (D-06).
    found = metadata.get("format_version", "unknown")
    if found != FORMAT_VERSION:
        raise StoreError(
            Diagnostic("unsupported layer store format {}: delete {} and rebuild it with {}", found, label, Diagnostic(command))
        )
    stored_name = metadata.get("embedder", "unknown")
    stored_width = None
    if remote_role is not None:
        stored_width = openai_store_dimension(
            stored_name, metadata.get("dimension"), remote_role, rebuild=rebuild,
        )
        # D-04: the prefixes are part of the embedder identity. Checked once, before
        # the unchanged check and before any provider request, so an unchanged
        # source is refused too and no text leaves for a store that is refused.
        for key in ("document_prefix", "query_prefix"):
            stored = metadata.get(key)
            configured = remote_role.options.get(key, "")
            if stored != configured:
                raise StoreMismatch(
                    Diagnostic("store uses {} {}, but configuration sets {} {}", Diagnostic(key), repr(stored), Diagnostic(key), repr(configured)),
                    rebuild=rebuild,
                )
    elif stored_name != backend.name:
        raise StoreMismatch(
            Diagnostic("store uses {}, but selected {}", stored_name, backend.name), rebuild=rebuild
        )
    if remote_role is None and metadata.get("dimension") != str(backend.dimension):
        raise StoreError(Diagnostic("cannot add layers for {} to this store", backend.name))
    return stored_width


def load_embedder(
    alias: str,
    backend: Backend,
    remote_role: RoleConfig | None,
    resources: ExitStack,
    stored_width: int | None,
    *,
    new_store: bool = False,
    local_files_only: bool = False,
) -> Embedder:
    """Load the selected embedder; a remote one is closed with `resources`."""
    if remote_role is None:
        if backend is MultilingualEmbedder and new_store and not local_files_only:
            return MultilingualEmbedder.for_new_store()
        return get_embedder(alias, local_files_only=local_files_only)
    embedder = resources.enter_context(closing(OpenAIEmbedder(remote_role)))
    if stored_width is not None and embedder.dimension != stored_width:
        raise StoreError(
            Diagnostic("store uses dimension {}, but provider returned dimension {}", stored_width, embedder.dimension)
        )
    return embedder


def delete_meeting(conn: duckdb.DuckDBPyConnection, meeting_id: str) -> None:
    """Delete every row of one meeting from a format 2 store."""
    conn.execute("DELETE FROM store_info WHERE key = ?", [SOURCE_PREFIX + meeting_id])
    conn.execute("DELETE FROM store_info WHERE key = ?", [DOC_DATE_PREFIX + meeting_id])
    conn.execute("DELETE FROM store_info WHERE key = ?", [FAILED_PREFIX + meeting_id])
    conn.execute("DELETE FROM store_info WHERE key = ?", [POLICY_PREFIX + meeting_id])
    # terms has no meeting id, so its rows go through term_docs. Never match by
    # id prefix: meeting `a` would take the rows of meeting `a#b`.
    conn.execute(
        "DELETE FROM terms WHERE (item_type, item_id) IN "
        "(SELECT item_type, item_id FROM term_docs WHERE meeting_id = ?)",
        [meeting_id],
    )
    tables = {row[0] for row in conn.execute("SHOW TABLES").fetchall()}
    if "active_sources" in tables:
        conn.execute("DELETE FROM active_sources WHERE meeting_id = ?", [meeting_id])
    if "segment_notes" in tables:
        conn.execute(
            "DELETE FROM segment_notes WHERE segment_id IN "
            "(SELECT segment_id FROM segments WHERE meeting_id = ?)", [meeting_id],
        )
    if "meeting_notes" in tables:
        conn.execute("DELETE FROM meeting_notes WHERE meeting_id = ?", [meeting_id])
    if "items" in tables:
        conn.execute("DELETE FROM items WHERE meeting_id = ?", [meeting_id])
    if "enrichment_state" in tables:
        conn.execute("DELETE FROM enrichment_state WHERE meeting_id = ?", [meeting_id])
    for table in ("term_docs", "windows", "utterances", "segments", "meetings"):
        conn.execute(f"DELETE FROM {table} WHERE meeting_id = ?", [meeting_id])


def _parse(source: Path, meeting_id: str, raw: bytes, limits: Limits) -> Transcript:
    try:
        transcript = parse_transcript_bytes(raw, filename=source.name, meeting_id=meeting_id, limits=limits)
    except ReaderRefusal:
        raise
    except EmptyTranscriptError as exc:
        raise StoreError(Diagnostic("cannot read {}: no utterances", source.name)) from exc
    except UnicodeError as exc:
        raise StoreError(Diagnostic("cannot read {}: invalid UTF-8", source.name)) from exc
    except ValueError as exc:
        raise StoreError(Diagnostic("cannot read {}: invalid transcript data", source.name)) from exc
    return transcript


def insert_meeting(
    conn: duckdb.DuckDBPyConnection,
    meeting_id: str,
    transcript: Transcript,
    *,
    source_file: str,
    digest: str,
    embedder: Embedder,
    settings: LayerSettings,
    duplicate_of: str | None = None,
    translation_failed: bool = False,
    stored: StoredLayers = NO_STORED_LAYERS,
) -> str:
    """Build and insert one meeting's layers; return its STO-001 output line."""
    try:
        layers = build_meeting_layers(meeting_id, transcript, embedder, settings, stored)
    except SegmentCountError as exc:
        raise StoreError(Diagnostic("{}: {}", meeting_id, exc)) from exc
    except (ValueError, RuntimeError) as exc:
        # The reader refuses a file without a nonblank utterance (SRC-009), so this is a
        # layer build failure.
        raise StoreError(Diagnostic("{}: cannot build layers", source_file)) from exc

    meeting = layers.meeting
    conn.execute(
        "INSERT INTO meetings VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        [
            meeting.meeting_id,
            meeting.title,
            meeting.date,
            meeting.participants,
            meeting.duration_seconds,
            meeting.summary,
            meeting.metadata,
            meeting.segment_ids,
            source_file,
            digest,
            # Linked by collections (COL-004); mnv ingest passes None (D-03).
            duplicate_of,
            meeting.embedding.tolist(),
        ],
    )
    conn.executemany(
        "INSERT INTO segments VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        [
            (
                item.segment_id,
                item.meeting_id,
                item.position,
                item.start_seconds,
                item.last_start_seconds,
                item.speakers,
                item.window_ids,
                item.utterance_ids,
                item.text,
                item.embedding.tolist(),
            )
            for item in layers.segments
        ],
    )
    conn.executemany(
        "INSERT INTO windows VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        [
            (
                item.window_id,
                item.meeting_id,
                item.segment_id,
                item.position,
                item.first_utterance,
                item.last_utterance,
                item.start_seconds,
                item.speakers,
                item.header,
                item.text,
                item.embedding.tolist(),
            )
            for item in layers.windows
        ],
    )
    if translation_failed:
        conn.execute("INSERT INTO store_info VALUES (?, ?)", [FAILED_PREFIX + meeting_id, "1"])
    translated = layers.utterances[0].text_original is not None
    columns = (
        "utterance_id, meeting_id, segment_id, window_ids, position, speaker, "
        "start_seconds, end_seconds, source_line, text, embedding"
    )
    placeholders = "?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?"
    if translated:
        conn.execute(
            "INSERT INTO store_info VALUES (?, ?)", [POLICY_PREFIX + meeting_id, TRANSLATION_POLICY]
        )
        columns += ", text_original, language"
        placeholders += ", ?, ?"
    conn.executemany(
        f"INSERT INTO utterances ({columns}) VALUES ({placeholders})",
        [
            (
                item.utterance_id,
                item.meeting_id,
                item.segment_id,
                item.window_ids,
                item.position,
                item.speaker,
                item.start_seconds,
                item.end_seconds,
                item.source_line,
                item.text,
                item.embedding.tolist(),
                *((item.text_original, item.language) if translated else ()),
            )
            for item in layers.utterances
        ],
    )
    conn.executemany("INSERT INTO terms VALUES (?, ?, ?, ?)", layers.terms)
    conn.executemany(
        "INSERT INTO term_docs VALUES (?, ?, ?, ?)",
        [
            (item_type, item_id, meeting.meeting_id, length)
            for item_type, item_id, length in layers.term_docs
        ],
    )
    return (
        f"{meeting.meeting_id}: {len(layers.utterances)} utterances, "
        f"{len(layers.windows)} windows, {len(layers.segments)} segments"
    )


def _links_to_legacy_index(path: Path) -> bool:
    return path.is_symlink() and path.resolve().name == LEGACY_INDEX_NAME


def _find_sources(path: Path, *, skipped: list[str] | None = None, caches: Collection[Path] = ()) -> list[Path]:
    # STO-001 with SRC-002: accepted types only, no leading dot, exact suffix case.
    try:
        if path.is_dir():
            sources = discover_files(
                path, lambda item: accepted(item.name, DEFAULT_SUFFIXES), skipped=skipped, recursive=True
            )
            # Check link targets after discovery has verified containment.
            sources = [source for source in sources if not _links_to_legacy_index(source)]
            blocked = {source for source in sources if in_cache(source, caches)}
            if skipped is not None:
                skipped.extend(source.name for source in sorted(blocked))
            sources = [source for source in sources if source not in blocked]
            if not sources:
                suffixes = Diagnostic(", ".join(DEFAULT_SUFFIXES))
                if skipped:
                    raise StoreError(
                        Diagnostic(
                            "no transcripts of an accepted type ({}) in {}. skipped: {}",
                            suffixes, path, skipped_names(skipped),
                        )
                    )
                raise StoreError(
                    Diagnostic("no transcripts of an accepted type ({}) in {}", suffixes, path)
                )
            return sources
        if path.is_file():
            check_input(path, caches)
            if not accepted(path.name, DEFAULT_SUFFIXES) or _links_to_legacy_index(path):
                raise StoreError(Diagnostic("not an accepted transcript type: {}", path))
            return [path]
    except OSError as exc:
        failed = Path(exc.filename) if exc.filename else path
        # Name the subfolder that failed, below the folder as the user typed it.
        root = path.resolve()
        if failed.is_relative_to(root):
            failed = path / failed.relative_to(root)
        raise StoreError(Diagnostic("cannot access transcripts at {}: {}", failed, exc.strerror)) from exc
    raise StoreError(Diagnostic("transcript file or directory not found: {}", path))


def _batch_sources(
    paths: list[Path], skipped: list[str], caches: Collection[Path]
) -> tuple[dict[Path, Path], set[Path]]:
    """Keep the widest supplied root for overlapping paths. Also return the files named directly."""
    sources = {}
    named = set()
    listings = {}
    for path in paths:
        found = _find_sources(path, skipped=skipped, caches=caches)
        root = source_path(path.resolve(), listings) if path.is_dir() else None
        for source in found:
            source = source_path(source, listings)
            if root is None:
                named.add(source)
            relative = source.relative_to(root or source.parent)
            if source not in sources or len(relative.parts) > len(sources[source].parts):
                sources[source] = relative
    return dict(sorted(sources.items(), key=lambda item: (item[0].name, item[1], item[0]))), named


def _check_same_names(sources: dict[Path, Path], known: dict[bytes, str]) -> None:
    """Refuse new files that differ from another file of the batch only in their type."""
    groups = {}
    for source in sources:
        groups.setdefault((source.parent, source.stem), []).append(source)
    for (_, stem), group in groups.items():
        # A stored path already has its id, so only the new files are in conflict.
        new = [source.name for source in group if canonical_key(source) not in known]
        if not new or len(group) == 1:
            continue
        if len(new) == len(group):
            raise StoreError(Diagnostic("duplicate meeting id: {}", stem))
        raise StoreError(Diagnostic("duplicate meeting id: {} (new: {})", stem, ", ".join(new)))


def _free_id(stem: str, relative: Path, key: str, reserved: set[str]) -> str:
    suffix = sha256(relative.as_posix().encode()).hexdigest()[:8]
    if f"{stem}-{suffix}" not in reserved:
        return f"{stem}-{suffix}"
    for width in range(8, len(key) + 1, 8):
        candidate = f"{stem}-{key[:width]}"
        if candidate not in reserved:
            return candidate
    # A store can also contain filenames that occupy every digest prefix.
    counter = 1
    while f"{stem}-{key}{counter:08x}" in reserved:
        counter += 1
    return f"{stem}-{key}{counter:08x}"


def _meeting_ids(
    conn, sources: dict[Path, Path], metadata: dict, initialize: bool, limits: Limits, store_dir: Path
):
    stored = stored_sources(conn)
    # An ID from an earlier ingest comes before one that a build assigned to the same file.
    known = {key: meeting_id for meeting_id, key in sorted(
        stored.items(), key=lambda item: (SOURCE_PREFIX + item[0] in metadata, item[0])
    )}
    _check_same_names(sources, known)
    existing = {}
    if not initialize:
        rows = conn.execute("SELECT meeting_id, source_sha256 FROM meetings")
        existing = dict(rows.fetchall())
    reserved = set(existing) | {source.stem for source in sources}
    legacy = {stem: digest for stem, digest in existing.items() if stem not in stored}
    # Old rows go to the files with their text first, so the order of the files does not matter.
    for source in sources:
        key, stem = canonical_key(source), source.stem
        if key not in known and stem in legacy and _read_source(source, limits)[1] == legacy[stem]:
            known[key] = stem
            del legacy[stem]
    assigned = {}
    warnings = []
    for source, relative in sources.items():
        key = canonical_key(source)
        stem = source.stem
        if key in known:
            meeting_id = known[key]
        elif stem not in existing:
            meeting_id = stem
        else:
            meeting_id = _free_id(stem, relative, key.hex(), reserved)
            if stem in legacy:
                warnings.append(
                    f"Kept {stem} and stored {meeting_id}. {stem} can be removed if it was "
                    f"an earlier version: mnv remove {stem} --store {shlex.quote(str(store_dir))}"
                )
        reserved.add(meeting_id)
        existing.setdefault(meeting_id, None)
        assigned[meeting_id] = source
    return assigned, warnings


def _read_source(source: Path, limits: Limits) -> tuple[bytes, str]:
    try:
        raw = read_bytes(source, limits)
    except OSError as exc:
        raise StoreError(Diagnostic("cannot read {}: {}", source.name, exc.strerror)) from exc
    return raw, sha256(raw).hexdigest()


def _prepare_group(
    group: list[tuple[str, Path, str, bool]], limits: Limits, translations: Translations, files_left: int
) -> dict[str, Transcript]:
    meetings = {}
    for meeting_id, source, expected, _ in group:
        raw, digest = _read_source(source, limits)
        if digest != expected:
            raise StoreError(Diagnostic("transcript changed during ingest: {}", source.name))
        meetings[meeting_id] = _parse(source, meeting_id, raw, limits)
        del raw
    return translations.prepare(meetings, files_left=files_left)


def stored_local_alias(metadata: dict[str, str], fallback: str) -> str:
    for alias in LOCAL_EMBEDDERS:
        if select_embedder(alias)[1].name == metadata.get("embedder"):
            return alias
    return fallback


def _write_store(
    conn: duckdb.DuckDBPyConnection,
    database: Path,
    sources: dict[Path, Path],
    embedder_name: str | None,
    *,
    store_dir: Path,
    named: set[Path],
    role: RoleConfig | None,
    initialize: bool,
    translations: Translations | None,
    settings: LayerSettings,
    limits: Limits,
    warnings: list[str] | None,
) -> tuple[list[str], bool]:
    """Add the meetings. Return the report and whether the store changed."""
    implicit = embedder_name is None and translations is not None and translations.config.uses_default_embedder
    if implicit:
        embedder_name = default_embedder(translations.config.language_mode)
    try:
        alias, backend = select_embedder(embedder_name, role=role)
    except ValueError as exc:
        raise StoreError(Diagnostic("{}", exc)) from exc
    remote_role = role if backend is OpenAIEmbedder else None
    rebuild = rebuild_command(database.parent)
    with ExitStack() as resources:
        embedder = None
        stored_width = None
        mode = translations.config.language_mode if translations else "multilingual"
        metadata = {}
        if not initialize:
            mode = check_mode(conn, translations.config.requested_mode if translations else mode, rebuild)
            metadata = dict(conn.execute("SELECT key, value FROM store_info").fetchall())
            if implicit:
                alias, backend = select_embedder(stored_local_alias(metadata, alias))
            stored_width = check_store_identity(
                metadata, database.as_posix(), backend, remote_role, rebuild=rebuild
            )

        replaying = bool(translations and translations.recording and not translations.recording.record)
        if replaying and remote_role:
            raise StoreError(Diagnostic("replay requires a local embedder. Use --embedder hash"))
        assigned, notices = _meeting_ids(conn, sources, metadata, initialize, limits, store_dir)
        stored = stored_sources(conn)
        report = {}
        changed = initialize

        def store_meeting(meeting_id: str, source: Path, digest: str, replacing: bool, transcript: Transcript):
            nonlocal embedder, changed
            changed = True
            if embedder is None:
                embedder = load_embedder(
                    alias, backend, remote_role, resources, stored_width,
                    new_store=initialize, local_files_only=replaying,
                )
                if initialize:
                    create_store_schema(conn, embedder, remote_role, mode)
            if replacing:
                delete_meeting(conn, meeting_id)
            conn.execute("INSERT INTO store_info VALUES (?, ?)", [SOURCE_PREFIX + meeting_id, canonical_key(source).hex()])
            report[meeting_id] = insert_meeting(
                conn, meeting_id, transcript, source_file=source.name, digest=digest,
                embedder=embedder, settings=settings,
                translation_failed=bool(translations and meeting_id in translations.failed_meetings),
            )

        # English progress needs the number of changed files before the first group.
        # Keep only paths and digests across groups, and verify each file on re-read.
        changes = []
        for meeting_id, source in assigned.items():
            raw, digest = _read_source(source, limits)
            previous = None if initialize else conn.execute(
                "SELECT source_sha256 FROM meetings WHERE meeting_id = ?", [meeting_id]
            ).fetchone()
            refresh = mode == "english" and (
                metadata.get(POLICY_PREFIX + meeting_id) != TRANSLATION_POLICY
                or bool(translations and translations.recording)
            )
            learn_path = previous is not None and SOURCE_PREFIX + meeting_id not in metadata
            if learn_path and previous != (digest,) and meeting_id not in stored:
                raise StoreError(Diagnostic("transcript changed during ingest: {}", source.name))
            if previous == (digest,) and FAILED_PREFIX + meeting_id not in metadata and not refresh:
                if learn_path:
                    changed = True
                    conn.execute(
                        "INSERT INTO store_info VALUES (?, ?)", [SOURCE_PREFIX + meeting_id, canonical_key(source).hex()]
                    )
                report[meeting_id] = f"{meeting_id}: unchanged"
            elif mode == "english":
                changes.append((meeting_id, source, digest, previous is not None))
            else:
                store_meeting(meeting_id, source, digest, previous is not None, _parse(source, meeting_id, raw, limits))
            del raw

        if translations and mode == "english":
            for start in range(0, len(changes), ENGLISH_GROUP_SIZE):
                group = changes[start:start + ENGLISH_GROUP_SIZE]
                files_left = len(changes) - start - len(group)
                meetings = _prepare_group(group, limits, translations, files_left)
                for meeting_id, source, digest, replacing in group:
                    store_meeting(meeting_id, source, digest, replacing, meetings[meeting_id])
                del meetings
        for meeting_id, source in assigned.items():
            changed |= remember(conn, meeting_id, canonical_key(source), named=source in named)
        lines = [report[meeting_id] for meeting_id in assigned]
        if translations and mode == "english" and translations.has_summary():
            lines.append(translations.summary())
        if warnings is not None:
            warnings.extend(notices)
        if remote_role is not None:
            cuts = embedder.cut_count if isinstance(embedder, OpenAIEmbedder) else 0
            lines.append(f"truncated inputs: {cuts}")
    return lines, changed


def ingest(
    path: Path | list[Path],
    store_dir: Path,
    embedder_name: str | None = None,
    *,
    role: RoleConfig | None = None,
    layers: LayerSettings = DEFAULT_SETTINGS,
    config: Config | None = None,
    replay: Path | None = None,
    record: Path | None = None,
    skipped: list[str] | None = None,
    warnings: list[str] | None = None,
    limits: Limits = DEFAULT_LIMITS,
) -> list[str]:
    from mnv.build import StoreUnchanged, build_lock, clear_removals, reachable_stores, staged_store
    from mnv.manifest import named_digests, removed_paths, restore, writer_lock

    discovered_skips = [] if skipped is None else skipped
    caches = cache_roots(config, store_dir) if config else {store_dir / ".translations"}
    sources, named = _batch_sources([path] if isinstance(path, Path) else path, discovered_skips, caches)
    destination = store_file(store_dir)
    try:
        lock = writer_lock(config.data_dir, locked=[store_dir]) if config else nullcontext()
        # Initial imports can stage independently. The hard link selects the
        # winner while the shared lock keeps removal and updates out.
        creating = config is None and not destination.exists()
        store_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
        with build_lock(store_dir, standalone=True, creating=creating), lock:
            matches = removed_paths(config, sources) if config else {}
            if destination.exists():
                if not os.access(destination, os.W_OK):
                    raise StoreError(Diagnostic("cannot save {}: the file is read-only", destination))
                take_over_log(destination)
            blocked, stored = set(), set()
            if destination.exists() and sources.keys() - named:
                with closing(duckdb.connect(str(destination), read_only=True)) as reader:
                    blocked = removed_sources(reader)
                    stored = set(stored_sources(reader).values())
            # A record by ID alone says nothing about a file that the store knows by its path. The manifest
            # of this folder says nothing about a file that another folder restored in this store.
            removed = [source for source in sources if source not in named and (
                (key := canonical_key(source)) in blocked
                or (key not in stored and (source in matches or id_key(source.stem) in blocked)))]
            sources = {source: relative for source, relative in sources.items() if source not in removed}
            if not sources:
                return [f"{source.stem}: removed" for source in removed]
            if config and named:
                named_sources = named_digests(config, named)
                reachable, unread = reachable_stores(config, store_dir)
            translations = Translations(config, store_dir / ".translations", replay, record) if config else None
            if not creating and destination.exists():
                # A program that reads the store keeps the old file and does not stop the import.
                with suppress(StoreUnchanged), staged_store(destination) as conn:
                    lines, changed = _write_store(
                        conn, destination, sources, embedder_name, role=role, initialize=False, named=named,
                        store_dir=store_dir, settings=layers, translations=translations, limits=limits,
                        warnings=warnings,
                    )
                    if not changed:
                        raise StoreUnchanged
            else:
                with TemporaryDirectory(prefix=".layers-", dir=store_dir) as private_dir:
                    staged = Path(private_dir) / STORE_FILE
                    # Closing the connection rolls back any unfinished transaction.
                    with closing(duckdb.connect(str(staged))) as conn:
                        conn.begin()
                        lines, _ = _write_store(
                            conn, staged, sources, embedder_name, role=role, initialize=True, named=named,
                            store_dir=store_dir, settings=layers, translations=translations, limits=limits,
                            warnings=warnings,
                        )
                        conn.commit()
                    # A hard link publishes without overwriting a competing import.
                    try:
                        os.link(staged, destination)
                    except FileExistsError as exc:
                        raise StoreError(
                            Diagnostic("cannot publish {}: destination already exists", destination)
                        ) from exc
            if config and named:
                restore(config, named_sources)
            lines.extend(f"{source.stem}: removed" for source in removed)
        if config and named:
            # The other stores take their own locks.
            clear_removals(config, named_sources, reachable)
            if warnings is not None:
                warnings.extend(unread)
    except (ModelLoadError, ProviderError) as exc:
        raise StoreError(Diagnostic("{}", exc)) from exc
    except OSError as exc:
        raise StoreError(Diagnostic("cannot save {}: {}", destination, exc.strerror)) from exc
    except duckdb.Error as exc:
        raise StoreError(Diagnostic("cannot write layer store {}", destination)) from exc

    if warnings is not None and translations and translations.missing_extra:
        warnings.append(translations.missing_warning())
    if skipped is None:
        lines[:0] = [format_line("skipped", "ingest", name) for name in discovered_skips]
    return [*lines, f"saved: {destination.as_posix()}"]
