---
phase: 48-ticket-123-mcp-query-embedding-prefix-checks
depth: standard
iteration: 1
files_reviewed: 5
files_reviewed_list:
  - src/mnv/mcp_query.py
  - src/mnv/mcp_query_safety.py
  - src/mnv/mcp_embed_worker.py
  - src/mnv/semantic.py
  - tests/test_mcp_query.py
findings:
  critical: 0
  warning: 0
  info: 0
  total: 0
  necessity: 0
status: clean
---

# Phase 48 code review

Reviewed the five source and test files changed between `10fd118` and `b1ee903` against [STO-002](../../../openspec/specs/store/spec.md#requirement-sto-002-re-ingest-is-idempotent). No findings required a fix or disposition.

The direct callback captures both stored values before DuckDB evaluates the query. The guarded path passes those values through worker setup, separately from the configured role options. In both paths the shared loader compares the two prefix fields before constructing the provider embedder and issuing its dimension probe. A missing metadata row survives the worker round trip as Python `None`, distinct from an empty prefix.

The regression covers each prefix independently on both paths. It checks the diagnostic and mock request count on refusal, and the probe, prefixed query input and vector width on success. It also exercises a guarded plain SELECT with each configuration.
