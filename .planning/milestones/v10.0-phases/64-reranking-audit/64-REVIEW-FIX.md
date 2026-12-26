---
phase: 64-reranking-audit
fixed_at: 2026-12-26T13:09:03.737Z
review_path: .planning/phases/64-reranking-audit/64-REVIEW.md
iteration: 1
findings_in_scope: 2
fixed: 2
skipped: 0
status: all_fixed
---

# Phase 64 reranking audit fixes

## Fixed issues

- WR-01 (multilingual prompt corruption) — Commit 4ce3169 decodes the provider's UTF-8 bytes directly. The command round trip failed before the fix and passed afterward with Ukrainian text and Latin-1 standard input.
- WR-02 (local configuration affecting replay) — Commit 89b7d6f documents the clean configuration needed for the saved measurements and explains how a similarity threshold changes the reference path.
