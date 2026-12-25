---
phase: 51-ticket-105-duplicate-links-after-google-doc-title-changes-to
reviewed: 2026-12-25T12:00:20Z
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

All 11 checked-in rename and upgrade regressions passed, including the retry after publication. A separate offline probe found a false duplicate link when a later listing supplied a creation timestamp matching the stored display day.

## Narrative Findings (AI reviewer)

### CR-02 (BLOCKER) — Later creation metadata can change a retained meeting's date

**File:** `src/mnv/build.py:569-579`, `tests/test_gdrive.py:855`

**Issue:** The build compares the stored display date with the current Drive creation date. Matching days cannot establish which date the reader had when it wrote the meeting. The offline probe changed only the later creation timestamp in the existing retitle test to November 3, the meeting ID's date. The retained Doc gained a detection date of November 3 and its peer linked to it. Before the rename, the detection date was null and the peer was unlinked.

**Fix:** Preserve the nullable reader date at insertion and read it for retained meetings. Distinguish a recorded null from missing evidence in older stores. Extend the creation-time regression with a later timestamp on the display day.
