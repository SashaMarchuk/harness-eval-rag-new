---
phase: 85
fixed_at: 2026-12-28T03:18:59Z
review_path: .planning/phases/85-ticket-174-reader-input-limits/85-REVIEW.md
iteration: 1
findings_in_scope: 1
fixed: 1
skipped: 0
status: all_fixed
---

# Phase 85 code review fix

## CR-02 — Exact-size DOCX member with a separate end marker

Commit `09cdd9b` updated `src/mnv/docx_text.py` and `tests/test_reader_limits.py`. The decoder receives the remaining compressed input before its last output buffer fills. The output cap still uses the remaining byte budget.

I checked the fix in the ticket worktree. All three focused cases passed, including the forged-size archive and the new empty-block regression.

`uv run --offline --no-sync pytest -q tests/test_reader_limits.py -k "archive_boundary or empty_deflate"`
