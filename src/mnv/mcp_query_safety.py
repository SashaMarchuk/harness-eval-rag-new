"""Controlled execution of agent-authored DuckDB reads."""

import json
from collections.abc import Callable, Sequence
from contextlib import closing
from pathlib import Path

import duckdb

from mnv.store import STORE_FILE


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
    embed_text: Callable[[str], Sequence[float]],
    format_cell: Callable[[object], object],
) -> str:
    """Return JSON for a guarded read, or raise an expected QueryError."""
    try:
        connection = duckdb.connect(
            str(store_dir / STORE_FILE),
            read_only=True,
            config={"enable_external_access": "false", "lock_configuration": "true"},
        )
        with closing(connection):
            try:
                statements = connection.extract_statements(sql)
            except duckdb.ParserException as exc:
                raise QueryError("rejected", str(exc)) from exc
            if len(statements) != 1 or statements[0].type != duckdb.StatementType.SELECT:
                raise QueryError("rejected", "expected exactly one SELECT statement")

            cursor = connection.execute(statements[0])
            columns = [item[0] for item in cursor.description]
            rows = [[format_cell(value) for value in row] for row in cursor.fetchall()]
            return json.dumps(
                {"columns": columns, "rows": rows, "row_count": len(rows), "truncated": False},
                ensure_ascii=False,
                default=str,
            )
    except duckdb.Error as exc:
        raise QueryError("error", str(exc)) from exc
