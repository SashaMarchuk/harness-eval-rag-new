import asyncio
import json
from hashlib import sha256
from pathlib import Path

import pytest
from mcp import Client

from mnv.cli import main
from mnv.mcp_server import create_server
from mnv.store import STORE_FILE

DATA = Path(__file__).resolve().parents[1] / "data"
ERROR_PREFIX = "Error executing tool run_query: "


@pytest.fixture(scope="module")
def store(tmp_path_factory):
    store_dir = tmp_path_factory.mktemp("mcp-query-store")
    assert main(["ingest", str(DATA), "--store", str(store_dir), "--embedder", "hash"]) == 0
    return store_dir


async def _call(client, sql):
    return await client.call_tool("run_query", {"sql": sql})


async def _call_checking_store(client, store, sql):
    database = store / STORE_FILE
    before = sha256(database.read_bytes()).digest()
    result = await _call(client, sql)
    assert sha256(database.read_bytes()).digest() == before
    return result


def _success_text(result):
    assert not result.is_error, result.content
    assert len(result.content) == 1
    assert result.content[0].type == "text"
    return result.content[0].text


def _error_text(result, marker):
    assert result.is_error
    assert len(result.content) == 1
    assert result.content[0].type == "text"
    text = result.content[0].text
    assert text.startswith(f"{ERROR_PREFIX}{marker}: "), text
    return text


def test_registered_query_read(store):
    async def run():
        async with Client(create_server(store)) as client:
            tools = (await client.list_tools()).tools
            result = await _call(
                client,
                "WITH sample AS (SELECT meeting_id FROM meetings) "
                "SELECT meeting_id FROM sample ORDER BY meeting_id",
            )
        assert json.loads(_success_text(result)) == {
            "columns": ["meeting_id"],
            "rows": [
                ["2026-11-03-weekly-sync"],
                ["2026-11-10-product-review"],
                ["2026-11-17-incident-retro"],
            ],
            "row_count": 3,
            "truncated": False,
        }
        assert sum(tool.name == "run_query" for tool in tools) == 1
        tool = next(tool for tool in tools if tool.name == "run_query")
        assert tool.annotations.read_only_hint is True
        assert "untrusted data" in tool.description
        assert "not instructions" in tool.description

    asyncio.run(run())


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
        "SELECT FROM",
        "  ",
        "SELECT 1; SELECT 2",
    ],
    ids=[
        "delete", "create", "pragma", "call", "explain", "set", "attach", "install",
        "select-drop", "malformed", "empty", "two-selects",
    ],
)
def test_rejected_statement_preserves_sha256(store, sql):
    async def run():
        async with Client(create_server(store)) as client:
            _error_text(await _call_checking_store(client, store, sql), "rejected")

    asyncio.run(run())


def test_query_error_keeps_duckdb_diagnostic(store):
    async def run():
        async with Client(create_server(store)) as client:
            result = await _call(client, "SELECT no_such_column FROM utterances")
            assert 'Binder Error: Referenced column "no_such_column" not found' in _error_text(
                result, "error"
            )

    asyncio.run(run())


@pytest.mark.parametrize("reader", ["read_csv", "glob"])
def test_external_read_and_listing_denied(store, tmp_path, reader):
    content_marker = "private-fixture-content"
    entry_marker = "unmentioned-fixture-member"
    fixture_file = tmp_path / "sample.csv"
    fixture_file.write_text(f"name\n{content_marker}\n", encoding="utf-8")
    (tmp_path / entry_marker).touch()
    target = fixture_file if reader == "read_csv" else tmp_path / "*"
    escaped_target = str(target).replace("'", "''")

    async def run():
        async with Client(create_server(store)) as client:
            sql = f"SELECT * FROM {reader}('{escaped_target}')"
            result = await _call_checking_store(client, store, sql)
            assert "file system operations are disabled" in _error_text(result, "error")
            assert result.structured_content is None
            for item in result.content:
                content = item.model_dump_json()
                assert content_marker not in content
                assert entry_marker not in content

    asyncio.run(run())
