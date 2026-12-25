---
phase: 51-ticket-105-duplicate-links-after-google-doc-title-changes-to
reviewed: 2026-12-25T11:15:33Z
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

An offline sync and build reproduced a false duplicate link when the second Drive listing supplied a previously absent creation time. Both commands exited successfully. The affected specifications are SRC-008 (reader dates) and COL-004 (duplicate recordings).

## Narrative Findings (AI reviewer)

### Critical issues

#### CR-01: A newly available creation time can validate an unrelated display date

**Classification:** BLOCKER

**File:** `src/mnv/build.py:551-563`

**Issue:** The first build stored November 3 as the display date for an undated Google Doc named `2026-11-03 agenda`. The Doc and its November 3 near-match were separate. On the next sync, the title gained `.txt` and the listing supplied `2026-11-30T09:00:00Z`. The bytes were unchanged. The retained-date check found November 30 but kept November 3 because it only tests whether a date exists. The build then linked the peer to the Doc. Neither the original read nor the new creation time supports November 3 as the detection date.

**Fix:** Preserve the nullable reader date when writing the meeting and reuse it for retained content. For legacy reconstruction, accept an ambiguous display date only if the reader evidence yields that same day. Extend the rename regression with a second listing that supplies a different creation date. Verify the peer stays unlinked after a real store write.
