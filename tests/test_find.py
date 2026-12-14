"""`mnv find` keyword side and hybrid ranking (SEM-002, SEM-003).

Requirement text: openspec/changes/add-collections-and-hybrid-search/specs/semantic-search/spec.md.

Stores are read only inside `closing(...)` and closed before each `main` call: DuckDB refuses a
second connection to the same file with a different configuration (40-RESEARCH Pitfall 1).
"""

from contextlib import closing
from pathlib import Path

import pytest

from mnv import store
from mnv.cli import main
from mnv.find import (
    RRF_K,
    Candidate,
    Filters,
    FindHit,
    find,
    fuse,
    hits_for_store,
    merge_hits,
    ranked_ids,
    store_ref,
)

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
    assert len(first) == 9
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
