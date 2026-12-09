---
phase: 27-mcp-server-ticket-58-mcp-001
reviewed: 2026-12-09T15:56:00Z
depth: standard
files_reviewed: 18
files_reviewed_list:
  - README.md
  - pyproject.toml
  - src/mnv/cli.py
  - src/mnv/mcp_fetch.py
  - src/mnv/mcp_query.py
  - src/mnv/mcp_query_safety.py
  - src/mnv/mcp_search.py
  - src/mnv/mcp_server.py
  - src/mnv/semantic.py
  - src/mnv/store.py
  - tests/conftest.py
  - tests/test_console_script.py
  - tests/test_mcp_fetch_payload.py
  - tests/test_mcp_query.py
  - tests/test_mcp_retrieval.py
  - tests/test_mcp_search_payload.py
  - tests/test_mcp_server.py
  - uv.lock
findings:
  critical: 0
  warning: 0
  info: 0
  necessity: 0
  total: 0
status: clean
---

# Phase 27 code review

Reviewed the integrated MCP adapters, query execution, search and fetch handlers, store access, CLI, dependencies and integration tests against the phase plans and the [MCP delta spec](../../../openspec/changes/add-mcp-retrieval/specs/mcp/spec.md).

## Narrative Findings (AI reviewer)

| Initial severity | Finding | Resolution |
| --- | --- | --- |
| Warning | A SQL result containing a non-finite float could succeed with invalid JSON in its first text item. | Fixed. Strict serialization rejects unrepresentable rows with an SDK-visible query error. A regression test exercises a nested NaN through the client. |
| Warning | Search and fetch used different DuckDB connection settings from schema and SQL. Overlapping readers could fail to open the store. Keeping a reader open also kept the configuration lock and SQL embedding function alive across calls. | Fixed. MCP readers share guarded connection settings from startup. Each query removes its embedding function before releasing the query lock. Standalone retrieval keeps its existing connection settings. An integration test holds a guarded reader open across all four tools and two consecutive SQL queries. |

Both regression tests failed before the fixes. Re-review confirmed that each tool still closes its own reader and that the stored child order and standalone retrieval tests pass. No findings remain open.
