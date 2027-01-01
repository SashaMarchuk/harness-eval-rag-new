import asyncio
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from threading import Event
from time import monotonic

import duckdb
import pytest
from mcp import Client

from mnv import mcp_query_safety
from mnv.cli import main
from mnv.mcp_query_safety import QUERY_TIMEOUT_SECONDS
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
        "SELECT ?, $named",
        "SELECT FROM",
        "  ",
        "SELECT 1; SELECT 2",
    ],
    ids=[
        "delete",
        "create",
        "pragma",
        "call",
        "explain",
        "set",
        "attach",
        "install",
        "select-drop",
        "mixed-parameters",
        "malformed",
        "empty",
        "two-selects",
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


def test_long_duckdb_diagnostic_fits_client_response(store):
    async def run():
        async with Client(create_server(store)) as client:
            name = "missing_" + "x" * 20_000
            text = _error_text(await _call(client, f'SELECT "{name}" FROM meetings'), "error")
        assert "Binder Error" in text and "missing_" in text
        assert len(text) <= 20_000

    asyncio.run(run())


@pytest.mark.parametrize("cell", ["'Infinity'::DOUBLE", "MAP([DATE '2026-01-01'], [1])"])
def test_non_json_result_has_a_diagnostic(store, cell):
    async def run():
        async with Client(create_server(store)) as client:
            text = _error_text(await _call(client, f"SELECT {cell} AS value"), "error")
        assert "result cannot be represented as JSON" in text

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
            assert f"cannot read the function {reader}" in _error_text(result, "rejected")
            assert result.structured_content is None
            for item in result.content:
                content = item.model_dump_json()
                assert content_marker not in content
                assert entry_marker not in content

    asyncio.run(run())


@pytest.mark.parametrize(
    ("generated", "limit", "returned", "truncated"),
    [
        (0, None, 0, False),
        (99, None, 99, False),
        (100, None, 100, False),
        (101, None, 100, True),
        (1000, None, 100, True),
        (1000, 500, 100, True),
        (1000, 50, 50, False),
    ],
)
def test_client_row_cap(store, generated, limit, returned, truncated):
    async def run():
        async with Client(create_server(store)) as client:
            sql = f"SELECT * FROM range({generated}) ORDER BY range"
            if limit is not None:
                sql += f" LIMIT {limit}"
            result = await _call(client, sql)
        assert json.loads(_success_text(result)) == {
            "columns": ["range"],
            "rows": [[i] for i in range(returned)],
            "row_count": returned,
            "truncated": truncated,
        }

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


def test_client_output_cap(store):
    exact_length = 20_000 - len(json.dumps(_output(["s"], [[""]])))
    escaped = 'é"\\\n'

    async def run():
        async with Client(create_server(store)) as client:
            result = await _call(client, "SELECT repeat('x', 5000) AS s FROM range(10)")
            _matches_output(result, ["s"], [["x" * 5000]] * 3, truncated=True)
            assert len(json.dumps(_output(["s"], [["x" * 5000]] * 4, truncated=True))) > 20_000

            exact = await _call(client, f"SELECT repeat('x', {exact_length}) AS s")
            assert len(_matches_output(exact, ["s"], [["x" * exact_length]])) == 20_000
            over = await _call(client, f"SELECT repeat('x', {exact_length + 1}) AS s")
            _matches_output(over, ["s"], [], truncated=True)
            oversized = await _call(client, "SELECT repeat('x', 30000) AS s")
            _matches_output(oversized, ["s"], [], truncated=True)

            sql = f"SELECT i, repeat('{escaped}', 850) AS s FROM range(10) AS t(i) ORDER BY i"
            unicode_result = await _call(client, sql)
            rows = [[i, escaped * 850] for i in range(3)]
            text = _matches_output(unicode_result, ["i", "s"], rows, truncated=True)
            assert len(text.encode("utf-8")) > 20_000
            next_row = rows + [[3, escaped * 850]]
            assert (
                len(json.dumps(_output(["i", "s"], next_row, truncated=True), ensure_ascii=False))
                > 20_000
            )

            sql = f'SELECT 1 AS "{"x" * 20_001}"'
            metadata = await _call_checking_store(client, store, sql)
            error = _error_text(metadata, "error")
            assert "column metadata exceeds the response character limit" in error
            assert len(error) <= 20_000

            small = await _call(client, "SELECT 'short' AS s")
            _matches_output(small, ["s"], [["short"]])

            sql = (
                "SELECT i, embedding, repeat('x', 5000) AS s "
                "FROM (SELECT embedding FROM utterances LIMIT 1), range(10) AS t(i) ORDER BY i"
            )
            vectors = await _call(client, sql)
            _matches_output(
                vectors,
                ["i", "embedding", "s"],
                [[i, "<vector 256>", "x" * 5000] for i in range(3)],
                truncated=True,
            )

    asyncio.run(run())


async def _timed_client_query(store):
    async with Client(create_server(store)) as client:
        sql = "SELECT sum(a.range * b.range) FROM range(10000000) a, range(10000000) b"
        started = monotonic()
        result = await _call(client, sql)
        elapsed = monotonic() - started
        follow_up = await _call(client, "SELECT 1 AS ok")
    assert QUERY_TIMEOUT_SECONDS == 5
    assert "query exceeded 5 seconds" in _error_text(result, "timeout")
    assert 5 <= elapsed <= 10, elapsed
    _matches_output(follow_up, ["ok"], [[1]])
    return elapsed


def test_client_query_timeout(store):
    script = (
        "import asyncio, runpy, sys\n"
        "from pathlib import Path\n"
        "test = runpy.run_path(sys.argv[1])['_timed_client_query']\n"
        "print(asyncio.run(test(Path(sys.argv[2]))))\n"
    )
    result = subprocess.run(
        [sys.executable, "-c", script, str(Path(__file__).resolve()), str(store)],
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    elapsed = float(result.stdout)
    print(f"MCP query timed out after {elapsed:.3f} seconds")


def test_client_timeout_includes_worker_queue(store, monkeypatch):
    monkeypatch.setattr(mcp_query_safety, "QUERY_TIMEOUT_SECONDS", 0.1)
    release = Event()

    async def run():
        async with Client(create_server(store)) as client:
            loop = asyncio.get_running_loop()
            loop.set_default_executor(ThreadPoolExecutor(max_workers=1))
            occupied = loop.run_in_executor(None, release.wait, 3)
            try:
                _error_text(await _call(client, "SELECT 1"), "timeout")
                assert not occupied.done()
            finally:
                release.set()
                await occupied
            _matches_output(await _call(client, "SELECT 1 AS ok"), ["ok"], [[1]])

    asyncio.run(run())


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


@pytest.mark.parametrize(
    ("sql", "columns", "rows"),
    [
        (
            (
                "SELECT utterance_id FROM utterances ORDER BY array_cosine_similarity("
                "embedding, embed('batch job opened a connection per row')) DESC LIMIT 1"
            ),
            ["utterance_id"],
            [["2026-11-17-incident-retro#u0002"]],
        ),
        (
            (
                "SELECT m.title, count(*) AS n FROM utterances u JOIN meetings m USING (meeting_id) "
                "WHERE u.speaker = 'Priya' GROUP BY m.title ORDER BY m.title"
            ),
            ["title", "n"],
            [["2026-11-17-incident-retro", 3], ["Weekly sync — 2026-11-03", 4]],
        ),
        (
            "SELECT utterance_id, embedding FROM utterances LIMIT 1",
            ["utterance_id", "embedding"],
            None,
        ),
    ],
    ids=["ranking", "filter-and-join", "vector-abbreviation"],
)
def test_client_query_compatibility(store, sql, columns, rows):
    async def run():
        async with Client(create_server(store)) as client:
            result = await _call(client, sql)
        if rows is None:
            payload = json.loads(_success_text(result))
            assert payload["columns"] == columns
            assert payload["row_count"] == 1
            assert payload["truncated"] is False
            ((utterance_id, vector),) = payload["rows"]
            assert "#u" in utterance_id
            assert vector == "<vector 256>"
        else:
            _matches_output(result, columns, rows)

    asyncio.run(run())


def test_registered_query_validates_stored_dimension(retrieval_store):
    with duckdb.connect(str(retrieval_store / STORE_FILE)) as connection:
        connection.execute("UPDATE store_info SET value = 'broken' WHERE key = 'dimension'")

    async def run():
        async with Client(create_server(retrieval_store)) as client:
            text = _error_text(await _call(client, "SELECT 1"), "error")
            assert "invalid embedding dimension" in text

    asyncio.run(run())
