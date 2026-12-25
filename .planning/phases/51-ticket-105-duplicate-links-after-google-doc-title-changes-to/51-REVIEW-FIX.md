---
phase: 51-ticket-105-duplicate-links-after-google-doc-title-changes-to
fixed_at: 2026-12-25T11:17:30.398Z
review_path: .planning/phases/51-ticket-105-duplicate-links-after-google-doc-title-changes-to/51-REVIEW.md
iteration: 1
findings_in_scope: 1
fixed: 1
skipped: 0
status: all_fixed
---

# Phase 51 code review fixes

Iteration 1 fixed the sole finding. No findings were skipped.

## Fixed Issues

### CR-01: A newly available creation time can validate an unrelated display date

**Status** — Fixed and confirmed by the second code review.

Commit `a844ed9` changed `src/mnv/build.py` and `tests/test_gdrive.py`.

For known Doc exports, the build now checks the reader's day against the ambiguous stored day. Legacy rows retain their existing handling. The fix uses the existing schema.

## Verification

Checks ran in the assigned ticket worktree. Before the fix, the new rename case linked the peer and five cases passed. After the fix, all six targeted cases passed. The test checked the stored links after rebuilding. Python parsing, Ruff and the staged diff check passed.
