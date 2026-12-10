---
phase: 33-openai-compatible-provider
plan: "05"
subsystem: retrieval
tags: [semantic-search, evaluation, embeddings, offline-tests]
requires:
  - phase: 33-04
    provides: Remote store identity and dimension metadata
provides:
  - Semantic CLI queries against the store's configured embedding space
  - Evaluation with one checked backend across questions
affects: [33-06]
tech-stack:
  added: []
  patterns: [metadata preflight before query submission, managed provider lifetime]
key-files:
  created: []
  modified: [src/mnv/cli.py, src/mnv/semantic.py, src/mnv/eval.py, tests/test_cli_semantic.py, tests/test_eval.py]
key-decisions:
  - CLI semantic search and eval forward only the resolved embed role.
  - Remote query callers can validate a store identity and probe independently of a database connection.
requirements-completed: [CFG-005, EMB-001]
commits: 4
plan_head_before: 343e123e4c41fd782beb400877ac433b74061c34
plan_head_after: cc77c14a6625eb096731e49f07b63f9e19047e86
actuals:
  tokens: 4550
  tasks: 2
  commits: 4
duration: 4min
completed: 2026-12-10
status: complete
---

# Phase 33 Plan 05 Summary

Semantic search uses the store's identity and configured query prefix. Evaluation checks that identity once and reuses the resulting backend across its labeled questions.

## Task Commits

1. Remote semantic CLI search. RED `f0866cf`, GREEN `412c354`.
2. Shared query backend for eval. RED `0cfcb79`, GREEN `cc77c14`.

## Verification

- Both RED cases passed the GSD JUnit checker. Semantic search failed to recognize the tagged remote store identity. Eval recognized the identity and failed because the configured embed role did not reach the store backend.
- The semantic tracer passed all 24 tests twice. The fake confirmed the query prefix, authentication, and citation while the legacy environment selected hash. Missing roles, model mismatches, and inconsistent stored metadata sent zero requests. A changed probe width sent only the probe. Upstream diagnostic content was omitted from CLI output.
- The combined focused suite passed 40 tests. Eval reused one probe for three query-prefixed requests and produced the expected hit rates. Incompatible metadata kept questions local, and a failed later provider call emitted a single diagnostic with no partial metrics.
- Both pinned-model eval tests passed in cache-only mode. Ruff and `git diff --check` passed. The orchestrator owns the full regression gate for Wave 4.

## Integration

`semantic_search` and `evaluate` accept optional `role=` keyword arguments. In `mnv.semantic`, `read_stored_embedder(conn)` returns the canonical name and the `openai` alias for remote stores. `open_store_embedder(conn, quiet=..., role=...)` manages the provider lifetime. `load_openai_store_embedder(name, dimension, role, quiet=...)` accepts the stored dimension as text and returns a checked remote backend for callers that own its lifetime.

## Deviations from Plan

The orchestrator handles the shared full-suite run and shared planning updates. The executor ran both targeted commands, the tracer rerun, and the cache-only eval tests.

## Self-Check: PASSED

All five implementation and test files exist. The four task commits are ancestors of the recorded plan head.
