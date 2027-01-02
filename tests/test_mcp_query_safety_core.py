import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor, TimeoutError
from hashlib import sha256
from pathlib import Path
from textwrap import dedent
from threading import Event

import pytest

from mnv import mcp_query_safety as safety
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
    if (
        isinstance(value, (list, tuple))
        and len(value) > 16
        and all(isinstance(item, float) for item in value)
    ):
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


def test_query_lifetime_with_another_reader(store):
    config = {"enable_external_access": "false", "lock_configuration": "true"}
    with safety.duckdb.connect(str(store / STORE_FILE), read_only=True, config=config) as reader:
        for sql in ("SELECT embed('hello')", "SELECT embed(repeat('é', 1001))", "SELECT 2"):
            if "1001" in sql:
                with pytest.raises(QueryError, match="^rejected:"):
                    _query(store, sql)
            else:
                assert json.loads(_query(store, sql))["row_count"] == 1
            assert reader.execute(
                "SELECT count(*) FROM duckdb_functions() WHERE function_name = 'embed'"
            ).fetchone() == (0,)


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
        "SELECT \ud800",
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
    with pytest.raises(QueryError, match="^rejected: a query cannot read the function") as caught:
        _query(store, f"SELECT * FROM {reader}('{escaped_target}')")
    assert "fixture-content" not in caught.value.message
    if reader == "glob":
        assert file.name not in caught.value.message


@pytest.fixture
def embed_calls(store, monkeypatch):
    actual_embed = HashEmbedder.embed
    calls = []

    def record(embedder, texts):
        calls.extend(texts)
        return actual_embed(embedder, texts)

    monkeypatch.setattr(HashEmbedder, "embed", record)
    return calls


def test_embed_binds_constants_only(store, embed_calls):
    result = _query(store, "SELECT embed('words'), embed('two' || ' words')")
    assert json.loads(result)["rows"] == [["<vector 256>", "<vector 256>"]]
    assert embed_calls == ["words", "two words"]

    embed_calls.clear()
    with pytest.raises(QueryError, match="^rejected:.*constant"):
        _query(store, "SELECT embed(text) FROM (SELECT text FROM utterances LIMIT 1)")
    assert embed_calls == []


def test_embed_ranks_against_stored_vectors(store):
    result = _query(
        store,
        "SELECT utterance_id FROM utterances ORDER BY array_cosine_similarity("
        "embedding, embed('batch job opened a connection per row')) DESC LIMIT 1",
    )
    assert json.loads(result)["rows"] == [["2026-11-17-incident-retro#u0002"]]


def test_embed_budget_and_cache(store, embed_calls):
    sql = "SELECT embed('repeat'), embed('repeat') FROM range(3)"
    assert json.loads(_query(store, sql))["row_count"] == 3
    assert embed_calls == ["repeat"]

    for size in (8, 9, 8):
        embed_calls.clear()
        texts = [f"word {i}" for i in range(size)]
        sql = "SELECT " + ", ".join(f"embed('{text}')" for text in texts)
        if size == 9:
            with pytest.raises(QueryError, match="^rejected:.*8 distinct"):
                _query(store, sql)
            assert len(set(embed_calls)) == 8
        else:
            assert json.loads(_query(store, sql))["rows"] == [["<vector 256>"] * 8]
            assert embed_calls == texts
        assert len(embed_calls) == 8

    embed_calls.clear()
    _query(store, "SELECT embed(repeat('é', 1000))")
    with pytest.raises(QueryError, match="^rejected:.*1000 characters"):
        _query(store, "SELECT embed(repeat('é', 1001))")
    assert embed_calls == ["é" * 1000]


def test_embed_callbacks_are_isolated_across_concurrent_requests(store):
    first_started = Event()
    second_started = Event()
    release_first = Event()

    def embed_first(text):
        first_started.set()
        assert release_first.wait(3)
        return _embed_text(text)

    def run_second():
        second_started.set()
        return _query(store, "SELECT embed('second')")

    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(_query, store, "SELECT embed('first')", embed_text=embed_first)
        try:
            assert first_started.wait(2)
            second = pool.submit(run_second)
            assert second_started.wait(2)
            with pytest.raises(TimeoutError):
                second.result(timeout=0.2)
        finally:
            release_first.set()
        assert json.loads(first.result(timeout=2))["rows"] == [["<vector 256>"]]
        assert json.loads(second.result(timeout=2))["rows"] == [["<vector 256>"]]


def _observe_query_connection(monkeypatch, wrapper):
    connect = safety.duckdb.connect

    class Database:
        def __init__(self, *args, **kwargs):
            self.actual = connect(*args, **kwargs)

        def cursor(self):
            return wrapper(self.actual.cursor())

        def close(self):
            self.actual.close()

    monkeypatch.setattr(safety.duckdb, "connect", Database)


@pytest.mark.parametrize("case", ["success", "error", "expired"])
def test_deadline_lifetime(store, monkeypatch, case):
    events = []

    class Connection:
        def __init__(self, actual):
            self.actual = actual

        def __getattr__(self, name):
            return getattr(self.actual, name)

        def interrupt(self):
            events.append("interrupt")
            self.actual.interrupt()

        def close(self):
            events.append("close")
            self.actual.close()

    class Timer:
        def __init__(self, interval, interrupt):
            assert 4.9 < interval <= 5
            self.interrupt = interrupt

        def start(self):
            events.append("start")
            if case == "expired":
                self.interrupt()

        def cancel(self):
            events.append("cancel")

        def join(self):
            events.append("join")

    _observe_query_connection(monkeypatch, Connection)
    monkeypatch.setattr(safety, "Timer", Timer, raising=False)
    if case == "error":
        with pytest.raises(QueryError, match="^error:"):
            _query(store, "SELECT no_such_column FROM utterances")
    elif case == "expired":
        with pytest.raises(QueryError, match="^timeout:"):
            _query(store, "SELECT 1")
    else:
        assert json.loads(_query(store, "SELECT 1"))["rows"] == [[1]]

    expected = ["start", "cancel", "join", "close"]
    if case == "expired":
        expected.insert(1, "interrupt")
    assert events == expected


def test_deadline_interrupts_real_query_and_closes_connection(store):
    # Bound the test process even if the production interrupt regresses.
    script = dedent(
        """
        import json
        import sys
        from pathlib import Path
        from time import monotonic

        from mnv.mcp_query_safety import QueryError, execute_query

        def run(sql):
            return execute_query(
                Path(sys.argv[1]), sql, embed_text=lambda text: [], format_cell=lambda value: value
            )

        started = monotonic()
        try:
            run("SELECT sum(a.range * b.range) FROM range(10000000) a, range(10000000) b")
        except QueryError as exc:
            print(json.dumps([str(exc), monotonic() - started, json.loads(run("SELECT 1"))]))
        """
    )
    result = subprocess.run(
        [sys.executable, "-c", script, str(store)],
        check=True,
        capture_output=True,
        text=True,
        timeout=10,
    )
    message, elapsed, followup = json.loads(result.stdout)
    assert message.startswith("timeout:")
    assert 4.9 <= elapsed < 10
    assert followup["rows"] == [[1]]


@pytest.mark.parametrize("size", [99, 100, 101, 1000])
def test_fetch_consumption_bound(store, monkeypatch, size):
    fetches = []

    class Cursor:
        def __init__(self, actual):
            self.actual = actual
            self.description = actual.description

        def fetchall(self):
            rows = self.actual.fetchall()
            fetches.append(("fetchall", None, len(rows)))
            return rows

        def fetchmany(self, limit):
            rows = self.actual.fetchmany(limit)
            fetches.append(("fetchmany", limit, len(rows)))
            return rows

    class Connection:
        def __init__(self, actual):
            self.actual = actual

        def __getattr__(self, name):
            return getattr(self.actual, name)

        def execute(self, statement, *parameters):
            cursor = self.actual.execute(statement, *parameters)
            if isinstance(statement, safety.duckdb.Statement):
                return Cursor(cursor)
            return cursor

    _observe_query_connection(monkeypatch, Connection)
    result = json.loads(_query(store, f"SELECT range FROM range({size}) ORDER BY range DESC"))
    assert fetches == [("fetchmany", 101, min(size, 101))]
    assert result == {
        "columns": ["range"],
        "rows": [[value] for value in list(reversed(range(size)))[:100]],
        "row_count": min(size, 100),
        "truncated": size > 100,
    }


@pytest.mark.parametrize("extra_chars", [0, 1])
def test_serialized_prefix_exact_fit_and_first_overflow(store, extra_chars):
    metadata = {"columns": ["s"], "rows": [[""]], "row_count": 1, "truncated": False}
    length = 20_000 - len(json.dumps(metadata)) + extra_chars
    text = _query(store, f"SELECT repeat('é', {length}) AS s")
    if extra_chars:
        assert json.loads(text) == {
            "columns": ["s"],
            "rows": [],
            "row_count": 0,
            "truncated": True,
        }
    else:
        assert len(text) == 20_000
        assert json.loads(text) == {**metadata, "rows": [["é" * length]]}


def test_serialized_prefix_counts_escapes_and_keeps_whole_rows(store):
    cell = ('"\\\n\té🙂') * 600
    text = _query(
        store,
        "SELECT i, repeat(chr(34) || chr(92) || chr(10) || chr(9) || 'é🙂', 600) AS s "
        "FROM range(6) AS t(i) ORDER BY i",
    )
    assert len(text) <= 20_000
    assert json.loads(text) == {
        "columns": ["i", "s"],
        "rows": [[i, cell] for i in range(3)],
        "row_count": 3,
        "truncated": True,
    }


def test_serialized_prefix_applies_vector_formatter_first(store):
    result = json.loads(_query(store, "SELECT embedding FROM utterances"))
    assert result["rows"] == [["<vector 256>"]] * 28
    assert result["row_count"] == 28
    assert not result["truncated"]


def test_serialized_prefix_rejects_oversized_column_metadata(store):
    name = "a" * 20_000
    with pytest.raises(QueryError, match="^error:.*column metadata") as caught:
        _query(store, f'SELECT 1 AS "{name}"')
    assert len(str(caught.value)) < 100
