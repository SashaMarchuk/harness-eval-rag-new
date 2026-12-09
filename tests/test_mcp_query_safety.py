import asyncio
import json
import os
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
from time import monotonic

import duckdb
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


@pytest.mark.parametrize("sql", ["SELECT ?, $named"], ids=["mixed-parameters"])
def test_rejected_statement_preserves_sha256(store, sql):
    async def run():
        async with Client(create_server(store)) as client:
            _error_text(await _call_checking_store(client, store, sql), "rejected")

    asyncio.run(run())


def test_long_duckdb_diagnostic_fits_client_response(store):
    async def run():
        async with Client(create_server(store)) as client:
            name = "missing_" + "x" * 20_000
            text = _error_text(await _call(client, f'SELECT "{name}" FROM meetings'), "error")
        assert "Binder Error" in text and "missing_" in text
        assert len(text) <= 20_000

    asyncio.run(run())


@pytest.mark.parametrize("projection", ["{}", "embed('valid'), {}", "embed({})"])
def test_constant_binder_diagnostic(store, projection):
    expression = "constant_or_null(text, TRUE)"
    sql = f"SELECT {expression} FROM utterances"
    with (
        duckdb.connect(str(store / STORE_FILE), read_only=True) as connection,
        pytest.raises(duckdb.BinderException) as caught,
    ):
        connection.sql(sql)
    sql = f"SELECT {projection.format(expression)} FROM utterances"

    async def run():
        async with Client(create_server(store)) as client:
            text = _error_text(await _call(client, sql), "error")
            assert text == f"{ERROR_PREFIX}error: {caught.value}"

    asyncio.run(run())


def _output(columns, rows, *, truncated=False):
    return {
        "columns": columns,
        "rows": rows,
        "row_count": len(rows),
        "truncated": truncated,
    }


def _matches_output(result, columns, rows, *, truncated=False):
    text = _success_text(result)
    assert len(text) <= 20_000
    expected = _output(columns, rows, truncated=truncated)
    assert json.loads(text) == expected
    assert text == json.dumps(expected, ensure_ascii=False)
    return text


def test_client_embed_from_stdin(store):
    code = (
        "import asyncio, sys\n"
        "from pathlib import Path\n"
        "from mcp import Client\n"
        "from mnv.mcp_server import create_server\n"
        "async def run():\n"
        "    async with Client(create_server(Path(sys.argv[1]))) as client:\n"
        "        result = await client.call_tool('run_query', "
        "{'sql': \"SELECT embed('test') AS v\"})\n"
        "        assert not result.is_error, result.content\n"
        "        print(result.content[0].text)\n"
        "asyncio.run(run())\n"
    )
    result = subprocess.run(
        [sys.executable, "-", str(store)], input=code, text=True, capture_output=True,
        check=True, timeout=10,
    )
    assert json.loads(result.stdout)["rows"] == [["<vector 256>"]]


def _observe_hash_worker(tmp_path, monkeypatch, *, slow=False):
    log = tmp_path / "calls.jsonl"
    log.touch()
    # Install the probe in the worker interpreter, around the actual store backend.
    (tmp_path / "sitecustomize.py").write_text(
        "import json, os, time\n"
        "from mnv.embeddings import HashEmbedder\n"
        "actual = HashEmbedder.embed\n"
        "def record(self, texts):\n"
        f"    with open({str(log)!r}, 'a') as stream:\n"
        f"        print(json.dumps({'os.getpid()' if slow else 'texts'}), file=stream)\n"
        f"    time.sleep({30 if slow else 0})\n"
        "    return actual(self, texts)\n"
        "HashEmbedder.embed = record\n"
    )
    monkeypatch.setenv("PYTHONPATH", str(tmp_path), prepend=os.pathsep)
    return log


@pytest.fixture
def embed_calls(store, tmp_path, monkeypatch):
    log = _observe_hash_worker(tmp_path, monkeypatch)

    def read():
        return [text for line in log.read_text().splitlines() for text in json.loads(line)]

    return read, lambda: log.write_text("")


def test_client_timeout_stops_embedding(store, tmp_path, monkeypatch):
    log = _observe_hash_worker(tmp_path, monkeypatch, slow=True)

    async def run():
        async with Client(create_server(store)) as client:
            started = monotonic()
            _error_text(await _call(client, "SELECT embed('slow')"), "timeout")
            assert 5 <= monotonic() - started < 10
            pid = int(log.read_text())
            started = monotonic()
            _matches_output(await _call(client, "SELECT 1 AS ok"), ["ok"], [[1]])
            assert monotonic() - started < 1
            with pytest.raises(ProcessLookupError):
                os.kill(pid, 0)

    asyncio.run(run())


@pytest.mark.parametrize(
    "sql",
    [
        "SELECT embed(text) FROM utterances",
        "SELECT embed(text) FROM (SELECT text FROM utterances LIMIT 1)",
    ],
    ids=["utterance-column", "single-row-column"],
)
def test_client_embed_rejects_columns(store, embed_calls, sql):
    calls, _ = embed_calls
    async def run():
        async with Client(create_server(store)) as client:
            rejected = await _call_checking_store(client, store, sql)
            assert "requires a constant expression" in _error_text(rejected, "rejected")
            assert calls() == []
            _matches_output(await _call(client, "SELECT 1 AS ok"), ["ok"], [[1]])

    asyncio.run(run())


def test_client_embed_budget(store, embed_calls):
    calls, clear = embed_calls
    async def run():
        async with Client(create_server(store)) as client:
            texts = [f"word {i}" for i in range(9)]
            expressions = [f"embed('{text}') AS v{i}" for i, text in enumerate(texts)]
            accepted = await _call(client, "SELECT " + ", ".join(expressions[:8]))
            _matches_output(accepted, [f"v{i}" for i in range(8)], [["<vector 256>"] * 8])
            assert calls() == texts[:8]

            clear()
            sql = "SELECT " + ", ".join(expressions)
            rejected = await _call_checking_store(client, store, sql)
            assert "at most 8 distinct texts" in _error_text(rejected, "rejected")
            assert len(calls()) == len(set(calls())) == 8

            clear()
            accepted = await _call(client, "SELECT embed(repeat('é', 1000)) AS v")
            _matches_output(accepted, ["v"], [["<vector 256>"]])
            rejected = await _call_checking_store(
                client, store, "SELECT embed(repeat('é', 1001)) AS v"
            )
            assert "at most 1000 characters" in _error_text(rejected, "rejected")
            assert calls() == ["é" * 1000]
            _matches_output(await _call(client, "SELECT 1 AS ok"), ["ok"], [[1]])

    asyncio.run(run())


def test_client_embed_memoization(store, embed_calls, monkeypatch):
    calls, _ = embed_calls
    # The store selects the backend even when the process default differs.
    monkeypatch.setenv("MNV_EMBEDDER", "model2vec")
    sql = "SELECT embed('repeat') AS v, embed('repeat') AS w FROM range(3)"

    async def run():
        async with Client(create_server(store)) as client:
            expected_rows = [["<vector 256>", "<vector 256>"]] * 3
            _matches_output(await _call(client, sql), ["v", "w"], expected_rows)
            assert calls() == ["repeat"]
            _matches_output(await _call(client, sql), ["v", "w"], expected_rows)
            assert calls() == ["repeat", "repeat"]

    asyncio.run(run())


def test_registered_query_validates_stored_dimension(retrieval_store):
    with duckdb.connect(str(retrieval_store / STORE_FILE)) as connection:
        connection.execute("UPDATE store_info SET value = 'broken' WHERE key = 'dimension'")

    async def run():
        async with Client(create_server(retrieval_store)) as client:
            text = _error_text(await _call(client, "SELECT 1"), "error")
            assert "invalid embedding dimension" in text

    asyncio.run(run())
