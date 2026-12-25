---
phase: 42-enrichment
status: all_fixed
fixed: 2
skipped: 0
findings_in_scope: 2
review_path: .planning/phases/42-enrichment/42-REVIEW.md
fixed_at: 2026-12-25T10:20:26.431Z
iteration: 2
---

# Phase 42 corrective review

## Ticket 121 segment language checks

The [follow-up review](42-REVIEW.md) closed both findings. See the [offline verification results](42-121-VERIFICATION.md). The isolated worktree passed all 24 focused CLI tests, Python syntax checks and Ruff.

### CR-01 shared month name

**Status:** fixed and verified by offline CLI tests

Commit `54d187d` ranks rare words separately when the meeting dictionaries lack the full title. The live correction and both cache repair tests failed before the fix. Each now stores the corrected note and replays without another call.

Files changed include `src/mnv/enrich.py`, `tests/test_enrich_publication.py` and `tests/test_enrich_cache.py`.

### CR-02 British spelling

**Status:** fixed and verified by offline CLI tests

Commit `37cd852` accepts rare spellings when the large dictionary and detector support the meeting language. The CLI previously rejected Finalisation. It now publishes in two calls and replays without another call.

Files changed include `src/mnv/enrich.py` and `tests/test_enrich_publication.py`.

## Earlier review

| Finding | Disposition | Verification |
| --- | --- | --- |
| W3 | Fixed in `eafd993` | `test_legacy_summary_is_reused_under_zero_budget` reproduced an unexpected embedding call before the fix. After the fix the same legacy store replays without provider calls or changes to the store bytes. |

W1 and W2 were resolved in the earlier review. Re-review found no remaining open findings.

## Re-review of `ea5da37`

W7 is fixed. The focused fallback recovery regression failed before the change and passed afterward. It also reads the published row through the next transaction and checks both unrelated files. All seven findings have dispositions in the phase review.
