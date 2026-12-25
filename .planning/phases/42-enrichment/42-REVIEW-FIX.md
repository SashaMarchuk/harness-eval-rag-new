---
phase: 42-enrichment
status: fixed
fixed: 3
skipped: 0
findings_in_scope: 3
review_path: .planning/phases/42-enrichment/42-121-REVIEW.md
fixed_at: 2026-12-25T12:11:39Z
iteration: 3
---

# Phase 42 corrective review

## Fixed Issues

### CR-07: A shared preposition hides two German words

**Status:** fixed

Commit `3c681a8` checks the roots of quoted compounds. Both German phrases triggered correction in each field. Both cache formats discarded the invalid reply on read and reused the replacement on replay. The product-name controls still passed. All 67 focused CLI cases passed during re-review.

### CR-05: A quoted German compound and month can publish in an English meeting

**Status:** fixed

Commit `e5ac45a` applies the context comparison to compound evidence. Six regressions cover both fields through publication and both cache key formats.

### CR-06: Two product names prevent publication of an English title

**Status:** fixed

Commits `13cb325` and `09c3d26` allow multiple transcript names with supporting context. Four product-title controls passed through publication and replay.

## Earlier review

## Fixed Issues

### CR-04: An English meeting can publish a German title quoted in the transcript

**Status:** fixed and verified by independent review and offline CLI tests

Commit `bed092b` checks each matching foreign dictionary. The validator discounts a match only when the surrounding words are more than ten times as frequent in the meeting language. The quoted title `Releasetermin November` now triggers live correction and cache repair for both key formats. All three cases failed before the fix.

Files changed include `src/mnv/enrich.py`, `tests/test_enrich_publication.py` and `tests/test_enrich_cache.py`.

### CR-03: A product name prevents publication of an English note

**Status:** fixed and verified by independent review and offline CLI tests

Commit `edda3ea` checks for the unfamiliar word anywhere in the transcript. The CLI now publishes `WireGuard is ready` from `The WireGuard deployment is ready.` in two calls and replays it with no further calls. This case failed before the fix.

Files changed include `src/mnv/enrich.py` and `tests/test_enrich_publication.py`.

All 102 publication, cache and limit tests passed offline in the ticket 121 worktree. Ruff, Python syntax and Git whitespace checks passed.

#### Second iteration on 2026-12-25 at 11:02:48 UTC

Commit `80bb89b` replaces the capitalization check. A phrase of two to four words can pass with one unfamiliar word when it occurs in the transcript, the detector ranks the meeting language first and the other words occur in its small dictionary.

The CLI tests for `Proxmox is ready`, `Vuex is ready` and `WireGuard update` failed before the fix. All three and `WireGuard is ready` now publish in two calls and replay without another call. All 37 focused offline tests passed in the ticket 121 worktree, including the foreign title and cache controls. Ruff, Python syntax and Git whitespace checks passed.

Files changed include `src/mnv/enrich.py` and `tests/test_enrich_publication.py`.

#### First iteration on 2026-12-25 at 11:00:28 UTC

Commit `3600364` accepts a single unfamiliar mixed-case name when the detector ranks the meeting language first and at least two other words appear in its small dictionary.

The offline CLI test for `WireGuard is ready` failed before the fix. It now publishes the title in two calls and replays from cache without another call. All 34 focused tests passed in the ticket 121 worktree, including the German corrections. Ruff, Python syntax checks and the Git whitespace check passed.

Files changed include `src/mnv/enrich.py` and `tests/test_enrich_publication.py`.

#### Previous ticket 121 review

The previous review closed two findings on 2026-12-25 at 10:20:26 UTC in iteration 2.

The [follow-up review](42-121-REVIEW.md) closed both findings. See the [offline verification results](42-121-VERIFICATION.md). The isolated worktree passed all 24 focused CLI tests, Python syntax checks and Ruff.

### CR-01: A shared month name hides a German title

**Status:** fixed and verified by offline CLI tests

Commit `54d187d` ranks rare words separately when the meeting dictionaries lack the full title. The live correction and both cache repair tests failed before the fix. Each now stores the corrected note and replays without another call.

Files changed include `src/mnv/enrich.py`, `tests/test_enrich_publication.py` and `tests/test_enrich_cache.py`.

### CR-02: The large dictionary rejects a valid English spelling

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
