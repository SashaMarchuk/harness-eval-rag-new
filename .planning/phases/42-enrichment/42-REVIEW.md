---
phase: 42-enrichment
reviewed: 2026-12-25T11:07:42Z
status: clean
depth: standard
files_reviewed: 3
files_reviewed_list:
  - src/mnv/enrich.py
  - tests/test_enrich_publication.py
  - tests/test_enrich_cache.py
findings:
  critical: 0
  warning: 0
  info: 0
  total: 0
  necessity: 0
---

# Phase 42 code review

## Summary

All four ticket findings are closed. The final review covered the three scoped files. All 102 offline publication, cache and limit tests passed, including the original language cases and the two latest regressions.

## Narrative Findings (AI reviewer)

No open findings. The entries below preserve the failures and their dispositions.

### CR-03: A product name prevents publication of an English note

**Severity:** BLOCKER

**File:** `src/mnv/enrich.py:150-166`

**Issue:** The expanded search treats a match in any large foreign dictionary as decisive when the English dictionary lacks one word. The English list lacks `WireGuard`. The Chinese list contains all three words in `WireGuard is ready`, even though the detector ranks English first. In the offline release fixture, the third speaker line used that exact sentence. The previous validator published the English title in two calls. The corrective validator rejected both identical segment attempts, exited 1, and left both note tables empty.

**Fix:** Account for product names when evaluating a phrase. For example, score the surrounding English words separately when the unknown token names a product in the transcript. Add a CLI regression for first-attempt publication and cache replay of `WireGuard is ready`. Keep the German compound correction cases.

**Disposition — open after the first fix.** The mixed-case name change in commit `3600364` published `WireGuard is ready` in two calls and replayed it with zero calls. `Proxmox is ready` and `Vuex is ready` lack internal capitals. `WireGuard update` has only two words. Each title occurred verbatim in its English fixture transcript. In each case the CLI rejected two valid replies, exited 1, and left both note tables empty.

Use evidence from the transcript and the surrounding words to evaluate a rare name across different spellings and phrase lengths. A standalone foreign compound should still require correction. Include both two-word and three-word publication and replay controls.

**Disposition — open after the second fix.** Commit `80bb89b` accepts all four verbatim titles, but line 152 requires every title word to appear together in the transcript. With the transcript sentence `The WireGuard deployment is ready.`, the preceding commit published `WireGuard is ready` and replayed it with zero calls. The new version rejected two valid replies and left both note tables empty. Check for the name itself in the transcript and evaluate the remaining words independently. Cover a paraphrased title.

**Final disposition — fixed.** Commit `edda3ea` checks whether the unfamiliar word occurs in the transcript. The paraphrased WireGuard title and the four verbatim controls each published in two calls, then replayed with zero additional calls.

### CR-04: An English meeting can publish a German title quoted in the transcript

**Severity:** BLOCKER

**File:** `src/mnv/enrich.py:151-155`

**Issue:** The phrase check treats one familiar word as evidence for English even when both languages use it. In the release fixture with `The German slide says Releasetermin November.`, the preceding commit rejected the German title `Releasetermin November` twice. The revised CLI published it in two calls and reused it with zero calls on replay. English ranked first for the isolated title with probability 0.142, and its small dictionary contains `November`.

**Fix:** Before allowing a grounded name, compare the surrounding vocabulary with the languages that contain the full phrase. Shared words such as `November` cannot resolve the language. Cover live correction and cache repair for a quoted German phrase alongside the English paraphrase.

**Final disposition — fixed.** Commit `bed092b` compares the familiar words against each competing dictionary. The quoted German title triggered correction, and publication took three calls. Current and legacy cache repairs each took one segment call. Replaying each repaired entry added zero calls. These controls also passed after the paraphrase fix.

## Closed ticket findings

The following findings record the original failures and their verified dispositions.

### CR-01: A shared month name hides a German title

**Severity:** BLOCKER

**File:** `src/mnv/enrich.py:140`

**Issue:** The large dictionary lookup only checks the detector’s top ten languages for the whole field. For `Liefertermin November`, German falls outside that group. The German dictionary contains both words, while the English dictionary lacks `Liefertermin`. The lookup misses that evidence and falls back to a result that includes English. With the fixture summary unchanged, the CLI published the German title in two calls. A second run reused it with zero calls.

**Fix:** When the first candidates provide no evidence, check the remaining applicable dictionaries before accepting an ambiguous detector result. Cover this title through live correction and cache repair.

**Disposition — fixed.** Commit `54d187d` adds language candidates from individual rare words. The CLI requested correction for `Liefertermin November`. Both current and legacy cache entries triggered one fresh segment call. The next run reused the corrected note with zero calls.

### CR-02: The large dictionary rejects a valid English spelling

**Severity:** BLOCKER

**File:** `src/mnv/enrich.py:147`

**Issue:** `Finalisation` is a British English spelling. The base validator accepts it. The new large-list check finds it in English and French, but French uses it about 13 times as often. The tenfold cutoff therefore rejects it. With this title and the fixture summary, the CLI requested correction, rejected the same valid reply again, exited 1 and left both note tables empty.

**Fix:** Treat an attested rare word in the expected language as ambiguous when the detector also supports that language. A foreign frequency advantage alone should not veto it. Add a first-attempt publication and cache replay regression for `Finalisation`, alongside the existing foreign-title controls.

**Disposition — fixed.** Commit `37cd852` checks for both dictionary and detector evidence in the meeting language. The CLI published `Finalisation` on the first segment attempt, used its second call for the meeting summary, and replayed with zero additional calls.

## Earlier phase review history

Reviewed the four execution plans' changes, including command dispatch, attempt accounting, item validation, cache reuse, store publication and fixture coverage.

## W1 — Filtered segment replies lose meeting-wide validation context

In `src/mnv/enrich.py`, publication caches only accepted items. A subsequent run can reuse this filtered reply after a different segment changes. In the synthetic three-segment meeting, adding the previously unknown commitment owner to segment three should allow the first segment's commitment through validation. The cached first segment has already lost the item and bypasses the provider. The regression test confirmed that the expected first-segment commitment was absent (ENR-004, ENR-005).

**Disposition — fixed.** Filtered replies use a cache key tied to the entire meeting input. Fully accepted replies retain segment-level reuse and are validated against the current meeting on replay. The cache version changes because older entries cannot distinguish filtered replies. The regression now stores the commitment under the first segment after the owner appears elsewhere. All 16 cache tests passed on re-review.

## W2 — Embedding quota exhaustion continues into later meetings

A simulated HTTP 402 during window re-embedding produced six summarize calls across three meetings. Only two calls belonged to the failed meeting. Store publication wrapped the typed error, and the runner treated it as an ordinary meeting failure (ENR-005).

**Disposition — fixed.** The meeting loop now detects provider limit codes from both direct provider failures and their store wrappers. The regression checks the stop message, exit code, two calls and unchanged published store.

## Integration re-review

Compared the merged tree at `11401fe` with the reviewed tree at `c4d1be7`. The only phase 42 source file changed in that interval was `src/mnv/cli.py`. The admin parsers set their handler on their own subcommands. The enrichment parser still dispatches to `_run_enrich` with the same selectors and modes. Both previous fixes and their regression tests are intact. No new findings.

## W3 — Replaying a legacy publication calls the embedder

The review of `4a2d194` covered store permissions, language validation, summary cache sharing and pruning. The legacy replay fixture used an old summary cache entry alongside a new store digest. With the digest actually written by the previous release, the CLI estimated zero calls but invoked the embedder and attempted to replace the store (ENR-005).

**Disposition — fixed in `eafd993`.** After validating cached notes and the summary, replay recognizes both publication digest formats. The regression seeds the legacy digest, fails on an embedding call, checks the summarize call count and compares the complete store bytes. It failed before the fix and passed on re-review. All three findings are closed.

## W4 — Pruning removes live cache entries after the whitespace-key change

Re-reviewed the changes since `bae3486`, including the short-title language checks, offline word lists and normalized prompt keys. On an unchanged synthetic meeting with a double space, the ENR-005 CLI regression seeded the previous release's cache keys and reproduced `Pruned 2 cache entries`. Both entries belonged to the stored meeting.

**Disposition — fixed.** Pruning retains both input identities for stored meetings. Replay checks the old keys with the current validators and recognizes the matching publication digest. The regression covers both accepted and filtered segment replies. Each case prunes zero entries, plans zero calls and replays with the original provider call count and unchanged store bytes. All four findings are closed.

## W5 — Replaying a structured cache entry loses reuse after an equivalent edit

Reviewed the ENR-005 cache changes in `b03d900` against the prior phase review. A synthetic Teams transcript replayed from an older structured segment key without a provider call. Moving text across the speaker separator preserved the rendered prompt byte for byte. After rebuilding and pruning, the dry run planned two calls and the zero-call budget prevented republication.

**Disposition — fixed.** An enrichment run now saves fully validated replies read from the older segment keys under the rendered-prompt key. Filtered replies retain their meeting-specific keys. The regression exercises the upgrade through the CLI and checks the provider call count and published notes after the edit. All 26 cache tests passed. W1 through W5 are closed for #114. The separate ENR-002 language defect remains tracked in #121.

## W6 — Staging cleanup can report failure after the store was published

Reviewed the private DuckDB staging directory added in `18dfe7b` and its callers in build and enrichment. Both writers hold the build lock. DuckDB creates the WAL inside the private directory, and the replacement store inherits the existing store's permissions.

If directory removal raised an OS error after the atomic swap, the writer reported a store failure with the new data already visible. The same cleanup path could mask a provider error during rollback.

**Disposition — fixed.** Final cleanup preserves the transaction outcome. The next writer must remove any leftover staging directory before opening DuckDB. A regression injected a directory removal failure and reproduced the erroneous store failure before the fix. On re-review it passed, including reading the published row in the next transaction and confirming cleanup. All six findings are closed for #114. The ENR-002 language follow-up remains with #121.

## W7 — A later writer leaves fallback staging directories behind

Reviewed the store-access and staging changes in `ea5da37`, their publication tests and the previous six dispositions. When a source occupies the preferred staging path, the writer uses a temporary sibling. If cleanup fails, the next writer previously checked only the preferred path. The regression reproduced the abandoned marked directory after a second successful publication.

**Disposition — fixed.** Recovery now checks both the preferred path and fallback siblings under the build lock. It requires a directory-specific marker, ignores symlinks and removes only the known temporary store, WAL and empty directories. The regression confirms recovery while preserving the configured source and an unmarked archive containing a file named like the temporary store. W1 through W7 are closed for #114. The live and cached reply language follow-up remains with #121.

## W8 — The verification metadata omitted #127

At `2535011`, the requirements index and verification narrative recorded the supplemental ENR-005 replay failure, but the verification report's structured list of deferred findings named only #121. Readers of that list would miss the validator's failed verdict for #127.

**Disposition — fixed.** The list now cites #127, the failed validation at `5279940` and owner comment 55. The historical verdict and the separate #121 language finding remain recorded. Comparing the tree with the previous code review at `3e23d0a` showed that only planning records changed. W1 through W7 retain their fixes.
