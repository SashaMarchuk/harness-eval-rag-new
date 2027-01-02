"""Hybrid keyword and meaning search over layer stores (SEM-002, SEM-003, SEM-004).

Requirement text:
openspec/changes/add-collections-and-hybrid-search/specs/semantic-search/spec.md.

Per store, BM25 is computed at query time from the `terms` and `term_docs` tables with each
type's own statistics, the vector score is the SEM-001 dot product with the query embedded by
the store's own embedder, and the two top-50 lists are fused by the configured ranking.
"""

import json
import math
import os
import re
from collections import Counter, defaultdict
from collections.abc import Iterable, Mapping, Sequence
from contextlib import ExitStack, closing, contextmanager
from dataclasses import dataclass, field, replace
from pathlib import Path

import duckdb
import numpy as np

from mnv import translation
from mnv.config import Config, ConfigError, RoleConfig, SearchSettings
from mnv.diagnostics import Diagnostic
from mnv.index import K1, B
from mnv.path_checks import PathError, child
from mnv.search import format_time, make_snippet
from mnv.semantic import check_store_embedder, open_store_embedder
from mnv.sources import default_store
from mnv.store import (
    FORMAT_VERSION,
    StoreError,
    StoreMismatch,
    check_mode,
    open_store_reader,
    rebuild_command,
    store_file,
)
from mnv.terms import fold, keyword_tokens
from mnv.translation import Question, prepare_question

RRF_K = 60
LIST_SIZE = 50
BUILT_TYPES = ("utterance", "window", "segment", "meeting")
UNBUILT_TYPES = ("decision", "commitment", "quote")
FIND_TYPES = BUILT_TYPES + UNBUILT_TYPES
DEFAULT_TYPE = "window"
DEFAULT_FIND_LIMIT = 10
MAX_FIND_LIMIT = 50

# Meeting filters (D-06), applied before ranking. Date bounds (D-15) are both inclusive,
# compared as ISO `YYYY-MM-DD` text; a NULL date fails both comparisons, so undated meetings
# drop out exactly when a bound is given. A linked duplicate (`duplicate_of` set by mnv build)
# drops out unless duplicates are included (D-18).
_MEETING_PREDICATES = (
    "($date_from::VARCHAR IS NULL OR m.date >= $date_from::VARCHAR) "
    "AND ($date_to::VARCHAR IS NULL OR m.date <= $date_to::VARCHAR) "
    "AND ($include_duplicates::BOOLEAN OR m.duplicate_of IS NULL)"
)

# One fixed query per item type. Columns: item id, meeting id, title, date, start seconds,
# speakers, display text, embedding. Window display text is `text`, never `header` (LAY-005).
# These are separate from `mnv.semantic._PROJECTIONS`, which keeps returning no windows.
# An utterance's one speaker becomes a one-item list, so a NULL speaker stays `None` (shown as
# `Unknown`). A meeting has no start column, so its time is NULL (`--:--:--`), its speakers
# are its participants and its text is its summary.
_FIND_PROJECTIONS = {
    "utterance": (
        "SELECT u.utterance_id, u.meeting_id, m.title, m.date, u.start_seconds, [u.speaker], "
        "u.text, u.embedding FROM utterances u JOIN meetings m USING (meeting_id) "
        f"WHERE {_MEETING_PREDICATES} ORDER BY u.utterance_id"
    ),
    "window": (
        "SELECT w.window_id, w.meeting_id, m.title, m.date, w.start_seconds, w.speakers, "
        "w.text, w.embedding FROM windows w JOIN meetings m USING (meeting_id) "
        f"WHERE {_MEETING_PREDICATES} ORDER BY w.window_id"
    ),
    "segment": (
        "SELECT s.segment_id, s.meeting_id, m.title, m.date, s.start_seconds, s.speakers, "
        "s.text, s.embedding FROM segments s JOIN meetings m USING (meeting_id) "
        f"WHERE {_MEETING_PREDICATES} ORDER BY s.segment_id"
    ),
    "meeting": (
        "SELECT m.meeting_id, m.meeting_id, m.title, m.date, NULL, m.participants, "
        f"m.summary, m.embedding FROM meetings m WHERE {_MEETING_PREDICATES} "
        "ORDER BY m.meeting_id"
    ),
}

# Query-time BM25 with per-type N, avgdl and df over the whole store. `allowed` limits which
# items get a score; it joins `meetings` for the meeting filters (`_MEETING_PREDICATES`), so a
# filtered-out item never takes a list place (D-06).
_BM25_SQL = f"""
WITH q(term) AS (SELECT DISTINCT unnest($terms::VARCHAR[])),
allowed AS (
    SELECT d.item_type, d.item_id, d.length
    FROM term_docs d JOIN meetings m USING (meeting_id)
    WHERE list_contains($types::VARCHAR[], d.item_type) AND {_MEETING_PREDICATES}
),
stats AS (
    SELECT item_type, count(*) AS n, avg(length) AS avgdl
    FROM term_docs
    WHERE list_contains($types::VARCHAR[], item_type)
    GROUP BY item_type
),
df AS (
    SELECT t.item_type, t.term, count(*) AS df
    FROM terms t JOIN q USING (term)
    WHERE list_contains($types::VARCHAR[], t.item_type)
    GROUP BY t.item_type, t.term
)
SELECT a.item_id,
    sum(
        ln(1 + (s.n - df.df + 0.5) / (df.df + 0.5)) * t.tf * ($k1::DOUBLE + 1)
        / (t.tf + $k1::DOUBLE * (1 - $b::DOUBLE + $b::DOUBLE * a.length / s.avgdl))
    ) AS score
FROM allowed a
JOIN terms t ON t.item_type = a.item_type AND t.item_id = a.item_id
JOIN df ON df.item_type = t.item_type AND df.term = t.term
JOIN stats s ON s.item_type = a.item_type
GROUP BY a.item_type, a.item_id
ORDER BY score DESC, a.item_id
"""


@dataclass(frozen=True)
class StoreRef:
    collection: str
    store_dir: Path
    # A configured collection, not a `--store DIR`: a missing store names the collection.
    configured: bool = False
    mode: str | None = None
    # The command that makes this store again. None selects it by its folder.
    rebuild: str | None = None


def store_ref(path: Path, mode=None) -> StoreRef:
    """A single store; its collection label is the folder's base name (D-12).

    `abspath` normalizes `.`, `..` and a trailing slash but does not follow a symlink, so a
    store reached through a link keeps the link's name (40-REVIEW IN-04).
    """
    return StoreRef(Path(os.path.abspath(path)).name, path, mode=mode)


def store_directory(config: Config, option: Path | None = None) -> Path:
    """Resolve STO-003 without creating anything. Collections retain their project root."""
    return default_store(config) if option is None else option


def client_message(error: Exception, refs: Iterable[StoreRef]) -> str:
    """An error of these stores for an MCP or HTTP client: no local path, and the command stays whole."""
    if isinstance(error, duckdb.Error):
        # DuckDB puts the absolute path of the file into its errors.
        return "cannot read layers.duckdb"
    message = error.for_clients() if isinstance(error, StoreMismatch) else error.args[0] if error.args else ""
    if not isinstance(message, Diagnostic):
        message = Diagnostic("{}", message)

    def hide(value: str) -> str:
        for ref in refs:
            for folder in {ref.store_dir.as_posix(), str(ref.store_dir), str(ref.store_dir.resolve())}:
                value = re.sub(rf"(?<![\w./-]){re.escape(folder)}(?![\w.-])", "<store>", value)
        return value

    return str(message.redact_fields(hide))


def resolve_stores(
    config: Config,
    *,
    store: Path | None = None,
    collections: Iterable[str] | None = None,
    index_dir: Path | None = None,
) -> list[StoreRef]:
    """The stores one `mnv find` reads (D-11, D-17).

    `--store DIR` is one store labelled by its folder name. Otherwise each chosen collection,
    or else every configured one, in name order, is read at `<index_dir>/<name>`. A name must
    be a configured collection before any path is built from it.

    A collection whose store is missing stays in the list, so opening it is an error:
    a full `mnv build` writes a store for every configured collection, an empty one included.
    """
    if store is not None:
        return [store_ref(store_directory(config, store), config.requested_mode)]
    base = store_directory(config, index_dir)
    if not collections and not config.collections:
        return [store_ref(base, config.requested_mode)]
    if collections:
        names = sorted(set(collections))
        for name in names:
            if name not in config.collections:
                raise ConfigError(Diagnostic("unknown collection {}", name))
    else:
        names = sorted(config.collections)
    mode = config.requested_mode
    try:
        refs = [StoreRef(name, child(base, name), configured=True, mode=mode) for name in names]
    except PathError as exc:
        raise ConfigError(Diagnostic("invalid collection path: {}", exc)) from exc
    if index_dir is not None and index_dir != config.index_dir:
        # `--collection` reads the configured folder only.
        return refs
    return [replace(ref, rebuild=rebuild_command(ref.store_dir, ref.collection)) for ref in refs]


@dataclass(frozen=True)
class Filters:
    types: tuple[str, ...] = (DEFAULT_TYPE,)
    speaker: str | None = None
    date_from: str | None = None
    date_to: str | None = None
    include_duplicates: bool = False


@dataclass(frozen=True)
class Candidate:
    item_type: str
    item_id: str
    meeting_id: str
    title: str
    date: str | None
    start_seconds: int | None
    speakers: tuple[str | None, ...]
    text: str
    fields: dict[str, str | None] = field(default_factory=dict)
    text_original: str | None = None
    language: str | None = None
    source_text: str | None = None


@dataclass(frozen=True)
class Citation:
    position: int
    speaker: str | None
    start_seconds: int | None
    text: str
    text_original: str | None
    language: str | None

    def payload(self):
        result = {
            "position": self.position,
            "speaker": self.speaker,
            "start_seconds": self.start_seconds,
            "start_time": format_time(self.start_seconds),
            "snippet": make_snippet(self.text),
        }
        if self.text_original is not None:
            result.update(text=self.text, text_original=self.text_original, language=self.language)
        return result


def select_citation(conn, meeting_id, item_type, item_id, query_vector) -> Citation | None:
    """Use transcript order to break ties among the item's stored utterances."""
    membership = {
        "window": "list_contains(window_ids, ?)",
        "segment": "segment_id = ?",
    }[item_type]
    evidence = "text_original, language" if check_mode(conn, None) == "english" else "NULL, NULL"
    rows = conn.execute(
        f"SELECT position, speaker, start_seconds, text, {evidence}, embedding "
        f"FROM utterances WHERE meeting_id = ? AND {membership} ORDER BY position",
        [meeting_id, item_id],
    ).fetchall()
    if not rows:
        # A segment made entirely of later pieces of a long turn owns no utterances.
        if item_type == "segment" and conn.execute(
            "SELECT 1 FROM segments WHERE meeting_id = ? AND segment_id = ? "
            "AND len(utterance_ids) = 0",
            [meeting_id, item_id],
        ).fetchone():
            return None
        raise StoreError(Diagnostic("missing utterances for {}", item_id))
    winner = max(rows, key=lambda row: np.dot(row[-1], query_vector))
    return Citation(*winner[:-1])


@dataclass(frozen=True)
class FindHit:
    collection: str
    item_type: str
    item_id: str
    fused: float
    vector_score: float
    keyword_matched: bool
    meeting_id: str
    title: str
    date: str | None
    start_seconds: int | None
    speakers: tuple[str | None, ...]
    text: str
    fields: dict[str, str | None] = field(default_factory=dict)
    text_original: str | None = None
    language: str | None = None
    source_text: str | None = None
    citation: Citation | None = None


def fuse(*ranked: Sequence[str]) -> dict[str, float]:
    """Reciprocal rank fusion: sum of 1 / (RRF_K + rank), rank from 1; absent adds nothing."""
    scores: dict[str, float] = {}
    for ids in ranked:
        for rank, item_id in enumerate(ids, 1):
            scores[item_id] = scores.get(item_id, 0.0) + 1 / (RRF_K + rank)
    return scores


def ranked_ids(scores: Mapping[str, float], size: int = LIST_SIZE) -> list[str]:
    """Ids by score descending, then id, cut to `size`."""
    return sorted(scores, key=lambda item_id: (-scores[item_id], item_id))[:size]


@dataclass(frozen=True)
class Ranked:
    hit: FindHit
    keyword: float
    vector: float
    cross_language: bool
    has_keyword: bool
    has_vector: bool


def hits_for_store(
    collection: str,
    candidates: Mapping[str, Candidate],
    bm25: Mapping[str, float],
    vector: Mapping[str, float],
    *,
    ranked: list[Ranked] | None = None,
    question_language: str | None = None,
    indexed: Mapping[str, Candidate] | None = None,
) -> list[FindHit]:
    """Fuse one store's top BM25 and top vector lists into hits (SEM-003)."""
    keyword_list = ranked_ids({item_id: score for item_id, score in bm25.items() if score > 0})
    vector_list = ranked_ids(vector)
    keywords, vectors = set(keyword_list), set(vector_list)
    hits = []
    for item_id, fused in fuse(keyword_list, vector_list).items():
        item = candidates[item_id]
        hits.append(
            FindHit(
                collection=collection,
                item_type=item.item_type,
                item_id=item_id,
                fused=fused,
                vector_score=vector[item_id],
                keyword_matched=bm25.get(item_id, 0.0) > 0,
                meeting_id=item.meeting_id,
                title=item.title,
                date=item.date,
                start_seconds=item.start_seconds,
                speakers=item.speakers,
                text=item.text,
                fields=item.fields,
                text_original=item.text_original,
                language=item.language,
                source_text=item.source_text,
            )
        )
        if ranked is not None:
            different = False
            if question_language is not None:
                source = indexed[item_id] if indexed is not None else item
                language, confidence = translation.detect(source.text)
                different = confidence >= 0.9 and language != question_language
            ranked.append(Ranked(
                hits[-1],
                bm25[item_id] if item_id in keywords else 0.0,
                vector[item_id] if item_id in vectors else 0.0,
                different,
                item_id in keywords,
                item_id in vectors,
            ))
    return hits


def normalize(values, present):
    scores = [value for value, included in zip(values, present, strict=True) if included]
    if not scores:
        return [0.0] * len(values)
    low, high = min(scores), max(scores)
    if low == high:
        return [float(included) for included in present]
    return [
        (value - low) / (high - low) if included else 0.0
        for value, included in zip(values, present, strict=True)
    ]


def combine(ranked: list[Ranked], settings: SearchSettings, limit: int) -> list[FindHit]:
    if settings.fusion == "rrf" or not ranked:
        return merge_hits((row.hit for row in ranked), limit)
    keywords = normalize([row.keyword for row in ranked], [row.has_keyword for row in ranked])
    vectors = normalize([row.vector for row in ranked], [row.has_vector for row in ranked])
    weight = settings.keyword_weight
    hits = [
        replace(row.hit, fused=vector if row.cross_language else weight * keyword + (1 - weight) * vector)
        for row, keyword, vector in zip(ranked, keywords, vectors, strict=True)
    ]
    return merge_hits(hits, limit)


def merge_hits(hits: Iterable[FindHit], limit: int) -> list[FindHit]:
    """Fused score descending, then collection name, then id (D-04); cut to `limit`."""
    return sorted(hits, key=lambda hit: (-hit.fused, hit.collection, hit.item_id))[:limit]


def _meeting_parameters(filters: Filters) -> dict[str, object]:
    """The bound values of `_MEETING_PREDICATES`."""
    return {
        "date_from": filters.date_from,
        "date_to": filters.date_to,
        "include_duplicates": filters.include_duplicates,
    }


def _has_items(conn: duckdb.DuckDBPyConnection, types: Iterable[str]) -> bool:
    return bool(set(types).intersection(UNBUILT_TYPES)) and bool(
        conn.execute(
            "SELECT 1 FROM information_schema.tables WHERE table_schema = 'main' "
            "AND table_name = 'items'"
        ).fetchone()
    )


def _item_scores(
    conn: duckdb.DuckDBPyConnection, terms: Sequence[str], filters: Filters
) -> dict[str, float]:
    """Use whole-store per-type statistics when the publisher omitted keyword rows."""
    rows = conn.execute(
        "SELECT type, item_id, text FROM items WHERE type IN (SELECT unnest(?)) "
        "AND type NOT IN (SELECT item_type FROM term_docs) ORDER BY item_id",
        [list(filters.types)],
    ).fetchall()
    groups = defaultdict(dict)
    for kind, item_id, text in rows:
        groups[kind][item_id] = Counter(keyword_tokens(text))
    scores = {}
    query = set(terms)
    for docs in groups.values():
        n = len(docs)
        avgdl = sum(sum(counts.values()) for counts in docs.values()) / n
        df = Counter(term for counts in docs.values() for term in counts if term in query)
        for item_id, counts in docs.items():
            matches = query.intersection(counts)
            if not matches:
                continue
            length = sum(counts.values())
            norm = K1 * (1 - B + B * length / avgdl)
            scores[item_id] = math.fsum(
                math.log(1 + (n - df[term] + 0.5) / (df[term] + 0.5))
                * counts[term] * (K1 + 1) / (counts[term] + norm)
                for term in matches
            )
    return scores


def bm25_scores(
    conn: duckdb.DuckDBPyConnection, terms: Sequence[str], filters: Filters
) -> dict[str, float]:
    """BM25 score of every item of the chosen types that matches at least one query term."""
    if not terms:
        return {}
    rows = conn.execute(
        _BM25_SQL,
        {
            "terms": list(terms),
            "types": list(filters.types),
            "k1": K1,
            "b": B,
            **_meeting_parameters(filters),
        },
    ).fetchall()
    scores = {item_id: float(score) for item_id, score in rows}
    if _has_items(conn, filters.types):
        scores.update(_item_scores(conn, terms, filters))
    return scores


def speaker_matches(speakers: Iterable[str | None], name: str) -> bool:
    """D-14: some speaker equals `name` after `fold` and lower case; `None` never matches."""
    key = fold(name).lower()
    return any(speaker is not None and fold(speaker).lower() == key for speaker in speakers)


def load_candidates(
    conn: duckdb.DuckDBPyConnection, filters: Filters
) -> dict[str, tuple[Candidate, list[float]]]:
    """Every item of the chosen types that passes the filters, with its embedding.

    The date and duplicate filters run in SQL and the speaker filter here, all before either
    ranked list is cut to its top 50, so a filtered-out item never takes a list place (D-06).
    """
    candidates: dict[str, tuple[Candidate, list[float]]] = {}
    for item_type, sql in _FIND_PROJECTIONS.items():
        if item_type not in filters.types:
            continue
        rows = conn.execute(sql, _meeting_parameters(filters)).fetchall()
        for item_id, meeting_id, title, date, start, speakers, text, embedding in rows:
            if filters.speaker is not None and not speaker_matches(speakers, filters.speaker):
                continue
            candidates[item_id] = (
                Candidate(
                    item_type, item_id, meeting_id, title, date, start, tuple(speakers), text
                ),
                embedding,
            )
    if _has_items(conn, filters.types):
        rows = conn.execute(
            f"""SELECT i.type, i.item_id, i.meeting_id, m.title, m.date, u.start_seconds,
                       i.speaker, i.text, i.embedding, i.fields
                FROM items i JOIN meetings m USING (meeting_id)
                JOIN utterances u ON u.meeting_id = i.meeting_id
                    AND u.position = i.first_utterance
                WHERE list_contains($types::VARCHAR[], i.type) AND {_MEETING_PREDICATES}
                ORDER BY i.item_id""",
            {"types": list(filters.types), **_meeting_parameters(filters)},
        ).fetchall()
        for kind, item_id, meeting_id, title, date, start, speaker, text, embedding, fields in rows:
            if filters.speaker is not None and not speaker_matches([speaker], filters.speaker):
                continue
            candidates[item_id] = (
                Candidate(
                    kind, item_id, meeting_id, title, date, start, (speaker,), text, json.loads(fields)
                ),
                embedding,
            )
    return candidates


def open_find_store(ref: StoreRef) -> duckdb.DuckDBPyConnection:
    """Open a store read-only on a guarded connection (D-08) and check its format.

    A store of another format gives one error line with a rebuild hint, not a raw DuckDB
    catalog error (40-RESEARCH Assumption A13).
    """
    path = store_file(ref.store_dir)
    if not path.is_file():
        if ref.configured:
            raise StoreError(
                Diagnostic("collection {} has no store at {}; run mnv build first", ref.collection, path.as_posix())
            )
        raise StoreError(
            Diagnostic("layer store missing at {}; run mnv ingest or mnv build first", path.as_posix())
        )
    conn = open_store_reader(ref.store_dir, guarded=True, mode=ref.mode, rebuild=ref.rebuild)
    try:
        row = conn.execute(
            "SELECT value FROM store_info WHERE key = 'format_version'"
        ).fetchone()
    except duckdb.Error:
        row = None
    found = "unknown" if row is None else row[0]
    if found != FORMAT_VERSION:
        conn.close()
        raise StoreError(
            Diagnostic("unsupported layer store format {}: rebuild {} with mnv build or mnv ingest", found, path.as_posix())
        )
    return conn


def held_types(stores: Sequence[StoreRef], types: Sequence[str]) -> tuple[str, ...]:
    """The requested types that at least one store holds. Only `mnv enrich` adds the last three."""
    held = set(BUILT_TYPES)
    if not held.issuperset(types):
        for ref in stores:
            with closing(open_find_store(ref)) as conn:
                if _has_items(conn, types):
                    held.update(kind for (kind,) in conn.execute("SELECT DISTINCT type FROM items").fetchall())
    return tuple(kind for kind in types if kind in held)


def find(
    stores: Sequence[StoreRef],
    query: str,
    filters: Filters,
    limit: int,
    *,
    role: RoleConfig | None,
    settings: SearchSettings | None = None,
) -> list[FindHit]:
    return search(stores, query, filters, limit, role=role, config=None, settings=settings)[0]


def search_configured(
    config: Config,
    query: str,
    limit: int,
    *,
    filters: Filters = Filters(),
    store: Path | None = None,
    collections: Iterable[str] | None = None,
    index_dir: Path | None = None,
) -> tuple[list[FindHit], Question]:
    """Apply the same store selection and ranking to CLI and web queries."""
    stores = resolve_stores(config, store=store, collections=collections, index_dir=index_dir)
    return search(stores, query, filters, limit, role=config.models["embed"], config=config)


def search(
    stores: Sequence[StoreRef],
    query: str,
    filters: Filters,
    limit: int,
    *,
    role: RoleConfig | None,
    config: Config | None,
    settings: SearchSettings | None = None,
    page: slice = slice(None),
) -> tuple[list[FindHit], Question]:
    settings = settings or (config.search if config else SearchSettings())
    with _ranking(
        stores, query, filters, role=role, config=config, detect_language=settings.fusion == "convex"
    ) as (ranked, question, sources):
        hits = combine(ranked, settings, limit)
        for index in range(len(hits))[page]:
            hit = hits[index]
            if hit.item_type in ("window", "segment"):
                conn, vector = sources[hit.collection]
                citation = select_citation(conn, hit.meeting_id, hit.item_type, hit.item_id, vector)
                hits[index] = replace(hit, citation=citation)
        return hits, question


def rank_candidates(stores, query, filters, *, role, config, detect_language):
    with _ranking(
        stores, query, filters, role=role, config=config, detect_language=detect_language
    ) as (ranked, question, _):
        return ranked, question


@contextmanager
def _ranking(stores, query, filters, *, role, config, detect_language):
    """Collect the ranked lists for every store before combining scores.

    Every store is opened and its format checked, then every store's embedder is loaded and
    checked, before the query is embedded. So a missing or old store, or an embedder that does
    not match the configuration, fails before the query is sent to a provider (40-REVIEW WR-01).
    """
    ranked: list[Ranked] = []
    with ExitStack() as stack:
        conns = [(ref, stack.enter_context(closing(open_find_store(ref)))) for ref in stores]
        # STO-002: every store's stored identity is checked offline first, so a later
        # mismatching store fails before an earlier openai store probes its provider.
        for ref, conn in conns:
            if not filters.types:
                continue
            check_store_embedder(
                conn, role=role, label=f"store {ref.store_dir.as_posix()}",
            )
        backends = [
            (
                ref,
                conn,
                stack.enter_context(
                    open_store_embedder(
                        conn, role=role, label=f"store {ref.store_dir.as_posix()}",
                    )
                ),
            )
            for ref, conn in conns if filters.types
        ]
        question = prepare_question(config, query, [conn for _, conn in conns])
        sources = {}
        languages = {}
        for ref, conn, backend in backends:
            english = check_mode(conn, None) == "english"
            search_text = question.text if english else query
            terms = keyword_tokens(search_text)
            query_vector = backend.embed_query(search_text)
            sources[ref.collection] = conn, query_vector
            loaded = load_candidates(conn, filters)
            scores = bm25_scores(conn, terms, filters)
            candidates = {item_id: item for item_id, (item, _) in loaded.items()}
            indexed = candidates
            if english:
                from mnv.evidence import project

                candidates = project(conn, candidates)
            bm25 = {item_id: score for item_id, score in scores.items() if item_id in candidates}
            vector = {
                item_id: float(np.dot(embedding, query_vector))
                for item_id, (_, embedding) in loaded.items()
            }
            if detect_language and search_text not in languages:
                language, confidence = translation.detect(search_text)
                languages[search_text] = language if confidence >= 0.4 else None
            hits_for_store(
                ref.collection, candidates, bm25, vector, ranked=ranked,
                question_language=languages.get(search_text), indexed=indexed,
            )
        yield ranked, question, sources
