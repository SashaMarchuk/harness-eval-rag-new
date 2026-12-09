---
phase: 30-search-and-open-context-ticket-61-mcp-005-mcp-006
depth: standard
files_reviewed: 10
files_reviewed_list:
  - src/mnv/mcp_fetch.py
  - src/mnv/mcp_query_safety.py
  - src/mnv/mcp_search.py
  - src/mnv/mcp_server.py
  - src/mnv/semantic.py
  - src/mnv/store.py
  - tests/conftest.py
  - tests/test_mcp_fetch_payload.py
  - tests/test_mcp_retrieval.py
  - tests/test_mcp_search_payload.py
findings:
  critical: 0
  warning: 0
  info: 0
  total: 0
status: clean
---

# Phase 30 code review

Reviewed the changes from the server integration base `d0efb80` through `d4c9060` against the [phase specification](../../../openspec/changes/add-mcp-retrieval/specs/mcp/spec.md). Traced search from the MCP binding into the CLI's shared ranking function and checked fetch projections, stored relationship order and SDK error propagation.

## WR-01 · Incompatible DuckDB readers · Fixed in `a0246a7`

Search and fetch used default DuckDB settings while the query and schema tools disabled external access. If one of those readers held the database open, DuckDB refused both retrieval calls. Two public SDK regression cases reproduced the failure on the hash store. All four tools now use the same read-only connection settings. Re-running the cases after the change passed both.

## Follow-up on ambiguous IDs

At `d4c9060`, fetch checks all three layers before expansion. The public regression ingests a meeting named after an existing utterance and checks the SDK error on plain fetch and both expansion modes. Unique IDs still resolve through their stored links. The re-review found no open issues.
