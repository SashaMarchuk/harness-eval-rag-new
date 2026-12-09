"""Rank stored transcript layers against a query embedding."""

from dataclasses import dataclass
from pathlib import Path

import duckdb
import numpy as np

from mnv.embeddings import HashEmbedder, Model2VecEmbedder, ModelLoadError, get_embedder
from mnv.store import STORE_FILE, StoreError

_PROJECTIONS = {
    "segment": "SELECT segment_id, start_seconds, array_to_string(speakers, ', '), text, "
    "embedding FROM segments",
    "meeting": "SELECT meeting_id, 0, title, summary, embedding FROM meetings",
    "utterance": "SELECT utterance_id, start_seconds, speaker, text, embedding FROM utterances",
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


def store_embedder(
    conn: duckdb.DuckDBPyConnection, *, quiet: bool = False
) -> HashEmbedder | Model2VecEmbedder:
    row = conn.execute("SELECT value FROM store_info WHERE key = 'embedder'").fetchone()
    if not row or row[0] not in _BACKENDS:
        raise StoreError("unknown embedder in store")
    try:
        return get_embedder(_BACKENDS[row[0]], quiet=quiet)
    except ModelLoadError as exc:
        raise StoreError(str(exc)) from exc


def rank_vector(
    conn: duckdb.DuckDBPyConnection, query_vector: np.ndarray, layer: str, limit: int
) -> list[SemanticHit]:
    hits = []
    for name, sql in _PROJECTIONS.items():
        if layer in ("all", name):
            for item_id, start, label, text, vector in conn.execute(sql).fetchall():
                score = float(np.dot(vector, query_vector))
                hits.append(SemanticHit(name, item_id, score, start, label, text))

    hits.sort(key=lambda hit: (-hit.score, hit.item_id))
    return hits[:limit]


def semantic_search(store_dir: Path, query: str, layer: str, limit: int) -> list[SemanticHit]:
    path = store_dir / STORE_FILE
    if not path.exists():
        raise StoreError("semantic store missing; run mnv ingest first")
    with duckdb.connect(str(path), read_only=True) as conn:
        query_vector = store_embedder(conn).embed([query])[0]
        return rank_vector(conn, query_vector, layer, limit)
