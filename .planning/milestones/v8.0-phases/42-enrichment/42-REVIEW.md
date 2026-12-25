---
phase: 42-enrichment
reviewed: 2026-12-25T10:29:00Z
depth: standard
files_reviewed: 7
files_reviewed_list:
  - .planning/ROADMAP.md
  - .planning/STATE.md
  - .planning/phases/42-enrichment/42-06-PLAN.md
  - .planning/phases/42-enrichment/42-06-SUMMARY.md
  - .planning/phases/42-enrichment/42-CONTEXT.md
  - .planning/state.json
  - openspec/changes/add-enrichment-and-access/specs/enrichment/spec.md
findings:
  critical: 3
  warning: 9
  info: 0
  total: 12
  necessity: 0
status: clean
---

# Phase 42 code review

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

## Ticket 130 enrichment documentation review

## Summary

The reviewer checked the branch against the recorded decisions preserved in the earlier phase context. All 11 provision links resolved.

## Narrative Findings (AI reviewer)

### Critical issues

#### CR-01 — The publication scenario omits invalid segment reply structure

**Classification:** BLOCKER
**File:** `openspec/changes/add-enrichment-and-access/specs/enrichment/spec.md:31`
**Issue:** The new condition covers only ENR-002 (segment title and summary checks). A reply can satisfy both fields and still have an invalid structure. For example, an object in the `items` field fails the segment schema at `src/mnv/enrich.py:33`. Repeating that response exhausts the same retry and prevents publication. The original decision covered any segment that still failed validation. The replacement leaves the outcome for this case unspecified.
**Fix:** Apply the scenario to any segment reply that still fails JSON, schema, or segment-result validation after correction. Keep individual item rejection under ENR-004 (item validation).

#### CR-02 — The plan summary marks deferred requirements complete

**Classification:** BLOCKER
**File:** `.planning/phases/42-enrichment/42-06-SUMMARY.md:15`
**Issue:** The machine-readable completion list includes ENR-002 (segment and meeting results) and ENR-005 (cache and limits). Both remain unchecked in `.planning/REQUIREMENTS.md:6` and `.planning/REQUIREMENTS.md:9`. Phase verification assigns language validation and supplemental cache replay to separate tickets. A consumer of the summary can therefore close work that this documentation change never completed.
**Fix:** Leave `requirements-completed` empty for this documentation plan. Keep provision IDs as references to reviewed material.

#### CR-03 — Resume records disagree about the current plan and next step

**Classification:** BLOCKER
**File:** `.planning/STATE.md:7-12`, `.planning/STATE.md:30-36`, `.planning/state.json:27-30`
**Issue:** The stop record says plan 06 completed and awaits code review. The current position still points to plan 04, labels the phase ready to execute, and says it is verified for a pull request. The JSON handoff instead directs the next worker to verification. Readers choosing different state fields can repeat completed work or bypass the pending review.
**Fix:** Record plan 06 and its actual activity date in both representations. Align phase status, next action, and the roadmap with the same pending review stage.

### Warnings

#### WR-01 — Milestone totals include four standalone fixes

**Classification:** WARNING
**File:** `.planning/STATE.md:14-19`, `.planning/state.json:30`
**Issue:** The active roadmap and JSON list four milestone phases. The new state counts eight by including four standalone fixes below the roadmap's progress table. It also counts eleven plans, while the milestone table lists five enrichment plans and two catalog plans. The displayed milestone progress now depends on unrelated work.
**Fix:** Calculate the totals from the four phases in the active milestone and their plan records. Derive completed phases and the percentage from the same status list after reconciling the handoff.

## Documentation re-review

| Finding | Disposition |
| --- | --- |
| CR-01, publication on segment failure | Fixed in `36306f8`. The scenario covers parsing, schema and result validation. |
| CR-02, deferred requirements | Fixed in `7096bcf`. The plan summary records the provisions as reviewed. Its completion list is empty. |
| CR-03, resume records | Fixed in `4684b77`. Both state records and the roadmap point to verification. |
| WR-01, milestone totals | Fixed in `6dabbed`. The totals match the four phases and seven recorded plans in the milestone. |

The reviewer confirmed all four fixes and found no further issues.
