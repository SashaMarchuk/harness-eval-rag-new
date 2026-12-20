---
phase: 42-enrichment
plan: "03"
subsystem: cli, cache
tags: [enrichment, cache, replay, preview, pruning]
requires:
  - phase: 42-02
    provides: validated extracted items and atomic meeting publication
provides:
  - validated reply cache and publication identity
  - read-only meeting admission estimator and cache pruning
affects: [42-04]
actuals:
  tokens: 9048
  tasks: 2
  commits: 2
commits: 2
plan_head_before: 92b460399edef97b2076cd5e0ec4cd27f9b00960
plan_head_after: 50d604aec40fe2f7de46cfb27158c1b2865c84b0
tech-stack:
  added: []
  patterns: [content-addressed cache, atomic file replacement, transactional publication marker]
key-files:
  created: [src/mnv/enrich_cache.py, tests/test_enrich_cache.py]
  modified: [src/mnv/enrich.py, src/mnv/enrich_store.py, src/mnv/store.py, src/mnv/cli.py, README.md, tests/test_enrich_cli.py, tests/test_enrich_publication.py, tests/test_enrich_items.py]
key-decisions:
  - Record publication identity in the staged DuckDB transaction.
  - Keep input identity independent of model and version for pruning.
  - Revalidate cached item data against the current meeting before use.
requirements-completed: [ENR-001, ENR-005]
duration: 6min
completed: 2026-12-20
status: complete
---

# Phase 42 Plan 03 Summary

Validated enrichment cache with publication-aware replay, a shared preview estimator, and collection-wide input liveness checks.

## Task Commits

1. `30a7f09` — Cache validated enrichment and track publication.
2. `50d604a` — Preview uncached work and prune obsolete inputs.

## Verification

All checks ran with `UV_OFFLINE=1`.

| Check | Result |
| --- | --- |
| `uv run pytest -q tests/test_enrich_cache.py` (task 3.1) | 10 passed |
| `uv run pytest -q tests/test_enrich_cache.py tests/test_enrich_cli.py tests/test_enrich_items.py tests/test_enrich_publication.py` | 30 passed during task 3.1 |
| `uv run pytest -q tests/test_enrich_cache.py tests/test_enrich_cli.py tests/test_enrich_publication.py tests/test_enrich_items.py tests/test_build_lifecycle.py` | 59 passed during task 3.2 |
| `uv run pytest -q tests/test_enrich_cache.py` (task 3.2 final) | 15 passed |
| `uv run ruff check .` | Passed |

The cache tests cover the assigned ENR-005 replay and pruning scenarios and ENR-001 dry run scenario, including date, text, model, prompt and schema invalidation, partial retry, failed publication recovery, rejected items, cached-reply corruption and state preservation.

## Deviations from Plan

- [Rule 2] Added an internal publication marker to `src/mnv/enrich_store.py` and its replacement cleanup to `src/mnv/store.py`. This marker participates in the same staged transaction as the notes and items, so validated cache entries can survive a failed publication and a rebuilt meeting can republish. Included in `30a7f09`.
- [Rule 1] Prior tests in `tests/test_enrich_publication.py` and `tests/test_enrich_items.py` that deliberately execute a second model run now change the wrapper path. Their original publication and item identity assertions remain intact. Included in `30a7f09`.
- [Rule 2] Added regression coverage for reusing unaffected segment inputs after editing another segment. A changed segment invalidates the meeting summary identity, and cached item validation uses the entire current meeting. Included in `50d604a`.

## Self-Check: PASSED

Both created files exist and the two task commits are ancestors of the current branch head.
