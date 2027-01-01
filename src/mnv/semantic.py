"""Rank stored transcript layers against a query embedding."""

from collections.abc import Callable, Iterator, Mapping
from contextlib import contextmanager
from dataclasses import dataclass, replace
from pathlib import Path

import duckdb
import numpy as np

from mnv.config import Config, RoleConfig
from mnv.diagnostics import Diagnostic
from mnv.embeddings import (
    HashEmbedder,
    Model2VecEmbedder,
    ModelLoadError,
    MultilingualEmbedder,
    get_embedder,
)
from mnv.openai_embeddings import OpenAIEmbedder
from mnv.providers import ProviderError
from mnv.search import display_speaker
from mnv.store import (
    StoreError,
    StoreMismatch,
    check_mode,
    open_store_reader,
    openai_store_dimension,
    parse_openai_identity,
    rebuild_command,
    store_file,
)
from mnv.translation import Question, prepare_question

_PROJECTIONS = {
    # Speaker labels are built in Python: a SQL list join would drop NULL speakers (35-D04).
    "segment": "SELECT segment_id, start_seconds, NULL, text, "
    "embedding, meeting_id, meeting_id, NULL, speakers FROM segments",
    "meeting": "SELECT meeting_id, 0, title, summary, embedding, meeting_id, NULL, NULL, "
    "participants FROM meetings",
    "utterance": "SELECT utterance_id, start_seconds, NULL, text, embedding, meeting_id, "
    "segment_id, speaker, NULL FROM utterances",
}
_BACKENDS = {
    HashEmbedder.name: "hash",
    Model2VecEmbedder.name: "model2vec",
    MultilingualEmbedder.name: "model2vec-multilingual",
}


@dataclass(frozen=True)
class SemanticHit:
    layer: str
    item_id: str
    score: float
    start_seconds: int | None
    label: str
    text: str
    meeting_id: str
    parent_id: str | None
    speaker: str | None
    speakers: list[str | None] | None
    text_original: str | None = None
    language: str | None = None
    source_text: str | None = None


def read_stored_embedder(conn: duckdb.DuckDBPyConnection) -> tuple[str, str]:
    """Return the store's canonical embedder name and backend alias."""
    rows = conn.execute("SELECT value FROM store_info WHERE key = 'embedder'").fetchall()
    name = rows[0][0] if rows else None
    if isinstance(name, str):
        if name in _BACKENDS:
            return name, _BACKENDS[name]
        if parse_openai_identity(name) is not None:
            return name, "openai"
    raise StoreError(Diagnostic("unknown embedder in store"))


def check_openai_prefixes(
    prefixes: Mapping[str, str | None], role: RoleConfig, label: str = Diagnostic("store"),
    *, rebuild: str | None = None,
) -> None:
    """STO-002: refuse a store whose stored prefixes differ from the configured embed role.

    A missing row is refused, the same rule as check_store_identity on ingest.
    """
    for key in ("document_prefix", "query_prefix"):
        stored = prefixes.get(key)
        configured = role.options.get(key, "")
        if stored != configured:
            raise StoreMismatch(
                Diagnostic("{} uses {} {}, but configuration sets {} {}", label, Diagnostic(key), repr(stored), Diagnostic(key), repr(configured)),
                rebuild=rebuild,
            )


def load_openai_store_embedder(
    name: str, dimension: str | None, role: RoleConfig | None, *, quiet: bool = False,
    prefixes: Mapping[str, str | None] | None = None, label: str = Diagnostic("store"),
    rebuild: str | None = None,
) -> OpenAIEmbedder:
    """Validate stored metadata and probe compatibility before accepting query text."""
    width = openai_store_dimension(name, dimension, role, rebuild=rebuild)
    if prefixes is not None:
        assert role is not None  # openai_store_dimension refuses a missing role
        # Checked before get_embedder, whose dimension probe is already a provider request.
        check_openai_prefixes(prefixes, role, label, rebuild=rebuild)
    try:
        backend = get_embedder("openai", role=role, quiet=quiet)
    except ProviderError as exc:
        raise StoreError(Diagnostic("{}", exc)) from exc
    assert isinstance(backend, OpenAIEmbedder)
    if backend.dimension == width and backend.name == name:
        return backend
    backend.close()
    if backend.dimension != width:
        raise StoreMismatch(
            Diagnostic("store uses dimension {}, but provider returned dimension {}", width, backend.dimension),
            rebuild=rebuild,
        )
    raise StoreMismatch(
        Diagnostic("store uses {}, but provider returned {}", name, backend.name), rebuild=rebuild
    )


def _store_info(conn: duckdb.DuckDBPyConnection) -> dict[str, str]:
    return dict(conn.execute("SELECT key, value FROM store_info").fetchall())


def read_stored_prefixes(
    conn: duckdb.DuckDBPyConnection, *, info: Mapping[str, str] | None = None,
) -> dict[str, str | None]:
    """Snapshot both prefixes, preserving missing rows as None."""
    if info is None:
        info = _store_info(conn)
    return {key: info.get(key) for key in ("document_prefix", "query_prefix")}


def check_store_embedder(
    conn: duckdb.DuckDBPyConnection, *, role: RoleConfig | None, label: str = Diagnostic("store"),
    rebuild: str | None = None,
) -> str:
    """Return the recorded backend alias after checking the configured role offline.

    Checks the model, dimension and prefixes without contacting the provider, so a caller
    that opens several stores can check them all before any store probes its provider.
    """
    name, alias = read_stored_embedder(conn)
    if alias == "openai":
        info = _store_info(conn)
        openai_store_dimension(name, info.get("dimension"), role, rebuild=rebuild)
        assert role is not None  # openai_store_dimension refuses a missing role
        check_openai_prefixes(info, role, label, rebuild=rebuild)
    return alias


def store_embedder(
    conn: duckdb.DuckDBPyConnection, *, quiet: bool = False, role: RoleConfig | None = None,
    label: str = Diagnostic("store"), rebuild: str | None = None,
) -> HashEmbedder | Model2VecEmbedder | OpenAIEmbedder:
    name, alias = read_stored_embedder(conn)
    if alias == "openai":
        info = _store_info(conn)
        return load_openai_store_embedder(
            name,
            info.get("dimension"),
            role,
            quiet=quiet,
            prefixes=read_stored_prefixes(conn, info=info),
            label=label,
            rebuild=rebuild,
        )
    try:
        return get_embedder(alias, quiet=quiet)
    except ModelLoadError as exc:
        raise StoreError(Diagnostic("{}", exc)) from exc


@contextmanager
def open_store_embedder(
    conn: duckdb.DuckDBPyConnection, *, quiet: bool = False, role: RoleConfig | None = None,
    label: str = Diagnostic("store"), rebuild: str | None = None,
) -> Iterator[HashEmbedder | Model2VecEmbedder | OpenAIEmbedder]:
    """Close any owned remote provider and report safe store errors to callers."""
    backend = store_embedder(conn, quiet=quiet, role=role, label=label, rebuild=rebuild)
    try:
        yield backend
    except (ModelLoadError, ProviderError) as exc:
        raise StoreError(Diagnostic("{}", exc)) from exc
    finally:
        if isinstance(backend, OpenAIEmbedder):
            backend.close()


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
                if name == "segment":
                    label = ", ".join(display_speaker(s) for s in speakers)
                elif name == "utterance":
                    label = display_speaker(speaker)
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
    *, guarded: bool = False, role: RoleConfig | None = None, mode=None, config: Config | None = None,
) -> list[SemanticHit]:
    return semantic_result(
        store_dir, query, layer, limit, meeting_id, guarded=guarded, role=role, mode=mode, config=config,
    )[0]


def semantic_result(
    store_dir: Path, query: str, layer: str, limit: int, meeting_id: str | None = None,
    *, guarded: bool = False, role: RoleConfig | None = None, mode=None, config: Config | None = None,
    on_ranked: Callable[[duckdb.DuckDBPyConnection, np.ndarray, list[SemanticHit]], None] | None = None,
) -> tuple[list[SemanticHit], Question]:
    path = store_file(store_dir)
    if not path.exists():
        raise StoreError(Diagnostic("semantic store missing; run mnv ingest first"))
    with open_store_reader(store_dir, guarded=guarded, mode=mode) as conn:
        with open_store_embedder(conn, role=role, rebuild=rebuild_command(store_dir)) as backend:
            question = prepare_question(config, query, [conn])
            query_vector = backend.embed_query(question.text)
        hits = rank_vector(conn, query_vector, layer, limit, meeting_id)
        if check_mode(conn, None) == "english":
            from mnv.evidence import evidence

            fields = evidence(conn, {hit.item_id: hit.layer for hit in hits})
            hits = [replace(hit, **fields[hit.item_id]) for hit in hits]
        if on_ranked is not None:
            on_ranked(conn, query_vector, hits)
        return hits, question
