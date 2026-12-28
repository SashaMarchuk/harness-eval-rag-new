---
phase: 85-ticket-174-reader-input-limits
reviewed: 2026-12-28T09:13:53Z
depth: standard
files_reviewed: 5
files_reviewed_list:
  - README.md
  - src/mnv/index.py
  - src/mnv/ingest.py
  - tests/test_cli_index.py
  - tests/test_reader_limits.py
findings:
  critical: 0
  warning: 0
  info: 0
  total: 0
  necessity: 0
status: clean
---

# Phase 85 Code Review

**Reviewed:** 2026-12-28T09:13:53Z
**Depth:** standard
**Files Reviewed:** 5
**Status:** clean

## Summary

The review covered the reader correction in plan 04 for ticket 249. I checked both entry points against SEC-001 (reader input limits) and traced the cached routing path. The index scope issue is resolved. No findings remain open.

## Narrative Findings (AI reviewer)

**Resolved blocker — index suffixes.** The last execution expanded the index discovery rule. The lead's verdict was explicit.

> Do not add `.json` to the suffixes of `index`. For `index` the existing test with the same content in a `.txt` file is enough.

I checked the restored suffix set in `src/mnv/index.py:31`, the empty-folder diagnostic in `tests/test_cli_index.py:205` and the fixture in `tests/test_reader_limits.py:384`. The index code and its diagnostic test match the pre-correction versions.

The shared helper distinguishes an empty segment list from a failed match. Both callers check size before decoding. The JSON reader checks depth and passes decoded segment strings to the existing line checker. The fallback checks the original decoded text.

The regression checks the last indexed segment, the sync manifest and the exact text returned for routing. The index fixture uses a supported suffix with the same bytes as the JSON fixture. The README matches the implementation.

---

_Reviewed: 2026-12-28T09:13:53Z_
_Reviewer: the agent (gsd-code-reviewer)_
_Depth: standard_
