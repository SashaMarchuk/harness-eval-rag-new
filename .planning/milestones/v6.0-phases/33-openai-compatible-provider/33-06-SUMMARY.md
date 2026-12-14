---
phase: 33-openai-compatible-provider
plan: "06"
subsystem: mcp
tags: [mcp, duckdb, embeddings, offline-tests]
requires:
  - phase: 33-05
    provides: Checked remote query backend shared with semantic search and eval
provides:
  - MCP semantic search using the CLI-selected embed role
  - Guarded MCP SQL embedding worker using the store dimension and query prefix
affects: [mcp-retrieval]
tech-stack:
  added: []
  patterns: [lazy worker setup over private stdin, shared store dimension for SQL binding and execution]
key-files:
  created: []
  modified:
    - src/mnv/cli.py
    - src/mnv/mcp_server.py
    - src/mnv/mcp_search.py
    - src/mnv/mcp_query.py
    - src/mnv/mcp_query_safety.py
    - src/mnv/mcp_embed_worker.py
    - tests/conftest.py
    - tests/test_mcp_retrieval.py
    - tests/test_mcp_query.py
key-decisions:
  - The remote worker receives its expected identity and provider options over private stdin and resolves the credential by its environment variable name.
  - Configured model compatibility is checked on the first admitted embed call so ordinary SQL needs no provider.
requirements-completed: [CFG-005, EMB-001]
commits: 4
plan_head_before: 5e0942caccad6cc8f2533dd440183da76846b714
plan_head_after: fc65fd7ce2d74d50631adafc9a0ab40524975f3c
actuals:
  tokens: 6526
  tasks: 2
  commits: 4
duration: 6min
completed: 2026-12-10
status: complete
---

# Phase 33 Plan 06 Summary

MCP semantic search and guarded SQL now retrieve from remote embedding stores. SQL preflight and execution use the stored vector width, and the existing deadline reaps a stalled provider worker.

## Task Commits

1. Configured MCP semantic search. RED `2a9e4d6`, GREEN `661f35f`.
2. Dimension-aware guarded SQL and remote worker. RED `f62cc3b`, GREEN `fc65fd7`.

## Verification

- Both GSD JUnit evidence checks passed. The stdio search returned a missing embed-role diagnostic after successful schema and fetch calls. The guarded query accepted ordinary SQL and rejected a nonconstant embed argument, then failed the valid cosine query when the old embedding worker disconnected.
- Both tracer runs passed all 46 tests. The stdio client used a config outside its working directory and received the expected citation from the 1,024-wide store. Schema and fetch made zero provider calls.
- All 96 tests in the guarded query suite passed. The remote worker returned a 1,024-wide embedding for cosine ranking and made one prefixed call for a repeated value. Ordinary SQL, nonconstant arguments, and a mismatched model made zero requests. The timeout test observed the stalled worker exit and verified successful SQL and embedding calls afterward. Provider failures produced sanitized diagnostics.
- Ruff and `git diff --check` passed. The orchestrator owns the full regression gate for Wave 5.

## Deviations from Plan

- [Rule 3] Added the cross-process fake to `tests/conftest.py` in `2a9e4d6`. Both MCP suites share the existing socket-denial bootstrap and install a scripted HTTPX transport for the server and worker. The recorded trace contains a credential match flag in place of header values.
- The orchestrator handles the shared full-suite run and planning updates. The executor ran both targeted commands and the tracer rerun.

## Self-Check: PASSED

All nine implementation and test files exist. The four task commits are ancestors of the recorded plan head.
