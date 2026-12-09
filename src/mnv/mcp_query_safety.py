"""Controlled execution of agent-authored DuckDB reads."""

import json
from collections.abc import Callable, Sequence
from contextlib import ExitStack, closing
from multiprocessing import get_context
from pathlib import Path
from threading import Event, Lock, Timer
from time import monotonic

import duckdb

from mnv.embeddings import DIMENSION, ModelLoadError, get_embedder
from mnv.semantic import store_embedder_alias
from mnv.store import STORE_FILE, StoreError

MAX_ROWS = 100
MAX_OUTPUT_CHARS = 20_000
QUERY_TIMEOUT_SECONDS = 5
MAX_EMBED_TEXTS = 8
MAX_EMBED_CHARS = 1000

# DuckDB shares Python UDF registrations between connections to the same database.
_QUERY_LOCK = Lock()
_VECTOR_TYPE = f"FLOAT[{DIMENSION}]"
_BIND_EMBED_MACRO = (
    "CREATE TEMP MACRO embed(x) AS "
    f"constant_or_null(NULL::{_VECTOR_TYPE}, constant_or_null(CAST(x AS VARCHAR), TRUE))"
)
_CONSTANT_ARGUMENT_ERROR = (
    'The "arg1" argument in function "constant_or_null" must be a constant expression'
)


class QueryError(Exception):
    """An expected query failure suitable for reporting to the client."""

    def __init__(self, marker: str, message: str):
        self.marker = marker
        self.message = message
        super().__init__(f"{marker}: {message}")


def execute_query(
    store_dir: Path,
    sql: str,
    *,
    format_cell: Callable[[object], object],
    embed_text: Callable[[str], Sequence[float]] | None = None,
    deadline: float | None = None,
) -> str:
    """Return JSON for a guarded read, or raise an expected QueryError."""
    if deadline is None:
        deadline = monotonic() + QUERY_TIMEOUT_SECONDS
    expired = Event()
    timeout_message = f"query exceeded {QUERY_TIMEOUT_SECONDS} seconds"

    def check_deadline():
        if expired.is_set() or monotonic() >= deadline:
            raise QueryError("timeout", timeout_message)

    if not _QUERY_LOCK.acquire(timeout=max(0, deadline - monotonic())):
        raise QueryError("timeout", timeout_message)
    try:
        check_deadline()
        database = duckdb.connect(
            str(store_dir / STORE_FILE),
            read_only=True,
            config={"enable_external_access": "false", "lock_configuration": "true"},
        )
        # A child connection leaves the Python client progress printer off for stdio.
        with closing(database), closing(database.cursor()) as connection:
            def interrupt():
                expired.set()
                connection.interrupt()

            check_deadline()
            timer = Timer(max(0, deadline - monotonic()), interrupt)
            timer.start()
            try:
                with ExitStack() as resources:
                    return _run_query(
                        connection, sql, embed_text, format_cell, check_deadline, deadline, resources
                    )
            finally:
                timer.cancel()
                timer.join()
                check_deadline()
    except (duckdb.Error, StoreError) as exc:
        check_deadline()
        raise QueryError("error", str(exc)) from exc
    finally:
        _QUERY_LOCK.release()


def _run_query(connection, sql, embed_text, format_cell, check_deadline, deadline, resources):
    check_deadline()
    try:
        statements = connection.extract_statements(sql)
    except duckdb.Error as exc:
        raise QueryError("rejected", str(exc)) from exc
    except TypeError as exc:
        raise QueryError("rejected", "SQL must be valid UTF-8 text") from exc
    if len(statements) != 1 or statements[0].type != duckdb.StatementType.SELECT:
        raise QueryError("rejected", "expected exactly one SELECT statement")
    statement = statements[0]

    # Bind with a typed placeholder so DuckDB checks foldability before seeing the UDF.
    check_deadline()
    connection.execute(_BIND_EMBED_MACRO)
    try:
        connection.sql(statement)
    except duckdb.BinderException as exc:
        if _CONSTANT_ARGUMENT_ERROR not in str(exc):
            raise
        # Bind the same argument and return type with only the foldability check removed.
        connection.execute(
            "CREATE OR REPLACE TEMP MACRO embed(x) AS "
            f"constant_or_null(NULL::{_VECTOR_TYPE}, CAST(x AS VARCHAR))"
        )
        connection.sql(statement)  # Ordinary binder errors propagate with DuckDB's diagnostic.
        raise QueryError("rejected", "embed(text) requires a constant expression") from exc
    check_deadline()
    connection.execute("DROP MACRO embed")
    if embed_text is None:
        embed_text = _prepare_store_embedder(connection, deadline, resources)

    cache = {}
    violation = None

    def embed(text):
        nonlocal violation
        check_deadline()
        if violation is not None:
            raise violation
        if len(text) > MAX_EMBED_CHARS:
            violation = QueryError(
                "rejected", f"embed(text) accepts at most {MAX_EMBED_CHARS} characters"
            )
            raise violation
        if text not in cache:
            if len(cache) >= MAX_EMBED_TEXTS:
                violation = QueryError(
                    "rejected", f"embed(text) accepts at most {MAX_EMBED_TEXTS} distinct texts"
                )
                raise violation
            try:
                cache[text] = embed_text(text)
            except ModelLoadError as exc:
                violation = QueryError("error", str(exc))
                raise violation from exc
        return cache[text]

    connection.create_function("embed", embed, ["VARCHAR"], _VECTOR_TYPE)
    try:
        check_deadline()
        cursor = connection.execute(statement)
        check_deadline()
        columns = [item[0] for item in cursor.description]
        raw_rows = cursor.fetchmany(MAX_ROWS + 1)
    except duckdb.Error as exc:
        if violation is not None:
            raise violation from exc
        raise
    finally:
        connection.abort()
        connection.remove_function("embed")
    if violation is not None:
        raise violation
    check_deadline()
    return _serialize_prefix(columns, raw_rows, format_cell, check_deadline)


def _embed_worker(pipe, alias, backend_factory):
    with pipe:
        try:
            backend = backend_factory(alias)
            while True:
                text = pipe.recv()
                pipe.send((True, backend.embed([text])[0].tolist()))
        except EOFError:
            return
        except ModelLoadError as exc:
            pipe.send((False, str(exc)))


def _prepare_store_embedder(connection, deadline, resources):
    alias = store_embedder_alias(connection)
    pipe = None

    def embed_text(text):
        nonlocal pipe
        if pipe is None:
            # A spawned worker owns model loading and inference, and never inherits DuckDB.
            context = get_context("spawn")
            pipe, child = context.Pipe()
            resources.callback(pipe.close)
            with child:
                worker = context.Process(target=_embed_worker, args=(child, alias, get_embedder))
                worker.start()
            # ExitStack runs these in reverse order, including on timeout.
            resources.callback(worker.close)
            resources.callback(worker.join)
            resources.callback(worker.kill)
        try:
            pipe.send(text)
            if not pipe.poll(max(0, deadline - monotonic())):
                raise QueryError("timeout", f"query exceeded {QUERY_TIMEOUT_SECONDS} seconds")
            success, result = pipe.recv()
        except (EOFError, OSError) as exc:
            raise ModelLoadError("Embedding worker disconnected") from exc
        if not success:
            raise ModelLoadError(result)
        return result

    return embed_text


def _serialize_prefix(columns, raw_rows, format_cell, check_deadline):
    def serialize(rows):
        try:
            return json.dumps(
                {
                    "columns": columns,
                    "rows": rows,
                    "row_count": len(rows),
                    "truncated": len(rows) < len(raw_rows),
                },
                ensure_ascii=False,
                default=str,
                allow_nan=False,
            )
        except (TypeError, ValueError, RecursionError) as exc:
            raise QueryError("error", f"result cannot be represented as JSON: {exc}") from exc

    rows = []
    prefix = serialize(rows)
    if len(prefix) > MAX_OUTPUT_CHARS:
        raise QueryError("error", "column metadata exceeds the response character limit")

    # Stop after the first overflow. Later rows cannot be part of an ordered prefix.
    for raw_row in raw_rows[:MAX_ROWS]:
        check_deadline()
        rows.append([format_cell(value) for value in raw_row])
        candidate = serialize(rows)
        if len(candidate) > MAX_OUTPUT_CHARS:
            break
        prefix = candidate
    return prefix
