---
phase: 07-read-vtt-transcripts-ticket-3-ing-002
fixed_at: 2026-12-05T21:23:52Z
review_path: .planning/phases/07-read-vtt-transcripts-ticket-3-ing-002/07-REVIEW.md
iteration: 2
findings_in_scope: 2
fixed: 2
skipped: 0
status: all_fixed
---

# Phase 07 Code Review Fix Report

## Fixed Issues

### WR-01: Unicode separators can end a cue early

**Commit** `96bf738`

The parser splits on CRLF, LF, and CR. Unicode separators inside a cue
no longer truncate the cue. The regression test covers both consecutive
Unicode separators and a Unicode separator on its own payload line.

### WR-02: Metadata prefix matching skips valid cue identifiers

**Commit** `96bf738`

The parser accepts cue identifiers beginning with `STYLE ` or `REGION\t`.
The existing metadata tests still cover bare headers and inline `NOTE`
comments.

## Checks

Both new regression tests failed before the fix. After the fix,
`uv sync --locked`, `uv run --locked ruff check .`, `uv run --locked pytest`
(76 tests), and `git diff --check` passed.
