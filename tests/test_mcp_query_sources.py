"""What a query of `run_query` may read, and the local paths it never shows (MCP-004)."""

import json
import os
from pathlib import Path

import duckdb
import pytest

from mnv import mcp_query_safety
from mnv.cli import main
from mnv.mcp_query_safety import QueryError, execute_query
from mnv.store import STORE_FILE, open_store_reader

DATA = Path(__file__).resolve().parents[1] / "data"
# As a constant inside SQL. The cast puts a path into the error text of DuckDB.
SQL_TEXT = "SELECT ''x''::INET"
SETTINGS = ("access_mode", "enable_external_access", "lock_configuration")


@pytest.fixture(scope="module")
def store(tmp_path_factory):
    store_dir = tmp_path_factory.mktemp("sources") / "private-store"
    assert main(["ingest", str(DATA), "--store", str(store_dir), "--embedder", "hash"]) == 0
    return store_dir


def query(store, sql):
    return execute_query(store, sql, embed_text=lambda text: [0.0] * 256, format_cell=lambda value: value)


def rows(store, sql):
    return json.loads(query(store, sql))["rows"]


def answer(store, sql):
    try:
        return query(store, sql)
    except QueryError as error:
        return str(error)


def refused(store, sql):
    with pytest.raises(QueryError, match="^rejected: ") as caught:
        query(store, sql)
    assert str(store) not in str(caught.value)
    return str(caught.value)


def _value(kind):
    """A constant that a parameter of this type accepts."""
    if kind is None or kind in ("VARCHAR", "JSON") or kind.startswith(("ANY", "T", "\"")):
        return "'temp_directory'"
    return "1" if kind.endswith(("INT", "INTEGER", "DOUBLE", "FLOAT")) else "NULL"


def _all_sources():
    """A query for each function, pragma, view and setting that this DuckDB lists."""
    with duckdb.connect() as conn:
        for name, kind, types in conn.execute(
            "SELECT function_name, function_type, arg_min(parameter_types, len(parameter_types)) FROM duckdb_functions() "
            "WHERE function_name != 'sleep_ms' GROUP BY ALL ORDER BY ALL"
        ).fetchall():
            call = f'"{name}"({", ".join(_value(item) for item in types)})'
            if kind in ("table", "table_macro", "pragma"):
                yield from (f"FROM {call}", f'FROM "{name}"()', f"FROM \"{name}\"('SELECT 1')")
                yield f"PRAGMA {name}"
            else:
                yield f"SELECT {call}"
                # A function may run or plan a text. Its flags are optional.
                yield f'SELECT "{name}"(\'{SQL_TEXT}\')'
        for (schema, name) in conn.execute("SELECT schema_name, view_name FROM duckdb_views()").fetchall():
            yield from (f'FROM "{name}"', f'FROM {schema}."{name}"')
            yield f'WITH "{name}" AS (SELECT 1) FROM (SHOW "{name}")'
        for (name,) in conn.execute("SELECT name FROM duckdb_settings()").fetchall():
            yield f"SELECT current_setting('{name}')"
            yield f"WITH {name} AS (SELECT 1) FROM (SHOW {name})"


def test_no_source_of_duckdb_shows_a_local_path(store):
    private = {str(path) for folder in (store, Path.home()) for path in (folder, folder.resolve())}
    queries = list(dict.fromkeys(_all_sources()))
    assert len(queries) > 1000
    assert [sql for sql in queries if any(path in answer(store, sql) for path in private)] == []


@pytest.mark.parametrize("sql", [
    "SELECT path FROM duckdb_databases()",
    "FROM duckdb_databases",
    "FROM pragma_database_list",
    "FROM pg_catalog.pg_settings",
    "FROM information_schema.tables",
    "FROM sqlite_master",
    "FROM query('FROM duckdb_databases()')",
    "FROM system.main.duckdb_settings()",
    "FROM 'layers.duckdb'",
    "FROM read_text('layers.duckdb')",
    "SELECT (SELECT max(path) FROM duckdb_databases())",
    "SELECT 1 LIMIT (SELECT count(path) FROM duckdb_databases())",
    "SELECT 1 ORDER BY (SELECT max(path) FROM duckdb_databases())",
    "SELECT 1 FROM meetings WHERE EXISTS (FROM duckdb_databases())",
    "FROM meetings JOIN duckdb_databases() ON true",
    "FROM range((SELECT length(max(path)) FROM duckdb_databases()))",
    "SELECT 1 UNION ALL SELECT path FROM duckdb_databases()",
    "FROM duckdb_databases() PIVOT (count(*) FOR path IN ('a'))",
    "SELECT list_transform([1], lambda x: (SELECT max(path) FROM duckdb_databases()))",
    "WITH a AS (SELECT path FROM duckdb_databases()) FROM a",
    # A CTE does not see itself or a later one, so these names mean the views of DuckDB.
    "WITH pragma_database_list AS (FROM pragma_database_list) FROM pragma_database_list",
    "WITH a AS (FROM duckdb_databases), duckdb_databases AS (SELECT 1) FROM a",
    "WITH RECURSIVE duckdb_databases AS (FROM duckdb_databases UNION ALL FROM duckdb_databases) FROM duckdb_databases",
    "SELECT (WITH duckdb_databases AS (SELECT 1) FROM duckdb_databases), path FROM duckdb_databases",
    # The Kelvin sign is not the letter k.
    'WITH "duc\u212adb_databases" AS (SELECT 1) FROM duckdb_databases',
    "SELECT current_setting('temp_directory')",
    "SELECT CURRENT_SETTING('temp_directory')",
    "SELECT main.current_setting('temp_directory')",
    "SELECT 'temp_directory'.current_setting()",
    "SELECT current_setting('temp' || '_directory')",
    "SELECT list_transform(['temp_directory'], lambda x: current_setting(x))",
    "WITH temp_directory AS (SELECT 1) FROM (SHOW temp_directory)",
    'WITH """databases""" AS (SELECT 1) FROM (SHOW """databases""")',
    "SELECT json_serialize_plan('SELECT current_setting(''temp_directory'')', optimize := true)",
    "SELECT json_serialize_plan('SELECT ''x''::INET')",
    "SELECT get_block_size('layers')",
    "SELECT pg_get_viewdef(1)",
    "SHOW DATABASES",
    "SHOW ALL TABLES",
    "DESCRIBE duckdb_databases",
    "SUMMARIZE duckdb_databases",
    "FROM (SHOW DATABASES)",
])
def test_other_sources_are_refused(store, sql):
    refused(store, sql)


def test_very_long_query_is_refused(store):
    allowed = "SELECT 1 --"
    assert rows(store, allowed.ljust(mcp_query_safety.MAX_SQL_CHARS, "x")) == [[1]]
    assert "100,000 characters" in refused(store, allowed.ljust(mcp_query_safety.MAX_SQL_CHARS + 1, "x"))


def test_very_deep_query_is_refused(store):
    refused(store, "SELECT " + "(SELECT " * 400 + "1" + ")" * 400)


@pytest.mark.parametrize(("sql", "expected"), [
    ("SELECT count(*) FROM meetings", [[3]]),
    ("SELECT count(*) FROM main.MEETINGS", [[3]]),
    ("SELECT count(*) FROM layers.meetings", [[3]]),
    ("SELECT count(*) FROM layers.main.meetings", [[3]]),
    ("WITH a AS (SELECT 1 AS n), b AS (SELECT n + 1 FROM a) FROM b", [[2]]),
    ("WITH meetings AS (SELECT count(*) AS n FROM meetings) FROM meetings", [[3]]),
    ("WITH a AS (SELECT 7 AS n) SELECT (SELECT max(n) FROM A)", [[7]]),
    ("WITH RECURSIVE t(n) AS (SELECT 1 UNION ALL SELECT n + 1 FROM t WHERE n < 3) FROM t", [[1], [2], [3]]),
    ("FROM range(2)", [[0], [1]]),
    ("FROM generate_series(1, 2)", [[1], [2]]),
    ("FROM unnest([4, 5])", [[4], [5]]),
    ("SELECT unnest([4, 5])", [[4], [5]]),
    ("SELECT key FROM json_each('{\"a\": 1}')", [["a"]]),
    ("SELECT key FROM json_tree('{\"a\": 1}') WHERE key IS NOT NULL", [["a"]]),
    ("VALUES (1)", [[1]]),
    ("WITH meetings AS (SELECT 1) SELECT column_name FROM (SHOW meetings) LIMIT 1", [["meeting_id"]]),
    ("WITH a AS (SELECT 1 AS n) SELECT column_name FROM (DESCRIBE a)", [["n"]]),
])
def test_allowed_sources(store, sql, expected):
    assert rows(store, sql) == expected


def test_tables_and_settings_can_be_listed(store):
    tables = [name for (name,) in rows(store, "SHOW TABLES")]
    assert "meetings" in tables
    for sql in ("DESCRIBE meetings", "SHOW meetings", "FROM (DESCRIBE meetings)", "SUMMARIZE meetings"):
        assert rows(store, sql)[0][0] == "meeting_id"
    for name in SETTINGS:
        assert len(rows(store, f"SELECT current_setting('{name}')")) == 1


def test_error_texts_name_folders_without_showing_them(store, tmp_path, monkeypatch):
    home = tmp_path / "private-home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))
    text = answer(store, "SELECT 'x'::INET")
    assert text.startswith("error: ") and "private-home" not in text

    def fail(text):
        from mnv.embeddings import ModelLoadError

        raise ModelLoadError(f"no model in {home}/cache or {store}/model")

    with pytest.raises(QueryError) as caught:
        execute_query(store, "SELECT embed('a')", embed_text=fail, format_cell=str)
    assert str(caught.value) == "error: no model in <home>/cache or <store>/model"


def test_replaced_store_of_an_open_reader(store):
    """A store that a build replaces while a reader is open is read under another name."""
    reader = open_store_reader(store, guarded=True)
    try:
        copy = store / "copy.duckdb"
        copy.write_bytes((store / STORE_FILE).read_bytes())
        os.replace(copy, store / STORE_FILE)
        assert rows(store, "SELECT current_database()") == [["published"]]
        for name in ("meetings", "main.meetings", "published.meetings"):
            assert rows(store, f"SELECT count(*) FROM {name}") == [[3]]
        refused(store, "SELECT path FROM duckdb_databases()")
        refused(store, "SELECT current_setting('temp_directory')")
        assert str(store) not in answer(store, "SELECT 'x'::INET")
    finally:
        reader.close()
