import json
from hashlib import sha256
from pathlib import Path

import pytest

from mnv.cli import main
from mnv.embeddings import HashEmbedder
from mnv.mcp_query_safety import QueryError, execute_query
from mnv.store import STORE_FILE

DATA = Path(__file__).resolve().parents[1] / "data"


@pytest.fixture(scope="module")
def store(tmp_path_factory):
    store_dir = tmp_path_factory.mktemp("query-store")
    assert main(["ingest", str(DATA), "--store", str(store_dir), "--embedder", "hash"]) == 0
    return store_dir


def _embed_text(text):
    return HashEmbedder().embed([text])[0].tolist()


def _format_cell(value):
    if isinstance(value, (list, tuple)) and len(value) > 16:
        if all(isinstance(item, float) for item in value):
            return f"<vector {len(value)}>"
    return value


def _query(store, sql, *, embed_text=_embed_text):
    return execute_query(store, sql, embed_text=embed_text, format_cell=_format_cell)


def test_guarded_store_read(store):
    meetings = [
        ["2026-11-03-weekly-sync"],
        ["2026-11-10-product-review"],
        ["2026-11-17-incident-retro"],
    ]
    for sql in (
        "SELECT meeting_id FROM meetings ORDER BY meeting_id",
        "FROM meetings SELECT meeting_id ORDER BY meeting_id",
    ):
        assert json.loads(_query(store, sql)) == {
            "columns": ["meeting_id"],
            "rows": meetings,
            "row_count": 3,
            "truncated": False,
        }

    settings = _query(
        store,
        "SELECT current_setting('access_mode'), current_setting('enable_external_access'),"
        " current_setting('lock_configuration')",
    )
    assert json.loads(settings)["rows"] == [["read_only", False, True]]


@pytest.mark.parametrize(
    "sql",
    [
        "DELETE FROM utterances",
        "CREATE TEMP TABLE t AS SELECT 1",
        "PRAGMA database_list",
        "CALL pragma_version()",
        "EXPLAIN SELECT 1",
        "SET threads = 1",
        "ATTACH 'x.duckdb'",
        "INSTALL vss",
        "SELECT 1; DROP TABLE utterances",
        "SELECT 1; SELECT 2",
        "SELECT FROM",
        "  ",
    ],
)
def test_statement_gate_preserves_store(store, sql):
    database = store / STORE_FILE
    before = sha256(database.read_bytes()).digest()
    with pytest.raises(QueryError, match="^rejected:") as caught:
        _query(store, sql)
    assert caught.value.marker == "rejected"
    assert sha256(database.read_bytes()).digest() == before


def test_binder_error_preserves_diagnostic(store):
    with pytest.raises(QueryError, match="^error:.*no_such_column") as caught:
        _query(store, "SELECT no_such_column FROM utterances")
    assert caught.value.marker == "error"
    assert "Binder Error" in caught.value.message


@pytest.mark.parametrize("reader", ["read_csv", "glob"])
def test_external_access_denies_disposable_fixture(store, tmp_path, reader):
    file = tmp_path / "fixture-entry.csv"
    file.write_text("name\nfixture-content\n", encoding="utf-8")
    target = file if reader == "read_csv" else tmp_path / "*"
    escaped_target = str(target).replace("'", "''")
    with pytest.raises(QueryError, match="file system operations are disabled") as caught:
        _query(store, f"SELECT * FROM {reader}('{escaped_target}')")
    assert "fixture-content" not in caught.value.message
    if reader == "glob":
        assert file.name not in caught.value.message
