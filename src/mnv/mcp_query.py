"""Schema, embedding and display helpers for the layer store."""

from collections.abc import Callable
from contextlib import closing

import duckdb

from mnv.config import RoleConfig
from mnv.embeddings import ModelLoadError, get_embedder
from mnv.providers import ProviderError
from mnv.semantic import load_openai_store_embedder, read_stored_embedder
from mnv.store import StoreError

_COLUMN_DESCRIPTIONS = {
    "meetings": {
        "meeting_id": "Meeting ID derived from the transcript filename.",
        "title": "Meeting title as displayed to readers.",
        "date": "ISO date derived from the meeting ID, when available.",
        "participants": "Distinct speakers in order of first appearance.",
        "duration_seconds": "Offset in seconds of the meeting's last utterance.",
        "summary": "Representative utterances in chronological order.",
        "segment_ids": "IDs of the meeting's segments in chronological order.",
        "source_file": "Original transcript filename including its extension.",
        "source_sha256": "SHA-256 digest of the original transcript bytes.",
        "embedding": "Embedding of the meeting title and summary.",
    },
    "segments": {
        "segment_id": "Unique segment ID within the store.",
        "meeting_id": "ID of the parent meeting.",
        "position": "One-based chronological position within the meeting.",
        "start_seconds": "Offset in seconds of the segment's first utterance.",
        "last_start_seconds": "Offset in seconds of the segment's last utterance.",
        "speakers": "Distinct speakers in order of first appearance in the segment.",
        "utterance_ids": "IDs of the segment's utterances in chronological order.",
        "text": "Text of the segment's utterances joined in chronological order.",
        "embedding": "Embedding of the segment text.",
    },
    "utterances": {
        "utterance_id": "Unique utterance ID within the store.",
        "meeting_id": "ID of the parent meeting.",
        "segment_id": "ID of the parent segment.",
        "position": "One-based position among nonblank utterances in transcript order.",
        "speaker": "Speaker name or label from the transcript.",
        "start_seconds": "Offset in seconds from the start of the meeting.",
        "text": "Transcript text for this utterance.",
        "embedding": "Embedding of the utterance text.",
    },
    "store_info": {
        "key": "Name of a store setting, such as embedder or dimension.",
        "value": "Persisted value of the setting as text.",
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
            "SELECT m.title, count(*) AS n FROM utterances u JOIN meetings m USING (meeting_id) "
            "WHERE u.speaker = 'Priya' GROUP BY m.title ORDER BY m.title"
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
    tables = {}
    for table, descriptions in _COLUMN_DESCRIPTIONS.items():
        columns = conn.execute(f"DESCRIBE {table}").fetchall()
        [(row_count,)] = conn.execute(f"SELECT count(*) FROM {table}").fetchall()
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
    backend = None

    def embed(text: str) -> list[float]:
        nonlocal backend
        try:
            if alias == "openai":
                with closing(load_openai_store_embedder(name, str(dimension), role)) as remote:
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
