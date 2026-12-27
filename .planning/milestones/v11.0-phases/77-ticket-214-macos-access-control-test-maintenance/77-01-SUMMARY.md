---
phase: 77-ticket-214-macos-access-control-test-maintenance
plan: "01"
subsystem: testing
tags: [darwin, acl, enrichment]
requires: []
provides: [Native access comparison in the enrichment test]
affects: []
tech-stack:
  added: []
  patterns: [Darwin file descriptor snapshots]
key-files:
  created: [.planning/phases/77-ticket-214-macos-access-control-test-maintenance/77-01-SUMMARY.md]
  modified: [tests/test_enrich_publication.py]
key-decisions:
  - Compare ordered native bytes and resolve the original account independently.
requirements-completed: []
completed: 2026-12-27
---

# Phase 77, plan 01 — macOS access preservation

Ticket 184 (milestone setup) recorded the 01:06 UTC failure in its execution brief, line 244. Its result, line 9, recorded a later pass. The two calls to `ls -le` could display the same stored UUID as `user:nobody` or as a UUID. The exact cause of the lookup variation remains unknown.

The test now resolves the account with `mbr_uid_to_uuid` and checks the qualifier, deny tag and read permission on one entry. It compares the entire ordered list from `acl_copy_ext` on two fresh file descriptors. The original enrichment and notes checks remain. The first-build inheritance test stays intact. See COL-006 (Collection stores) for publication context.

## Execution evidence

- The focused test passed on Darwin. With only the access copy call disabled, enrichment succeeded and the ordered comparison failed with an empty list. Pytest exited 1. The driver restored the original bytes in `finally` and verified equality. The product diff was empty.
- The restored test passed 50 consecutive runs. The execution result records each run.
- The offline suite reported 2770 passed, 5 deselected, 1 xfailed in 520.47s.
- Ruff passed. Strict OpenSpec validation passed all 25 items.
- All eight phases remained in the state JSON. The seven parallel phases retain their original status.

## Deviations

None. The temporary fault stayed local to the test run.
