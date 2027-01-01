import shutil
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

import duckdb
import httpx
import pytest

from mnv import store
from mnv.cli import main
from mnv.config import RoleConfig
from mnv.embeddings import HashEmbedder, Model2VecEmbedder
from mnv.ingest import read_transcript
from mnv.layers import build_meeting_layers

PRODUCT_REVIEW = Path(__file__).resolve().parent.parent / "data" / "2026-11-10-product-review.txt"
DATA_DIR = PRODUCT_REVIEW.parent
# STO-001 format 2: (column, type, nullable) of every table, in order. Time, date and
# speaker columns accept null; term_docs holds one keyword length row per item (SEM-002).
TABLE_COLUMNS = {
    "active_sources": [("meeting_id", "VARCHAR", "NO"), ("source_digest", "BLOB", "NO")],
    "store_info": [("key", "VARCHAR", "NO"), ("value", "VARCHAR", "NO")],
    "meetings": [
        ("meeting_id", "VARCHAR", "NO"),
        ("title", "VARCHAR", "NO"),
        ("date", "VARCHAR", "YES"),
        ("participants", "VARCHAR[]", "NO"),
        ("duration_seconds", "BIGINT", "YES"),
        ("summary", "VARCHAR", "NO"),
        ("metadata", "VARCHAR[]", "NO"),
        ("segment_ids", "VARCHAR[]", "NO"),
        ("source_file", "VARCHAR", "NO"),
        ("source_sha256", "VARCHAR", "NO"),
        ("duplicate_of", "VARCHAR", "YES"),
        ("embedding", "FLOAT[256]", "NO"),
    ],
    "segments": [
        ("segment_id", "VARCHAR", "NO"),
        ("meeting_id", "VARCHAR", "NO"),
        ("position", "INTEGER", "NO"),
        ("start_seconds", "BIGINT", "YES"),
        ("last_start_seconds", "BIGINT", "YES"),
        ("speakers", "VARCHAR[]", "NO"),
        ("window_ids", "VARCHAR[]", "NO"),
        ("utterance_ids", "VARCHAR[]", "NO"),
        ("text", "VARCHAR", "NO"),
        ("embedding", "FLOAT[256]", "NO"),
    ],
    "windows": [
        ("window_id", "VARCHAR", "NO"),
        ("meeting_id", "VARCHAR", "NO"),
        ("segment_id", "VARCHAR", "NO"),
        ("position", "INTEGER", "NO"),
        ("first_utterance", "VARCHAR", "NO"),
        ("last_utterance", "VARCHAR", "NO"),
        ("start_seconds", "BIGINT", "YES"),
        ("speakers", "VARCHAR[]", "NO"),
        ("header", "VARCHAR", "NO"),
        ("text", "VARCHAR", "NO"),
        ("embedding", "FLOAT[256]", "NO"),
    ],
    "utterances": [
        ("utterance_id", "VARCHAR", "NO"),
        ("meeting_id", "VARCHAR", "NO"),
        ("segment_id", "VARCHAR", "NO"),
        ("window_ids", "VARCHAR[]", "NO"),
        ("position", "INTEGER", "NO"),
        ("speaker", "VARCHAR", "YES"),
        ("start_seconds", "BIGINT", "YES"),
        ("end_seconds", "DOUBLE", "YES"),
        ("source_line", "INTEGER", "YES"),
        ("text", "VARCHAR", "NO"),
        ("embedding", "FLOAT[256]", "NO"),
    ],
    "terms": [
        ("item_type", "VARCHAR", "NO"),
        ("item_id", "VARCHAR", "NO"),
        ("term", "VARCHAR", "NO"),
        ("tf", "INTEGER", "NO"),
    ],
    "term_docs": [
        ("item_type", "VARCHAR", "NO"),
        ("item_id", "VARCHAR", "NO"),
        ("meeting_id", "VARCHAR", "NO"),
        ("length", "INTEGER", "NO"),
    ],
}


def _names(table):
    return [name for name, _, _ in TABLE_COLUMNS[table]]


def test_reopened_store_has_exact_schema_and_layer_records(tmp_path):
    (tmp_path / "mnv.yaml").write_text("language: {mode: multilingual}\nindex_dir: index")
    mnv = Path(sys.executable).with_name("mnv")
    result = subprocess.run(
        [str(mnv), "ingest", str(PRODUCT_REVIEW), "--embedder", "hash"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr

    transcript = read_transcript(PRODUCT_REVIEW)
    layers = build_meeting_layers(PRODUCT_REVIEW.stem, transcript, HashEmbedder())
    meeting = layers.meeting
    with duckdb.connect(str(tmp_path / "index" / "layers.duckdb"), read_only=True) as conn:
        assert conn.execute("SHOW TABLES").fetchall() == [
            (table,) for table in sorted(TABLE_COLUMNS)
        ]
        for table, columns in TABLE_COLUMNS.items():
            described = conn.execute(f"DESCRIBE {table}").fetchall()
            assert [column[:3] for column in described] == columns

        assert conn.execute("SELECT * FROM store_info ORDER BY key").fetchall() == [
            ("dimension", "256"),
            ("document_prefix", ""),
            ("embedder", "hash-256-v1"),
            ("format_version", "2"),
            ("ingest_source:" + PRODUCT_REVIEW.stem, sha256(bytes(PRODUCT_REVIEW)).hexdigest()),
            ("language.mode", "multilingual"),
            ("query_prefix", ""),
        ]
        assert conn.execute("SELECT * FROM meetings").fetchall() == [
            (
                "2026-11-10-product-review",
                meeting.title,
                meeting.date,
                meeting.participants,
                meeting.duration_seconds,
                meeting.summary,
                list(transcript.header),
                meeting.segment_ids,
                PRODUCT_REVIEW.name,
                sha256(PRODUCT_REVIEW.read_bytes()).hexdigest(),
                None,
                tuple(meeting.embedding.tolist()),
            )
        ]
        assert conn.execute("SELECT * FROM segments ORDER BY position").fetchall() == [
            (
                item.segment_id,
                item.meeting_id,
                item.position,
                item.start_seconds,
                item.last_start_seconds,
                item.speakers,
                item.window_ids,
                item.utterance_ids,
                item.text,
                tuple(item.embedding.tolist()),
            )
            for item in layers.segments
        ]
        assert conn.execute("SELECT * FROM windows ORDER BY position").fetchall() == [
            (
                item.window_id,
                item.meeting_id,
                item.segment_id,
                item.position,
                item.first_utterance,
                item.last_utterance,
                item.start_seconds,
                item.speakers,
                item.header,
                item.text,
                tuple(item.embedding.tolist()),
            )
            for item in layers.windows
        ]
        assert len(layers.utterances) == 9
        assert conn.execute("SELECT * FROM utterances ORDER BY position").fetchall() == [
            (
                item.utterance_id,
                item.meeting_id,
                item.segment_id,
                item.window_ids,
                item.position,
                item.speaker,
                item.start_seconds,
                item.end_seconds,
                item.source_line,
                item.text,
                tuple(item.embedding.tolist()),
            )
            for item in layers.utterances
        ]
        assert conn.execute("SELECT * FROM terms ORDER BY ALL").fetchall() == sorted(layers.terms)
        assert conn.execute("SELECT * FROM term_docs ORDER BY ALL").fetchall() == sorted(
            (item_type, item_id, PRODUCT_REVIEW.stem, length)
            for item_type, item_id, length in layers.term_docs
        )


def test_initial_publication_preserves_competing_creator(tmp_path, monkeypatch, capsys):
    destination = tmp_path / "layers.duckdb"
    real_link = store.os.link

    def link_after_competitor(staged, final):
        assert final == destination
        with duckdb.connect(str(staged), read_only=True) as conn:
            assert conn.execute("SELECT count(*) FROM meetings").fetchone() == (1,)
        destination.write_bytes(b"competing creator")
        real_link(staged, final)

    monkeypatch.setattr(store.os, "link", link_after_competitor)

    assert (
        main(["ingest", str(PRODUCT_REVIEW), "--store", str(tmp_path), "--embedder", "hash"]) == 1
    )
    captured = capsys.readouterr()
    assert captured.out == ""
    (diagnostic,) = captured.err.splitlines()
    assert "already exists" in diagnostic
    assert destination.read_bytes() == b"competing creator"
    assert list(tmp_path.iterdir()) == [destination]


def test_unchanged_ingest_does_not_parse_construct_or_write(tmp_path, monkeypatch):
    store.ingest(PRODUCT_REVIEW, tmp_path, "hash")
    real_connect = duckdb.connect
    writes = []

    class ConnectionSpy:
        def __init__(self, database, **options):
            self.connection = real_connect(database, **options)

        def __getattr__(self, name):
            return getattr(self.connection, name)

        def execute(self, sql, *args):
            if sql.strip().split()[0].upper() != "SELECT":
                writes.append(sql)
            return self.connection.execute(sql, *args)

        def executemany(self, sql, *args):
            writes.append(sql)
            return self.connection.executemany(sql, *args)

    def unexpected_call(*args, **kwargs):
        pytest.fail("unchanged ingest tried to parse, construct an embedder or build layers")

    monkeypatch.setattr(duckdb, "connect", ConnectionSpy)
    monkeypatch.setattr(HashEmbedder, "__init__", unexpected_call)
    # 35-D09: store.py reads every transcript through parse_transcript_bytes.
    monkeypatch.setattr(store, "parse_transcript_bytes", unexpected_call)
    monkeypatch.setattr(store, "build_meeting_layers", unexpected_call)

    assert store.ingest(PRODUCT_REVIEW, tmp_path, "hash") == [
        f"{PRODUCT_REVIEW.stem}: unchanged",
        f"saved: {tmp_path / store.STORE_FILE}",
    ]
    assert writes == []


def test_backend_conflict_is_reported_before_model_construction(tmp_path, monkeypatch, capsys):
    store.ingest(PRODUCT_REVIEW, tmp_path, "hash")

    def unexpected_model_load(*args, **kwargs):
        pytest.fail("an incompatible store reached model construction")

    monkeypatch.setattr(Model2VecEmbedder, "__init__", unexpected_model_load)

    assert (
        main(["ingest", str(PRODUCT_REVIEW), "--store", str(tmp_path), "--embedder", "model2vec"])
        == 1
    )
    captured = capsys.readouterr()
    assert captured.out == ""
    (diagnostic,) = captured.err.splitlines()
    assert HashEmbedder.name in diagnostic
    assert Model2VecEmbedder.name in diagnostic


def _stored_rows(store_dir):
    with duckdb.connect(str(store_dir / store.STORE_FILE), read_only=True) as conn:
        return {
            table: conn.execute(f"SELECT * FROM {table} ORDER BY ALL").fetchall()
            for table in TABLE_COLUMNS
        }


def _meeting_rows(rows, meeting_id):
    """The rows of one meeting in every table; terms rows are found through term_docs."""
    found = {}
    for table in TABLE_COLUMNS:
        if table in ("store_info", "terms"):
            continue
        column = _names(table).index("meeting_id")
        found[table] = [row for row in rows[table] if row[column] == meeting_id]
    items = {(row[0], row[1]) for row in found["term_docs"]}
    found["terms"] = [row for row in rows["terms"] if (row[0], row[1]) in items]
    return found


def _remove_product_review_utterance(source):
    lines = source.read_bytes().splitlines(keepends=True)
    source.write_bytes(b"".join(line for line in lines if not line.startswith(b"[00:00:15]")))


def test_reingest_replaces_only_the_edited_meeting(tmp_path):
    """STO-002 "A changed transcript", ticket check 4: every table, terms included."""
    data = tmp_path / "data"
    shutil.copytree(PRODUCT_REVIEW.parent, data)
    destination = tmp_path / "original"
    store.ingest(data, destination, "hash")
    before = _stored_rows(destination)
    edited = data / PRODUCT_REVIEW.name
    _remove_product_review_utterance(edited)

    lines = store.ingest(data, destination, "hash")

    fresh = tmp_path / "fresh"
    store.ingest(edited, fresh, "hash")
    expected = _stored_rows(fresh)
    actual = _stored_rows(destination)
    assert lines == [
        "2026-11-03-weekly-sync: unchanged",
        "2026-11-10-product-review: 8 utterances, 1 windows, 1 segments",
        "2026-11-17-incident-retro: unchanged",
        f"saved: {destination / store.STORE_FILE}",
    ]
    assert actual["store_info"] == before["store_info"]
    assert expected["store_info"] == [
        row for row in actual["store_info"]
        if not row[0].startswith("ingest_source:") or row[0] == "ingest_source:" + edited.stem
    ]
    assert len(expected["utterances"]) == 8
    first_run = _meeting_rows(before, edited.stem)
    edited_rows = _meeting_rows(actual, edited.stem)
    for table, rows in _meeting_rows(expected, edited.stem).items():
        assert rows, table
        assert edited_rows[table] == rows, table
        if table == "active_sources":
            # The path stays the same even though the contents changed.
            assert rows == first_run[table]
            continue
        # No row of the first run is left unless the new run wrote the same row again.
        stale = [row for row in first_run[table] if row not in rows]
        assert stale, f"the edit changed no {table} row"
        assert not [row for row in stale if row in actual[table]], table
    for meeting_id in ("2026-11-03-weekly-sync", "2026-11-17-incident-retro"):
        assert _meeting_rows(actual, meeting_id) == _meeting_rows(before, meeting_id)


def test_reingest_spares_meeting_whose_id_extends_another(tmp_path):
    """STO-002 with meeting ids `a` and `a#b`: deletes match the meeting id, never a prefix."""
    data = tmp_path / "data"
    data.mkdir()
    (data / "a.txt").write_text("[00:00:01] Ada: alpha budget\n", encoding="utf-8")
    (data / "a#b.txt").write_text("[00:00:01] Bo: beta roadmap\n", encoding="utf-8")
    destination = tmp_path / "index"
    store.ingest(data, destination, "hash")
    before = _stored_rows(destination)
    (data / "a.txt").write_text("[00:00:01] Ada: alpha budget changed\n", encoding="utf-8")

    assert store.ingest(data, destination, "hash") == [
        "a#b: unchanged",  # `#` sorts before `.`, so a#b.txt is read first
        "a: 1 utterances, 1 windows, 1 segments",
        f"saved: {destination / store.STORE_FILE}",
    ]

    after = _stored_rows(destination)
    spared = _meeting_rows(after, "a#b")
    assert all(spared.values())
    assert spared == _meeting_rows(before, "a#b")
    assert _meeting_rows(after, "a") != _meeting_rows(before, "a")
    assert after["store_info"] == before["store_info"]


def test_later_invalid_input_rolls_back_edited_meeting(tmp_path, capsys):
    destination = tmp_path / "existing"
    batch = tmp_path / "batch"
    shutil.copytree(PRODUCT_REVIEW.parent, batch)
    store.ingest(batch, destination, "hash")
    before = _stored_rows(destination)
    assert before["windows"] and before["terms"] and before["term_docs"]
    edited = batch / PRODUCT_REVIEW.name
    _remove_product_review_utterance(edited)
    invalid = batch / "z-invalid.txt"
    invalid.write_text("# Missing utterances\n", encoding="utf-8")

    assert main(["ingest", str(batch), "--store", str(destination), "--embedder", "hash"]) == 1

    captured = capsys.readouterr()
    assert captured.out == ""
    (diagnostic,) = captured.err.splitlines()
    # SRC-009: a file with zero utterances is refused by the reader, before the layers.
    assert "cannot read z-invalid.txt: no utterances" in diagnostic
    assert _stored_rows(destination) == before


# The format 1 schema (phase 35 to 37): no windows, terms or term_docs tables.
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


def _format_1_store(store_dir, embedder=HashEmbedder.name):
    """A store as mnv ingest wrote it in format 1, holding one meeting row."""
    store_dir.mkdir()
    with duckdb.connect(str(store_dir / store.STORE_FILE)) as conn:
        conn.execute(FORMAT_1_DDL)
        conn.executemany(
            "INSERT INTO store_info VALUES (?, ?)",
            [("format_version", "1"), ("embedder", embedder), ("dimension", "256")],
        )
        conn.execute(
            "INSERT INTO meetings VALUES (?, ?, NULL, ?, NULL, ?, ?, ?, ?, ?)",
            [
                PRODUCT_REVIEW.stem, "Old title", ["Ada"], "old summary",
                [f"{PRODUCT_REVIEW.stem}#s01"], PRODUCT_REVIEW.name, "0" * 64, [0.0] * 256,
            ],
        )
    return store_dir / store.STORE_FILE


def _file_state(store_dir):
    return {path.name: sha256(path.read_bytes()).hexdigest() for path in store_dir.iterdir()}


def test_old_store_refusal_leaves_bytes_unchanged(tmp_path, capsys):
    """STO-001 "An old store" and D-06, ticket check 6: refused, never migrated."""
    database = _format_1_store(tmp_path / "index")
    before = _file_state(database.parent)

    assert main(["ingest", str(DATA_DIR), "--store", str(database.parent), "--embedder", "hash"]) == 1

    captured = capsys.readouterr()
    assert captured.out == ""
    (diagnostic,) = captured.err.splitlines()
    assert diagnostic == (
        f"mnv: error: unsupported layer store format 1: delete {database.as_posix()} "
        "and rebuild it with mnv ingest"
    )
    assert "delete" in diagnostic
    assert "rebuild" in diagnostic
    assert _file_state(database.parent) == before


def test_old_store_is_refused_before_any_model_load(tmp_path, monkeypatch, capsys):
    """STO-001 "An old store": the format line comes before the embedder check and model load."""
    database = _format_1_store(tmp_path / "index")
    before = _file_state(database.parent)

    def unexpected_model_load(*args, **kwargs):
        pytest.fail("a format 1 store reached model construction")

    monkeypatch.setattr(Model2VecEmbedder, "__init__", unexpected_model_load)

    assert (
        main(["ingest", str(DATA_DIR), "--store", str(database.parent), "--embedder", "model2vec"])
        == 1
    )
    captured = capsys.readouterr()
    assert captured.out == ""
    (diagnostic,) = captured.err.splitlines()
    assert "delete" in diagnostic
    assert "rebuild" in diagnostic
    assert HashEmbedder.name not in diagnostic
    assert Model2VecEmbedder.name not in diagnostic
    assert _file_state(database.parent) == before


def test_relaxed_store_does_no_schema_work(tmp_path, monkeypatch):
    """A changed file in an existing format 2 store replaces rows without schema work."""
    destination = tmp_path / "index"
    edited = tmp_path / PRODUCT_REVIEW.name
    shutil.copyfile(PRODUCT_REVIEW, edited)
    store.ingest(edited, destination, "hash")
    real_connect = duckdb.connect
    statements = []

    class ConnectionSpy:
        def __init__(self, database, **options):
            self.connection = real_connect(database, **options)

        def __getattr__(self, name):
            return getattr(self.connection, name)

        def execute(self, sql, *args):
            statements.append(sql)
            return self.connection.execute(sql, *args)

    monkeypatch.setattr(duckdb, "connect", ConnectionSpy)
    _remove_product_review_utterance(edited)
    store.ingest(edited, destination, "hash")

    assert statements
    assert not [sql for sql in statements if "ALTER" in sql.upper()]


def _embedding_response(vector=None):
    return httpx.Response(200, json={"data": [
        {"index": 0, "embedding": [3, 0, 0] if vector is None else vector},
    ]})


@pytest.fixture
def remote_ingest(tmp_path, monkeypatch, openai_transport):
    client = httpx.Client
    role = RoleConfig("openai", {
        "base_url": "https://embed.example.test/v1",
        "model": "synthetic:small",
        "document_prefix": "doc: ",
    })
    source = tmp_path / "alpha.txt"
    source.write_text("[00:00:01] Ada: first version\n", encoding="utf-8")

    def use_transport(*responses):
        fake = openai_transport(*responses)

        def create_client(**kwargs):
            kwargs["transport"] = fake.transport
            return client(**kwargs)

        monkeypatch.setattr(httpx, "Client", create_client)
        return fake

    return role, source, use_transport


def test_openai_unchanged_store_has_no_provider_requests(tmp_path, remote_ingest):
    role, source, use_transport = remote_ingest
    destination = tmp_path / "index"
    use_transport(*(_embedding_response() for _ in range(4)))
    store.ingest(source, destination, "openai", role=role)
    before = _stored_rows(destination)
    fake = use_transport(_embedding_response())

    assert store.ingest(source, destination, "openai", role=role) == [
        "alpha: unchanged",
        "truncated inputs: 0",
        f"saved: {destination / store.STORE_FILE}",
    ]
    assert fake.requests == []
    assert _stored_rows(destination) == before


@pytest.mark.parametrize("changed", [False, True])
def test_openai_store_rejects_a_different_model_before_http(tmp_path, remote_ingest, changed):
    role, source, use_transport = remote_ingest
    destination = tmp_path / "index"
    use_transport(*(_embedding_response() for _ in range(4)))
    store.ingest(source, destination, "openai", role=role)
    before = _stored_rows(destination)
    if changed:
        source.write_text("[00:00:01] Ada: second version\n", encoding="utf-8")
    fake = use_transport(_embedding_response())
    other = RoleConfig("openai", {**role.options, "model": "synthetic:large"})

    with pytest.raises(store.StoreError, match="store uses openai:synthetic:small:3") as error:
        store.ingest(source, destination, "openai", role=other)
    assert "openai:synthetic:large" in str(error.value)
    assert fake.requests == []
    assert _stored_rows(destination) == before


@pytest.mark.parametrize("changed", [False, True], ids=["unchanged", "changed"])
@pytest.mark.parametrize(
    ("key", "stored", "configured"),
    [("document_prefix", "passage: ", "doc: "), ("query_prefix", "query: ", "question: ")],
    ids=["document", "query"],
)
def test_openai_store_rejects_changed_prefix_before_provider_call(
    tmp_path, remote_ingest, key, stored, configured, changed
):
    """STO-002 "A different prefix" and D-04: refused before the probe, store unchanged."""
    role, source, use_transport = remote_ingest
    built = RoleConfig(
        "openai", {**role.options, "document_prefix": "passage: ", "query_prefix": "query: "}
    )
    destination = tmp_path / "index"
    use_transport(*(_embedding_response() for _ in range(4)))
    store.ingest(source, destination, "openai", role=built)
    before = _stored_rows(destination)
    files = _file_state(destination)
    if changed:
        source.write_text("[00:00:01] Ada: second version\n", encoding="utf-8")
    fake = use_transport()
    other = RoleConfig("openai", {**built.options, key: configured})

    with pytest.raises(store.StoreError) as error:
        store.ingest(source, destination, "openai", role=other)
    assert str(error.value) == (
        f"store uses {key} {stored!r}, but configuration sets {key} {configured!r}. "
        f"To rebuild it with the configured settings, run mnv rebuild --store {destination}"
    )
    assert fake.requests == []
    assert _stored_rows(destination) == before
    assert _file_state(destination) == files


def test_format_1_openai_store_sends_no_request(tmp_path, remote_ingest):
    """STO-001 "An old store" and D-06: an openai format 1 store gets the rebuild line."""
    role, source, use_transport = remote_ingest
    database = _format_1_store(tmp_path / "index", embedder="openai:synthetic:small:3")
    before = _file_state(database.parent)
    fake = use_transport()

    with pytest.raises(store.StoreError) as error:
        store.ingest(source, database.parent, "openai", role=role)
    assert str(error.value) == (
        f"unsupported layer store format 1: delete {database.as_posix()} "
        "and rebuild it with mnv ingest"
    )
    assert fake.requests == []
    assert _file_state(database.parent) == before


def test_openai_changed_source_probes_before_rejecting_new_width(tmp_path, remote_ingest):
    role, source, use_transport = remote_ingest
    destination = tmp_path / "index"
    use_transport(*(_embedding_response() for _ in range(4)))
    store.ingest(source, destination, "openai", role=role)
    before = _stored_rows(destination)
    source.write_text("[00:00:01] Ada: second version\n", encoding="utf-8")
    fake = use_transport(_embedding_response([1, 0, 0, 0]))

    with pytest.raises(store.StoreError, match="dimension 3.*dimension 4"):
        store.ingest(source, destination, "openai", role=role)
    assert [request["body"]["input"] for request in fake.requests] == [["dimension probe"]]
    assert _stored_rows(destination) == before


def test_openai_requested_dimension_conflict_never_reaches_provider(tmp_path, remote_ingest):
    role, source, use_transport = remote_ingest
    destination = tmp_path / "index"
    use_transport(*(_embedding_response() for _ in range(4)))
    store.ingest(source, destination, "openai", role=role)
    before = _stored_rows(destination)
    fake = use_transport(_embedding_response([1, 0, 0, 0]))
    resized = RoleConfig("openai", {**role.options, "dimensions": 4})

    with pytest.raises(store.StoreError, match="dimension 3.*dimension 4"):
        store.ingest(source, destination, "openai", role=resized)
    assert fake.requests == []
    assert _stored_rows(destination) == before


@pytest.mark.parametrize("populated", [False, True], ids=["new", "existing"])
def test_openai_later_provider_failure_preserves_publication(tmp_path, remote_ingest, populated):
    role, source, use_transport = remote_ingest
    destination = tmp_path / "index"
    if populated:
        use_transport(*(_embedding_response() for _ in range(4)))
        store.ingest(source, destination, "openai", role=role)
        before = _stored_rows(destination)
    source.write_text("[00:00:01] Ada: second version\n", encoding="utf-8")
    (tmp_path / "zeta.txt").write_text("[00:00:01] Ada: later meeting\n", encoding="utf-8")
    fake = use_transport(
        _embedding_response(),
        *(_embedding_response([0, 3, 0]) for _ in range(3)),
        httpx.Response(401, content="arbitrary provider response"),
    )

    with pytest.raises(store.StoreError, match="^embed embeddings: HTTP 401$"):
        store.ingest(tmp_path, destination, "openai", role=role)

    assert [request["body"]["input"] for request in fake.requests] == [
        ["dimension probe"],
        ["doc: second version"],
        # LAY-005: the window input is its header, a newline and its text.
        ["doc: alpha | no date | Ada\nAda: second version"],
        ["doc: alpha. second version"],
        ["doc: later meeting"],
    ]
    if populated:
        assert _stored_rows(destination) == before
    else:
        assert list(destination.iterdir()) == []


def test_simultaneous_searches_share_role_limit(tmp_path, remote_ingest, monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier, Event

    from mnv.providers import OpenAIProvider
    from mnv.semantic import semantic_search

    role, source, use_transport = remote_ingest
    role.options["max_concurrency"] = 1
    destination = tmp_path / "index"
    use_transport(*(_embedding_response() for _ in range(4)))
    store.ingest(source, destination, "openai", role=role)

    # Align the two independent clients immediately before their probe requests.
    probes = Barrier(2)
    send = OpenAIProvider._send

    def synchronized_send(self, operation, body, headers):
        if body["input"] == ["dimension probe"]:
            probes.wait(timeout=5)
        return send(self, operation, body, headers)

    monkeypatch.setattr(OpenAIProvider, "_send", synchronized_send)
    other_request = Event()

    def first_probe(request):
        other_request.wait(timeout=0.25)
        return _embedding_response()

    def reply(request):
        other_request.set()
        return _embedding_response()

    fake = use_transport(first_probe, reply, reply, reply)
    with ThreadPoolExecutor(2) as pool:
        searches = [pool.submit(semantic_search, destination, term, "all", 1, role=role)
                    for term in ("billing", "budget")]
        assert all(search.result() for search in searches)
    assert fake.peak == 1
    assert sorted(request["body"]["input"][0] for request in fake.requests) == [
        "billing", "budget", "dimension probe", "dimension probe",
    ]


def test_file_of_only_unicode_whitespace_is_refused_by_the_reader(tmp_path):
    """WR-03, SRC-009: a file holding only NBSP and U+3000 fails as a file with no utterances."""
    batch = tmp_path / "batch"
    batch.mkdir()
    (batch / "a.txt").write_text("Ann: Hello there\n", encoding="utf-8")
    (batch / "b.txt").write_text(" \n　\n", encoding="utf-8")

    with pytest.raises(store.StoreError, match="cannot read b.txt: no utterances"):
        store.ingest(batch, tmp_path / "store", "hash")


def test_whisper_times_past_the_caption_hour_bound_do_not_fail_the_ingest(tmp_path):
    """WR-05: a huge Whisper time is a bad time, and a time at the bound fits the store."""
    bound = 999_999_999 * 3600
    batch = tmp_path / "batch"
    batch.mkdir()
    (batch / "a.txt").write_text(
        '{"segments": [{"text": "hello there", "start": 1e300, "end": 1e300}]}',
        encoding="utf-8",
    )
    (batch / "b.txt").write_text(
        f'{{"segments": [{{"text": "general kenobi", "start": {bound}, "end": {bound}}}]}}',
        encoding="utf-8",
    )

    store.ingest(batch, tmp_path / "store", "hash")

    rows = _stored_rows(tmp_path / "store")
    with duckdb.connect(str(tmp_path / "store" / store.STORE_FILE), read_only=True) as conn:
        starts = conn.execute(
            "SELECT meeting_id, start_seconds FROM utterances ORDER BY meeting_id"
        ).fetchall()
    assert len(rows["meetings"]) == 2
    assert starts == [("a", None), ("b", bound)]
