---
phase: 39-collections-routing-and-duplicates
fixed_at: 2026-12-14T14:20:00Z
review_path: .planning/phases/39-collections-routing-and-duplicates/39-REVIEW.md
iteration: 4
findings_in_scope: 0
fixed: 1
skipped: 2
status: all_fixed
---

# Phase 39: Code Review Fix Report (iteration 4)

**Source review:** .planning/phases/39-collections-routing-and-duplicates/39-REVIEW.md (iteration 4, incremental review of commit `b1a45d6`)

**Summary:**
- The review is `clean`: 0 Critical, 0 Warning, 14 Info. The default fix scope (Critical + Warning) is empty.
- IN-13 was fixed anyway. COL-001 and COL-003 say the dry run "writes nothing" and changes nothing, and `b1a45d6` left new files in `.mnv/`.
- IN-14 and IN-15 are declined, with reasons below.
- IN-02 to IN-12 are carried over from iteration 3, where they were already out of scope. IN-01 is fixed by `b1a45d6`.

## Fixed Issues

### IN-13: The snapshot leaves `manifest.sqlite-shm` and `manifest.sqlite-wal` in the data folder

**Files modified:** `src/mnv/manifest.py`, `tests/test_cli_route_review.py`
**Applied fix:** `manifest_snapshot` opens the source with `mode=rw` instead of `mode=ro`. A read-write connection removes the `-wal` and `-shm` files when it closes as the last connection. The backup writes nothing. The docstring now says this. The test `test_dry_run_and_review_list_leave_a_version_1_manifest_unchanged` now compares the full folder listing, `-wal` and `-shm` included. The test fails with `mode=ro` and passes with `mode=rw`.

## Skipped Issues

### IN-14: A read-only data folder fails the dry run and the listing

**Reason:** Not a regression. The code before `b1a45d6` failed in the same way, and `mode=rw` does not change it. SQLite needs a writable folder for the WAL index. A clearer error message is a separate improvement, outside this ticket.

### IN-15: Each dry run and review listing writes a copy of the manifest to the system temp folder

**Reason:** The copy lives in a 0700 temporary folder, outside the project. It is removed on a normal exit and on an exception. Only a SIGKILL or a power loss leaves it. An in-memory copy needs a refactor of `open_manifest`, which is larger than this Info item justifies. It can be a new ticket.

---

_Fixed: 2026-12-14_
_Iteration: 4_
