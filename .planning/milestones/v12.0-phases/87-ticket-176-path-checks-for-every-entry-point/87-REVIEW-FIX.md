---
phase: 87-ticket-176-path-checks-for-every-entry-point
fixed_at: 2026-12-28T04:48:55Z
review_path: .planning/phases/87-ticket-176-path-checks-for-every-entry-point/87-REVIEW.md
iteration: 1
findings_in_scope: 3
fixed: 3
skipped: 0
status: all_fixed
---

# Phase 87: Code Review Fix Report

## Fixed Issues

### WR-01: Database links can hide an external sidecar

Commit 1d00208 checks the sidecar paths for both the original name and the resolved file. The manifest, catalog and store share the check in `src/mnv/path_checks.py`. The regression cases in `tests/test_path_checks.py` cover all three callers.

### WR-02: An escaping collection link raises an unhandled HTTP error

Commit 754b2f8 handles the configuration error in the HTTP guard. The authenticated request in `tests/test_path_requests.py` reproduced the exception before the fix. The guard now returns an empty 503 response. The audit hook recorded no opens under the external store.

### WR-03: Folder sync opens transcripts under unsafe directory names

The sync audit test recorded three nested transcript opens under drive, UNC and encoded names. Commit 6bc6f51 applies the existing name check before recursion. The walker reports each rejected directory as skipped. The audit test now passes.

## Verification

The re-review confirmed that the checks run before the database opens. All 19 path tests, Ruff and strict OpenSpec validation passed. No findings remain open.

The offline suite passed 3,778 tests with one expected failure and five model tests deselected.
