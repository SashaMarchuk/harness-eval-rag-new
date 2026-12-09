"""Rank stored transcript layers against a query embedding."""

from dataclasses import dataclass
from pathlib import Path

import duckdb
import numpy as np

from mnv.embeddings import HashEmbedder, Model2VecEmbedder, ModelLoadError, get_embedder
from mnv.store import STORE_FILE, StoreError, open_store_reader

_PROJECTIONS = {
    "segment": "SELECT segment_id, start_seconds, array_to_string(speakers, ', '), text, "
    "embedding, meeting_id, meeting_id, NULL, speakers FROM segments",
    "meeting": "SELECT meeting_id, 0, title, summary, embedding, meeting_id, NULL, NULL, "
    "participants FROM meetings",
    "utterance": "SELECT utterance_id, start_seconds, speaker, text, embedding, meeting_id, "
    "segment_id, speaker, NULL FROM utterances",
}
_BACKENDS = {HashEmbedder.name: "hash", Model2VecEmbedder.name: "model2vec"}


@dataclass(frozen=True)
class SemanticHit:
    layer: str
    item_id: str
    score: float
    start_seconds: int
    label: str
    text: str
    meeting_id: str
    parent_id: str | None
    speaker: str | None
    speakers: list[str] | None


def read_stored_embedder(conn: duckdb.DuckDBPyConnection) -> tuple[str, str]:
    """Return the store's canonical embedder name and its local backend alias."""
    rows = conn.execute("SELECT value FROM store_info WHERE key = 'embedder'").fetchall()
    name = rows[0][0] if rows else None
    if name not in _BACKENDS:
        raise StoreError("unknown embedder in store")
    return name, _BACKENDS[name]


def store_embedder(
    conn: duckdb.DuckDBPyConnection, *, quiet: bool = False
) -> HashEmbedder | Model2VecEmbedder:
    _, alias = read_stored_embedder(conn)
    try:
        return get_embedder(alias, quiet=quiet)
    except ModelLoadError as exc:
        raise StoreError(str(exc)) from exc


def rank_vector(
    conn: duckdb.DuckDBPyConnection, query_vector: np.ndarray, layer: str, limit: int,
    meeting_id: str | None = None,
) -> list[SemanticHit]:
    hits = []
    predicate = "" if meeting_id is None else " WHERE meeting_id = ?"
    parameters = [] if meeting_id is None else [meeting_id]
    for name, sql in _PROJECTIONS.items():
        if layer in ("all", name):
            rows = conn.execute(sql + predicate, parameters).fetchall()
            for item_id, start, label, text, vector, meeting, parent, speaker, speakers in rows:
                score = float(np.dot(vector, query_vector))
                hits.append(
                    SemanticHit(
                        name,
                        item_id,
                        score,
                        start,
                        label,
                        text,
                        meeting,
                        parent,
                        speaker,
                        speakers,
                    )
                )

    hits.sort(key=lambda hit: (-hit.score, hit.item_id))
    return hits[:limit]


def semantic_search(
    store_dir: Path, query: str, layer: str, limit: int, meeting_id: str | None = None,
    *, guarded: bool = False,
) -> list[SemanticHit]:
    path = store_dir / STORE_FILE
    if not path.exists():
        raise StoreError("semantic store missing; run mnv ingest first")
    with open_store_reader(store_dir, guarded=guarded) as conn:
        try:
            query_vector = store_embedder(conn).embed([query])[0]
        except ModelLoadError as exc:
            raise StoreError(str(exc)) from exc
        return rank_vector(conn, query_vector, layer, limit, meeting_id)
