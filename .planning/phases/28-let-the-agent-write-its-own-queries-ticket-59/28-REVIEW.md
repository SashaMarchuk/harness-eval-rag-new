---
phase: 28-let-the-agent-write-its-own-queries-ticket-59
reviewed: 2026-12-09T15:59:46.398435+00:00
depth: standard
files_reviewed: 9
files_reviewed_list:
  - src/mnv/mcp_query.py
  - src/mnv/mcp_query_safety.py
  - src/mnv/mcp_server.py
  - src/mnv/mcp_search.py
  - src/mnv/mcp_fetch.py
  - src/mnv/semantic.py
  - src/mnv/store.py
  - src/mnv/layers.py
  - tests/test_mcp_query.py
findings:
  critical: 0
  warning: 1
  info: 0
  total: 1
  necessity: 0
status: issues_found
---

## Narrative Findings (AI reviewer)

**WR-01 — Concurrent tool calls can fail to open the store.** The schema and SQL tools open guarded DuckDB connections. Fetch and semantic search use default connections. DuckDB requires concurrent connections to a database to agree on these settings. The SDK regression test held a guarded reader open, ran schema inspection and ranking, then observed a configuration mismatch when fetching the returned ID. Use the same guarded settings for all four read paths.
