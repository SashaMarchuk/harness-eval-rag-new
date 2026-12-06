---
phase: 15-results-open-the-meeting-at-the-cited-time-ticket-24-web-003
reviewed: 2026-12-06T06:17:43Z
depth: standard
files_reviewed: 4
files_reviewed_list:
  - src/mnv/api.py
  - src/mnv/web.py
  - tests/test_web.py
  - tests/test_web_meeting.py
findings:
  critical: 0
  warning: 3
  info: 0
  total: 3
  necessity: 0
status: issues_found
---

# Phase 15 Code Review

## Summary

Reviewed the search result markup, meeting route, fragment generation, transcript anchors and tests. The regular result path uses consistent fragment IDs and escapes the URL and display text. The findings cover test coverage and two edge cases in the URL contract.

## Narrative Findings (AI reviewer)

### WR-01 Result-link test can count a link outside the result

**File** `tests/test_web.py:45`

The parser assigns every anchor to the most recently started result, even after that result closes. A link following the final result can satisfy the ownership assertions while leaving that result without a link.

**Fix** Track the open result and record links outside any result with no owner.

### WR-02 Dot-only meeting IDs normalize to other paths

**File** `src/mnv/web.py:54`

Indexing accepts filenames such as `..txt` and `...txt`. Their stems are reserved URL path segments. Browsers normalize the generated links to `/meetings/` and `/`, respectively. The existing single-segment meeting URL cannot represent these IDs in browsers.

**Disposition** Declined. Supporting these filenames in browser navigation requires an additional meeting URL or an ID encoding contract beyond the existing `/meetings/<id>` route selected for this ticket.

### WR-03 Separate chunks can cite the same displayed second

**File** `src/mnv/web.py:66`

A long WebVTT transcript can start multiple chunks within the same whole second. Both links select the first utterance of that second.

**Disposition** Declined. Phase 15 decisions D-03 and D-05 select whole-second links and the first utterance in transcript order. The phase context explicitly defers resolving cross-chunk collisions, which requires carrying the exact utterance identity.
