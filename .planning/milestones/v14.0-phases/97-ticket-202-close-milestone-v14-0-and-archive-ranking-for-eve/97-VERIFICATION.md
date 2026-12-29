---
phase: 97-ticket-202-close-milestone-v14-0-and-archive-ranking-for-eve
verified: 2026-12-29T12:50:00Z
status: passed
score: 5/5
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: passed
  previous_score: 3/3
  gaps_closed: []
  gaps_remaining: []
  regressions: []
covered_files: [
  ".planning/milestones/v14.0-phases/97-ticket-202-close-milestone-v14-0-and-archive-ranking-for-eve/97-01-PLAN.md",
  ".planning/milestones/v14.0-phases/97-ticket-202-close-milestone-v14-0-and-archive-ranking-for-eve/97-01-SUMMARY.md",
  "bench/compare.py",
  "docs/audit/baseline.json",
  "docs/audit/embeddings.md",
  "docs/audit/fusion-tuning.json",
  "docs/audit/language-modes.json",
  "docs/audit/ranking.md",
  "openspec/changes/archive/2026-12-29-ranking-for-every-language/specs/answer/spec.md",
  "openspec/changes/archive/2026-12-29-ranking-for-every-language/specs/benchmark/spec.md",
  "openspec/changes/archive/2026-12-29-ranking-for-every-language/specs/embeddings/spec.md",
  "openspec/changes/archive/2026-12-29-ranking-for-every-language/specs/semantic-search/spec.md",
  "openspec/changes/archive/2026-12-29-ranking-for-every-language/specs/sources/spec.md",
  "openspec/changes/archive/2026-12-29-ranking-for-every-language/tasks.md",
  "openspec/specs/answer/spec.md",
  "openspec/specs/benchmark/spec.md",
  "openspec/specs/embeddings/spec.md",
  "openspec/specs/semantic-search/spec.md",
  "openspec/specs/sources/spec.md",
  "src/mnv/config.py",
  "tests/test_benchmark.py"
]
covered_digest: "v4:sha256:45a9176220e04ee5e6fcd1a32b1e7f00ec1764dcb04a34d5574b1547f088d2b0"
---

# Phase 97 verification

**Goal** Audit and close v14.0 and archive ranking-for-every-language.

## Goal achievement

| Check | Result | Evidence |
| --- | --- | --- |
| Four groups and six IDs | Verified | Each merge passed `git merge-base --is-ancestor` against 690ae98, the pre-audit commit. All four task rows and six index entries are checked. |
| RNK-002 and BEN-002 | Verified | The ranking replay matched the published report. The live hash run matched all five recorded values. See the measurements below. |
| Original evidence and completion | Verified | Git trees matched for 52 original files. The roadmap, project, milestone and state files agree on completion. |
| OpenSpec | Verified | Eight archived files, seven matching requirement blocks and five current specs. Strict validation passed. |
| Roadmap and plan checks | Verified | All 12 plan and summary pairs are present. The three closeout tasks have passing evidence. The three-dot diff is limited to planning and OpenSpec. |

## Merged evidence

The [audit](../../v14.0-MILESTONE-AUDIT.md) links each group to its verification report. Each report has passed status. I compared relative paths and blob IDs from `git ls-tree -r` at each merge, 690ae98 and the archive. All three trees agreed for each phase.

| Group | Merge | Files | Evidence |
| --- | --- | ---: | --- |
| Setup | 43156e8 | 5 | Phase 92 registered the six IDs. |
| 1 | 2c5256c | 14 | Phase 93 verified SEM-003, RNK-001 and RNK-002. The pooled scaling, language guard, tie and tuning tests passed. The lead stated “the gate result (convex, 0.5) is accepted.” The loader and tuning output agree. |
| 2 | c8d2485 | 15 | Phase 94 verified RNK-003 and EMB-001. The multilingual 128M candidate gained 0.456 with a same-language loss of 0.086. English retained 8M. The notice was silent at 100 MB and appeared at 101 MB. Mixed stores retained their recorded models. |
| 3 | e1a2e30 | 7 | Phase 95 verified ANS-003. The default is off. The classify and local paths preserved ties. The package files match approved revision 0f2428d. |
| 4 | 6f2a73a | 11 | Phase 96 verified SRC-011. WebVTT, SRT and Whisper stored 0 and 1 seconds at 999 and 1999 ms, then 1 and 2 at 1000 and 2000 ms. Teams displayed zero at 250 and 251 ms. |

## Archive and links

The audit commit 3afe540 preceded f013ba4, the separate OpenSpec maintenance commit. The GSD closeout followed in 7c41e10. Only the first three task checkboxes changed in the archived change. I compared the current requirement blocks with the original blocks updated by the delta. All matched, including unrelated requirements. The active change directory is gone.

GSD verified the audit and its link to `docs/audit/ranking.md`. The file checker rejected the phase directory as a file. The tree comparison above verifies its contents directly. All milestone links resolved. The [roadmap](../../v14.0-ROADMAP.md) and both state records show 6/6 phases and 12/12 plans. The [index](../../v14.0-REQUIREMENTS.md) maps all six IDs to the correct phases.

## Measurements

The ranking, baseline, tuning and language mode reports are unchanged since 2c5256c. The five fold winners were 0.5. The gate used unrounded bounds. The displayed BEN-001 lower bounds were −0.008333 overall and zero for both speaker and time. QMSum gave +0.012474 for validation and test and +0.026941 for the independent training check. The gate tests reject equality and accept a 0.000001 increase at all five thresholds.

I ran the offline `hash_metrics` fixture from `tests/test_benchmark.py` on 240 questions. Decimal subtraction of 0.02 gave the following floors.

| Metric | Live and recorded | Floor |
| --- | ---: | ---: |
| Recall@5 | 0.4875 | 0.4675 |
| MRR@10 | 0.4085896164021164 | 0.3885896164021164 |

For each metric independently, `check_floors` accepted equality and 0.0001 above the floor. It rejected 0.0001 below. The recorded 8M recall of 0.5875 leaves 0.2625 below 0.85.

## Checks

- The three pinned QMSum splits matched their digests. The offline `bench/compare.py --ranking --qmsum DIR` replay exited zero. `cmp` against `docs/audit/ranking.md` returned zero differences.
- `openspec validate --all --strict` passed 26 items. Ruff passed. Both tracked-path tests passed. The focused offline suite passed 144 tests.
- Full offline pytest passed 4245 tests with 5 deselected in 499.79 seconds.

No shell probes or human checks were declared. No unresolved debt markers or gaps surfaced.
