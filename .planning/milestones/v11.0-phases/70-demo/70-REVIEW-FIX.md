---
phase: 70-demo
fixed_at: 2026-12-27T03:20:01.200Z
review_path: .planning/phases/70-demo/70-REVIEW.md
iteration: 1
findings_in_scope: 1
fixed: 1
skipped: 0
status: all_fixed
---

# Phase 70 code review fixes

## Fixed Issues

### CR-01: A partial option enables downloads

**Commit:** `d6e1296` (reject abbreviated demo download flags)

**Files modified:** `src/mnv/cli.py`, `tests/test_cli_errors.py`

**Applied fix:** Disabled option abbreviation on the demo parser. The new error case checks that `--d` returns a usage error before the demo runs.

## Verification

The Python syntax checks, Ruff and `git diff --check` passed in the ticket worktree. All eight tests passed with `uv run --offline pytest -q tests/test_cli_errors.py tests/test_demo.py`.
