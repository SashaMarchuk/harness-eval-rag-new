---
phase: 87-ticket-176-path-checks-for-every-entry-point
reviewed: 2026-12-28T11:09:15Z
depth: standard
files_reviewed: 5
files_reviewed_list:
  - src/mnv/enrich.py
  - src/mnv/sources.py
  - tests/test_build_lifecycle.py
  - tests/test_enrich_cache.py
  - tests/test_path_checks.py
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

## Ticket 251 final review

The lead clarified the accepted files rule in comment 12. “SRC-002 wins and stays unchanged.”

Comment 12 supersedes comment 2 for the Drive cases in 87-02-PLAN.md. The eight-file count in 87-02-SUMMARY.md describes the initial run. See the final Drive results in [87-VERIFICATION.md](87-VERIFICATION.md).

CR-01 is superseded. The earlier fix treated two leading-dot titles as exceptions. The current audit expects both to be skipped for both file types. CR-02 is fixed. The punctuation exception is gone. The audit checks the exact fetched IDs, including native documents and uploads with a text suffix. It also checks that extensionless uploads stay out of the manifest.

The Drive loop checks the file ID before fetching. The cache writer checks the suffix and resolves the hashed filename under the source cache. The title still reaches routing and the output formatter. The audit checks cache writes, stored titles and routing in a separate process.

The prune scan checks every link before deletion. The internal case moves the only live store below a nested directory. The external case compares the full cache snapshot after the error. The routing test fixes the clock at the point of use and compares complete rows.

No open findings remain.
