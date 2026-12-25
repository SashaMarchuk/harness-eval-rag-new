---
phase: 45-shared-http-server
plan: "03"
status: complete
subsystem: http
tags: [mcp, access, duckdb]
requires: [45-01, 45-02]
provides: [shared listener, scoped search and get, permission matrix]
affects: [shared limits and audit]
tech-stack:
  added: []
  patterns: [request-scoped store resolver]
key-files:
  created: [tests/test_http_access.py, tests/test_http_policy.py]
  modified: [src/mnv/cli.py, src/mnv/http_server.py, src/mnv/mcp_search.py, src/mnv/mcp_fetch.py]
key-decisions:
  - Use the existing guarded readers and explicit projections.
  - Check browser headers in the parent app before SDK dispatch.
requirements-completed: [MCP-010, ACC-003, ACC-002, MCP-007, MCP-009, MCP-011]
completed: 2026-12-25
---

# Phase 45 plan 03 — Shared retrieval

The CLI starts the dedicated app. Search resolves its collection mapping inside the call. Get uses the same request scope. Its existing explicit projections omit duplicate links. The local stdio callers keep their fixed store lists.

## Task evidence

1. The initial listener checks failed before the CLI and header policy landed. Commit c71334f added both. The six HTTP policy and transport checks passed.
2. The initial matrix observed only describe. The SDK also included an invalid argument value in a validation error. Commit c71334f registered the other tools and replaced that diagnostic at the shared boundary. The four stdio regression modules passed 112 tests.
3. Commit 1fe25f4 exercised the matrix with real stores and a separate CLI process. The focused run across access, retrieval, server and catalog tests passed 74 tests. The DuckDB probe observed the read-only exception and compared the original file bytes. Commit c2319f7 added a parallel two-session check that passed separately.

## Deviations

The header cases live in tests/test_http_policy.py to keep listener checks separate from authentication fixtures. Independent fixture work started alongside the transport. Integration used the completed transport and settings. See the final plan summary for the combined gates.

## Self-Check: PASSED
