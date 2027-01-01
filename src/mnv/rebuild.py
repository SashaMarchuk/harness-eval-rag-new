"""`mnv rebuild`: make a store again from its own rows (STO-005).

Requirement text: openspec/changes/one-store/specs/store/spec.md.

The new store is written next to the old one with the configured embedder and language mode,
checked against the old one, and swapped in with one rename. No source file is read. Only what
follows from the embedder, the format and the language mode is made again.
"""

import datetime
from collections import defaultdict
from contextlib import ExitStack, closing
from dataclasses import dataclass, replace
from operator import attrgetter, itemgetter
from pathlib import Path
from types import SimpleNamespace

import duckdb
import numpy as np

from mnv.build import BuildResult, _Embedders, embedder_name, staged_store, store_locks
from mnv.config import Config, ConfigError, RoleConfig
from mnv.diagnostics import Diagnostic
from mnv.embeddings import default_embedder, select_embedder
from mnv.enrich_store import create_items, insert_items
from mnv.find import store_directory
from mnv.ingest import Transcript, Utterance
from mnv.layers import StoredLayers, build_meeting_layers, window_places
from mnv.openai_embeddings import OpenAIEmbedder
from mnv.path_checks import child
from mnv.providers import ProviderError
from mnv.store import (
    DOC_DATE_PREFIX,
    ENGLISH_GROUP_SIZE,
    FAILED_PREFIX,
    FORMAT_VERSION,
    POLICY_PREFIX,
    SOURCE_PREFIX,
    Backend,
    Embedder,
    StoreError,
    check_mode,
    create_store_schema,
    insert_meeting,
    store_file,
    store_option,
    stored_local_alias,
    torn_log,
)
from mnv.translation import Translations

# Every table and column of a format 2 store, as (kept as stored, made again). The check after
# the copy compares the kept columns. A name that is not here stops the rebuild.
_LAYERS = {
    "meetings": (
        ("meeting_id", "title", "date", "participants", "duration_seconds", "metadata", "source_file",
         "source_sha256", "duplicate_of"),
        ("summary", "segment_ids", "embedding"),
    ),
    "utterances": (
        ("utterance_id", "meeting_id", "position", "speaker", "start_seconds", "end_seconds", "source_line"),
        ("segment_id", "window_ids", "text", "text_original", "language", "embedding"),
    ),
    "segments": ((), (
        "segment_id", "meeting_id", "position", "start_seconds", "last_start_seconds", "speakers",
        "window_ids", "utterance_ids", "text", "embedding",
    )),
    "windows": ((), (
        "window_id", "meeting_id", "segment_id", "position", "first_utterance", "last_utterance",
        "start_seconds", "speakers", "header", "text", "embedding",
    )),
    "terms": ((), ("item_type", "item_id", "term", "tf")),
    "term_docs": ((), ("item_type", "item_id", "meeting_id", "length")),
    "store_info": ((), ("key", "value")),
}
_ITEMS = ("item_id", "meeting_id", "segment_id", "type", "first_utterance", "last_utterance", "speaker",
          "fields", "text")
_COPIED = {
    "segment_notes": ("segment_id", "title", "summary"),
    "meeting_notes": ("meeting_id", "summary"),
    "enrichment_state": ("meeting_id", "cache_digest"),
    "active_sources": ("meeting_id", "source_digest"),
    "removed_meetings": ("source_digest", "id_digest", "managed"),
}
_TABLES = {
    **_LAYERS, "items": (_ITEMS, ("embedding",)), **{name: (columns, ()) for name, columns in _COPIED.items()},
}
# Columns that an older store or a multilingual store does not have.
_OPTIONAL = {("removed_meetings", "managed"), ("utterances", "text_original"), ("utterances", "language")}
_SETTINGS = {"format_version", "language.mode", "embedder", "dimension", "query_prefix", "document_prefix"}


@dataclass(frozen=True)
class _Old:
    """What the rebuild needs to know about the old store before it writes."""

    path: Path
    metadata: dict[str, str]
    mode: str
    tables: dict[str, set[str]]
    meetings: list[str]

    @property
    def original(self) -> str:
        return "text_original" if self.mode == "english" else "text"

    def untranslated(self, meeting_id: str) -> bool:
        return FAILED_PREFIX + meeting_id in self.metadata


def rebuild_store(config: Config, store: Path | None = None, collection: str | None = None) -> BuildResult:
    """Make one store again with the configured settings and swap it in when it is complete."""
    root = _select(config, store, collection)
    index = config.index_dir.resolve()
    # A build of any collection locks the index folder, also for a collection of an earlier configuration.
    shared = {index} & {root.resolve(), root.resolve().parent}
    with store_locks({root} | shared, config.data_dir):
        old = _inspect(store_file(root))
        mode = config.requested_mode or old.mode
        alias, backend, remote_role = _embedder(config, old, mode)
        # The cache of `mnv build` for a collection, of `mnv ingest` for any other store.
        cache = index if root.resolve().parent == index and root.name in config.collections else root
        translations = Translations(config, cache / ".translations")
        with ExitStack() as resources:
            embedders = _Embedders(alias, backend, remote_role, resources, new_store=True)
            lines = _write(old, mode, config, embedders, translations)
        result = BuildResult(lines)
        if mode == "english" and translations.has_summary():
            result.lines.append(translations.summary())
        if remote_role is not None:
            result.lines.append(f"truncated inputs: {embedders.cuts()}")
        if translations.missing_extra:
            result.warnings.append(translations.missing_warning("run mnv rebuild again"))
        result.lines.append(f"saved: {old.path.as_posix()}")
        return result


def _select(config: Config, store: Path | None, collection: str | None) -> Path:
    if collection is not None:
        if collection not in config.collections:
            raise ConfigError(Diagnostic("unknown collection {}", collection))
        root = child(config.index_dir, collection)
    else:
        root = store_directory(config, store)
    if not store_file(root).is_file():
        if store is None and collection is None and config.collections:
            raise StoreError(Diagnostic("choose one store with --collection NAME or --store DIR"))
        raise StoreError(
            Diagnostic("layer store missing at {}; run mnv ingest or mnv build first", store_file(root).as_posix())
        )
    # A store folder can be a link. Work on its target.
    return root.resolve() if root.is_symlink() else root


def _inspect(path: Path) -> _Old:
    """Refuse a store that the rebuild cannot copy in full, before anything is written or loaded."""
    label = path.as_posix()
    if path.is_symlink():
        raise StoreError(Diagnostic("store {} is a link. Put the database file itself into the folder", label))
    if path.with_suffix(".duckdb.wal").exists():
        # An import opens the store for writing and saves what an interrupted one left.
        raise StoreError(Diagnostic(
            "store {} has unsaved changes. Run mnv ingest with one of your files, the previous settings and "
            "{}, then repeat the rebuild. If they stay, {}", label, store_option(path.parent), torn_log(path),
        ))
    try:
        with closing(duckdb.connect(str(path), read_only=True)) as conn:
            metadata = dict(conn.execute("SELECT key, value FROM store_info").fetchall())
            found = metadata.get("format_version", "unknown")
            if found != FORMAT_VERSION:
                # STO-001: format 1 has no header lines, so only the source files give a full store.
                raise StoreError(Diagnostic(
                    "unsupported layer store format {}: delete {} and rebuild it with mnv ingest", found, label
                ))
            mode = check_mode(conn, None)
            tables = defaultdict(set)
            for schema, table, column in conn.execute(
                "SELECT schema_name, table_name, column_name FROM duckdb_columns() "
                "WHERE database_name = current_database() AND NOT internal"
            ).fetchall():
                tables[table if schema == "main" else f"{schema}.{table}"].add(column)
            _check_schema(tables, metadata, mode, label)
            meetings = [row[0] for row in conn.execute("SELECT meeting_id FROM meetings ORDER BY rowid").fetchall()]
    except duckdb.Error as exc:
        raise StoreError(Diagnostic("cannot read layer store {}", label)) from exc
    return _Old(path, metadata, mode, dict(tables), meetings)


def _check_schema(tables: dict[str, set[str]], metadata: dict[str, str], mode: str, label: str) -> None:
    for table in sorted(tables.keys() | _LAYERS.keys()):
        if table not in _TABLES or table not in tables:
            state = "unknown" if table in tables else "missing"
            raise StoreError(Diagnostic("cannot rebuild {}: {} table {}", label, Diagnostic(state), table))
        known = {column for columns in _TABLES[table] for column in columns}
        required = {column for column in known if (table, column) not in _OPTIONAL}
        if table == "utterances" and mode == "english":
            required = known
        for column in sorted(tables[table] ^ known):
            if column not in known or column in required:
                state = "missing" if column in known else "unknown"
                raise StoreError(
                    Diagnostic("cannot rebuild {}: {} column {}.{}", label, Diagnostic(state), table, column)
                )
    for key in sorted(metadata):
        if key not in _SETTINGS and not key.startswith(
            (SOURCE_PREFIX, DOC_DATE_PREFIX, FAILED_PREFIX, POLICY_PREFIX)
        ):
            raise StoreError(Diagnostic("cannot rebuild {}: unknown setting {}", label, key))


def _embedder(config: Config, old: _Old, mode: str) -> tuple[str, Backend, RoleConfig | None]:
    role = config.models["embed"]
    try:
        if config.uses_default_embedder:
            # RNK-003: with no embedder configured, a command uses the one that the store records.
            alias = stored_local_alias(old.metadata, "")
            if not alias:
                raise StoreError(Diagnostic(
                    "store uses {}. Set models.embed to rebuild it", old.metadata.get("embedder", "unknown")
                ))
            if mode != old.mode and alias == default_embedder(old.mode):
                alias = default_embedder(mode)
            return (*select_embedder(alias), None)
        alias, backend = select_embedder(embedder_name(config, "rebuild"), role=role)
    except (ValueError, ProviderError) as exc:
        raise StoreError(Diagnostic("{}", exc)) from exc
    return alias, backend, role if backend is OpenAIEmbedder else None


def _write(
    old: _Old, mode: str, config: Config, embedders: _Embedders, translations: Translations,
) -> list[str]:
    transcripts = _transcripts(old, mode, config, translations)
    changed = set()
    lines = []
    with staged_store(old.path, fresh=True) as conn:
        _attach(conn, old)
        # An empty store with a local embedder needs no model.
        embedder = embedders.get(None) if old.meetings or embedders.remote_role else embedders.backend
        create_store_schema(conn, embedder, embedders.remote_role, mode)
        if "items" in old.tables:
            create_items(conn, embedder.dimension)
        for meeting_id, transcript in transcripts.items():
            texts = conn.execute("SELECT text FROM old.utterances WHERE meeting_id = ? ORDER BY position", [meeting_id])
            same = texts.fetchall() == [(item.text,) for item in transcript.utterances]
            if not same:
                changed.add(meeting_id)
            lines.append(_insert(
                conn, old, meeting_id, transcript, embedder, config, keep_summary=same,
                failed=meeting_id in translations.failed_meetings,
            ))
        _copy(conn, old, mode)
        _check(conn, old, mode, changed)
    return lines


def _transcripts(
    old: _Old, mode: str, config: Config, translations: Translations
) -> dict[str, Transcript]:
    """Read, translate and check every meeting before the first embedding."""
    result = {}
    try:
        with closing(duckdb.connect(":memory:")) as conn:
            _attach(conn, old)
            for start in range(0, len(old.meetings), ENGLISH_GROUP_SIZE):
                group = old.meetings[start:start + ENGLISH_GROUP_SIZE]
                result.update((name, _read_transcript(conn, old, name, mode)) for name in group)
                if mode == "english":
                    # An English store keeps its translations. Only failed ones are tried again.
                    pending = {name: result[name] for name in group if old.mode != mode or old.untranslated(name)}
                    result.update(translations.prepare(pending, files_left=len(old.meetings) - start - len(group)))
            _check_layers(conn, old, config, result)
    except duckdb.Error as exc:
        raise StoreError(Diagnostic("cannot read layer store {}", old.path.as_posix())) from exc
    except (ProviderError, OSError) as exc:
        raise StoreError(Diagnostic("{}", exc)) from exc
    return result


def _attach(conn: duckdb.DuckDBPyConnection, old: _Old) -> None:
    filename = str(old.path.resolve()).replace("'", "''")
    conn.execute(f"ATTACH '{filename}' AS old (READ_ONLY)")


def _check_layers(
    conn: duckdb.DuckDBPyConnection, old: _Old, config: Config, transcripts: dict[str, Transcript]
) -> None:
    """Refuse a store that cannot be kept before the first embedding. No kept column depends on a vector."""
    zeros = SimpleNamespace(embed=lambda texts: np.zeros((len(texts), 1)))
    changed = [table for table in ("utterances", "items") if table in old.tables and conn.execute(
        f"SELECT 1 FROM old.{table} ANTI JOIN old.meetings USING (meeting_id) LIMIT 1").fetchone()]
    for meeting_id, transcript in transcripts.items():
        stored = StoredLayers(None, _stored_segments(conn, old, meeting_id))
        try:
            layers = build_meeting_layers(meeting_id, transcript, zeros, config.layers, stored)
        except (ValueError, RuntimeError) as exc:
            raise StoreError(Diagnostic("{}: {}", meeting_id, exc)) from exc
        for table, items in (("meetings", [layers.meeting]), ("utterances", layers.utterances)):
            kept = [name for name in _TABLES[table][0] if hasattr(items[0], name)]
            rows = conn.execute(f"SELECT {', '.join(kept)} FROM old.{table} WHERE meeting_id = ?", [meeting_id])
            if sorted(rows.fetchall(), key=itemgetter(0)) != sorted(map(attrgetter(*kept), items), key=itemgetter(0)):
                changed.append(table)
    if changed:
        raise StoreError(Diagnostic("cannot rebuild {}: {} would change", old.path.as_posix(), changed[0]))


def _read_transcript(
    conn: duckdb.DuckDBPyConnection, old: _Old, meeting_id: str, mode: str
) -> Transcript:
    """The transcript that the source file gave, from the rows of the store."""
    title, date, metadata = conn.execute(
        "SELECT title, date, metadata FROM old.meetings WHERE meeting_id = ?", [meeting_id]
    ).fetchone()
    try:
        day = None if date is None else datetime.date.fromisoformat(date)
    except ValueError:
        raise StoreError(
            Diagnostic("cannot read layer store {}: {} has an invalid date", old.path.as_posix(), meeting_id)
        ) from None
    translated = "text_original, language" if old.mode == "english" else "NULL, NULL"
    utterances = [
        Utterance(
            speaker, start, text, end_seconds=end, source_line=line, text_original=original, language=language
        )
        for speaker, start, text, end, line, original, language in conn.execute(
            f"SELECT speaker, start_seconds, text, end_seconds, source_line, {translated} "
            "FROM old.utterances WHERE meeting_id = ? ORDER BY position", [meeting_id],
        ).fetchall()
    ]
    if old.mode == "english" and mode != "english":
        utterances = [replace(item, text=item.text_original, text_original=None, language=None)
                      for item in utterances]
    return Transcript(title, utterances, header=tuple(metadata), date=day)


def _stored_segments(
    conn: duckdb.DuckDBPyConnection, old: _Old, meeting_id: str
) -> list[tuple[tuple[int, int], str | None]]:
    """The segments of a meeting when notes or items refer to them, else nothing.

    A note describes one part of the meeting, so new boundaries would put it on other text.
    """
    titles = {}
    if "segment_notes" in old.tables:
        titles = dict(conn.execute(
            "SELECT segment_id, n.title FROM old.segment_notes n JOIN old.segments s USING (segment_id) "
            "WHERE s.meeting_id = ?", [meeting_id],
        ).fetchall())
    used = bool(titles) or "items" in old.tables and conn.execute(
        "SELECT 1 FROM old.items WHERE meeting_id = ? LIMIT 1", [meeting_id]
    ).fetchone()
    if not used:
        return []
    rows = conn.execute(
        "SELECT w.segment_id, u.position FROM old.windows w "
        "JOIN old.utterances u ON u.utterance_id = w.first_utterance "
        "WHERE w.meeting_id = ? ORDER BY w.position", [meeting_id],
    ).fetchall()
    starts = {}
    for (segment_id, _), place in zip(rows, window_places([row[1] for row in rows]), strict=True):
        starts.setdefault(segment_id, place)
    return [(place, titles.get(segment_id)) for segment_id, place in starts.items()]


def _insert(
    conn: duckdb.DuckDBPyConnection, old: _Old, meeting_id: str, transcript: Transcript,
    embedder: Embedder, config: Config, *, keep_summary: bool, failed: bool,
) -> str:
    source_file, digest, duplicate_of, summary = conn.execute(
        "SELECT source_file, source_sha256, duplicate_of, summary FROM old.meetings WHERE meeting_id = ?",
        [meeting_id],
    ).fetchone()
    line = insert_meeting(
        conn, meeting_id, transcript, source_file=source_file, digest=digest, embedder=embedder,
        settings=config.layers, duplicate_of=duplicate_of, translation_failed=failed,
        stored=StoredLayers(summary if keep_summary else None, _stored_segments(conn, old, meeting_id)),
    )
    if "items" in old.tables:
        insert_items(conn, conn.execute(
            f"SELECT {', '.join(_ITEMS)} FROM old.items WHERE meeting_id = ? ORDER BY rowid", [meeting_id]
        ).fetchall(), embedder)
    return line


def _kept_settings(old: _Old, mode: str) -> tuple[str, ...]:
    # The marker of an older language rule stays, so the next ingest still applies the new rule.
    kept = (SOURCE_PREFIX, DOC_DATE_PREFIX)
    return (*kept, POLICY_PREFIX) if old.mode == mode == "english" else kept


def _copy(conn: duckdb.DuckDBPyConnection, old: _Old, mode: str) -> None:
    """Copy the rows that have nothing to do with the embedder or the language mode."""
    for prefix in _kept_settings(old, mode):
        conn.execute("DELETE FROM store_info WHERE starts_with(key, ?)", [prefix])
        conn.execute("INSERT INTO store_info SELECT key, value FROM old.store_info WHERE starts_with(key, ?)",
                     [prefix])
    for table, ddl in conn.execute(
        "SELECT table_name, sql FROM duckdb_tables() WHERE database_name = 'old'"
    ).fetchall():
        if table in _COPIED:
            conn.execute(ddl)
            columns = ", ".join(column for column in _COPIED[table] if column in old.tables[table])
            conn.execute(f"INSERT INTO {table} ({columns}) SELECT {columns} FROM old.{table} ORDER BY rowid")


def _check(conn: duckdb.DuckDBPyConnection, old: _Old, mode: str, changed: set[str]) -> None:
    """Compare what a rebuild keeps before the new store replaces the old one."""
    def same(what: str, before: str, after: str, *args: object) -> None:
        for first, second in ((before, after), (after, before)):
            if conn.execute(f"({first}) EXCEPT ALL ({second}) LIMIT 1", [*args, *args]).fetchone():
                raise StoreError(Diagnostic("cannot rebuild {}: {} would change", old.path.as_posix(), what))

    for table, columns in old.tables.items():
        kept = ", ".join(column for column in _TABLES[table][0] if column in columns)
        if kept:
            same(table, f"SELECT {kept} FROM old.{table}", f"SELECT {kept} FROM {table}")
    for prefix in _kept_settings(old, mode):
        query = "SELECT key, value FROM {}store_info WHERE starts_with(key, ?)"
        same("store_info", query.format("old."), query.format(""), prefix)
    original = "text_original" if mode == "english" else "text"
    same("utterance texts", f"SELECT utterance_id, {old.original} FROM old.utterances",
         f"SELECT utterance_id, {original} FROM utterances")
    unchanged = "FROM {}meetings WHERE meeting_id NOT IN (SELECT unnest(?::VARCHAR[]))"
    same("summaries", "SELECT meeting_id, summary " + unchanged.format("old."),
         "SELECT meeting_id, summary " + unchanged.format(""), sorted(changed))
    if old.mode == mode == "english" and conn.execute(
        "SELECT 1 FROM old.utterances o JOIN utterances n USING (utterance_id) "
        "WHERE o.text <> o.text_original AND (n.text, n.language) IS DISTINCT FROM (o.text, o.language) LIMIT 1"
    ).fetchone():
        raise StoreError(Diagnostic("cannot rebuild {}: translations would change", old.path.as_posix()))
    for table in ("segment_notes", "items"):
        # An entry of a segment that the old store has must still have its segment.
        if table in old.tables and conn.execute(
            f"SELECT 1 FROM old.{table} JOIN old.segments USING (segment_id) "
            "WHERE segment_id NOT IN (SELECT segment_id FROM segments) LIMIT 1"
        ).fetchone():
            raise StoreError(Diagnostic("cannot rebuild {}: {} would lose a segment", old.path.as_posix(), table))
