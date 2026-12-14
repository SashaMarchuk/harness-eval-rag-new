---
phase: 41-close-milestone-v7-0-ticket-111
verified: 2026-12-14T21:58:37Z
status: passed
score: 30/30 must-haves verified
covered_files:
  - .planning/MILESTONES.md
  - .planning/PROJECT.md
  - .planning/RETROSPECTIVE.md
  - .planning/ROADMAP.md
  - .planning/STATE.md
  - .planning/milestones/v7.0-MILESTONE-AUDIT.md
  - .planning/milestones/v7.0-REQUIREMENTS.md
  - .planning/milestones/v7.0-ROADMAP.md
  - .planning/milestones/v7.0-phases/41-close-milestone-v7-0-ticket-111/41-01-PLAN.md
  - .planning/milestones/v7.0-phases/41-close-milestone-v7-0-ticket-111/41-01-SUMMARY.md
  - .planning/milestones/v7.0-phases/41-close-milestone-v7-0-ticket-111/41-02-PLAN.md
  - .planning/milestones/v7.0-phases/41-close-milestone-v7-0-ticket-111/41-02-SUMMARY.md
  - .planning/milestones/v7.0-phases/41-close-milestone-v7-0-ticket-111/41-03-PLAN.md
  - .planning/milestones/v7.0-phases/41-close-milestone-v7-0-ticket-111/41-03-SUMMARY.md
  - .planning/milestones/v7.0-phases/41-close-milestone-v7-0-ticket-111/41-04-PLAN.md
  - .planning/milestones/v7.0-phases/41-close-milestone-v7-0-ticket-111/41-04-SUMMARY.md
  - .planning/state.json
  - openspec/changes/archive/2026-12-15-add-collections-and-hybrid-search/tasks.md
  - openspec/specs/collections/spec.md
  - openspec/specs/layers/spec.md
  - openspec/specs/semantic-search/spec.md
  - openspec/specs/store/spec.md
covered_digest: "v4:sha256:f47f1d254974ca85550743bca00fe765b7b51891075afeac633677b4fe837a6a"
behavior_unverified: 0
overrides_applied: 0
---

# Phase 41: Close milestone v7.0 (ticket #111) Verification Report

**Phase Goal:** Close milestone v7.0 as v6.0 was closed in ticket #95 (PR #97), without starting milestone 8. Archive the OpenSpec change `add-collections-and-hybrid-search` into the canonical specs. Write the v7.0 milestone audit, phase archive, requirement index and MILESTONES.md entry. Planning and OpenSpec files only.
**Verified:** 2026-12-14T21:58:37Z (2026-12-15 local time)
**Status:** passed
**Re-verification:** No, initial verification

All commands below ran on branch `harness/20261214-201649-551e45/t111` at `809c217`. `main` and `origin/main` are both `6d10da7` (PR #110 merge).

## Ticket acceptance checks

| # | Acceptance check (ticket #111) | Result | Evidence |
| --- | --- | --- | --- |
| AC1 | Strict validation passes except the EMB-001, STO-001, STO-002 length warnings (#96); change archived; requirements promoted | MET | See AC1 below |
| AC2 | MILESTONES.md v7.0 entry; v7.0 audit, requirements and roadmap files exist; audit maps every phase to its PR | MET | See AC2 below |
| AC3 | ROADMAP.md shows v7.0 shipped and no active milestone | MET | See AC3 below |
| AC4 | `uv run ruff check .` and `uv run pytest` pass | MET | See AC4 below |
| Scope | No product code changes | MET | `git diff --stat main...HEAD -- . ':!.planning' ':!openspec'` prints nothing |

### AC1: OpenSpec

`openspec validate --all --strict` (openspec 1.16.0), exit 1:

```
✓ change/add-answers-and-evals
  ℹ [INFO] access/spec.md: Archive would refuse this delta: access: target spec does not exist; ...
  ℹ [INFO] mcp/spec.md: Archive would refuse this delta: mcp MODIFIED failed for header "### Requirement: MCP-010 Shared HTTP server" - not found
✓ change/add-enrichment-and-access
✓ spec/api ... ✓ spec/collections ... (all others ✓)
✗ spec/embeddings
  ⚠ [WARNING] requirements[0]: Requirement text is very long (>500 characters). ...
✗ spec/store
  ⚠ [WARNING] requirements[0]: Requirement text is very long (>500 characters). ...
  ⚠ [WARNING] requirements[1]: Requirement text is very long (>500 characters). ...
Totals: 16 passed, 2 failed (18 items)
```

- `requirements[0]` of `openspec/specs/embeddings/spec.md` is EMB-001 (line 8). `requirements[0]` and `[1]` of `openspec/specs/store/spec.md` are STO-001 (line 8) and STO-002 (line 40). These are exactly the three warnings the ticket allows. There is no other WARNING and no ERROR.
- The two INFO lines belong to the milestone 8 change `add-answers-and-evals`. They are not warnings or errors. The same run on a clean checkout of `main` prints the same two INFO lines, so this phase did not cause them. On `main`, the totals were `17 passed, 1 failed`: the STO-001 and STO-002 warnings appear only after promotion, as the ticket expects.
- `ls -d openspec/changes/archive/*add-collections-and-hybrid-search` prints `openspec/changes/archive/2026-12-15-add-collections-and-hybrid-search`. `ls openspec/changes/add-collections-and-hybrid-search` prints `No such file or directory`. `openspec/changes/` now holds only `add-answers-and-evals`, `add-enrichment-and-access` and `archive`.
- Promotion: on a clean checkout of `main`, `openspec archive add-collections-and-hybrid-search --yes` (exit 0), then `diff -r` of its `openspec/specs` against this branch, shows one changed line only. It is line 4 of `openspec/specs/collections/spec.md`: the tool's `TBD - created by archiving change ...` Purpose is replaced by a one-sentence Purpose. No requirement text differs. The archived change folder differs from the fresh archive only in its `tasks.md` boxes (8 of 8 ticked). The other six files are renames at 100 percent similarity.
- Every v7.0 requirement header is in `openspec/specs/`: STO-001 and STO-002 in `store`; LAY-001 and LAY-003 to LAY-006 in `layers`; COL-001 to COL-006 in `collections`; SEM-001 to SEM-005 in `semantic-search`. LAY-002 is under `## REMOVED Requirements` in the archived layers delta, so its absence from the canonical spec is correct.

### AC2: Milestone files and phase-to-PR map

- `grep -c "^## v7.0" .planning/MILESTONES.md` prints `1`. The entry is the first section: `## v7.0 Collections, turn windows and hybrid search (Shipped: 2026-12-15)`, with `5 phases (38–41), 29 plans` and a Closeout line that links `milestones/v7.0-MILESTONE-AUDIT.md`.
- `.planning/milestones/v7.0-MILESTONE-AUDIT.md`, `v7.0-REQUIREMENTS.md` and `v7.0-ROADMAP.md` exist.
- The audit frontmatter has `milestone: v7.0`, `status: tech_debt`, `requirements: 19/19`, `phases: 5/5`. Its table maps 38 → #101, 39 → #103, 39.1 → #108, 40 → #106, and 41 → "this closeout PR (ticket #111)". The closeout PR number does not exist yet, so the audit names the ticket and not a guessed number.
- `git log --merges main --oneline` confirms the map:

```
0a37d96 Merge pull request #108 from SashaMarchuk/harness/104-duplicate-links-after-build-unreadable-k
3dfac17 Merge pull request #106 from SashaMarchuk/harness/100-keyword-and-hybrid-search
962c4fc Merge pull request #103 from SashaMarchuk/harness/99-collections-routing-and-duplicates
e495b81 Merge pull request #101 from SashaMarchuk/harness/98-store-format-2-windows-and-segments
6d10da7 Merge pull request #110 from SashaMarchuk/harness/107-mnv-find-refuse-a-store-whose-embedder-p
```

  Tickets #98, #99, #100 and #104 match the archived roadmap's phase lines for 38, 39, 40 and 39.1. The audit lists PR #110 (ticket #107) as a quick task, not as a phase.
- The verification status and score of each phase in the audit match the archived records: 38 `human_needed` 21/21, 39 `passed` 8/8, 39.1 `human_needed` 29/30, 40 `human_needed` 24/24.

### AC3: ROADMAP.md

`.planning/ROADMAP.md` lists seven shipped milestones (v1.0 to v7.0) and nothing else. Its last line is:

```
- ✅ **v7.0 Collections, turn windows and hybrid search** — Phases 38–41 (shipped 2026-12-15) — [archive](milestones/v7.0-ROADMAP.md)
```

The closeout script found no `🚧` marker, no `### Phase` section, no open box and no `openspec/changes/add-` link.

### AC4: Lint and tests

```
$ uv run ruff check .
All checks passed!
$ uv run pytest -q
2119 passed, 5 deselected in 165.68s (0:02:45)
exit=0
```

The counts match the audit's Closeout checks section. The opt-in model tests (`-m model`) were not run, as the default suite excludes them.

## Goal Achievement

### Observable Truths

Truths come from the archived roadmap's phase 41 goal and the `must_haves` of plans 41-01 to 41-04. Requirement IDs are cited, not restated.

| # | Truth | Status | Evidence |
| --- | --- | --- | --- |
| 1 | Phase goal: v7.0 closed as v6.0 was (PR #97), milestone 8 not started | ✓ VERIFIED | `git diff --name-only` of PR #97 (`cf2ff75`) and of this branch, phase folders left out, show the same file classes: archived change, promoted specs, `vX.0-phases/`, audit, requirements and roadmap archives, MILESTONES, RETROSPECTIVE, PROJECT, STATE, state.json, and the live REQUIREMENTS.md removed. PR #97 also replaced leftover `TBD` Purpose lines in six older specs; `grep -rn TBD openspec/specs` now finds nothing. PR #97 kept its plan in a quick task folder, this ticket in a phase folder. Unlike #97, no new milestone is started, as the ticket asks |
| 2 | 41-01: strict validation prints `Totals: 16 passed, 2 failed (18 items)` with only the three allowed warnings | ✓ VERIFIED | AC1 output |
| 3 | 41-01: change under `archive/2026-12-15-...`, live folder gone, 8 of 8 task boxes ticked | ✓ VERIFIED | AC1; `grep -c '^- \[x\]'` on the archived `tasks.md` = 8 |
| 4 | 41-01: `openspec/specs/` equals a fresh archive of `main` except one Purpose line | ✓ VERIFIED | `diff -r` in AC1 |
| 5 | 41-01: `v7.0-REQUIREMENTS.md` indexes the 19 IDs, all ticked, ID and title only, canonical paths, LAY-002 at the archived delta | ✓ VERIFIED | File read; 19 `- [x]` lines; no SHALL or MUST |
| 6 | 41-01: STO-002 and COL-001 to COL-004 ticked, with the STO-002 MCP prefix gap recorded as debt | ✓ VERIFIED | Index ticks; archived `39-VERIFICATION.md` lines 175 to 178 mark COL-001 to COL-004 SATISFIED; audit `tech_debt`; STATE.md Deferred Items row (v7.0) |
| 7 | 41-01: live `.planning/REQUIREMENTS.md` removed | ✓ VERIFIED | Closeout check 3c; file absent |
| 8 | 41-01: phases 38, 39, 39.1, 40 moved as pure renames, gone from `.planning/phases/` | ✓ VERIFIED | `git diff -M --name-status main...HEAD` shows only R100 for these; the only non-rename entries are the new phase 41 files |
| 9 | 41-01: milestone 8 change folders unchanged | ✓ VERIFIED | `git diff --stat main...HEAD -- openspec/changes/add-enrichment-and-access openspec/changes/add-answers-and-evals` is empty |
| 10 | 41-02: audit frontmatter `v7.0`, `tech_debt`, 19/19, 5/5 | ✓ VERIFIED | AC2 |
| 11 | 41-02: audit maps every phase to its PR, never a guessed number | ✓ VERIFIED | AC2 and merge log |
| 12 | 41-02: quick task 261215-3w1 listed as PR #110, not counted as a phase | ✓ VERIFIED | Audit paragraph under the table |
| 13 | 41-02: audit `tech_debt` names the STO-002 MCP prefix gap and #105 | ✓ VERIFIED | Audit frontmatter |
| 14 | 41-02: audit names the phase 41 archive folder | ✓ VERIFIED | `## Phase 41 records` section |
| 15 | 41-02: `v7.0-ROADMAP.md` has details for 38, 39, 39.1, 40, 41, all ticked, range `Phases 38–41`, links resolve | ✓ VERIFIED | `### Phase` headers at lines 29, 55, 76, 98, 120; no `- [ ]`; link check below |
| 16 | 41-02: neither new file restates requirement text | ✓ VERIFIED | `grep -c -E "SHALL|MUST"` = 0 on both |
| 17 | 41-03: one v7.0 MILESTONES entry at the top, 5 phases, 29 plans, `tech_debt` Closeout linking the audit | ✓ VERIFIED | AC2; 25 archived plans for 38 to 40 plus 4 for 41 = 29 PLAN files |
| 18 | 41-03: RETROSPECTIVE starts with the v7.0 section (What worked, What took longer, Lesson) | ✓ VERIFIED | `.planning/RETROSPECTIVE.md` line 3 and its subsections |
| 19 | 41-03: PROJECT.md shows v7.0 shipped with the three links and `## Next milestone` / `Awaiting milestone planning.` | ✓ VERIFIED | PROJECT.md lines 15, 28, 30; no `## Current Milestone`; no live change link |
| 20 | 41-03: milestone 8 not named as current or active | ✓ VERIFIED | No hit for `add-enrichment-and-access` or `add-answers-and-evals` in ROADMAP, STATE, PROJECT, MILESTONES or state.json |
| 21 | 41-03: no requirement text restated; links resolve | ✓ VERIFIED | SHALL/MUST count 0; link check below |
| 22 | 41-04: ROADMAP.md shipped-only with the exact v7.0 line | ✓ VERIFIED | AC3 |
| 23 | 41-04: STATE.md `milestone: v7.0`, `status: Awaiting next milestone`, Deferred Items list STO-002 gap and #105; state.json `"phases": []` and `/gsd-new-milestone` | ✓ VERIFIED | STATE.md frontmatter and Deferred Items rows; state.json read |
| 24 | 41-04: ruff and pytest pass | ✓ VERIFIED | AC4 |
| 25 | 41-04: every check of the 41-RESEARCH.md closeout script prints no FAIL | ✓ VERIFIED | Script run below |
| 26 | 41-04: no change under `src/`, `tests/`, `README.md`, `pyproject.toml`, `uv.lock`; milestone 8 untouched | ✓ VERIFIED | Closeout checks 5 and 8; scope diff empty |
| 27 | 41-04: audit Closeout checks record the ruff and pytest results | ✓ VERIFIED | Audit says "All checks passed!" and "2119 passed, 5 deselected"; this run reproduced both |
| 28 | 41-04: phase 41 folder archived, live folder absent, `find-phase 41` resolves the archive | ✓ VERIFIED | `gsd-tools query find-phase 41 --pick directory` prints `.planning/milestones/v7.0-phases/41-close-milestone-v7-0-ticket-111`; `git ls-files .planning/phases` prints nothing |
| 29 | 41-04: `41-04-SUMMARY.md` in the archive; nothing written under `.planning/phases/` after the move | ✓ VERIFIED | File present in the archive; branch diff has no added path under `.planning/phases/` |
| 30 | Scope: planning and OpenSpec files only (ticket #111) | ✓ VERIFIED | `git diff --stat main...HEAD -- . ':!.planning' ':!openspec'` prints nothing |

**Score:** 30/30 truths verified (0 present, behavior-unverified)

No truth is behavior-dependent. Each one is a file state or a command result, and each was observed directly.

### Required Artifacts

`gsd-tools query verify.artifacts` on each plan:

| Plan | Artifacts | Status |
| --- | --- | --- |
| 41-01 | `openspec/specs/collections/spec.md`, `v7.0-REQUIREMENTS.md`, archived `40-VERIFICATION.md` | 3/3 passed |
| 41-02 | `v7.0-MILESTONE-AUDIT.md`, `v7.0-ROADMAP.md` | 2/2 passed |
| 41-03 | `MILESTONES.md`, `RETROSPECTIVE.md`, `PROJECT.md` | 3/3 passed |
| 41-04 | `ROADMAP.md`, `STATE.md`, `state.json`, archived `41-RESEARCH.md` | 4/4 passed |

### Key Link Verification

`gsd-tools query verify.key-links` on each plan: 41-01 2/2, 41-02 3/3, 41-03 2/2, 41-04 2/2 verified.

A separate check of every relative markdown link in ROADMAP, STATE, PROJECT, MILESTONES, RETROSPECTIVE and the three v7.0 milestone files found 75 links and 0 broken.

### Data-Flow Trace (Level 4)

Not applicable. The phase changes planning and OpenSpec documents only and renders no dynamic data.

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
| --- | --- | --- | --- |
| Requirements promoted without text changes | fresh `openspec archive` on `main`, then `diff -r openspec/specs` | 1 line differs (collections Purpose) | ✓ PASS |
| Phase 41 resolves to the archive | `gsd-tools query find-phase 41 --pick directory` | archived path | ✓ PASS |
| Strict validation on `main` for comparison | `openspec validate --all --strict` on a clean `main` checkout | same two INFO lines; `17 passed, 1 failed` | ✓ PASS (baseline) |

### Probe Execution

| Probe | Command | Result | Status |
| --- | --- | --- | --- |
| 41-RESEARCH.md closeout script (checks 1a to 9) | lines 488 to 591 of `41-RESEARCH.md` saved as a script and run with `bash` from the repo root | exit 0, no `FAIL` line | PASS |

No `scripts/*/tests/probe-*.sh` file is declared by the plans.

### Requirements Coverage

All four plans declare `requirements: []`. The phase is a closeout and the roadmap says "Requirements: none". No requirement maps to phase 41, so none is orphaned. The 19 v7.0 IDs (STO-001, STO-002, LAY-001 to LAY-006, COL-001 to COL-006, SEM-001 to SEM-005) belong to phases 38 to 40. This phase only checks that they are indexed and promoted (truths 4, 5 and AC1).

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
| --- | --- | --- | --- | --- |
| `41-RESEARCH.md`, `41-REVIEW.md` | 141, 150, 507, 515; 42 | `TBD` | ℹ️ Info | Quotes of the tool's placeholder text and of the check that rejects it. Not debt markers |
| `41-VALIDATION.md` | 4 to 6, 73 to 78 | `status: draft`, unticked sign-off | ℹ️ Info | Same state as the v6.0 phase 37 record. The ticket does not ask for it |
| `openspec/specs/collections/spec.md` | 4 | hand-written Purpose | ℹ️ Info | Review finding IN-01 (wording of the Purpose sentence) was declined. v6.0 also replaced the TBD Purpose by hand in `65f5643`. A TBD Purpose would itself raise a strict warning |
| `v7.0-REQUIREMENTS.md` | STO-002 line | ticked with a known gap | ℹ️ Info | Review finding WR-01 was declined. The MCP prefix gap is recorded as tech debt in the audit and STATE.md, as v6.0 recorded its phase 36 gap |

No unreferenced `TBD`, `FIXME` or `XXX` marker. `grep -rnE "/(Users|home)/[a-z]"` over the new and edited planning files and `openspec/specs` found nothing.

### Human Verification Required

None. No plan declares a `<human-check>` block or `prohibitions`, and `41-VALIDATION.md` says "All phase behaviors have automated verification." The human items of phases 38, 39.1 and 40 are carried in the audit's Open items; they belong to those phases, not to this one.

### Gaps Summary

No gaps. All four ticket acceptance checks are met, and all 30 truths from the roadmap goal and the plan `must_haves` hold in the code and command output. Two known gaps stay open by design and are recorded as tech debt, not as phase 41 gaps: the STO-002 MCP prefix gap (no issue yet) and #105.

---

_Verified: 2026-12-14T21:58:37Z_
_Verifier: Claude (gsd-verifier)_
