import asyncio
import json
import os
import runpy
from itertools import pairwise
from pathlib import Path
from time import monotonic

import duckdb
import httpx
import mcp
import pytest

from mnv import mcp_query, mcp_query_safety
from mnv.config import load_config
from mnv.embeddings import HashEmbedder, Model2VecEmbedder
from mnv.mcp_server import create_server
from mnv.store import STORE_FILE, StoreError, ingest

DATA = Path(__file__).resolve().parents[1] / "data"
RANKING_SQL = (
    "SELECT utterance_id FROM utterances ORDER BY "
    "array_cosine_similarity(embedding, embed('batch job opened a connection per row')) DESC LIMIT 1"
)
SPEAKER_ROWS = [
    ["2026-11-17-incident-retro", "2026-11-17-incident-retro", 3],
    ["2026-11-03-weekly-sync", "Weekly sync — 2026-11-03", 4],
]
SPEAKER_SQL = (
    "SELECT m.meeting_id, m.title, count(*) AS n FROM utterances u "
    "JOIN meetings m USING (meeting_id) "
    "WHERE u.speaker = 'Priya' GROUP BY m.meeting_id, m.title ORDER BY m.title, m.meeting_id"
)


# D-12: every table of the format 2 store, in catalogue order. A count of None means the
# live count is checked to be positive (the terms count follows the tokenized text).
SAMPLE_COUNTS = {
    "meetings": 3,
    "segments": 3,
    "windows": 3,
    "utterances": 28,
    "terms": None,
    "term_docs": 37,
    "store_info": 5,
}


def assert_count(name, row_count, expected):
    if expected is None:
        assert row_count > 0, name
    else:
        assert row_count == expected, name


@pytest.fixture
def store(tmp_path):
    ingest(DATA, tmp_path, "hash")
    return tmp_path / STORE_FILE


@pytest.mark.parametrize(
    ("source", "counts"),
    [
        (DATA, SAMPLE_COUNTS),
        (
            DATA / "2026-11-03-weekly-sync.txt",
            {
                "meetings": 1, "segments": 1, "windows": 1, "utterances": 13,
                "terms": None, "term_docs": 16, "store_info": 5,
            },
        ),
    ],
)
def test_catalogue_reads_column_types_and_live_counts(source, counts, tmp_path, monkeypatch):
    ingest(source, tmp_path, "hash")
    monkeypatch.setattr(mcp_query, "get_embedder", lambda *args: pytest.fail("loaded an embedder"))

    with duckdb.connect(str(tmp_path / STORE_FILE), read_only=True) as conn:
        catalogue = mcp_query.schema_catalogue(conn)
        assert catalogue["embedder"] == {"name": "hash-256-v1", "dimension": 256}
        assert {function["name"] for function in catalogue["functions"]} == {
            "embed",
            "array_cosine_similarity",
        }
        assert list(catalogue["tables"]) == list(counts)
        for name, expected_count in counts.items():
            table = catalogue["tables"][name]
            expected_columns = conn.execute(f"DESCRIBE {name}").fetchall()
            assert [(col["name"], col["type"]) for col in table["columns"]] == [
                (column, data_type) for column, data_type, *_ in expected_columns
            ]
            assert all(
                col["description"].strip() and len(col["description"].splitlines()) == 1
                for col in table["columns"]
            )
            (live_count,) = conn.execute(f"SELECT count(*) FROM {name}").fetchone()
            assert table["row_count"] == live_count
            assert_count(name, live_count, expected_count)


def test_catalogue_optional_enrichment_tables(store):
    from mnv.enrich_store import publish_items

    with duckdb.connect(str(store)) as conn:
        publish_items(conn, "meeting", [], HashEmbedder())
        conn.execute("""
            CREATE TABLE segment_notes (segment_id VARCHAR, title VARCHAR, summary VARCHAR);
            CREATE TABLE meeting_notes (meeting_id VARCHAR, summary VARCHAR);
            CREATE TABLE enrichment_state (meeting_id VARCHAR, cache_digest VARCHAR);
        """)
        tables = mcp_query.schema_catalogue(conn)["tables"]
        for name in ("items", "segment_notes", "meeting_notes", "enrichment_state"):
            assert tables[name]["row_count"] == 0
            columns = tables[name]["columns"]
            assert [col["name"] for col in columns] == [
                row[0] for row in conn.execute(f"DESCRIBE {name}").fetchall()
            ]
            assert all(col["description"].strip() for col in columns)


def test_catalogue_describes_every_store_table(tmp_path):
    """D-12: describe.schema lists every table of the store, each column described."""
    ingest(DATA, tmp_path, "hash")
    with duckdb.connect(str(tmp_path / STORE_FILE), read_only=True) as conn:
        catalogue = mcp_query.schema_catalogue(conn)
        stored = {
            name for (name,) in conn.execute(
                "SELECT table_name FROM information_schema.tables WHERE table_schema = 'main'"
            ).fetchall()
        }
        assert set(catalogue["tables"]) == stored
        assert list(catalogue["tables"]) == list(SAMPLE_COUNTS)
        for name in stored:
            columns = catalogue["tables"][name]["columns"]
            assert [(c["name"], c["type"]) for c in columns] == [
                (column, data_type)
                for column, data_type, *_ in conn.execute(f"DESCRIBE {name}").fetchall()
            ]
            for column in columns:
                description = column["description"]
                assert description.strip(), (name, column["name"])
                assert len(description.splitlines()) == 1, (name, column["name"])


# The format 1 schema (phase 35 to 37), the same as FORMAT_1_DDL in tests/test_store.py:
# no windows, terms or term_docs tables, and none of the format 2 columns.
FORMAT_1_DDL = """
    CREATE TABLE store_info (key VARCHAR PRIMARY KEY, value VARCHAR NOT NULL);
    CREATE TABLE meetings (
        meeting_id VARCHAR PRIMARY KEY,
        title VARCHAR NOT NULL,
        date VARCHAR,
        participants VARCHAR[] NOT NULL,
        duration_seconds BIGINT,
        summary VARCHAR NOT NULL,
        segment_ids VARCHAR[] NOT NULL,
        source_file VARCHAR NOT NULL,
        source_sha256 VARCHAR NOT NULL,
        embedding FLOAT[256] NOT NULL
    );
    CREATE TABLE segments (
        segment_id VARCHAR PRIMARY KEY,
        meeting_id VARCHAR NOT NULL,
        position INTEGER NOT NULL,
        start_seconds BIGINT,
        last_start_seconds BIGINT,
        speakers VARCHAR[] NOT NULL,
        utterance_ids VARCHAR[] NOT NULL,
        text VARCHAR NOT NULL,
        embedding FLOAT[256] NOT NULL
    );
    CREATE TABLE utterances (
        utterance_id VARCHAR PRIMARY KEY,
        meeting_id VARCHAR NOT NULL,
        segment_id VARCHAR NOT NULL,
        position INTEGER NOT NULL,
        speaker VARCHAR,
        start_seconds BIGINT,
        text VARCHAR NOT NULL,
        embedding FLOAT[256] NOT NULL
    );
"""
FORMAT_1_COLUMNS = {
    "meetings": [
        "meeting_id", "title", "date", "participants", "duration_seconds", "summary",
        "segment_ids", "source_file", "source_sha256", "embedding",
    ],
    "segments": [
        "segment_id", "meeting_id", "position", "start_seconds", "last_start_seconds",
        "speakers", "utterance_ids", "text", "embedding",
    ],
    "utterances": [
        "utterance_id", "meeting_id", "segment_id", "position", "speaker", "start_seconds",
        "text", "embedding",
    ],
    "store_info": ["key", "value"],
}
FORMAT_1_COUNTS = {"meetings": 3, "segments": 3, "utterances": 28, "store_info": 3}


def _make_format_1(store):
    """Rewrite a built store as format 1 wrote it: FORMAT_1_DDL holding the built rows."""
    built = store.with_name("built.duckdb")
    store.rename(built)
    with duckdb.connect(str(store)) as conn:
        conn.execute(FORMAT_1_DDL)
        conn.execute(f"ATTACH '{built.as_posix()}' AS built (READ_ONLY)")
        for table in ("meetings", "segments", "utterances"):
            columns = ", ".join(FORMAT_1_COLUMNS[table])
            conn.execute(f"INSERT INTO {table} SELECT {columns} FROM built.{table}")
        conn.execute(
            "INSERT INTO store_info SELECT key, value FROM built.store_info "
            "WHERE key IN ('embedder', 'dimension')"
        )
        conn.execute("INSERT INTO store_info VALUES ('format_version', '1')")
        conn.execute("DETACH built")
    built.unlink()


def assert_format_1_catalogue(tables):
    """The catalogue of a format 1 store: its four tables and their columns, all described."""
    assert list(tables) == list(FORMAT_1_COLUMNS)
    for name, columns in FORMAT_1_COLUMNS.items():
        assert [column["name"] for column in tables[name]["columns"]] == columns, name
        assert all(
            column["description"].strip() and len(column["description"].splitlines()) == 1
            for column in tables[name]["columns"]
        ), name
        assert tables[name]["row_count"] == FORMAT_1_COUNTS[name], name


def test_catalogue_describes_a_format_1_store(store):
    """D-16, review WR-05: describe.schema keeps working on a format 1 store.

    It lists only the tables the store has, each column with its description.
    """
    _make_format_1(store)
    with duckdb.connect(str(store), read_only=True) as conn:
        assert dict(conn.execute("SELECT key, value FROM store_info").fetchall()) == {
            "format_version": "1", "embedder": "hash-256-v1", "dimension": "256",
        }
        catalogue = mcp_query.schema_catalogue(conn)
        for name in FORMAT_1_COLUMNS:
            assert [(c["name"], c["type"]) for c in catalogue["tables"][name]["columns"]] == [
                (column, data_type)
                for column, data_type, *_ in conn.execute(f"DESCRIBE {name}").fetchall()
            ]
    assert_format_1_catalogue(catalogue["tables"])
    assert catalogue["embedder"] == {"name": "hash-256-v1", "dimension": 256}


def test_catalogue_does_not_read_the_format_version(store):
    """D-16, review WR-05: the catalogue follows the tables, not the format_version value."""
    with duckdb.connect(str(store)) as conn:
        conn.execute("DELETE FROM store_info WHERE key = 'format_version'")
    with duckdb.connect(str(store), read_only=True) as conn:
        catalogue = mcp_query.schema_catalogue(conn)
    assert list(catalogue["tables"]) == list(SAMPLE_COUNTS)
    assert catalogue["tables"]["store_info"]["row_count"] == 4


def test_catalogue_refuses_an_undescribed_column(store):
    """Review WR-04: a column without a description is a StoreError, never a KeyError."""
    with duckdb.connect(str(store)) as conn:
        conn.execute("ALTER TABLE windows ADD COLUMN surprise VARCHAR")
    with (
        duckdb.connect(str(store), read_only=True) as conn,
        pytest.raises(StoreError, match=r"^undescribed column windows\.surprise in store$"),
    ):
        mcp_query.schema_catalogue(conn)


def test_built_in_examples_produce_expected_sample_rows(store):
    with duckdb.connect(str(store), read_only=True) as conn:
        examples = mcp_query.schema_catalogue(conn)["examples"]
        dimension, embed = mcp_query.make_query_embedder(conn)
        conn.create_function("embed", embed, ["VARCHAR"], f"FLOAT[{dimension}]")
        # Execute only the built-in examples against the test fixture.
        assert len(examples) >= 3
        assert all(example["question"].strip() for example in examples)
        rows = {example["sql"]: conn.execute(example["sql"]).fetchall() for example in examples}

    assert all(rows.values())
    assert rows[RANKING_SQL] == [("2026-11-17-incident-retro#u0002",)]
    assert rows[SPEAKER_SQL] == [tuple(row) for row in SPEAKER_ROWS]
    assert rows["SELECT count(*) AS n FROM meetings"] == [(3,)]


def test_speaker_example_distinguishes_meetings_with_same_title(store):
    with duckdb.connect(str(store)) as conn:
        conn.execute("UPDATE meetings SET title = 'Team sync'")
        examples = mcp_query.schema_catalogue(conn)["examples"]
        sql = next(example["sql"] for example in examples if "Priya" in example["question"])
        assert conn.execute(sql).fetchall() == [
            ("2026-11-03-weekly-sync", "Team sync", 4),
            ("2026-11-17-incident-retro", "Team sync", 3),
        ]


def test_query_embedding_loads_the_stored_backend_lazily(store, monkeypatch):
    monkeypatch.setenv("MNV_EMBEDDER", "model2vec")
    monkeypatch.setattr(Model2VecEmbedder, "__init__", lambda *args: pytest.fail("loaded model"))
    get_embedder = mcp_query.get_embedder
    aliases = []

    def record_lookup(alias):
        aliases.append(alias)
        return get_embedder(alias)

    monkeypatch.setattr(mcp_query, "get_embedder", record_lookup)
    with duckdb.connect(str(store), read_only=True) as conn:
        dimension, embed = mcp_query.make_query_embedder(conn)
        assert dimension == 256
        assert aliases == []
        conn.create_function("embed", embed, ["VARCHAR"], f"FLOAT[{dimension}]")
        assert aliases == []
        data_type, vector = conn.execute(
            "SELECT typeof(embed('status page')), embed('status page')"
        ).fetchone()

    assert data_type == "FLOAT[256]"
    assert list(vector) == HashEmbedder().embed(["status page"])[0].tolist()
    assert aliases == ["hash"]


@pytest.mark.parametrize(
    ("key", "value", "message"),
    [
        ("embedder", "unknown", "unknown embedder"),
        ("dimension", "broken", "invalid embedding dimension"),
        ("dimension", "0", "invalid embedding dimension"),
    ],
)
def test_query_embedding_rejects_invalid_metadata(store, key, value, message):
    with duckdb.connect(str(store)) as conn:
        conn.execute("UPDATE store_info SET value = ? WHERE key = ?", [value, key])
    with (
        duckdb.connect(str(store), read_only=True) as conn,
        pytest.raises(StoreError, match=message),
    ):
        mcp_query.make_query_embedder(conn)


def test_formats_vector_cells_and_preserves_ordinary_arrays(store):
    with duckdb.connect(str(store), read_only=True) as conn:
        row = conn.execute("SELECT utterance_id, embedding FROM utterances LIMIT 1").fetchone()
        fixed16, fixed17, floats17, strings17, integers17 = conn.execute("""
            SELECT
                list_transform(range(16), lambda x: x::FLOAT)::FLOAT[16],
                list_transform(range(17), lambda x: x::FLOAT)::FLOAT[17],
                list_transform(range(17), lambda x: x::FLOAT),
                list_transform(range(17), lambda x: x::VARCHAR),
                range(17)
        """).fetchone()

    assert isinstance(row[0], str)
    assert [mcp_query.format_cell(cell) for cell in row] == [row[0], "<vector 256>"]
    assert mcp_query.format_cell(fixed16) == fixed16
    assert mcp_query.format_cell(fixed17) == "<vector 17>"
    assert mcp_query.format_cell(floats17) == "<vector 17>"
    assert mcp_query.format_cell(strings17) == strings17
    assert mcp_query.format_cell(integers17) == integers17


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
async def client(store, anyio_backend):
    async with mcp.Client(create_server(store.parent)) as session:
        yield session


async def _call(client, name, **arguments):
    result = await client.call_tool(name, arguments)
    assert not result.is_error, [content.text for content in result.content]
    payload = json.loads(result.content[0].text)
    assert isinstance(payload, dict)
    return payload


def _remote_stdio(settings):
    return mcp.StdioServerParameters(
        command=str(settings.command), cwd=settings.work, env=dict(os.environ),
        args=["--config", str(settings.config), "mcp", "--store", str(settings.store)],
    )


class GuardedQueries:
    """Exercise the real executor directly for remote stores without publishing SQL."""
    def __init__(self, settings):
        self.store = settings.store
        self.role = load_config(settings.config).models["embed"]

    async def query(self, sql):
        result = await asyncio.to_thread(
            mcp_query_safety.execute_query, self.store, sql,
            format_cell=mcp_query.format_cell, role=self.role,
        )
        return json.loads(result)

    async def error(self, sql, detail):
        with pytest.raises(mcp_query_safety.QueryError) as exc:
            await self.query(sql)
        assert detail in str(exc.value)
        assert os.environ["TEST_MCP_API_KEY"] not in str(exc.value)


@pytest.mark.anyio
async def test_remote_describe_omits_sql(anyio_backend, remote_mcp_store):
    settings = remote_mcp_store
    async with mcp.Client(_remote_stdio(settings)) as client:
        tools = (await client.list_tools()).tools
        assert sorted(tool.name for tool in tools) == ["describe", "get", "search"]
        payload = await _call(client, "describe")
        assert "schema" not in payload
        assert payload["collections"][0]["embedder"] == "openai:trial:tag:1024"
        assert settings.requests() == []


@pytest.mark.anyio
async def test_remote_replacement_disables_sql(store, anyio_backend, remote_mcp_store):
    settings = remote_mcp_store
    server = create_server(store.parent, config=load_config(settings.config))
    (settings.store / STORE_FILE).replace(store)
    async with mcp.Client(server) as client:
        assert "schema" not in await _call(client, "describe")
        result = await client.call_tool("run_query", {"sql": "SELECT embed('billing')"})
        assert result.is_error
        assert "requires a local embedder" in result.content[0].text
        assert settings.requests() == []


@pytest.fixture(params=["matching", "document_prefix", "query_prefix"])
def prefix_case(request, remote_mcp_store):
    settings = remote_mcp_store
    key = request.param
    if key != "matching":
        old_value = {"document_prefix": "passage: ", "query_prefix": "query: "}[key]
        text = settings.config.read_text(encoding="utf-8")
        settings.config.write_text(
            text.replace(f"{key}: '{old_value}'", f"{key}: 'changed: '"),
            encoding="utf-8",
        )
    return settings, key


def test_remote_direct_query_prefix(prefix_case, monkeypatch, openai_transport):
    settings, key = prefix_case
    role = load_config(settings.config).models["embed"]

    def response():
        return httpx.Response(200, json={"data": [
            {"index": 0, "embedding": [1.0] + [0.0] * 1023},
        ]})

    fake = openai_transport(response(), response())
    client = httpx.Client

    def create_client(**kwargs):
        kwargs["transport"] = fake.transport
        return client(**kwargs)

    monkeypatch.setattr(httpx, "Client", create_client)
    with duckdb.connect(str(settings.store / STORE_FILE), read_only=True) as conn:
        dimension, embed = mcp_query.make_query_embedder(conn, role=role)
        assert dimension == 1024
        assert fake.requests == []
        if key == "matching":
            assert len(embed("billing")) == 1024
            assert [request["body"]["input"] for request in fake.requests] == [
                ["dimension probe"], ["query: billing"],
            ]
        else:
            with pytest.raises(StoreError, match=key):
                embed("billing")
            assert fake.requests == []


@pytest.mark.anyio
async def test_remote_guarded_query_prefix(anyio_backend, prefix_case):
    settings, key = prefix_case
    queries = GuardedQueries(settings)
    assert (await queries.query("SELECT 1"))["rows"] == [[1]]
    assert settings.requests() == []
    sql = "SELECT array_length(embed('billing'))"
    if key == "matching":
        assert (await queries.query(sql))["rows"] == [[1024]]
    else:
        await queries.error(sql, key)

    requests = settings.requests()
    if key == "matching":
        assert [request["input"] for request in requests] == [
            ["dimension probe"], ["query: billing"],
        ]
    else:
        assert requests == []


@pytest.mark.anyio
async def test_remote_guarded_query_uses_store_dimension(anyio_backend, remote_mcp_store):
    settings = remote_mcp_store
    queries = GuardedQueries(settings)
    with duckdb.connect(str(settings.store / STORE_FILE), read_only=True) as conn:
        schema = mcp_query.schema_catalogue(conn)
    assert schema["functions"][0]["signature"] == "embed(text VARCHAR) -> FLOAT[1024]"
    assert (await queries.query("SELECT count(*) FROM utterances"))["rows"] == [
        [1],
    ]
    await queries.error(
        "SELECT embed(text) FROM utterances", "requires a constant expression"
    )
    assert settings.requests() == []

    result = await queries.query(
        "SELECT utterance_id, typeof(embed('billing')) AS width, "
            "array_cosine_similarity(embedding, embed('billing')) AS score FROM utterances",
    )
    assert result["rows"] == [["synthetic#u0001", "FLOAT[1024]", 1.0]]

    requests = settings.requests()
    assert [request["input"] for request in requests] == [["dimension probe"], ["query: billing"]]
    assert len({request["pid"] for request in requests}) == 1
    assert all(request["authorized"] for request in requests)
    assert all(request["path"] == "/v1/embeddings" and request["model"] == "trial:tag"
               for request in requests)


@pytest.mark.anyio
async def test_public_search_tools_share_embed_slots(remote_mcp_store, monkeypatch, offline_network):
    settings = remote_mcp_store
    timings = settings.work / "timings.jsonl"
    monkeypatch.setenv("TEST_MCP_REQUEST_TIMINGS", str(timings))
    monkeypatch.setenv("MNV_MODELS__EMBED__MAX_CONCURRENCY", "1")

    # Use the same fake provider as the worker in the SDK server process.
    monkeypatch.setattr(httpx, "Client", httpx.Client)
    runpy.run_path(str(offline_network / "sitecustomize.py"))
    server = create_server(settings.store, config=load_config(settings.config))
    async with mcp.Client(server) as client, asyncio.TaskGroup() as tasks:
        sql = tasks.create_task(GuardedQueries(settings).query(RANKING_SQL))
        async with asyncio.timeout(5):
            while not settings.requests():
                await asyncio.sleep(0.01)
        search = await _call(client, "search", query="billing", types=["utterance"])

    assert sql.result()["rows"] == [["synthetic#u0001"]]
    assert [hit["id"] for hit in search["results"]] == ["synthetic#u0001"]
    requests = settings.requests()
    assert len(requests) == 4
    assert sum(entry["input"] == ["dimension probe"] for entry in requests) == 2
    assert len({entry["pid"] for entry in requests}) == 2
    intervals = sorted(json.loads(line) for line in timings.read_text().splitlines())
    assert len(intervals) == len(requests)
    for (_, end), (start, _) in pairwise(intervals):
        assert end <= start


@pytest.mark.anyio
async def test_remote_guarded_query_checks_model_before_worker(anyio_backend, remote_mcp_store):
    settings = remote_mcp_store
    text = settings.config.read_text(encoding="utf-8").replace("trial:tag", "trial:other")
    settings.config.write_text(text, encoding="utf-8")
    queries = GuardedQueries(settings)
    assert (await queries.query("SELECT 1 AS ok"))["rows"] == [[1]]
    await queries.error("SELECT embed('billing')", "store uses openai:trial:tag:1024")
    assert settings.requests() == []


@pytest.mark.anyio
async def test_remote_guarded_query_kills_stalled_provider_worker(
    anyio_backend, remote_mcp_store, monkeypatch,
):
    settings = remote_mcp_store
    monkeypatch.setattr(mcp_query_safety, "QUERY_TIMEOUT_SECONDS", 2)
    queries = GuardedQueries(settings)
    started = monotonic()
    await queries.error("SELECT embed('stall test')", "timeout: query exceeded")
    assert 1.9 <= monotonic() - started < 10
    probe, request = settings.requests()
    assert probe["input"] == ["dimension probe"]
    assert request["input"] == ["query: stall test"]
    assert request["pid"] == probe["pid"]

    assert (await queries.query("SELECT 1 AS ok"))["rows"] == [[1]]
    with pytest.raises(ProcessLookupError):
        os.kill(request["pid"], 0)
    await queries.error("SELECT embed('upstream failure')", "embed embeddings: HTTP 401")
    recovered = await queries.query("SELECT embed('recover') AS vector")
    assert recovered["rows"] == [["<vector 1024>"]]

    assert [entry["input"] for entry in settings.requests()[2:]] == [
        ["dimension probe"], ["query: upstream failure"], ["dimension probe"], ["query: recover"],
    ]


@pytest.mark.anyio
async def test_one_example_ranks_by_meaning(client):
    schema = (await _call(client, "describe"))["schema"]
    sql = next(
        example["sql"]
        for example in schema["examples"]
        if "embed(" in example["sql"] and "array_cosine_similarity(" in example["sql"]
    )
    assert (await _call(client, "run_query", sql=sql))["rows"]


@pytest.mark.anyio
async def test_rank_utterances_by_meaning(client, monkeypatch):
    monkeypatch.setenv("MNV_EMBEDDER", "model2vec")
    monkeypatch.setattr(Model2VecEmbedder, "__init__", lambda *args: pytest.fail("loaded model"))
    assert await _call(client, "run_query", sql=RANKING_SQL) == {
        "columns": ["utterance_id"],
        "rows": [["2026-11-17-incident-retro#u0002"]],
        "row_count": 1,
        "truncated": False,
    }
    invalid = await client.call_tool("run_query", {"sql": ""})
    assert invalid.is_error and "rejected:" in invalid.content[0].text


@pytest.mark.anyio
async def test_schema_lists_the_layers(client, store):
    schema = (await _call(client, "describe"))["schema"]
    assert schema["embedder"] == {"name": "hash-256-v1", "dimension": 256}
    assert list(schema["tables"]) == list(SAMPLE_COUNTS)
    with duckdb.connect(str(store), read_only=True) as conn:
        for name, count in SAMPLE_COUNTS.items():
            table = schema["tables"][name]
            assert table["row_count"] == conn.execute(f"SELECT count(*) FROM {name}").fetchone()[0]
            assert_count(name, table["row_count"], count)
            columns = table["columns"]
            assert [(c["name"], c["type"]) for c in columns] == [
                (n, t) for n, t, *_ in conn.execute(f"DESCRIBE {name}").fetchall()
            ]
            assert all(
                c["description"].strip() and len(c["description"].splitlines()) == 1
                for c in columns
            )
    assert {f["name"] for f in schema["functions"]} == {"embed", "array_cosine_similarity"}
    assert schema["limits"] == {
        "max_statements": 1,
        "statement_type": "SELECT",
        "max_rows": 100,
        "max_output_chars": 20_000,
        "timeout_seconds": 5,
        "max_embed_texts": 8,
        "max_embed_chars": 1000,
        "embed_text_must_be_constant": True,
    }


@pytest.mark.anyio
async def test_schema_on_format_1_store_lists_its_tables(store, anyio_backend):
    """D-16, review WR-05: describe.schema and run_query both work on a format 1 store."""
    _make_format_1(store)
    async with mcp.Client(create_server(store.parent)) as client:
        schema = (await _call(client, "describe"))["schema"]
        assert_format_1_catalogue(schema["tables"])
        assert schema["embedder"] == {"name": "hash-256-v1", "dimension": 256}
        count = await _call(client, "run_query", sql="SELECT count(*) AS n FROM meetings")
        assert count["rows"] == [[3]]
        rows = {}
        for example in schema["examples"]:
            sql = example["sql"]
            rows[sql] = (await _call(client, "run_query", sql=sql))["rows"]
        assert rows[RANKING_SQL] == [["2026-11-17-incident-retro#u0002"]]
        assert rows[SPEAKER_SQL] == SPEAKER_ROWS
        assert rows["SELECT count(*) AS n FROM meetings"] == [[3]]


@pytest.mark.anyio
async def test_all_examples_return_rows(client):
    examples = (await _call(client, "describe"))["schema"]["examples"]
    assert len(examples) >= 3
    for example in examples:
        assert example["question"].strip()
        result = await _call(client, "run_query", sql=example["sql"])
        assert result["row_count"] == len(result["rows"]) > 0


@pytest.mark.anyio
async def test_filter_and_join(client):
    assert await _call(client, "run_query", sql=SPEAKER_SQL) == {
        "columns": ["meeting_id", "title", "n"],
        "rows": SPEAKER_ROWS,
        "row_count": 2,
        "truncated": False,
    }


@pytest.mark.anyio
async def test_vectors_are_not_dumped(client):
    payload = await _call(
        client, "run_query", sql="SELECT utterance_id, embedding FROM utterances LIMIT 1"
    )
    [[identifier, vector]] = payload["rows"]
    assert isinstance(identifier, str)
    assert vector == "<vector 256>"
    assert payload == {
        "columns": ["utterance_id", "embedding"],
        "rows": [[identifier, vector]],
        "row_count": 1,
        "truncated": False,
    }
    arrays = await _call(
        client,
        "run_query",
        sql="""
        SELECT range(16)::FLOAT[16], range(17)::FLOAT[17], range(17)::FLOAT[],
               range(17)::VARCHAR[]
    """,
    )
    assert arrays["rows"] == [
        [list(range(16)), "<vector 17>", "<vector 17>", [str(i) for i in range(17)]]
    ]
    assert await _call(client, "run_query", sql="SELECT title FROM meetings WHERE false") == {
        "columns": ["title"],
        "rows": [],
        "row_count": 0,
        "truncated": False,
    }
    capped = await _call(client, "run_query", sql="SELECT * FROM range(101)")
    assert capped["row_count"] == len(capped["rows"]) == 100
    assert capped["truncated"] is True


@pytest.mark.anyio
async def test_public_tools_share_an_open_query_store(client, store):
    # Keep a reader open with the executor's settings throughout all four calls.
    with duckdb.connect(
        str(store),
        read_only=True,
        config={"enable_external_access": "false", "lock_configuration": "true"},
    ):
        assert (await _call(client, "describe"))["schema"]["tables"]["utterances"]["row_count"] == 28
        identifier = (await _call(client, "run_query", sql=RANKING_SQL))["rows"][0][0]
        assert (await _call(client, "get", id=identifier))["item"]["id"] == identifier
        assert (await _call(client, "search", query="batch job", limit=1))["results"]
