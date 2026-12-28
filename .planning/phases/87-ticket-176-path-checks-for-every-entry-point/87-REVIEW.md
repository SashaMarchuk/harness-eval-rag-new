---
phase: 87-ticket-176-path-checks-for-every-entry-point
reviewed: 2026-12-28T10:07:57Z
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
  critical: 1
  warning: 1
  info: 0
  total: 2
  necessity: 0
status: issues_found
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

## Ticket 251 follow-up

The review of the extensionless file fix covered both production modules and all three changed tests. The clock patch targets the imported function in routing. The prune scan finishes before cache deletion.

### CR-02: Punctuation changes which files sync

**Severity:** BLOCKER, declined
**File:** `src/mnv/sources.py:562-570`, `tests/test_path_checks.py:246-265`
**Issue:** With default suffixes, `text/plain` named `notes` is skipped, but `notes: planning` is fetched and indexed. Neither has a suffix under `src/mnv/manifest.py:195-204`. The new punctuation list bypasses SRC-002. The native Doc branch already supports the title cases, but the audit uses plain text for five of them.
**Decision:** The proposed change would drop the plain-text cases in the ticket audit. The explicit correction takes precedence for these titles. The test also checks that ordinary extensionless text is skipped before download. The punctuation exception remains a limitation for other extensionless text.

### WR-04: Unrelated files can stop pruning

**Severity:** WARNING, fixed
**File:** `src/mnv/enrich.py:425-431`
**Issue:** A regular file named `report%2F.txt` in the index now fails `check_name` before the directory test. Previously this file was ignored. It cannot be a collection.
**Resolution:** The scan skips regular files before calling `child`. The symlink check runs first, so every link still reaches validation before the directory check. Both prune cases passed with the added regular file in the internal case.

The follow-up review found no open findings.
