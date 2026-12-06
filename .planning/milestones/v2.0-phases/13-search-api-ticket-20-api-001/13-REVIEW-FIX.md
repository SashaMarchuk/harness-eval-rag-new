---
phase: 13
fixed_at: 2026-12-06T03:10:57Z
review_path: .planning/phases/13-search-api-ticket-20-api-001/13-REVIEW.md
iteration: 1
findings_in_scope: 2
fixed: 2
skipped: 0
status: all_fixed
---

# Phase 13 Code Review Fix Report

## Fixed issues

### CR-01: Malformed index data can return HTTP 200 and an incorrect result

**Files modified:** `src/mnv/api.py`, `tests/test_api.py`

**Commit:** `3cb315f`

**Applied fix:** The API checks the saved index version, stored parameters, field types, counts, meeting references and posting frequencies before ranking. Tests cover invalid fields and postings, including a query that would otherwise return no matches.

### CR-02: Some damaged indexes still yield HTTP 500

**Files modified:** `src/mnv/api.py`, `tests/test_api.py`

**Commit:** `2399892`

**Applied fix:** The API validates timestamp and text values and keeps result construction within the generic HTTP 503 error handler. Tests cover deeply nested JSON, a lone Unicode surrogate, a non-finite timestamp and a non-string meeting ID. They assert that the response omits the saved transcript marker and index location.

## Checks

Checks ran in the assigned ticket 20 worktree. Python syntax checks and `git diff --check` passed for both commits. `uv run --locked pytest -q tests/test_api.py` passed with 54 tests after CR-01 and 58 tests after CR-02.
