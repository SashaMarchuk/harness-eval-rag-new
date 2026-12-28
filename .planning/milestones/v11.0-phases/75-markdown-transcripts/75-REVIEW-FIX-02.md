---
phase: 75-markdown-transcripts
fixed_at: 2026-12-27T09:55:32.419Z
review_path: .planning/phases/75-markdown-transcripts/75-REVIEW.md
iteration: 2
findings_in_scope: 5
fixed: 5
skipped: 0
status: all_fixed
---

# Phase 75 Markdown transcript fixes

All five findings in the current review have fixes. Each commit includes a regression in `tests/test_ingest_markdown.py` and changes `src/mnv/markdown.py`. The second and fifth commits also update `src/mnv/ingest.py`.

## Fixed issues

- CR-01 (bracketed speakers), 4d5c804. Disabled Markdown link definitions for transcripts.
- CR-02 (speech after headings), 6790ea8. Used the closing rule of the recognized speaker block to preserve the reply.
- CR-03 (literal separators), 05ae152. Checked for a leading code fence before parsing YAML.
- CR-04 (deep quotes), 8825291. Rejected nesting at the parser limit with a physical line number.
- WR-01 (literal labels), 65342ce. Preserved literal preamble text as paragraphs and appended later code to the current speaker.

All five have status `fixed: requires human verification`.

## Verification

The isolated worktree used the main checkout's Python environment. Python compilation and Ruff passed. The Markdown, format and header tests passed together (143 tests).
