---
phase: 42-enrichment
reviewed: 2026-12-25T12:10:44Z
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

# Phase 42 code review for ticket 121

## Summary

All seven findings are closed. The review covered the language check, live correction, and cache replay against ENR-002. Both live and cached notes pass through `segment_check`. No new defect was found in the three changed Python files.

## Narrative Findings (AI reviewer)

### CR-07: A shared preposition hides two German words

**Severity:** BLOCKER

**File:** `src/mnv/enrich.py:149-159,178-182`

**Issue:** After the multiple-name fix, the English release fixture quoted `Projektplan in Arbeit`. The CLI published this German title in two calls and reused it without another call. The word `in` occurs only 1.07 times as often in English as in German. That small difference outweighed both German content words.

**Fix:** Require stronger context before treating several unfamiliar words as names. Keep the two-product title as a positive control.

**Earlier disposition.** Commit `e104391` blocked `Projektplan in Arbeit` but rejected valid two-product titles. Commit `09c3d26` restored those titles and retained the check for common foreign words. Both words in `Projektplan in Papierform` are missing from the small German list. The validator treated them as names and accepted the weak evidence from `in`.

The earlier reproduction replaced `The launch is ready.` with `The German slide says Projektplan in Papierform.` Both fields published and cached the German text in two calls without correction. Both replays returned success with zero calls.

**Final disposition — fixed.** Commit `3c681a8` checks compound roots before applying the name exception. An offline probe with the words present in the English transcript vocabulary rejected both quoted German phrases, `Liefertermin`, and `Entregables`. It accepted `Status`, `WireGuard on Proxmox`, and `Vuex and Proxmox`. The CLI regressions cover both fields for both phrases, including current and legacy cache entries.

### CR-05: A quoted German compound and month can publish in an English meeting

**Severity:** BLOCKER

**File:** `src/mnv/enrich.py:187-190`

**Issue:** The validator skips all compound evidence when one unfamiliar word occurs in the transcript. With the English fixture sentence `The German slide says Lieferstatus November.`, the CLI published the segment title `Lieferstatus November` in two calls. The next run reused the German title with zero calls. The same predicate checks the segment summary.

**Fix:** Compare compound evidence even when a word occurs in the transcript. Require the other words to distinguish the meeting language from the competing language before granting the name exception. Cover both fields and cache replay.

**Disposition — fixed.** Commit `e5ac45a` compares compound evidence against the surrounding words. Six live and cache cases failed before the fix and passed afterward.

### CR-06: Two product names prevent publication of an English title

**Severity:** BLOCKER

**File:** `src/mnv/enrich.py:165-182`

**Issue:** The context check requires exactly one unfamiliar word. The English fixture sentence `The Vuex and Proxmox update is ready.` supplies both names for the title `Vuex and Proxmox`. The base revision accepted it. The revised CLI rejected both identical replies, exited 1 and left both note tables empty.

**Fix:** Evaluate the remaining English context when multiple product names appear in the transcript. Add a publication and cache replay case for the two-name title alongside the quoted German compound case.

**Disposition — fixed.** Commit `13cb325` evaluates multiple names with nonempty context. The two-product title passed on the first attempt and replay added no calls. The next iteration rejected three WireGuard and Proxmox titles. Commit `09c3d26` restored all three by checking the competing common-word list.

## Historical dispositions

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
