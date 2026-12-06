---
phase: 17
fixed_at: 2026-12-06T05:18:29Z
review_path: .planning/phases/17-meeting-page-meetings-id-ticket-23-web-002/17-REVIEW.md
iteration: 1
findings_in_scope: 2
fixed: 2
skipped: 0
status: all_fixed
---

# Phase 17 Code Review Fix Report

## Fixed Issues

### WR-01: Long tokens overflow the transcript column

**Files modified:** `src/mnv/web.py`, `tests/test_web_meeting.py`  
**Commit:** `64b6af5`

The page enables `overflow-wrap: anywhere` for long unbroken text. The long-meeting test checks the wrapping rule and the full transcript.

### WR-02: Browser whitespace collapsing changes plain-text utterances

**Files modified:** `src/mnv/web.py`, `tests/test_web_meeting.py`  
**Commit:** `1cbd15d`

The heading, speaker, and utterance text use `white-space: pre-wrap` to preserve internal spacing. A route test checks the rule and transcript fields containing repeated spaces and a tab.

## Verification

Both targeted regression tests failed before their corresponding CSS changes. Python syntax and `git diff --check` passed for both fixes. In the ticket worktree, `uv run --locked pytest -q tests/test_web_meeting.py tests/test_api_meeting.py` passed all 41 tests.
