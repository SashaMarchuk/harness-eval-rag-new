---
phase: 45-shared-http-server
plan: "04"
status: complete
subsystem: http
tags: [audit, limits, duckdb]
requires: [45-03]
provides: [bounded tool responses, request audit, per-key admission]
affects: [shared client documentation]
tech-stack:
  added: []
  patterns: [request-local read deadline, outer audit middleware]
key-files:
  created: [src/mnv/http_limits.py, src/mnv/read_budget.py, tests/test_http_limits.py, tests/test_http_audit.py]
  modified: [src/mnv/audit.py, src/mnv/catalog_keys.py, src/mnv/http_server.py, src/mnv/mcp_search.py, src/mnv/store.py, src/mnv/providers.py, tests/test_http_server.py]
key-decisions:
  - Account for both response representations and resume from the last delivered row.
  - Share admission counts across sessions by catalog key ID.
requirements-completed: [MCP-010, ACC-005, ACC-006, MCP-007]
completed: 2026-12-25
---

# Phase 45 plan 04 — Limits and audit

## Task evidence

1. The initial HTTP search returned 4,954 characters. The first paging implementation produced a 2,001-character page because it reused a mutable result. Commit bb05c4c snapshots each candidate. The test follows the returned cursors and checks both representations. A separate failing timeout test showed that cancelling the SDK await left DuckDB working. The call now interrupts active readers and propagates its remaining budget to provider waits, requests and retries.
2. Commit 30d6ac5 added outer request auditing. Commit bb05c4c retained known identity metadata for denied credentials and integrated tool outcomes. The tests compare per-request record counts, safe fields, opt-in logging and denial behavior. They use temporary stores and a simulated provider.

The combined HTTP, provider, listener and documentation run passed 71 tests. Ruff passed. The final plan summary records the full gate.

## Deviations

The SDK runs synchronous tools in threads. The deadline therefore reaches the store and provider modules through src/mnv/read_budget.py. Local calls have no deadline context. The HTTP guard returns an empty 413 if even a minimal response exceeds the configured budget. A session test saw intermittent prior CLI output during key listing. The fixture now drains the capture before that command.

## Self-Check: PASSED
