---
phase: 51-ticket-105-duplicate-links-after-google-doc-title-changes-to
reviewed: 2026-12-25T12:03:50Z
depth: standard
files_reviewed: 6
files_reviewed_list:
  - src/mnv/manifest.py
  - src/mnv/sources.py
  - src/mnv/routing.py
  - src/mnv/build.py
  - src/mnv/store.py
  - tests/test_gdrive.py
findings:
  critical: 1
  warning: 0
  info: 0
  total: 1
  necessity: 0
status: issues_found
---

# Phase 51 code review · Google Doc title changes

## Summary

Newly inserted Docs now preserve their reader date across publication, replacement and retry. The same-day creation-time defect still affects an existing store after upgrade.

## Narrative Findings (AI reviewer)

### CR-02 (BLOCKER) — The first sync after upgrade can link a previously undated Doc

**File:** `src/mnv/build.py:575-583`, `src/mnv/sources.py:221`, `tests/test_gdrive.py:877`

**Issue:** An older DuckDB store has no saved reader date. On the first unchanged sync, SQLite replaces the previous creation time with the latest listing's value. The retained build then consults that value. In an offline probe, both meetings started unlinked. The probe removed the optional SQLite table and the DuckDB date keys to represent a pre-upgrade installation. Renaming the Doc and supplying a creation timestamp matching the display day caused the next successful build to link its peer. The checked-in legacy retitle fixture removes only the SQLite table, so its newly written DuckDB key masks this path.

**Fix:** Preserve the previous creation-time evidence, including an explicitly absent value, before the first upgraded sync replaces it. Use that evidence with the retained legacy revision. Test the upgrade with both older layouts and a same-day creation timestamp first appearing on the rename.
