---
phase: 52-ticket-137-short-segment-phrase-validation-and-replay
reviewed: 2026-12-25T13:09:30Z
depth: standard
files_reviewed: 3
files_reviewed_list:
  - src/mnv/enrich.py
  - tests/test_enrich_publication.py
  - tests/test_enrich_cache.py
findings:
  critical: 1
  warning: 0
  info: 0
  total: 1
  necessity: 0
status: issues_found
---

# Phase 52 Code Review

## Summary

I reviewed the integration diff and the changes since the phase plan. The live and cached checks share the same language decision. One cache collision can discard a valid reply.

## Narrative Findings (AI reviewer)

## Critical Issues

### CR-01: A standalone meeting can overwrite another meeting’s valid reply

**Classification:** BLOCKER

**File:** `src/mnv/enrich.py:394-398`

**Issue:** The new condition checks only the meeting reading the cache. Consider a multi-segment meeting with an English first segment and enough Ukrainian speech later to make Ukrainian the meeting language. Its valid Ukrainian reply with no items goes to the shared prompt key at line 578. A standalone English meeting with the same first prompt rejects that reply. With no item drops, line 397 leaves `preserve_shared` false. The English replacement overwrites the only copy at line 578. A later run for the unchanged Ukrainian meeting now needs another provider call. The previous condition preserved the shared reply in this case.

**Fix:** Preserve the shared entry when another meeting can use it. Use the existing filtered and collision keys for the replacement in that case. Test the multi-segment writer followed by a standalone reader, then replay both under a zero-call budget. The existing shared-prompt test at `tests/test_enrich_cache.py:679` covers two multi-segment meetings.

---

_Reviewed by gsd-code-reviewer at standard depth._
