---
phase: 51-ticket-105-duplicate-links-after-google-doc-title-changes-to
reviewed: 2026-12-25T11:55:45Z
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

After a manifest upgrade, two consecutive builds can disagree about duplicate links. The second build can link an undated Google Doc to a dated peer, even when the files and configuration stay identical.

## Narrative Findings (AI reviewer)

### CR-01 (BLOCKER) — Reused content bytes can create a false duplicate link

**File:** `src/mnv/build.py:547-557`, `src/mnv/sources.py:267-271`

**Issue:** The first sync after upgrade records the previous manifest digest. Matching bytes cannot identify which reader wrote a particular collection row. An offline probe synced an old manifest before its first build. The first build read the Doc without a filename and left its peer unlinked. The next build matched the digest, used the dated `.txt` title and linked the peer. Restoring an older revision after building an intervening edit reaches the same branch. Both builds succeed, so the user sees no error.

**Fix:** Persist the nullable detection date when inserting or replacing each collection meeting. Distinguish a recorded null from a legacy meeting with no recorded date. Use the existing reconstruction only for those legacy rows. Cover both upgrade-before-first-build and restoring prior bytes, asserting stable links across consecutive builds.
