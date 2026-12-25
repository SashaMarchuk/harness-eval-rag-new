---
phase: 43-mcp-tools-on-stdio
plan: "01"
status: complete
subsystem: mcp
tags: [stdio, discovery, duckdb]
requires: []
provides: [register_describe, scoped SQL, search limits]
affects: ["43-02", "43-03", "43-04"]
tech-stack:
  added: []
  patterns: [guarded store readers, stored embedder checks]
key-files:
  created: [src/mnv/mcp_describe.py]
  modified: [src/mnv/cli.py, src/mnv/mcp_server.py, src/mnv/mcp_query.py, src/mnv/mcp_query_safety.py, src/mnv/config.py, tests/test_config.py, tests/test_mcp_query.py, tests/test_mcp_server.py]
key-decisions:
  - Recheck the stored embedder on the same connection used to execute SQL.
requirements-completed: [MCP-001, MCP-002, MCP-007, MCP-011]
duration: 7min
completed: 2026-12-25
plan_head_before: f0ed0ffe5d7a04bc09f27130a2a579c8ae3e25b0
plan_head_after: d5b899bd692364f54fe72d2c7d9fe1833739cf2d
commits: 15
actuals:
  tokens: 11517
  tasks: 3
  commits: 15
---

# Phase 43 Plan 01 — Collection discovery

The stdio server now reads live collection metadata. Local stores expose SQL examples under `describe.schema`. The server reports the search limit from the active configuration.

## Verification

The three test files passed all 111 offline tests. Ruff passed on the changed files. The SDK exercised the sample searches, format 1 SQL examples and store replacement. The remote worker tests retained their timing, process cleanup and diagnostic checks.

## Test-first evidence

- The initial discovery tests failed on the absent tool and old default store path. The discovery change in de72163 passed all six focused tests.
- The catalogue tests exposed missing enrichment tables and search examples. The schema change in 99b3e36 added both.
- The config tests failed on missing limits. The discovery test then failed on the absent limit field. The change in d5b899b completed both checks.

## Deviations from Plan

The guarded executor now checks the embedder after opening the store. This prevents a live replacement from enabling remote SQL. The concurrency test runs the SDK and executor in one process to exercise the shared provider budget. The parent integrated the search and get registrations during this plan. The measured commit count includes concurrent work.

## Self-Check: PASSED
