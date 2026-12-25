---
phase: 51-ticket-105-duplicate-links-after-google-doc-title-changes-to
reviewed: 2026-12-25T11:57:57Z
depth: standard
files_reviewed: 5
files_reviewed_list:
  - src/mnv/manifest.py
  - src/mnv/sources.py
  - src/mnv/routing.py
  - src/mnv/build.py
  - tests/test_gdrive.py
findings:
  critical: 1
  warning: 0
  info: 0
  total: 1
  necessity: 0
status: issues_found
---

# Phase 51 code review · Google Doc title changes

## Summary

Both new offline tests pass for successful builds. One retry path still creates a false duplicate link after an upgrade.

## Narrative Findings (AI reviewer)

### CR-01 (BLOCKER) — Retrying an interrupted build can create a false duplicate link

**File:** `src/mnv/build.py:642`, `src/mnv/build.py:780`, `src/mnv/build.py:547`

**Issue:** The build publishes the new DuckDB file before clearing the legacy digest in SQLite. A crash or failed manifest write between these operations leaves the newly written meeting marked as legacy. On retry the bytes match, so the build skips insertion, uses the dated Doc title and links its peer. An offline test forced the SQLite update to fail once. The published store initially contained two unlinked meetings. The retry succeeded and linked the peer with identical input.

**Fix:** Store the nullable detection date alongside each meeting in the same DuckDB write. Distinguish a recorded null from an older meeting missing that evidence. Add a retry test that interrupts the build after store publication and verifies that its links stay unchanged.
