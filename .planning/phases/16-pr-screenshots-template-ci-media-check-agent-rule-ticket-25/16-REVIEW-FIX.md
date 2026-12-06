---
phase: 16-pr-screenshots-template-ci-media-check-agent-rule-ticket-25
fixed_at: 2026-12-06T04:51:54Z
review_path: .planning/phases/16-pr-screenshots-template-ci-media-check-agent-rule-ticket-25/16-REVIEW.md
iteration: 1
findings_in_scope: 3
fixed: 3
skipped: 0
status: all_fixed
---

# Phase 16 Code Review Fix Report

## Fixed findings

- WR-01. Require complete Markdown links and HTML media tags. Check actual HTML
  source attributes, accept angle-delimited link destinations with spaces, and
  handle sentence punctuation after bare media URLs.
- WR-02. Scan comments and code in source order and substitute whitespace to
  prevent joining unrelated fragments.
- WR-03. Include line breaks when matching recursive UI path globs.

Commit 6ff6a0e contains the fixes and 19 regression cases. The first 16
regression cases exposed 15 failures on the original implementation. The final
suite passed all 260 tests. The locked dependency sync, Ruff, actionlint and
Git diff checks passed.
