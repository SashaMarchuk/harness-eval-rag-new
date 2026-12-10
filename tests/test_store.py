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
TABLE_COLUMNS = {
    "store_info": ["key", "value"],
    "meetings": [
        "meeting_id",
        "title",
        "date",
        "participants",
        "duration_seconds",
        "summary",
        "segment_ids",
        "source_file",
        "source_sha256",
        "embedding",
    ],
    "segments": [
        "segment_id",
        "meeting_id",
        "position",
        "start_seconds",
        "last_start_seconds",
        "speakers",
        "utterance_ids",
        "text",
        "embedding",
    ],
    "utterances": [
        "utterance_id",
        "meeting_id",
        "segment_id",
        "position",
        "speaker",
        "start_seconds",
        "text",
        "embedding",
    ],
}


def test_reopened_store_has_exact_schema_and_layer_records(tmp_path):
    mnv = Path(sys.executable).with_name("mnv")
    result = subprocess.run(
        [str(mnv), "ingest", str(PRODUCT_REVIEW), "--embedder", "hash"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr

    items, segments, meeting = build_meeting_layers(
        PRODUCT_REVIEW.stem, read_transcript(PRODUCT_REVIEW), HashEmbedder()
    )
    with duckdb.connect(str(tmp_path / "index" / "layers.duckdb"), read_only=True) as conn:
        assert conn.execute("SHOW TABLES").fetchall() == [
            (table,) for table in sorted(TABLE_COLUMNS)
        ]
        for table, names in TABLE_COLUMNS.items():
            columns = conn.execute(f"DESCRIBE {table}").fetchall()
            assert [column[0] for column in columns] == names
            if "embedding" in names:
                assert columns[-1][1] == "FLOAT[256]"
            if table == "meetings":
                assert columns[names.index("date")][2] == "YES"

        assert conn.execute("SELECT * FROM store_info ORDER BY key").fetchall() == [
            ("dimension", "256"),
            ("embedder", "hash-256-v1"),
            ("format_version", "1"),
        ]
        assert conn.execute("SELECT * FROM meetings").fetchall() == [
            (
                "2026-11-10-product-review",
                meeting.title,
                meeting.date,
                meeting.participants,
                meeting.duration_seconds,
                meeting.summary,
                meeting.segment_ids,
                PRODUCT_REVIEW.name,
                sha256(PRODUCT_REVIEW.read_bytes()).hexdigest(),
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
                item.utterance_ids,
                item.text,
                tuple(item.embedding.tolist()),
            )
            for item in segments
        ]
        assert len(items) == 9
        assert conn.execute("SELECT * FROM utterances ORDER BY position").fetchall() == [
            (
                item.utterance_id,
                item.meeting_id,
                item.segment_id,
                item.position,
                item.speaker,
                item.start_seconds,
                item.text,
                tuple(item.embedding.tolist()),
            )
            for item in items
        ]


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
        def __init__(self, database):
            self.connection = real_connect(database)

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
    monkeypatch.setattr(store, "parse_txt", unexpected_call)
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
            table: conn.execute(f"SELECT * FROM {table} ORDER BY 1").fetchall()
            for table in TABLE_COLUMNS
        }


def _remove_product_review_utterance(source):
    lines = source.read_bytes().splitlines(keepends=True)
    source.write_bytes(b"".join(line for line in lines if not line.startswith(b"[00:00:15]")))


def test_reingest_replaces_only_the_edited_meeting(tmp_path):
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
        "2026-11-10-product-review: 8 utterances, 2 segments",
        "2026-11-17-incident-retro: unchanged",
        f"saved: {destination / store.STORE_FILE}",
    ]
    assert actual["store_info"] == before["store_info"] == expected["store_info"]
    assert len(expected["utterances"]) == 8
    for table, columns in TABLE_COLUMNS.items():
        if table == "store_info":
            continue
        meeting_column = columns.index("meeting_id")
        edited_rows = [row for row in actual[table] if row[meeting_column] == edited.stem]
        assert edited_rows == expected[table]
        assert [row for row in actual[table] if row[meeting_column] != edited.stem] == [
            row for row in before[table] if row[meeting_column] != edited.stem
        ]


def test_later_invalid_input_rolls_back_edited_meeting(tmp_path, capsys):
    destination = tmp_path / "existing"
    store.ingest(PRODUCT_REVIEW.parent, destination, "hash")
    before = _stored_rows(destination)
    batch = tmp_path / "batch"
    batch.mkdir()
    edited = batch / PRODUCT_REVIEW.name
    shutil.copyfile(PRODUCT_REVIEW, edited)
    _remove_product_review_utterance(edited)
    invalid = batch / "z-invalid.txt"
    invalid.write_text("# Missing utterances\n", encoding="utf-8")

    assert main(["ingest", str(batch), "--store", str(destination), "--embedder", "hash"]) == 1

    captured = capsys.readouterr()
    assert captured.out == ""
    (diagnostic,) = captured.err.splitlines()
    assert "z-invalid.txt: no nonblank utterances" in diagnostic
    assert _stored_rows(destination) == before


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
        ["dimension probe"], ["doc: second version"], ["doc: second version"],
        ["doc: alpha. second version"], ["doc: later meeting"],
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
