---
phase: 73-short-help
fixed_at: 2026-12-27T03:09:52.674Z
review_path: .planning/phases/73-short-help/73-REVIEW.md
iteration: 2
findings_in_scope: 2
fixed: 2
skipped: 0
status: all_fixed
---

# Phase 73 short help review fixes

## WR-01 (wrapped usage text)

Fixed in `e9aa80f` (short help test). The assertion in `tests/test_cli_help.py` now normalizes whitespace across the full usage paragraph before comparing it with the expected text.

## Verification

The Python syntax check passed in the isolated worktree. All six tests passed there with `env COLUMNS=30 uv run --offline pytest -q tests/test_cli_help.py`.

## WR-02 (wrapped hidden command usage)

Fixed in `6ba2b62` (hidden command help test). Both help tests now use the same whitespace normalization in `tests/test_cli_help.py`. The hidden command check still verifies the command name and usage prefix.

The Python syntax check and `git diff --check` passed in the isolated worktree. All six tests passed there with `env COLUMNS=20 uv run --offline pytest -q tests/test_cli_help.py` and again with `COLUMNS=30`.
