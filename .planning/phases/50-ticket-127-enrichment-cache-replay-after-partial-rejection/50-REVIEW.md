---
phase: 50-ticket-127-enrichment-cache-replay-after-partial-rejection
reviewed: 2026-12-25T11:57:51Z
depth: standard
files_reviewed: 3
files_reviewed_list:
  - src/mnv/enrich.py
  - src/mnv/enrich_items.py
  - tests/test_enrich_cache.py
findings:
  critical: 1
  warning: 0
  info: 0
  total: 1
  necessity: 0
status: issues_found
---

# Phase 50 Code Review Report

## Summary

Reviewed the revision-restore tests in `24605f3` and cache storage changes in `c36c1f0` against ENR-005 (cache and limits). One replay defect remains. Scope resolution reported `no-task-commit-rows`. The phase range and summary supplied the three source paths. The three earlier findings remain resolved.

## Narrative Findings (AI reviewer)

### CR-04 — Restoring a revision first served from the fallback can replace its commitment

**Classification:** BLOCKER

**File:** `src/mnv/enrich.py:466-472`

**Issue:** A fallback hit skips the write at line 466. A later provider call can overwrite that fallback at line 472. The earlier revision then has no exact entry. The following sequence follows the lookup order at lines 282–295 and needs no cache pruning.

1. The original shared reply contains a commitment by “Tomas Berg: Release: Chair”.
2. Move “Chair:” into the utterance text. A fresh partial reply retains a commitment by “Tomas Berg: Release”. Enrichment saves this revision and updates the meeting fallback.
3. Move a different speaker’s suffix into their text. The rendered prompt stays identical. Enrichment publishes the same commitment from the fallback and skips saving this revision.
4. Move “Release:” into the text too. Both cached speakers now fail validation. A fresh partial reply retains a decision and replaces the fallback.
5. Restore the third revision. Its exact key is empty and the shared speaker fails validation. The fallback decision passes validation and replaces the previously published commitment under a zero-call budget.

**Fix:** When a segment uses the meeting fallback, save its validated note under the current transcript key during execution. Keep previews read-only. Add a recorded-provider regression that restores the third revision and compares all published item rows.

### Resolved CR-03 — A boundary edit lost the second meeting’s cached decision

**File:** `src/mnv/enrich.py:456-460`

**Red:** At `400329a` (language collision fix), moving “Chair:” from B’s final speaker label into its text preserved the rendered prompt. After rebuild, preview rose from zero to two calls and 256 input tokens.

**Green:** At `4b11a51` (meeting-specific replay across boundary edits), pruning retained B’s entry. Preview reported zero calls and tokens. Replay restored B’s original decision under a zero-call budget. Both complete item rows matched the initial publication.

### Resolved CR-02 — A second meeting’s language could evict the first meeting’s valid reply

**File:** `src/mnv/enrich.py:265-274`

**Red:** At `d87c2b1` (item evidence fix), two meetings shared “OK.” but their other segments established English and Ukrainian. Writing the Ukrainian reply displaced the English entry. The unchanged English meeting then missed its cache.

**Green:** At `400329a` (language collision fix), the English/Ukrainian CLI regression preserved both sets of notes. Preview reported zero calls and tokens. Replay left the six initial provider calls unchanged.

### Resolved CR-01 — Replay replaced a meeting’s commitment with another meeting’s decision

**File:** `src/mnv/enrich.py:445-448`

**Red:** At `7e00484` (filtered reply backup), the offline CLI first stored “Check release” in A and “Proceed” in B. An unchanged second run stored “Proceed” in both meetings and made zero provider calls.

**Green:** At `d87c2b1` (preserve shared replies on item evidence mismatches), both collision cases preserved every item row under a zero-call budget. The two corrupt-entry replacement cases also passed.
