---
phase: 10
fixed_at: 2026-12-06T00:48:12Z
review_path: 10-REVIEW.md
iteration: 1
findings_in_scope: 1
fixed: 1
skipped: 0
status: all_fixed
---

# Phase 10 Code Review Fix Report

## Fixed Issues

### WR-01: Query word order can reverse tied results

Commit `ecc9ba9127873aa70419f8da7331aba2db588411` uses `math.fsum` for each chunk's BM25 contributions and adds a test that reverses the same three terms. The regression test failed before the fix and passed after it.

## Skipped Issues

### IN-01: A foreign index can pass JSON parsing and fail during search

Declined for this phase. The phase plan reserves schema and shape validation for a separate ticket. Normal search uses the saved IDX-001 output, which `mnv index` writes atomically.

### IN-02: Citation fields can contain terminal control characters

Declined for this phase. The phase plan records terminal output encoding as a follow-up for local transcript files.

## Repository Gates

- `uv sync --locked` succeeded.
- `uv run ruff check .` passed.
- `uv run pytest --basetemp .pytest_cache/code-review-suite` passed all 157 tests on Python 3.12.16, including the installed console command and SRCH-001 scenario.
- `test ! -e index` and `git diff --check` passed.
