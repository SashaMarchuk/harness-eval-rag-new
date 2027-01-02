"""Controlled execution of agent-authored DuckDB reads."""

import json
import subprocess
import sys
from collections.abc import Callable, Sequence
from contextlib import ExitStack, closing
from pathlib import Path
from threading import Event, Lock, Timer
from time import monotonic

import duckdb

from mnv.config import RoleConfig, provider_fields
from mnv.diagnostics import Diagnostic
from mnv.embeddings import DIMENSION, LOCAL_EMBEDDERS, ModelLoadError
from mnv.mcp_query import embedding_dimension
from mnv.providers import role_slots
from mnv.semantic import read_stored_embedder, read_stored_prefixes
from mnv.store import StoreError, open_store_reader, openai_store_dimension, reader_cursor

MAX_ROWS = 100
MAX_OUTPUT_CHARS = 20_000
MAX_SQL_CHARS = 100_000
QUERY_TIMEOUT_SECONDS = 5
MAX_EMBED_TEXTS = 8
MAX_EMBED_CHARS = 1000

# DuckDB shares Python UDF registrations between connections to the same database.
_QUERY_LOCK = Lock()
_CONSTANT_ARGUMENT_ERROR = (
    'The "arg1" argument in function "constant_or_null" must be a constant expression'
)

# What a query may read beside the tables of the store (MCP-004). DuckDB's catalog functions, views
# and other settings show local paths, so everything that is not named here is refused.
_TABLE_FUNCTIONS = {"range", "generate_series", "unnest", "json_each", "json_tree"}
_SETTINGS = {"access_mode", "enable_external_access", "lock_configuration"}
# These plan SQL given as text, or read the catalog in their own definition.
_REFUSED_FUNCTIONS = {
    "json_serialize_plan", "get_block_size", "format_type", "pg_get_constraintdef", "pg_get_viewdef",
}
_QUERY_NODES = {"SELECT_NODE", "SET_OPERATION_NODE", "RECURSIVE_CTE_NODE"}
_RELATIONS = {
    "BASE_TABLE", "TABLE_FUNCTION", "SHOW_REF", "JOIN", "SUBQUERY", "EXPRESSION_LIST", "PIVOT", "EMPTY",
}


class QueryError(Exception):
    """An expected query failure suitable for reporting to the client."""

    def __init__(self, marker: str, message: str):
        self.marker = marker
        self.message = message
        super().__init__(f"{marker}: {message}")


def _hide_paths(message: str, store_dir: Path) -> str:
    """Name the store folder and the home folder in an error text instead of showing them."""
    names = {}
    for folder, name in ((Path.home(), "<home>"), (store_dir, "<store>")):
        for path in (folder.absolute(), folder.resolve()):
            if path != path.parent:
                names |= {str(path): name, path.as_posix(): name}
    for path in sorted(names, key=len, reverse=True):
        message = message.replace(path, names[path])
    return message


def execute_query(
    store_dir: Path,
    sql: str,
    *,
    format_cell: Callable[[object], object],
    embed_text: Callable[[str], Sequence[float]] | None = None,
    deadline: float | None = None,
    role: RoleConfig | None = None,
    local_only: bool = False,
    mode=None,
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
        # Clients see this error, so it does not show the local path.
        rebuild = Diagnostic("mnv rebuild --store <store>")
        try:
            database = open_store_reader(store_dir, guarded=True, mode=mode, rebuild=rebuild)
        except duckdb.Error as exc:
            # DuckDB puts the absolute path of the file into this error.
            raise QueryError("error", "cannot read layers.duckdb") from exc
        # A child connection leaves the Python client progress printer off for stdio.
        with closing(database), closing(reader_cursor(database)) as connection:
            def interrupt():
                expired.set()
                connection.interrupt()

            check_deadline()
            timer = Timer(max(0, deadline - monotonic()), interrupt)
            timer.start()
            try:
                with ExitStack() as resources:
                    if local_only and read_stored_embedder(connection)[1] not in LOCAL_EMBEDDERS:
                        raise QueryError("rejected", "SQL requires a local embedder")
                    return _run_query(
                        connection, sql, embed_text, format_cell, check_deadline, deadline, resources,
                        role=role,
                    )
            finally:
                timer.cancel()
                timer.join()
                check_deadline()
    except QueryError as exc:
        raise QueryError(exc.marker, _hide_paths(exc.message, store_dir)) from exc
    except (duckdb.Error, StoreError) as exc:
        check_deadline()
        raise QueryError("error", _hide_paths(str(exc), store_dir)) from exc
    finally:
        _QUERY_LOCK.release()


def _fold(name: str) -> str:
    """Lower only ASCII letters, as DuckDB does: str.lower also turns the Kelvin sign into a k."""
    return name.encode("utf-8", "surrogatepass").lower().decode("utf-8", "surrogatepass")


def _check_sources(connection, sql: str, check_deadline: Callable[[], None]) -> None:
    """Refuse a query that reads anything except the sources MCP-004 names."""
    database, names = connection.execute(
        "SELECT current_database(), list(table_name) FROM duckdb_tables() "
        "WHERE database_name = current_database() AND schema_name = 'main' AND NOT internal"
    ).fetchone()
    tables = {_fold(name) for name in names or ()}
    prefixes = {("main",), (_fold(database),), (_fold(database), "main")}

    def refuse(source):
        raise QueryError(
            "rejected",
            f"a query cannot read {source}; use the tables of the store (SHOW TABLES, DESCRIBE <table>), "
            f"the functions {', '.join(sorted(_TABLE_FUNCTIONS))}, or describe()",
        )

    def check_relation(node, scope):
        kind = node["type"]
        if kind not in _RELATIONS:
            refuse(f"a source of type {kind}")
        if kind == "SHOW_REF" and node["query"] is None:
            if (node["show_type"], node["table_name"]) == ("SHOW_SPECIAL", '"tables"'):
                return
            if node["show_type"] not in ("SHOW", "DESCRIBE", "SUMMARY"):
                refuse("this SHOW statement")
        if kind == "BASE_TABLE" or (kind == "SHOW_REF" and node["query"] is None):
            *prefix, name = (_fold(part) for part in node["qualified_name"]["path"])
            # SHOW does not see a CTE: the name would mean a setting or a list of the catalog.
            visible = not prefix and name in scope and node.get("show_type") != "SHOW"
            if not (visible or name in tables and tuple(prefix) in prefixes | {()}):
                refuse(".".join((*prefix, name)))
        elif kind == "TABLE_FUNCTION":
            path = [_fold(part) for part in node["function"]["qualified_name"]["path"]]
            if len(path) != 1 or path[0] not in _TABLE_FUNCTIONS:
                refuse(f"the function {'.'.join(path)}")
        elif kind == "JOIN":
            check_relation(node["left"], scope)
            check_relation(node["right"], scope)
        elif kind == "PIVOT":
            check_relation(node["source"], scope)

    def check_setting(node):
        arguments = [argument["expression"] for argument in node["arguments"]]
        if len(arguments) == 1 and arguments[0]["type"] == "VALUE_CONSTANT":
            literal = arguments[0]["literal"]
            if literal["kind"] == "STRING" and _fold(literal["text"]) in _SETTINGS:
                return
        refuse(f"a setting other than {', '.join(sorted(_SETTINGS))}")

    def walk(node, scope):
        if isinstance(node, list):
            for item in node:
                walk(item, scope)
        if not isinstance(node, dict):
            return
        check_deadline()
        rest = dict(node)
        if "cte_map" in node:
            if node["type"] not in _QUERY_NODES:
                refuse(f"a query of type {node['type']}")
            # A CTE sees the ones before it. Only the recursive part of one sees itself.
            for entry in rest.pop("cte_map")["map"]:
                walk(entry["value"], scope)
                scope = scope | {_fold(entry["key"])}
            if node["type"] == "RECURSIVE_CTE_NODE":
                walk(rest.pop("right"), scope | {_fold(node["cte_name"])})
        if node.get("from_table") is not None:
            check_relation(node["from_table"], scope)
        if node.get("type") == "FUNCTION":
            name = _fold(node["qualified_name"]["path"][-1])
            if name == "current_setting":
                check_setting(node)
            elif name in _REFUSED_FUNCTIONS:
                refuse(f"the function {name}")
        for value in rest.values():
            walk(value, scope)

    (text,) = connection.execute("SELECT json_serialize_sql(?::VARCHAR)", [sql]).fetchone()
    try:
        tree = json.loads(text)
        if tree["error"]:
            raise QueryError("rejected", tree["error_message"])
        walk(tree["statements"], frozenset())
    except (KeyError, TypeError, IndexError, ValueError, RecursionError) as exc:
        # An unknown shape is refused, so an upgrade of DuckDB cannot open a hole in silence.
        raise QueryError("rejected", "the query cannot be checked; write a simpler one") from exc


def _run_query(connection, sql, embed_text, format_cell, check_deadline, deadline, resources, *, role):
    check_deadline()
    if len(sql) > MAX_SQL_CHARS:
        raise QueryError("rejected", f"a query has at most {MAX_SQL_CHARS:,} characters")
    try:
        statements = connection.extract_statements(sql)
    except duckdb.Error as exc:
        raise QueryError("rejected", str(exc)) from exc
    except TypeError as exc:
        raise QueryError("rejected", "SQL must be valid UTF-8 text") from exc
    if len(statements) != 1 or statements[0].type != duckdb.StatementType.SELECT:
        raise QueryError("rejected", "expected exactly one SELECT statement")
    statement = statements[0]
    _check_sources(connection, sql, check_deadline)

    dimension = DIMENSION
    if embed_text is None:
        name, alias = read_stored_embedder(connection)
        dimension = embedding_dimension(connection)
        prefixes = read_stored_prefixes(connection) if alias == "openai" else None
        embed_text = _prepare_store_embedder(
            alias, name, dimension, role, deadline, resources, prefixes=prefixes,
        )
    vector_type = f"FLOAT[{dimension}]"

    # Bind with a typed placeholder so DuckDB checks foldability before seeing the UDF.
    check_deadline()
    connection.execute(
        "CREATE TEMP MACRO embed(x) AS "
        f"constant_or_null(NULL::{vector_type}, constant_or_null(CAST(x AS VARCHAR), TRUE))"
    )
    try:
        connection.sql(statement)
    except duckdb.BinderException as exc:
        if _CONSTANT_ARGUMENT_ERROR not in str(exc):
            raise
        # Bind the same argument and return type with only the foldability check removed.
        connection.execute(
            "CREATE OR REPLACE TEMP MACRO embed(x) AS "
            f"constant_or_null(NULL::{vector_type}, CAST(x AS VARCHAR))"
        )
        connection.sql(statement)  # Ordinary binder errors propagate with DuckDB's diagnostic.
        raise QueryError("rejected", "embed(text) requires a constant expression") from exc
    check_deadline()
    connection.execute("DROP MACRO embed")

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
            except (ModelLoadError, StoreError) as exc:
                violation = QueryError("error", str(exc))
                raise violation from exc
        return cache[text]

    connection.create_function("embed", embed, ["VARCHAR"], vector_type)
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


def _prepare_store_embedder(alias, name, dimension, role, deadline, resources, *, prefixes):
    worker = None

    def embed_text(text):
        nonlocal worker
        remote_setup = None
        if worker is None:
            if alias == "openai":
                openai_store_dimension(name, str(dimension), role)
                assert role is not None
                # The isolated worker sends requests serially. Reserve its place in
                # the server's budget before its probe, until Popen has reaped it.
                slots = role_slots("embed", role)
                if not slots.acquire(timeout=max(0, deadline - monotonic())):
                    raise QueryError("timeout", f"query exceeded {QUERY_TIMEOUT_SECONDS} seconds")
                resources.callback(slots.release)
                fields = provider_fields("embed", "openai")
                remote_setup = {
                    "name": name,
                    "dimension": str(dimension),
                    "prefixes": prefixes,
                    "options": {
                        field: value for field, value in role.options.items() if field in fields
                    },
                }
            # Send the effective role over the pipe. Credentials are inherited by name.
            worker = resources.enter_context(
                subprocess.Popen(
                    [sys.executable, "-m", "mnv.mcp_embed_worker", alias],
                    stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE,
                    text=True,
                    encoding="utf-8",
                )
            )
            # Kill also unblocks a pipe read during model loading or native inference.
            timer = Timer(max(0, deadline - monotonic()), worker.kill)
            timer.start()
            resources.callback(worker.kill)
            resources.callback(timer.join)
            resources.callback(timer.cancel)
        try:
            if remote_setup is not None:
                worker.stdin.write(json.dumps(remote_setup) + "\n")
            worker.stdin.write(json.dumps(text) + "\n")
            worker.stdin.flush()
            reply = worker.stdout.readline()
        except OSError as exc:
            raise ModelLoadError("Embedding worker disconnected") from exc
        if not reply:
            raise ModelLoadError("Embedding worker disconnected")
        try:
            vector = json.loads(reply)
        except ValueError as exc:
            raise ModelLoadError("Invalid embedding worker response") from exc
        if isinstance(vector, str):
            raise ModelLoadError(vector)
        return vector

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
