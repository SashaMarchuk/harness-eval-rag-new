---
phase: 51-ticket-105-duplicate-links-after-google-doc-title-changes-to
fixed_at: 2026-12-25T12:02:59Z
review_path: .planning/phases/51-ticket-105-duplicate-links-after-google-doc-title-changes-to/51-REVIEW.md
iteration: 3
findings_in_scope: 1
fixed: 1
skipped: 0
status: all_fixed
---

# Phase 51 code review fixes

The automated review ran three fix iterations. The final review found a remaining upgrade case. No findings were skipped.

## Final disposition

Commit `d21cab3` fixed the remaining creation-time issue in older stores. The new fixture removed both forms of saved provenance. Before the fix, the first upgraded sync falsely linked the undated Doc. Both timestamp changes now preserve the original links. The independent review closed the finding.

All 15 rename and upgrade cases passed. The focused suite passed 405 tests. The full offline suite passed 2,242 tests with five model tests deselected. Ruff and the whitespace check passed.

## Fixed Issues

### CR-02 — Later creation metadata can change a retained meeting's date

**Status** — Fixed and checked by the follow-up review.

Commit `d3bfa7b` changed `src/mnv/build.py`, `src/mnv/routing.py`, `src/mnv/store.py` and `tests/test_gdrive.py`. The staged store records the reader date for known Doc exports when the display date matches the meeting ID. An empty value records a missing date. Older rows use the existing reconstruction. Deletion and replacement clear the prior entry.

Both new cases failed before the fix. Adding a same-day timestamp linked an undated Doc. Removing the timestamp broke an existing link. Both cases now preserve the original links. The tests also cover replacement and deletion.

All 69 Drive and store tests passed offline in the assigned ticket worktree. Ruff, Python parsing and the staged diff check passed. The staged changes contained no credentials.

## Previous iteration — 2026-12-25T11:59:34Z

### CR-01 — Retrying an interrupted build can create a false duplicate link

**Status** — Fixed and checked by the follow-up review.

Commit `0d2a6aa` moved digest cleanup before publishing the collection in `src/mnv/build.py`. Only inserts that reuse the legacy digest clear it. The update checks the digest and both file identity columns. An insert replaces a different digest or starts with no stored row.

The new offline test in `tests/test_gdrive.py` interrupts the build after publication. Before the fix, retrying inferred a date from the title. After the fix, the Doc stayed undated and the peer stayed unlinked. All 42 Drive tests passed in the assigned ticket worktree. Ruff, Python parsing and staged diff checks passed. The staged changes contained no credentials.

## Previous iteration — 2026-12-25T11:57:14Z

### CR-01 — Reused content bytes can create a false duplicate link

**Status** — Fixed and checked by the follow-up review.

Commit `5c6b2db` changed `src/mnv/build.py` and `tests/test_gdrive.py`. After a successful collection write, the manifest transaction clears the legacy digest for each inserted meeting. It looks up the source and file ID by meeting ID.

Both new offline cases reproduced the false date on the second build. After the fix, both builds kept the Doc undated and the peer unlinked. The cases cover an upgrade before the first build and a restored revision after an edit.

All 41 Drive tests passed in the assigned ticket worktree. Ruff, Python parsing and the staged diff check passed. The staged changes contained no credentials.

## Previous review — 2026-12-25T11:17:30.398Z

### CR-01: A newly available creation time can validate an unrelated display date

**Status** — Fixed and confirmed by the second code review.

Commit `a844ed9` changed `src/mnv/build.py` and `tests/test_gdrive.py`.

For known Doc exports, the build now checks the reader's day against the ambiguous stored day. Legacy rows retain their existing handling. The fix uses the existing schema.

## Verification

Checks ran in the assigned ticket worktree. Before the fix, the new rename case linked the peer and five cases passed. After the fix, all six targeted cases passed. The test checked the stored links after rebuilding. Python parsing, Ruff and the staged diff check passed.
