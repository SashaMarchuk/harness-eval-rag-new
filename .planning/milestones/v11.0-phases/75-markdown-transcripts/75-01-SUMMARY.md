---
phase: 75-markdown-transcripts
plan: "01"
requirements-completed: [SRC-002, SRC-010]
completed: 2026-12-27
---

# Phase 75, plan 01 — Markdown transcripts

Commit 2ca5bca adds the Markdown reader, default suffix, tests and README example. The reader uses safe YAML loading and preserves physical line numbers. It reuses the existing readers and metadata fallbacks. Explicit formats take precedence.

## Execution evidence

- SRC-010, Front matter and speakers. Weekly sync, 2026-11-03, Ana saying hello and Ben saying hi. The reader returned two utterances on lines 6 and 7.
- SRC-010, No front matter. Weekly notes.md yielded weekly-notes, no date and two unnamed paragraphs.
- SRC-002, Other files. Fresh `mnv sync` runs marked a.txt new and skipped .DS_Store and notes.pdf. The default run marked notes.md new. The restricted run skipped it.
- Direct `mnv add` and `mnv ingest --embedder hash` returned exit 1, no stdout and one stderr line each for both names. The add diagnostic was `mnv: error: src/.DS_Store: not an accepted file (a name must not start with "." and its suffix must be one of .txt, .vtt, .srt, .json, .docx, .md)`. Ingest printed `mnv: error: not an accepted transcript type: src/notes.pdf`. Each command used the corresponding path for the other case.
- The initial focused run exposed two missing behaviors. The combined reader and CLI checks passed 259 tests. Configuration documentation passed 14 tests. Ruff passed. Strict OpenSpec validation passed 25 items.
- Full offline pytest passed 2700 tests with one expected cross-language failure and five model tests deselected.
