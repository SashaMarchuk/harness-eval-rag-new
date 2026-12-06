---
phase: 16-pr-screenshots-template-ci-media-check-agent-rule-ticket-25
depth: standard
files_reviewed: 6
files_reviewed_list:
  - .github/pull_request_template.md
  - .github/scripts/check_pr_media.py
  - .github/workflows/pr-media.yml
  - CLAUDE.md
  - tests/test_pr_media_check.py
  - tests/test_pr_media_workflow.py
findings:
  critical: 0
  warning: 3
  info: 0
  total: 3
  necessity: 0
status: issues_found
---

# Phase 16 Code Review Report

## Warning

### WR-01 Media recognition accepts incomplete markup and misses delimited links

In `.github/scripts/check_pr_media.py`, the Markdown matcher accepts an opening
image or link without a closing delimiter. The HTML matcher treats similarly
named attributes and empty sources as media. A valid bare media URL followed by
sentence punctuation can fail the extension check. Recognize complete media
forms and preserve linked images with spaces in angle-delimited destinations.

### WR-02 A fence marker inside a comment can hide a real screenshot

In `.github/scripts/check_pr_media.py`, fence removal runs before comment removal.
An unmatched fence marker inside a comment consumes the rest of the description,
including media that appears after the comment. Match ignored regions in source
order and preserve boundaries between adjacent fragments.

### WR-03 Recursive UI globs miss paths containing a line break

In `.github/scripts/check_pr_media.py`, git reads paths as NUL-delimited records,
but the recursive glob expressions use a dot that excludes line breaks. Apply
the glob to the full filename, including line breaks.
