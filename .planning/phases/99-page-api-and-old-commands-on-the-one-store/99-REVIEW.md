---
phase: 99-page-api-and-old-commands-on-the-one-store
reviewed: 2026-12-29T16:26:01Z
depth: standard
files_reviewed: 30
files_reviewed_list:
  - README.md
  - src/mnv/api.py
  - src/mnv/cli.py
  - src/mnv/demo.py
  - src/mnv/doctor.py
  - src/mnv/find.py
  - src/mnv/index.py
  - src/mnv/search.py
  - src/mnv/store.py
  - src/mnv/web.py
  - tests/test_api.py
  - tests/test_api_meeting.py
  - tests/test_cli_config.py
  - tests/test_cli_errors.py
  - tests/test_cli_find.py
  - tests/test_cli_help.py
  - tests/test_cli_index.py
  - tests/test_cli_ingest.py
  - tests/test_cli_search.py
  - tests/test_cli_serve.py
  - tests/test_console_script.py
  - tests/test_demo.py
  - tests/test_index.py
  - tests/test_null_display.py
  - tests/test_path_checks.py
  - tests/test_path_local.py
  - tests/test_reader_limits.py
  - tests/test_search.py
  - tests/test_web.py
  - tests/test_web_meeting.py
findings:
  critical: 0
  warning: 2
  info: 1
  total: 3
  necessity: 0
status: issues_found
---

# Phase 99: Code Review Report

**Reviewed:** 2026-12-29T16:26:01Z
**Depth:** standard
**Files Reviewed:** 30
**Status:** issues_found

## Summary

Reviewed the command adapters, DuckDB queries, page and API responses, demo, documentation and tests. GSD used the phase range because task commit rows were absent. Its file list matched the execution diff. The counts in the index adapter follow ticket 230 comment 5. Group 2 owns default store placement and group 6 owns passage selection.

## Narrative Findings (AI reviewer)

## Warnings

### WR-01: Blank searches still start the ranking backend

**File:** `src/mnv/cli.py:910-914`

**Issue:** The blank-query check runs after `search_configured`. A configured remote embedding backend probes the provider when it opens, even for a blank query (`src/mnv/find.py:536-554`, `src/mnv/openai_embeddings.py:39-40`). A failed probe turns a known no-match case into an error. The hash backend hides this in `tests/test_cli_search.py:173-185`.

**Fix:** Return the no-match message before invoking the ranker for blank input. Test with a ranker that fails if called. Preserve the ranking path for punctuation.

### WR-02: The index adapter changes the skipped-file source field

**File:** `src/mnv/cli.py:751`

**Issue:** The shared helper labels skipped rows as `ingest` even when the caller ran `index`. The previous adapter passed `index` to `_report_skips`. Scripts filtering the second tab-separated field can miss skipped files. The new expectation in `tests/test_path_local.py:111` masks the change.

**Fix:** Pass the invoked command to the skip reporter and assert each command's own label in the path test. Keep the shared ingestion logic and the three summary fields.

## Info

### IN-01: The removed file writer left an unused exception

**File:** `src/mnv/index.py:25`

**Issue:** No code raises `IndexBuildError`. Its only remaining production references are the import and exception tuple in `src/mnv/cli.py:67` and `src/mnv/cli.py:635`.

**Fix:** Remove the class and both references.

---

_Reviewed: 2026-12-29T16:26:01Z_
_Reviewer: the agent (gsd-code-reviewer)_
_Depth: standard_
