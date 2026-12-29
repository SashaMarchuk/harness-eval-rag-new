"""`mnv find` keyword side and hybrid ranking (SEM-002, SEM-003).

Requirement text: openspec/changes/add-collections-and-hybrid-search/specs/semantic-search/spec.md.

Stores are read only inside `closing(...)` and closed before each `main` call: DuckDB refuses a
second connection to the same file with a different configuration (40-RESEARCH Pitfall 1).
"""

import math
from collections import defaultdict
from contextlib import closing
from pathlib import Path

import duckdb
import pytest

from mnv import store
from mnv.cli import main
from mnv.config import SearchSettings
from mnv.find import (
    RRF_K,
    Candidate,
    Filters,
    FindHit,
    bm25_scores,
    find,
    fuse,
    hits_for_store,
    merge_hits,
    ranked_ids,
    store_ref,
)
from mnv.index import K1, B
from mnv.terms import keyword_tokens

UKRAINIAN_MEETING = Path(__file__).resolve().parent / "fixtures" / "ukrainian-meeting.txt"
RELEASE_PHRASE = "перенесли реліз на п'ятницю"
RELEASE_WINDOW = "ukrainian-meeting#w0001"


@pytest.fixture(scope="module")
def ukrainian_store(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A hash store of the synthetic Ukrainian meeting; tests open their own connections."""
    store_dir = tmp_path_factory.mktemp("ukrainian-store")
    store.ingest(UKRAINIAN_MEETING, store_dir, "hash")
    return store_dir


def _window_text(store_dir: Path, window_id: str) -> str:
    with closing(store.open_store_reader(store_dir, guarded=True)) as conn:
        (text,) = conn.execute(
            "SELECT text FROM windows WHERE window_id = ?", [window_id]
        ).fetchone()
    return text


@pytest.mark.parametrize("query", ["п'ятницю", "РЕЛІЗ"], ids=["pyatnytsiu", "upper-reliz"])
def test_cyrillic_keywords_find_release_window(
    ukrainian_store: Path, query: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["find", query, "--store", str(ukrainian_store)]) == 0
    captured = capsys.readouterr()
    assert captured.err == ""
    first = captured.out.splitlines()[0].split("\t")
    assert len(first) == 10
    assert first[0] == ukrainian_store.name
    assert first[1] == "window"
    assert first[2] == RELEASE_WINDOW
    assert RELEASE_PHRASE in _window_text(ukrainian_store, RELEASE_WINDOW)

    hit = find([store_ref(ukrainian_store)], query, Filters(), 10, role=None)[0]
    assert hit.item_id == RELEASE_WINDOW
    assert hit.keyword_matched is True


def test_find_missing_store(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(tmp_path)
    assert main(["find", "billing", "--store", "nowhere"]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    (line,) = captured.err.splitlines()
    assert line.startswith("mnv: error:")
    assert "mnv ingest" in line
    assert list(tmp_path.iterdir()) == []


def _candidate(item_id: str) -> Candidate:
    return Candidate("window", item_id, "m", "Title", None, None, (None,), f"text {item_id}")


def _hit(fused: float, collection: str, item_id: str, vector: float, matched: bool) -> FindHit:
    return FindHit(
        collection, "window", item_id, fused, vector, matched, "m", "Title", None, None, (), ""
    )


def test_fusion_arithmetic() -> None:
    keyword = ["a", "b", "x"]
    vector = ["y", "b", "a"]
    scores = fuse(keyword, vector)
    assert scores["a"] == pytest.approx(1 / 61 + 1 / 63)
    assert scores["b"] == pytest.approx(2 / 62)
    assert scores["x"] == pytest.approx(1 / 63)
    assert scores["y"] == pytest.approx(1 / 61)
    # Both print as 0.0323, so the ranking must use the unrounded sums (Pitfall 2).
    assert scores["a"] > scores["b"]
    assert f"{scores['a']:.4f}" == f"{scores['b']:.4f}" == "0.0323"
    assert ranked_ids(scores)[:2] == ["a", "b"]
    assert keyword == ["a", "b", "x"]
    assert vector == ["y", "b", "a"]
    assert fuse(keyword, vector) == scores


def test_lists_hold_top_50() -> None:
    ids = [f"i{index:02d}" for index in range(60)]
    candidates = {item_id: _candidate(item_id) for item_id in ids}
    vector = {item_id: 1.0 - index / 100 for index, item_id in enumerate(ids)}

    hits = {hit.item_id: hit for hit in hits_for_store("eng", candidates, {}, vector)}
    assert len(hits) == 50
    assert hits["i49"].fused == pytest.approx(1 / (RRF_K + 50))
    assert hits["i49"].fused == pytest.approx(1 / 110)
    assert "i50" not in hits
    assert not any(hit.keyword_matched for hit in hits.values())

    hits = {hit.item_id: hit for hit in hits_for_store("eng", candidates, {"i59": 1.0}, vector)}
    assert len(hits) == 51
    assert hits["i59"].keyword_matched is True
    assert hits["i59"].vector_score == vector["i59"]
    assert hits["i59"].fused == pytest.approx(1 / 61)
    assert "i50" not in hits


def test_fusion_of_empty_lists() -> None:
    assert fuse([], []) == {}
    scores = fuse([], ["b", "a"])
    assert scores == pytest.approx({"b": 1 / 61, "a": 1 / 62})
    assert ranked_ids(scores) == ["b", "a"]


def test_merge_order_and_hit_fields() -> None:
    hits = [
        _hit(0.5, "eng", "z", 0.11, True),
        _hit(0.5, "eng", "a", 0.22, False),
        _hit(0.5, "dev", "q", 0.33, True),
        _hit(0.7, "zeta", "m", 0.44, False),
    ]
    merged = merge_hits(hits, 3)
    assert [(hit.collection, hit.item_id) for hit in merged] == [
        ("zeta", "m"),
        ("dev", "q"),
        ("eng", "a"),
    ]
    assert [(hit.vector_score, hit.keyword_matched) for hit in merged] == [
        (0.44, False),
        (0.33, True),
        (0.22, False),
    ]
    assert merged == [hits[3], hits[2], hits[1]]


def _reference_bm25(
    store_dir: Path, query: str, types: tuple[str, ...]
) -> tuple[dict[str, float], dict[str, tuple[int, float]]]:
    """BM25 in Python from the stored rows, with N, avgdl and df per item type."""
    with closing(store.open_store_reader(store_dir, guarded=True)) as conn:
        docs = conn.execute("SELECT item_type, item_id, length FROM term_docs").fetchall()
        rows = conn.execute("SELECT item_type, item_id, term, tf FROM terms").fetchall()
    terms = dict.fromkeys(keyword_tokens(query))
    lengths: dict[str, list[int]] = defaultdict(list)
    length_of = {}
    for item_type, item_id, length in docs:
        lengths[item_type].append(length)
        length_of[(item_type, item_id)] = length
    stats = {name: (len(values), sum(values) / len(values)) for name, values in lengths.items()}
    df: dict[tuple[str, str], int] = defaultdict(int)
    for item_type, _, term, _ in rows:
        df[(item_type, term)] += 1
    parts: dict[str, list[float]] = defaultdict(list)
    for item_type, item_id, term, tf in rows:
        if item_type not in types or term not in terms:
            continue
        n, avgdl = stats[item_type]
        frequency = df[(item_type, term)]
        idf = math.log(1 + (n - frequency + 0.5) / (frequency + 0.5))
        dl = length_of[(item_type, item_id)]
        parts[item_id].append(idf * tf * (K1 + 1) / (tf + K1 * (1 - B + B * dl / avgdl)))
    return {item_id: math.fsum(values) for item_id, values in parts.items()}, stats


def test_bm25_matches_reference_formula(ukrainian_store: Path) -> None:
    query = "реліз п'ятницю тести"
    types = ("window", "utterance")
    expected, stats = _reference_bm25(ukrainian_store, query, types)
    # Per-type statistics differ, so a store-wide N or avgdl would change the scores (D-02).
    assert stats["window"] != stats["utterance"]
    with closing(store.open_store_reader(ukrainian_store, guarded=True)) as conn:
        actual = bm25_scores(conn, keyword_tokens(query), Filters(types=types))
    assert any(item_id.endswith("#w0001") for item_id in actual)
    assert any("#u" in item_id for item_id in actual)
    assert set(actual) == set(expected)
    for item_id, score in expected.items():
        assert actual[item_id] == pytest.approx(score, rel=1e-9)


def test_accents_fold_the_same_way(
    ukrainian_store: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["find", "йосип", "--store", str(ukrainian_store)]) == 0
    first = capsys.readouterr().out.splitlines()[0].split("\t")
    assert first[1] == "window"
    assert "Йосип" in _window_text(ukrainian_store, first[2])

    with closing(store.open_store_reader(ukrainian_store, guarded=True)) as conn:
        maps = [
            bm25_scores(conn, keyword_tokens(query), Filters())
            for query in ("йосип", "ЙОСИП", "Йосип")
        ]
    assert maps[0]
    assert maps[0] == maps[1] == maps[2]

    hit = find([store_ref(ukrainian_store)], "йосип", Filters(), 10, role=None)[0]
    assert hit.item_id == first[2]
    assert hit.keyword_matched is True


def test_query_without_keyword_tokens_ranks_by_vector(
    ukrainian_store: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert keyword_tokens("...") == []
    assert main(["find", "...", "--store", str(ukrainian_store)]) == 0
    assert capsys.readouterr().out.splitlines()

    hits = find([store_ref(ukrainian_store)], "...", Filters(), 10, role=None, settings=SearchSettings("rrf"))
    assert hits
    assert not any(hit.keyword_matched for hit in hits)
    # Only the vector list contributes: the k-th hit scores 1 / (RRF_K + k).
    for rank, hit in enumerate(hits, 1):
        assert hit.fused == pytest.approx(1 / (RRF_K + rank))
    assert [hit.vector_score for hit in hits] == sorted(
        (hit.vector_score for hit in hits), reverse=True
    )


def test_keyword_search_offline_and_locked(
    ukrainian_store: Path, offline_network: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # duckdb_extensions() lists the user's extension folder, which a locked connection may not
    # read, so the statically linked extensions come from a plain in-memory connection.
    with closing(duckdb.connect()) as plain:
        static = {
            row[0]
            for row in plain.execute(
                "SELECT extension_name FROM duckdb_extensions()"
                " WHERE install_mode = 'STATICALLY_LINKED'"
            ).fetchall()
        }
    assert static

    # The held reader shares its database instance with the connection `find` opens. If `find`
    # opened the file with another configuration, DuckDB would refuse it (Pitfall 1).
    held = store.open_store_reader(ukrainian_store, guarded=True)
    try:
        assert main(["find", "РЕЛІЗ", "--store", str(ukrainian_store)]) == 0
        captured = capsys.readouterr()
        assert captured.err == ""
        assert captured.out.splitlines()[0].split("\t")[2] == RELEASE_WINDOW
        assert held.execute("SELECT current_setting('enable_external_access')").fetchone() == (
            False,
        )
        providers = {
            row[0]
            for row in held.execute(
                "SELECT DISTINCT extension_name FROM duckdb_functions()"
                " WHERE extension_name IS NOT NULL"
            ).fetchall()
        }
    finally:
        held.close()
    assert providers
    assert providers <= static
    assert "fts" not in providers


def test_repeated_find_is_identical(
    ukrainian_store: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["find", "реліз", "--store", str(ukrainian_store)]) == 0
    first = capsys.readouterr().out
    assert main(["find", "реліз", "--store", str(ukrainian_store)]) == 0
    second = capsys.readouterr().out
    assert first
    assert first == second


@pytest.mark.parametrize("kind", ["decision", "commitment", "quote"])
def test_enriched_ranking_uses_stored_text_and_vectors(tmp_path, kind):
    from mnv.embeddings import HashEmbedder
    from mnv.enrich_items import Item
    from mnv.enrich_store import publish_items

    source = tmp_path / "sync.txt"
    source.write_text("[00:00:04] Ada: billing\n[00:00:12] Bob: release\n")
    directory = tmp_path / "store"
    store.ingest(source, directory, "hash")
    filters = Filters(types=(kind,))

    def ranked():
        return find([store_ref(directory)], "billing", filters, 10, role=None, settings=SearchSettings("rrf"))

    assert ranked() == []
    embedder = HashEmbedder()
    vector = embedder.embed_query("billing")
    with duckdb.connect(str(directory / store.STORE_FILE)) as conn:
        items = [
            Item("a", "sync#s01", kind, 1, 1, "Ada", {"text": "release"}, "release"),
            Item("b", "sync#s01", kind, 2, 2, "Bob", {"text": "billing"}, "billing"),
        ]
        publish_items(conn, "sync", items, embedder)
        conn.execute("UPDATE items SET embedding = ?", [vector.tolist()])
    first, second = ranked()
    assert first.item_id == "b"
    assert first.keyword_matched and not second.keyword_matched
    assert first.vector_score == second.vector_score
    assert first.start_seconds == 12
    with duckdb.connect(str(directory / store.STORE_FILE)) as conn:
        conn.execute("UPDATE items SET text = 'billing'")
    first, second = ranked()
    assert first.item_id == "a"
    assert first.keyword_matched and second.keyword_matched
    with duckdb.connect(str(directory / store.STORE_FILE)) as conn:
        conn.execute("UPDATE items SET text = 'release'")
        conn.execute("UPDATE items SET embedding = ? WHERE item_id = 'b'", [(-vector).tolist()])
    first, second = ranked()
    assert first.item_id == "a"
    assert first.vector_score > second.vector_score
    assert first.fused > second.fused
    with duckdb.connect(str(directory / store.STORE_FILE)) as conn:
        conn.execute("UPDATE items SET embedding = ? WHERE item_id = 'a'", [(-vector).tolist()])
        conn.execute("UPDATE items SET embedding = ? WHERE item_id = 'b'", [vector.tolist()])
    first, second = ranked()
    assert first.item_id == "b"
    assert first.vector_score > second.vector_score
    assert first.fused == pytest.approx(1 / 61)


def test_convex_across_stores():
    from mnv.find import combine

    ranked = []
    for name, words, vectors in [("z", [2, 1.5], [1, 2]), ("a", [1, 0], [0.5, 0])]:
        candidates = {key: _candidate(key) for key in "ab"}
        hits_for_store(name, candidates, dict(zip("ab", words)), dict(zip("ab", vectors)),
                       ranked=ranked)
    hits = combine(ranked, SearchSettings("convex", 0.3), 4)
    assert [hit.collection for hit in hits] == ["z", "z", "a", "a"]
    assert hits[1].fused == pytest.approx(0.65)
    assert hits[1].vector_score == 1 and hits[1].keyword_matched
    assert not hits[-1].keyword_matched


@pytest.mark.parametrize("count", [50, 51, 1000])
def test_ranked_detection_limit(monkeypatch, count):
    calls = []
    monkeypatch.setattr("mnv.translation.detect", lambda text: (calls.append(text) or "es", 0.9))
    candidates = {str(i): _candidate(str(i)) for i in range(count)}
    words = {key: int(key) + 1 for key in candidates}
    vectors = {key: count - int(key) for key in candidates}
    ranked = []
    hits_for_store("a", candidates, words, vectors, ranked=ranked, question_language="en")
    assert len(calls) == len(ranked) == min(count, 100)
    assert all(row.cross_language for row in ranked)
    if count > 50:
        assert ranked[0].vector == 0 and ranked[0].hit.vector_score == 1
        assert ranked[-1].keyword == 0 and ranked[-1].hit.keyword_matched


@pytest.mark.parametrize("language,confidence,guarded", [
    ("es", 0.9, True), ("es", 0.899, False), ("en", 1, False),
])
@pytest.mark.parametrize("matched", [True, False])
def test_language_guard(monkeypatch, language, confidence, guarded, matched):
    from mnv.find import combine

    monkeypatch.setattr("mnv.translation.detect", lambda text: (language, confidence))
    ranked = []
    words = {"a": 2, "b": 1} if matched else {"b": 1}
    hits_for_store("a", {key: _candidate(key) for key in "abc"}, words, {"a": 1, "b": 0, "c": 2},
                   ranked=ranked, question_language="en")
    hits = combine(ranked, SearchSettings("convex", 0.5), 3)
    target = next(hit for hit in hits if hit.item_id == "a")
    assert target.fused == (0.5 if guarded else 0.25 + 0.5 * matched)


def test_convex_ties_and_constant_range():
    from mnv.find import combine

    ranked = []
    for name in ("z", "a"):
        candidates = {key: _candidate(key) for key in "ba"}
        hits_for_store(name, candidates, {}, dict.fromkeys(candidates, 1), ranked=ranked)
    hits = combine(ranked, SearchSettings("convex", 0.3), 4)
    assert [(hit.collection, hit.item_id) for hit in hits] == [
        ("a", "a"), ("a", "b"), ("z", "a"), ("z", "b")
    ]
    assert all(hit.fused == 0.7 for hit in hits)


def test_missing_score_after_scaling():
    from mnv.find import combine

    ranked = []
    candidates = {key: _candidate(key) for key in "abc"}
    hits_for_store("a", candidates, {"a": 2, "b": 4}, {"a": 1, "b": 2, "c": 3}, ranked=ranked)
    scores = {hit.item_id: hit.fused for hit in combine(ranked, SearchSettings("convex", 0.5), 3)}
    assert scores == {"a": 0, "b": 0.75, "c": 0.5}


@pytest.mark.parametrize("fusion", ["rrf", "convex"])
@pytest.mark.parametrize("limit", [1, 3, 4])
def test_cite_after_ranking(tmp_path, monkeypatch, fusion, limit):
    import mnv.find as hybrid
    from mnv.embeddings import HashEmbedder

    refs = []
    for name, speaker in [("a", "Ada"), ("b", "Ben")]:
        source = tmp_path / "sync.txt"
        source.write_text(
            f"[00:00:01] Sam: greeting\n[00:02:10] {speaker}: billing\n"
            "[00:02:11] Sam: billing\n"
        )
        directory = tmp_path / name
        store.ingest(source, directory, "hash")
        refs.append(store_ref(directory))
    filters = Filters(types=("window", "segment"))
    settings = SearchSettings(fusion)
    ranked, _ = hybrid.rank_candidates(
        refs, "billing", filters, role=None, config=None, detect_language=fusion == "convex"
    )
    expected = hybrid.combine(ranked, settings, limit)
    selected, embedded = [], []
    select = hybrid.select_citation
    embed = HashEmbedder.embed_query

    def track(conn, meeting, kind, item, vector):
        selected.append(item)
        return select(conn, meeting, kind, item, vector)

    def track_query(self, query):
        embedded.append(query)
        return embed(self, query)

    monkeypatch.setattr(hybrid, "select_citation", track)
    monkeypatch.setattr(HashEmbedder, "embed_query", track_query)
    hits = find(refs, "billing", filters, limit, role=None, settings=settings)
    assert embedded == ["billing", "billing"]
    assert selected == [hit.item_id for hit in expected]
    assert len(hits) == limit
    for hit, original in zip(hits, expected, strict=True):
        assert hybrid.replace(hit, citation=None) == original
        citation = hit.citation
        assert citation.position == 2
        assert citation.speaker == {"a": "Ada", "b": "Ben"}[hit.collection]
        assert citation.start_seconds == 130
        assert citation.text == "billing"
        assert hit.start_seconds == 1


def test_overlapping_windows_and_missing_metadata(tmp_path):
    from mnv.embeddings import HashEmbedder
    from mnv.find import select_citation

    source = tmp_path / "sync.txt"
    source.write_text("[00:00:01] Sam: greeting\n[00:00:02] Sam: billing\n")
    directory = tmp_path / "store"
    store.ingest(source, directory, "hash")
    vector = HashEmbedder().embed_query("billing")
    with duckdb.connect(str(directory / store.STORE_FILE)) as conn:
        conn.execute("UPDATE utterances SET window_ids = ['a', 'b'], speaker = NULL, "
                     "start_seconds = NULL WHERE position = 2")
        conn.execute("UPDATE utterances SET window_ids = ['a', 'c'] WHERE position = 1")
        for window in ("a", "b"):
            citation = select_citation(conn, "sync", "window", window, vector)
            assert (citation.position, citation.speaker, citation.start_seconds) == (2, None, None)
        assert select_citation(conn, "sync", "window", "c", vector).position == 1


def test_segment_with_no_owned_utterances_keeps_its_rank(tmp_path):
    from mnv.windows import LayerSettings

    source = tmp_path / "long.txt"
    source.write_text("[00:00:01] Ada: " + "billing " * 800)
    directory = tmp_path / "index"
    store.ingest(source, directory, "hash", layers=LayerSettings(window_max_tokens=20))
    hits = find([store_ref(directory)], "billing", Filters(types=("segment",)), 50, role=None)
    assert len(hits) > 1
    assert [hit.citation.position for hit in hits if hit.citation] == [1]
    assert all(hit.citation is None for hit in hits if not hit.text)
