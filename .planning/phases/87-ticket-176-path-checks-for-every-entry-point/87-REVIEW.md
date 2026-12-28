---
phase: 87-ticket-176-path-checks-for-every-entry-point
reviewed: 2026-12-28T08:21:25Z
depth: standard
files_reviewed: 35
files_reviewed_list:
  - src/mnv/api.py
  - src/mnv/audit.py
  - src/mnv/build.py
  - src/mnv/catalog.py
  - src/mnv/cli.py
  - src/mnv/command_provider.py
  - src/mnv/doctor.py
  - src/mnv/enrich.py
  - src/mnv/enrich_cache.py
  - src/mnv/eval.py
  - src/mnv/find.py
  - src/mnv/http_server.py
  - src/mnv/index.py
  - src/mnv/ingest.py
  - src/mnv/manifest.py
  - src/mnv/mcp_fetch.py
  - src/mnv/mcp_search.py
  - src/mnv/mcp_server.py
  - src/mnv/path_checks.py
  - src/mnv/retrieval_eval.py
  - src/mnv/role_chat.py
  - src/mnv/routing.py
  - src/mnv/search.py
  - src/mnv/semantic.py
  - src/mnv/sources.py
  - src/mnv/store.py
  - src/mnv/upload.py
  - tests/test_cli_add.py
  - tests/test_cli_sync.py
  - tests/test_build_lifecycle.py
  - tests/test_enrich_cache.py
  - tests/test_path_checks.py
  - tests/test_path_local.py
  - tests/test_path_requests.py
  - tests/test_web.py
findings:
  critical: 0
  warning: 0
  info: 0
  total: 0
  necessity: 0
status: clean
---

# Phase 87: Code Review Report

## Summary

The original SEC-003 review covered 33 files. All three warnings are closed. See the [fix report](87-REVIEW-FIX.md).

The incremental review covered the four Python files changed since the previous review (ed6b1e1). Both commands pass the same list to discovery and their shared reporting function. Its `finally` block flushes standard output before the caller handles an error. The original exception propagates. Direct callers retain their existing return values when they omit the list.

The audit test checks the command result, exact output order and opened files. Both commands opened only the empty transcript inside the test folder. The outside link produced no open event.

## Narrative Findings (AI reviewer)

WR-01 covered database sidecars. The shared path check now covers both the original database name and its resolved target before opening either.

WR-02 covered an unhandled configuration error for an escaping collection link. The HTTP guard now returns an empty 503 response before dispatch. The request test checks that response and watches for file opens under the external store.

WR-03 covered recursive folder sync. The walker checked the filename but entered directories with unsafe names. It now checks each directory before descent. The audit test records opens at every depth and confirms that only the valid transcript opens.

No findings remain open.

## Ticket 251 review

The incremental review covered the five Python files in the Drive, prune and routing changes. The prune scan validates links before reading stores or removing entries. The routing test patches the clock at its lookup site. Drive IDs and cache paths retain their checks.

### CR-01: Native Google Docs skip two acceptance cases

**Severity:** Critical, fixed
**File:** `src/mnv/sources.py:553-561`, `tests/test_path_checks.py:235-242`
**Issue:** The audit uses only `text/plain`. A native Google Doc titled `...` or `../../outside.txt` reaches the leading-dot branch and returns `skipped` before export. The new plain-text branch also admits `.draft`, which the existing hidden-name filter excluded. See SRC-002 and `tests/test_gdrive.py:429-445`.
**Resolution:** The hidden-name check now distinguishes dot-only titles and relative display titles from hidden files. The audit checks both MIME types for the two affected titles and verifies that plain-text .draft stays skipped.

The second review confirmed that the new cases use the existing file ID and cache checks. The audit passed. No findings remain open.
