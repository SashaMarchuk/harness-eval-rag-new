---
phase: 75-markdown-transcripts
fixed_at: 2026-12-27T09:57:19.060Z
review_path: .planning/phases/75-markdown-transcripts/75-REVIEW.md
iteration: 3
findings_in_scope: 1
fixed: 1
skipped: 0
status: all_fixed
---

# Phase 75 Markdown transcript fixes

## CR-01 (fence after speech)

Commit 85e7441 updates `src/mnv/markdown.py` and `tests/test_ingest_markdown.py`. The reader now checks CommonMark block maps before treating a separator as the end of YAML. Explicit title or date keys before the fence still trigger metadata validation.

Status `fixed: requires human verification`.

## Verification

Both fence styles failed before the fix. Afterward, Ana retained the literal title and separator, and Ben started on line 8. Invalid metadata still raised an error.

The isolated worktree used the main checkout's Python environment. Python compilation, Ruff and all 146 Markdown, format and header tests passed.
