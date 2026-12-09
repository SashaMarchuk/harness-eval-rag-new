from pathlib import Path

import duckdb
import pytest

from mnv import mcp_query
from mnv.embeddings import HashEmbedder, Model2VecEmbedder
from mnv.store import STORE_FILE, StoreError, ingest

DATA = Path(__file__).resolve().parents[1] / "data"
RANKING_SQL = (
    "SELECT utterance_id FROM utterances ORDER BY "
    "array_cosine_similarity(embedding, embed('batch job opened a connection per row')) DESC LIMIT 1"
)
SPEAKER_SQL = (
    "SELECT m.title, count(*) AS n FROM utterances u JOIN meetings m USING (meeting_id) "
    "WHERE u.speaker = 'Priya' GROUP BY m.title ORDER BY m.title"
)


@pytest.fixture
def store(tmp_path):
    ingest(DATA, tmp_path, "hash")
    return tmp_path / STORE_FILE


@pytest.mark.parametrize(
    ("source", "counts"),
    [
        (DATA, {"meetings": 3, "segments": 6, "utterances": 28, "store_info": 3}),
        (
            DATA / "2026-11-03-weekly-sync.txt",
            {"meetings": 1, "segments": 3, "utterances": 13, "store_info": 3},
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
            assert table["row_count"] == expected_count
            assert conn.execute(f"SELECT count(*) FROM {name}").fetchone() == (expected_count,)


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
    assert rows[SPEAKER_SQL] == [("2026-11-17-incident-retro", 3), ("Weekly sync — 2026-11-03", 4)]
    assert rows["SELECT count(*) AS n FROM meetings"] == [(3,)]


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
