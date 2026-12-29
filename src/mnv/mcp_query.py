"""Schema, embedding and display helpers for the layer store."""

from collections.abc import Callable
from contextlib import closing

import duckdb

from mnv.config import RoleConfig
from mnv.embeddings import ModelLoadError, get_embedder
from mnv.providers import ProviderError
from mnv.semantic import load_openai_store_embedder, read_stored_embedder, read_stored_prefixes
from mnv.store import StoreError

# D-12: every table of a format 2 store, in catalogue order, each column described. A format 1
# store has a subset of these tables and columns, so the same descriptions cover it (D-16).
_COLUMN_DESCRIPTIONS = {
    "meetings": {
        "meeting_id": "Meeting ID derived from the transcript filename.",
        "title": "Meeting title as displayed to readers.",
        "date": "ISO date the transcript reader found (header, filename or Drive time).",
        "participants": "Distinct speakers in order of first appearance.",
        "duration_seconds": "Offset in seconds of the last utterance that has a time.",
        "summary": "Representative utterances in chronological order.",
        "metadata": "Header lines of the transcript, in file order.",
        "segment_ids": "IDs of the meeting's segments in chronological order.",
        "source_file": "Original transcript filename including its extension.",
        "source_sha256": "SHA-256 digest of the original transcript bytes.",
        "duplicate_of": "ID of the meeting this one duplicates; NULL unless a duplicate is linked.",
        "embedding": "Embedding of the meeting title and summary.",
    },
    "segments": {
        "segment_id": "Unique segment ID within the store.",
        "meeting_id": "ID of the parent meeting.",
        "position": "One-based chronological position within the meeting.",
        "start_seconds": "Offset in seconds of the segment's first utterance.",
        "last_start_seconds": "Offset in seconds of the segment's last utterance.",
        "speakers": "Distinct speakers in order of first appearance in the segment.",
        "window_ids": "IDs of the segment's windows in order.",
        "utterance_ids": "IDs of the segment's utterances in chronological order.",
        "text": "Text of the segment's utterances joined in chronological order.",
        "embedding": "Mean of the segment's window embeddings, scaled to unit length.",
    },
    "windows": {
        "window_id": "Unique window ID within the store.",
        "meeting_id": "ID of the parent meeting.",
        "segment_id": "ID of the parent segment.",
        "position": "One-based position of the window within the meeting.",
        "first_utterance": "ID of the window's first utterance.",
        "last_utterance": "ID of the window's last utterance.",
        "start_seconds": "Offset in seconds of the window's first utterance.",
        "speakers": "Distinct speakers in order of first appearance in the window.",
        "header": "'<title> | <date> | <speakers>'; embedded and keyword-indexed, not returned.",
        "text": "Utterance texts of whole speaker turns, each prefixed with its speaker.",
        "embedding": "Embedding of the header, a newline and the text.",
    },
    "utterances": {
        "utterance_id": "Unique utterance ID within the store.",
        "meeting_id": "ID of the parent meeting.",
        "segment_id": "ID of the parent segment.",
        "window_ids": "IDs of the windows that hold this utterance, in order.",
        "position": "One-based position among nonblank utterances in transcript order.",
        "speaker": "Speaker name or label from the transcript.",
        "start_seconds": "Offset in seconds from the start of the meeting.",
        "end_seconds": "End offset in seconds when the transcript gives one.",
        "source_line": "One-based line in the decoded file where the utterance starts; NULL for JSON.",
        "text": "Transcript text for this utterance.",
        "embedding": "Embedding of the utterance text.",
        "text_original": "Original words in English mode.",
        "language": "Detected source language in English mode.",
    },
    "terms": {
        "item_type": "Type of the indexed item: window, utterance, segment or meeting.",
        "item_id": "ID of the indexed item.",
        "term": "Keyword token, lower-cased with accents removed.",
        "tf": "Number of times the term occurs in the item's keyword text.",
    },
    "term_docs": {
        "item_type": "Type of the indexed item: window, utterance, segment or meeting.",
        "item_id": "ID of the indexed item.",
        "meeting_id": "ID of the meeting the item belongs to.",
        "length": "Number of keyword tokens in the item's keyword text.",
    },
    "store_info": {
        "key": "Setting name: format_version, embedder, dimension, query_prefix, document_prefix.",
        "value": "Persisted value of the setting as text.",
    },
    "active_sources": {
        "meeting_id": "ID of the stored meeting.",
        "source_digest": "Digest of the source identity.",
        "synced": "Whether the identity comes from a synced source.",
    },
    "removed_meetings": {
        "source_digest": "Digest of the removed source identity.",
        "id_digest": "Digest of the removed meeting ID.",
        "managed": "Whether the manifest controls restoration.",
    },
    "segment_notes": {
        "segment_id": "Segment covered by the notes.",
        "title": "Generated segment title.",
        "summary": "Generated summary of the segment.",
    },
    "meeting_notes": {
        "meeting_id": "Meeting covered by the notes.",
        "summary": "Generated summary of the meeting.",
    },
    "enrichment_state": {
        "meeting_id": "Meeting with published enrichment.",
        "cache_digest": "Digest of the cached enrichment inputs.",
    },
    "items": {
        "item_id": "Unique enriched item ID.",
        "meeting_id": "Meeting containing the cited passage.",
        "segment_id": "Segment containing the cited passage.",
        "type": "Decision, commitment or quote.",
        "first_utterance": "First cited utterance number.",
        "last_utterance": "Last cited utterance number, inclusive.",
        "speaker": "Speaker named in the item, if known.",
        "fields": "Structured details for the item type.",
        "text": "Text indexed for retrieval.",
        "embedding": "Vector representation of the indexed text.",
    },
}

_EXAMPLES = (
    (
        "Which utterance best matches 'batch job opened a connection per row'?",
        (
            "SELECT utterance_id FROM utterances ORDER BY "
            "array_cosine_similarity(embedding, embed('batch job opened a connection per row')) "
            "DESC LIMIT 1"
        ),
    ),
    (
        "How many times did Priya speak in each meeting where she spoke?",
        (
            "SELECT m.meeting_id, m.title, count(*) AS n FROM utterances u "
            "JOIN meetings m USING (meeting_id) "
            "WHERE u.speaker = 'Priya' GROUP BY m.meeting_id, m.title ORDER BY m.title, m.meeting_id"
        ),
    ),
    ("How many meetings are in the store?", "SELECT count(*) AS n FROM meetings"),
)


def embedding_dimension(conn: duckdb.DuckDBPyConnection) -> int:
    rows = conn.execute("SELECT value FROM store_info WHERE key = 'dimension'").fetchall()
    if rows:
        try:
            dimension = int(rows[0][0])
        except ValueError as exc:
            raise StoreError("invalid embedding dimension in store") from exc
        if dimension > 0 and str(dimension) == rows[0][0]:
            return dimension
    raise StoreError("invalid embedding dimension in store")


def schema_catalogue(conn: duckdb.DuckDBPyConnection) -> dict[str, object]:
    """Read the current layer catalogue using application-owned SQL."""
    embedder, _ = read_stored_embedder(conn)
    dimension = embedding_dimension(conn)
    present = {
        name for (name,) in conn.execute(
            "SELECT table_name FROM duckdb_tables() "
            "WHERE database_name = current_database() AND schema_name = 'main'"
        ).fetchall()
    }
    tables = {}
    for table, descriptions in _COLUMN_DESCRIPTIONS.items():
        if table not in present:
            continue  # a format 1 store has no windows or keyword tables (D-16)
        columns = conn.execute(f"DESCRIBE {table}").fetchall()
        [(row_count,)] = conn.execute(f"SELECT count(*) FROM {table}").fetchall()
        undescribed = [name for name, *_ in columns if name not in descriptions]
        if undescribed:
            raise StoreError(f"undescribed column {table}.{undescribed[0]} in store")
        tables[table] = {
            "columns": [
                {"name": name, "type": data_type, "description": descriptions[name]}
                for name, data_type, *_ in columns
            ],
            "row_count": row_count,
        }

    return {
        "tables": tables,
        "embedder": {"name": embedder, "dimension": dimension},
        "functions": [
            {
                "name": "embed",
                "signature": f"embed(text VARCHAR) -> FLOAT[{dimension}]",
                "description": "Embed constant text with the backend used to build this store.",
            },
            {
                "name": "array_cosine_similarity",
                "signature": f"array_cosine_similarity(FLOAT[{dimension}], FLOAT[{dimension}])",
                "description": "Compare two vectors by cosine similarity, with higher closer.",
            },
        ],
        "examples": [{"question": question, "sql": sql} for question, sql in _EXAMPLES],
    }


def make_query_embedder(
    conn: duckdb.DuckDBPyConnection, *, role: RoleConfig | None = None,
) -> tuple[int, Callable[[str], list[float]]]:
    """Return the dimension and a lazy embedding callback for a guarded query."""
    name, alias = read_stored_embedder(conn)
    dimension = embedding_dimension(conn)
    prefixes = read_stored_prefixes(conn) if alias == "openai" else None
    backend = None

    def embed(text: str) -> list[float]:
        nonlocal backend
        try:
            if alias == "openai":
                with closing(load_openai_store_embedder(
                    name, str(dimension), role, prefixes=prefixes,
                )) as remote:
                    return remote.embed_query(text).tolist()
            if backend is None:
                backend = get_embedder(alias)
            return backend.embed_query(text).tolist()
        except (ModelLoadError, ProviderError) as exc:
            raise StoreError(str(exc)) from exc

    return dimension, embed


def format_cell(value: object) -> object:
    """Abbreviate long float vectors while preserving ordinary list cells."""
    if (
        isinstance(value, (list, tuple))
        and len(value) > 16
        and all(isinstance(element, float) for element in value)
    ):
        return f"<vector {len(value)}>"
    return value
