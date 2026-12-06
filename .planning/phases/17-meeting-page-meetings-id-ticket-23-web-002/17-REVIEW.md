---
phase: 17-meeting-page-meetings-id-ticket-23-web-002
reviewed: 2026-12-06T05:17:21Z
depth: standard
files_reviewed: 3
files_reviewed_list:
  - src/mnv/api.py
  - src/mnv/web.py
  - tests/test_web_meeting.py
findings:
  critical: 0
  warning: 2
  info: 0
  total: 2
  necessity: 0
status: issues_found
---

# Phase 17 Code Review

## Summary

Reviewed the shared API lookup, HTML rendering, and route tests. The lookup preserves API-002 behavior. The HTML renderer escapes transcript data and leaves meeting identifiers and internal errors out of error page bodies. All 40 focused route tests passed. Two browser-rendering issues affect supported transcript input even when the HTML source records the correct text.

## Narrative Findings (AI reviewer)

## Warnings

### WR-01 Long tokens overflow the transcript column

**File:** `src/mnv/web.py:10`

**Issue:** The stylesheet constrains the page width without allowing unbroken transcript text to wrap. The existing long-meeting test uses a 600-character token (`tests/test_web_meeting.py:336`). A browser lays that token out past the right edge, requiring horizontal scrolling to read the whole utterance.

**Fix:** Apply `overflow-wrap: anywhere` to the page body so it also handles long titles and speaker names.

### WR-02 Browser whitespace collapsing changes plain-text utterances

**File:** `src/mnv/web.py:40`

**Issue:** The plain-text parser trims speaker and body edges while preserving interior spaces and tabs (`src/mnv/ingest.py:42-47`). The renderer puts those values in spans with default HTML whitespace handling. The browser collapses internal spacing in a speaker name or utterance even though the API and HTML source retain it. The markup parser in the tests compares source text and misses this difference.

**Fix:** Apply `white-space: pre-wrap` to the speaker and text spans and the displayed meeting heading to preserve internal whitespace while allowing wrapping.
