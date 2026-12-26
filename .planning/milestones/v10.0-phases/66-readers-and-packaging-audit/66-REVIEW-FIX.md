---
phase: 66
fixed_at: 2026-12-26T13:11:20Z
review_path: .planning/phases/66-readers-and-packaging-audit/66-REVIEW.md
iteration: 1
findings_in_scope: 2
fixed: 2
skipped: 0
status: all_fixed
---

# Phase 66 review fixes

## WR-01 (source revision)

Commit bd3db23 updates `bench/packaging.py` and `bench/test_packaging.py`.
New runs record the checkout revision and flag changes to installation inputs.
The script reports an unavailable revision when Git metadata or Git is missing.
The regression test failed before the fix and passed after it.

## WR-02 (reader timing)

Commit 6c35509 updates `bench/readers_report.py` and `docs/audit/readers.md`.
The report explains when each reader loads its parser. The recorded times remain intact.

## Verification

The ticket checkout passed all 23 focused tests with
`uv run --offline pytest bench/test_readers.py bench/test_packaging.py -q`.
Python syntax checks and Ruff passed for the changed Python files.
