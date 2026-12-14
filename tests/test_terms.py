"""SEM-002 keyword terms build: fold, keyword tokens and the terms and term_docs tables.

Ranking (BM25) is phase 40. Per D-10 the `mnv find` scenarios (Cyrillic keywords, accent
folding, offline and locked) are checked here on the terms table and the window rows.
"""

from pathlib import Path

import duckdb
import pytest

from mnv import store
from mnv.terms import fold, keyword_tokens, term_rows

UKRAINIAN_MEETING = Path(__file__).resolve().parent / "fixtures" / "ukrainian-meeting.txt"
RELEASE_PHRASE = "перенесли реліз на п'ятницю"
# Item type -> (table, id column) of every item that has keyword text (SEM-002).
ITEM_TABLES = {
    "window": ("windows", "window_id"),
    "utterance": ("utterances", "utterance_id"),
    "segment": ("segments", "segment_id"),
    "meeting": ("meetings", "meeting_id"),
}


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        pytest.param("Йосип", ["иосип"], id="capital-yosyp"),
        pytest.param("йосип", ["иосип"], id="lower-yosyp"),
        pytest.param("РЕЛІЗ", ["реліз"], id="upper-reliz"),
        pytest.param("п'ятницю", ["п", "ятницю"], id="apostrophe-splits"),
        pytest.param("caf\u00e9", ["cafe"], id="nfc-cafe"),
        pytest.param("cafe\u0301", ["cafe"], id="nfd-cafe"),
        pytest.param("\ufb01le", ["file"], id="fi-ligature"),
    ],
)
def test_fold_and_keyword_tokens(text: str, expected: list[str]) -> None:
    assert keyword_tokens(text) == expected


def test_fold_keeps_case_and_drops_combining_marks() -> None:
    assert fold("Йосип cafe\u0301") == "Иосип cafe"


def test_term_rows_counts_and_sorts() -> None:
    assert term_rows("window", "m#w0001", "b a b") == (
        [("window", "m#w0001", "a", 1), ("window", "m#w0001", "b", 2)],
        3,
    )


def test_term_rows_of_text_without_tokens() -> None:
    assert term_rows("utterance", "m#u0001", "... —") == ([], 0)


@pytest.fixture(scope="module")
def ukrainian_store(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A hash store of the synthetic Ukrainian meeting; tests open their own connections."""
    store_dir = tmp_path_factory.mktemp("ukrainian-store")
    store.ingest(UKRAINIAN_MEETING, store_dir, "hash")
    return store_dir


def _rows(store_dir: Path, sql: str, params: list[object] | None = None) -> list[tuple]:
    conn = store.open_store_reader(store_dir, guarded=False)
    try:
        return conn.execute(sql, params or []).fetchall()
    finally:
        conn.close()


@pytest.mark.parametrize("query", ["п'ятницю", "РЕЛІЗ"], ids=["pyatnytsiu", "upper-reliz"])
def test_ukrainian_meeting_keyword_windows(ukrainian_store: Path, query: str) -> None:
    assert _rows(ukrainian_store, "SELECT count(*) FROM windows")[0][0] >= 2
    terms = sorted(set(keyword_tokens(query)))
    assert terms
    placeholders = ", ".join("?" for _ in terms)
    matches = _rows(
        ukrainian_store,
        "SELECT w.window_id, w.text FROM terms t JOIN windows w ON w.window_id = t.item_id"
        f" WHERE t.item_type = 'window' AND t.term IN ({placeholders})"
        " GROUP BY w.window_id, w.text HAVING count(DISTINCT t.term) = ?",
        [*terms, len(terms)],
    )
    assert len(matches) == 1
    assert RELEASE_PHRASE in matches[0][1]


def test_accent_fold_finds_the_yosyp_window(ukrainian_store: Path) -> None:
    assert keyword_tokens("йосип") == ["иосип"]
    yosyp_windows = {
        row[0]
        for row in _rows(
            ukrainian_store, "SELECT window_id FROM windows WHERE contains(text, ?)", ["Йосип"]
        )
    }
    assert yosyp_windows
    with_term = {
        row[0]
        for row in _rows(
            ukrainian_store,
            "SELECT item_id FROM terms WHERE item_type = 'window' AND term = ?",
            ["иосип"],
        )
    }
    assert yosyp_windows <= with_term


def test_term_docs_one_row_per_item(ukrainian_store: Path) -> None:
    for item_type, (table, id_column) in ITEM_TABLES.items():
        ids = [row[0] for row in _rows(ukrainian_store, f"SELECT {id_column} FROM {table}")]
        assert ids, item_type
        docs = _rows(
            ukrainian_store,
            "SELECT item_id, meeting_id, length FROM term_docs WHERE item_type = ?",
            [item_type],
        )
        # One row per item, and no row for an item that does not exist.
        assert sorted(item_id for item_id, _, _ in docs) == sorted(ids), item_type
        assert {meeting_id for _, meeting_id, _ in docs} == {"ukrainian-meeting"}
        sums = dict(
            _rows(
                ukrainian_store,
                "SELECT item_id, sum(tf) FROM terms WHERE item_type = ? GROUP BY item_id",
                [item_type],
            )
        )
        assert set(sums) <= set(ids), item_type
        assert {item_id: length for item_id, _, length in docs} == {
            item_id: sums.get(item_id, 0) for item_id in ids
        }, item_type
    assert _rows(ukrainian_store, "SELECT count(*) FROM terms WHERE tf < 1") == [(0,)]
    assert _rows(ukrainian_store, "SELECT DISTINCT item_type FROM terms ORDER BY item_type") == [
        (item_type,) for item_type in sorted(ITEM_TABLES)
    ]

    empty = _rows(ukrainian_store, "SELECT utterance_id FROM utterances WHERE text = '...'")
    assert len(empty) == 1
    (empty_id,) = empty[0]
    assert _rows(
        ukrainian_store,
        "SELECT length FROM term_docs WHERE item_type = 'utterance' AND item_id = ?",
        [empty_id],
    ) == [(0,)]
    assert _rows(
        ukrainian_store,
        "SELECT count(*) FROM terms WHERE item_type = 'utterance' AND item_id = ?",
        [empty_id],
    ) == [(0,)]


def test_terms_read_on_locked_connection_loads_no_extension(ukrainian_store: Path) -> None:
    # duckdb_extensions() lists the user's extension folder, which a locked connection may not
    # read, so the statically linked extensions come from a plain in-memory connection. On the
    # locked connection, duckdb_functions() names the extension of every function it can call.
    plain = duckdb.connect()
    try:
        static = {
            row[0]
            for row in plain.execute(
                "SELECT extension_name FROM duckdb_extensions()"
                " WHERE install_mode = 'STATICALLY_LINKED'"
            ).fetchall()
        }
    finally:
        plain.close()
    assert static

    conn = store.open_store_reader(ukrainian_store, guarded=True)
    try:
        assert conn.execute("SELECT current_setting('enable_external_access')").fetchone() == (
            False,
        )
        release = conn.execute(
            "SELECT item_type, item_id FROM terms WHERE term = ? ORDER BY item_type, item_id",
            keyword_tokens("РЕЛІЗ"),
        ).fetchall()
        assert ("window", "ukrainian-meeting#w0001") in release
        providers = {
            row[0]
            for row in conn.execute(
                "SELECT DISTINCT extension_name FROM duckdb_functions()"
                " WHERE extension_name IS NOT NULL"
            ).fetchall()
        }
    finally:
        conn.close()
    assert providers
    assert providers <= static
    assert "fts" not in providers
