---
phase: 54-ticket-143-answer-mode-and-cited-responses
plan: "03"
subsystem: http
tags: [python, access, answers]
requires:
  - phase: 54-02
    provides: Shared answer builder
provides: [POST /api/ask, access matrix, offline validation]
affects: [55, 56]
actuals:
  tasks: 3
  commits: 3
commits: 3
plan_head_before: a4fdec0e54d5f7a6554ca9dbb54abc583620e7b9
plan_head_after: 875e91b7347bf9cf44c959ac4188ff419a2393b6
tech-stack:
  added: []
  patterns: [request-local store filtering, recorded command input]
key-files:
  created: [tests/test_http_answer.py]
  modified: [src/mnv/http_server.py, src/mnv/audit.py, tests/test_http_access.py, tests/test_http_policy.py, tests/test_http_audit.py, .planning/phases/54-ticket-143-answer-mode-and-cited-responses/54-VALIDATION.md]
key-decisions:
  - Omitted collections use the full readable set. An empty list selects none.
  - Return empty error bodies for invalid requests and provider failures.
requirements-completed: [ANS-001, MCP-010, ACC-003]
completed: 2026-12-25
status: complete
---

# Phase 54 Plan 03 — Shared HTTP endpoint

The HTTP route uses the same answer builder as the CLI. The guard resolves access before the route filters store references and starts the worker thread.

## Tasks

1. HTTP tests and guarded route — `8813f40`, `89ab9a2`.
2. Matrix and tool discovery — `875e91b`.
3. Group 1 gate results and scenario coverage — [validation](54-VALIDATION.md).

## Verification

- ANS-001 scenario 2 — `test_access_applies` and `test_answer_matches_cli` passed.
- MCP-010 scenarios 1–4 — `test_invalid_credentials_never_open_stores`, `test_ask_credentials`, `test_discovery_and_interleaved_readers` and `test_host_origin_and_route_boundary` passed.
- ACC-003 scenarios 1–2 — `test_matrix_retrieval`, `test_answers_respect_access` and `test_live_revocations_and_empty_scope` passed.
- The HTTP suite passed 36 tests after task 1 and 37 after task 2. The final answer suite passed 27 tests.

## TDD gate compliance

`test_access_applies` first returned HTTP 404. The JUnit report returned `RED_EVIDENCE_OK`. The route then passed. The matrix passed on its first run against the filter from task 1.

## Handoff

The OpenSpec owner can mark group 1 complete in the active change. Groups 2 and 3 remain pending.

## Self-Check: PASSED
