# Phase 41: Close milestone v7.0 (ticket #111) - Research

**Researched:** 2026-12-15
**Domain:** Milestone closeout. This covers the OpenSpec archive, the GSD milestone archive and the planning documents. No product code changes.
**Confidence:** HIGH. Every command result below was observed in this session in scratch copies. Three decisions are marked `[ASSUMED]` and need the planner or the owner.

<user_constraints>
## User Constraints

There is no CONTEXT.md for this phase. The constraints come from the ticket #111 text, the ROADMAP phase 41 entry and AGENTS.md.

### Locked (ticket #111 acceptance criteria, verbatim)
- `openspec validate --all --strict` passes, except the length warnings on EMB-001, STO-001 and STO-002 already filed for a person in #96 (do not change requirement text here); `add-collections-and-hybrid-search` is under `openspec/changes/archive/`.
- `.planning/MILESTONES.md` has a v7.0 entry; `.planning/milestones/v7.0-MILESTONE-AUDIT.md`, `v7.0-REQUIREMENTS.md` and `v7.0-ROADMAP.md` exist; the audit maps every phase to its PR.
- `.planning/ROADMAP.md` shows v7.0 shipped and no active milestone.
- `uv run ruff check .` and `uv run pytest` pass.

### Locked (ticket #111 scope, verbatim from `gh issue view 111`)
- "Planning and OpenSpec files only; no product code."
- "1. Archive the OpenSpec change `add-collections-and-hybrid-search` and promote its requirements to the canonical specs."
- "2. Complete GSD milestone v7.0 (phases 38-40 and any later v7.0 phase) with the milestone audit, the phase archive, the requirement index and the MILESTONES.md entry, on the model of PR #97."
- "Out of scope: starting milestone 8 (`add-enrichment-and-access`); changing requirement text."

Scope item 2 says "any later v7.0 phase" and "the phase archive". Phase 41 is a later v7.0 phase. The acceptance criteria do not name the phase folders, but the scope does. Leaving phase 41 live is therefore a deviation that needs a decision (Open Question 1).

### Claude's Discretion
- How phase dirs are archived (tool or `git mv`).
- What the new planning files say, in the shape of the precedents.

### Deferred Ideas (OUT OF SCOPE)
- Starting milestone 8. This means no new REQUIREMENTS.md index, no new ROADMAP phases and no change to `openspec/changes/add-enrichment-and-access/`.
- Shortening EMB-001, STO-001 or STO-002. That is #96, for a person.
- Fixing docstrings in `src/` and `tests/` that cite `openspec/changes/add-collections-and-hybrid-search/...`. They are product code.
</user_constraints>

<phase_requirements>
## Phase Requirements

The phase has no requirement IDs. It changes no requirement text. The 19 v7.0 IDs are only re-indexed into `v7.0-REQUIREMENTS.md` (see Pattern 3).
</phase_requirements>

## Project Constraints (from CLAUDE.md -> AGENTS.md)

- Requirement text lives only in `openspec/`. Never restate, reword or invent requirements elsewhere. The audit, MILESTONES and RETROSPECTIVE entries cite IDs and titles only and contain no SHALL sentences.
- "GSD never edits `openspec/`." The ticket explicitly asks for the archive, and AGENTS.md says "After the milestone's PR is merged: `openspec archive <id> --yes`." The v6.0 precedent (65f5643) also ticked `tasks.md` and wrote Purpose lines. Ticking `tasks.md` and the one Purpose line are the only hand edits in `openspec/` (see Pitfall 1).
- Never write a local user folder into a tracked file; write `~/...`. `tests/test_no_local_paths.py` scans every tracked file. This matters because gsd-tools output contains absolute paths, so do not paste it.
- Every change comes with tests, and no test is skipped or weakened. This phase adds no code, and the existing suite is the gate.
- Do only what the ticket asks.
- PRs and comments are in English. No UI change, so PRC-001 media is not needed.
- `/gsd-plan-phase` must list `openspec/changes/<id>/proposal.md`, `design.md` and the delta specs in `<canonical_refs>`. Those paths move to `openspec/changes/archive/<date>-add-collections-and-hybrid-search/` during the archive task. A plan should list the pre-archive paths and note that they move, or list both forms.
- Commands: `uv sync`, `uv run pytest`, `uv run ruff check .`.

## Summary

The work has three parts. Each has a proven precedent and a dry run.

1. **OpenSpec archive.** `openspec archive add-collections-and-hybrid-search --yes` (openspec 1.16.0) runs cleanly in a scratch copy. It creates `openspec/specs/collections/spec.md`, updates `layers`, `semantic-search` and `store`, applies the LAY-002 REMOVED cleanly, and moves the change to `openspec/changes/archive/<today>-add-collections-and-hybrid-search/`. Afterwards strict validation reports **four** warnings, not three. The extra one is the placeholder Purpose of the new `collections` spec. After one Purpose sentence is written, validation reports exactly the three allowed length warnings: EMB-001, STO-001 and STO-002 (16 passed, 2 failed).
2. **GSD archive.** Write the audit, ROADMAP, REQUIREMENTS, MILESTONES, RETROSPECTIVE, PROJECT, STATE and state.json by hand, on the model of 65f5643 (v6.0), with the "close without starting the next milestone" parts of 8b8bf2f and d2057fe (v5.0). Use `git mv` to move phases 38, 39, 39.1 and 40 to `.planning/milestones/v7.0-phases/`. Do not use `gsd-tools milestone complete`. Its dry run shows it would also move the in-flight phase 41 folder, copy ROADMAP.md verbatim with now-broken `openspec/changes/add-collections-and-hybrid-search/` links, and auto-write 21 long accomplishment bullets.
3. **Gates.** With the archive and the moves of 38 to 40 applied in a scratch clone, the full suite passed (`2119 passed, 5 deselected`). No test reads the moved paths at runtime.

**Primary recommendation:** Use one plan with sequential tasks. (1) Tick `tasks.md`, archive, write the collections Purpose. (2) Tick STO-002 and COL-001 to COL-004, then write `v7.0-REQUIREMENTS.md` with `openspec/specs/` paths and remove the live `REQUIREMENTS.md`. (3) `git mv` phases 38, 39, 39.1 and 40, and write `v7.0-ROADMAP.md`. (4) Write the audit (status `tech_debt`), the MILESTONES, RETROSPECTIVE and PROJECT entries. (5) Update STATE.md and state.json. (6) Rewrite ROADMAP.md to shipped-only as the last content task (Pitfall 8). (7) Run the check script and the gates. Do not move the phase 41 folder during execution. Archiving it needs a decision: a post-verification `git mv` commit, or a stated deviation (Open Question 1, Pattern 5).

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Promote delta specs to canonical specs | OpenSpec CLI (`openspec archive`) | Hand edit (one Purpose line, `tasks.md` boxes) | The tool owns the spec merge. Hand-merging could reword requirements. |
| Milestone history (audit, MILESTONES, RETROSPECTIVE, PROJECT) | `.planning/` documents (hand-written) | — | The precedent shape is hand-written, and the tool output does not match it. |
| Phase archive | `git mv` into `.planning/milestones/v7.0-phases/` | `gsd-tools phases clear --archive-version v7.0` (at milestone 8 start) | Byte-identical moves keep the history readable, as v6.0 did. |
| Gate evidence | `openspec validate`, `uv run ruff`, `uv run pytest` | `git diff --name-only` scope check | Acceptance criteria are command results. |

## Standard Stack

No packages are installed. The tools are already present:

| Tool | Version (observed) | Purpose |
|------|-------------------|---------|
| openspec | 1.16.0 (`openspec --version`) `[VERIFIED: local CLI]` | archive and validate |
| uv | 0.13.8 `[VERIFIED: local CLI]` | `uv run ruff check .`, `uv run pytest` |
| gsd-tools | installed under `~/.claude/gsd-core/bin/gsd-tools.cjs` `[VERIFIED: local CLI]` | Use only `find-phase` / `init` checks. Do not use `milestone complete`. |
| gh | available `[VERIFIED: gh pr list worked]` | PR numbers for the audit table |

## Package Legitimacy Audit

Not applicable. This phase installs no external package.

**Packages removed due to [SLOP] verdict:** none
**Packages flagged as suspicious [SUS]:** none

## Q1. `openspec archive` behaviour (dry run, exact output)

Method: copy `openspec/` to a scratch folder, `git init`, commit, then run the archive. The real repo was not touched.

```
$ openspec archive add-collections-and-hybrid-search --yes
Proposal warnings in proposal.md (non-blocking):
  ⚠ Consider splitting changes with more than 10 deltas
Task status: 0/8 tasks
Warning: 8 incomplete task(s) found. Continuing due to --yes flag.

Specs to update:
  collections: create
  layers: update
  semantic-search: update
  store: update
Applying changes to openspec/specs/collections/spec.md:
  + 6 added
Applying changes to openspec/specs/layers/spec.md:
  + 3 added
  ~ 2 modified
  - 1 removed
Applying changes to openspec/specs/semantic-search/spec.md:
  + 4 added
  ~ 1 modified
Applying changes to openspec/specs/store/spec.md:
  ~ 2 modified
Totals: + 13, ~ 5, - 1, → 0
Specs updated successfully.
Change 'add-collections-and-hybrid-search' archived as '2026-12-15-add-collections-and-hybrid-search'.
EXIT=0
```
`[VERIFIED: scratch dry run, this session]`

`git status --short` after the archive:
```
 D openspec/changes/add-collections-and-hybrid-search/{design.md,proposal.md,tasks.md,specs/*/spec.md}
 M openspec/specs/layers/spec.md
 M openspec/specs/semantic-search/spec.md
 M openspec/specs/store/spec.md
?? openspec/changes/archive/2026-12-15-add-collections-and-hybrid-search/
?? openspec/specs/collections/
```

- **LAY-002 REMOVED applies cleanly.** The `layers` spec loses its LAY-002 section ("- 1 removed"). The `layers` spec then passes strict validation.
- **The date prefix is the run date.** The dry run gave `2026-12-15-`. If execution runs on another day, the folder name changes. Plans and checks must glob `openspec/changes/archive/*-add-collections-and-hybrid-search` and never hardcode the date. Links written after the archive must use the real folder name (read it with `ls -d`).
- **Ticking `tasks.md` first** removes the "8 incomplete task(s)" warning. The v6.0 (65f5643) and v5.0 (8b8bf2f) archives ticked every box first. Evidence for each box is in the table below.

### Strict validation after the archive (before any hand edit)
```
✗ spec/collections
  ⚠ [WARNING] overview: Purpose section is still a placeholder rather than a Purpose anyone wrote (the sentence `openspec archive` writes for a new capability, or a `TBD`/`TODO` marker left in its place). Replace it with what this capability is for, editing the main spec directly: a `## Purpose` in a delta is read only when the capability is created, so it cannot replace this one.
✗ spec/embeddings
  ⚠ [WARNING] requirements[0]: Requirement text is very long (>500 characters). ...
✗ spec/store
  ⚠ [WARNING] requirements[0]: Requirement text is very long (>500 characters). ...
  ⚠ [WARNING] requirements[1]: Requirement text is very long (>500 characters). ...
Totals: 15 passed, 3 failed (18 items)
EXIT=1
```
The placeholder text written by the archive is `TBD - created by archiving change add-collections-and-hybrid-search. Update Purpose after archive.` `[VERIFIED: scratch openspec/specs/collections/spec.md line 4]`

### Strict validation after replacing the collections Purpose (proved in scratch)
With the trial sentence "Route each meeting to one collection, link duplicate recordings, and keep one store per collection.":
```
✓ change/add-answers-and-evals
  ℹ [INFO] access/spec.md: Archive would refuse this delta: ...
  ℹ [INFO] mcp/spec.md: Archive would refuse this delta: ...
✓ change/add-enrichment-and-access
✓ spec/api
✓ spec/ci
✓ spec/collections
✓ spec/contributing
✗ spec/embeddings
  ⚠ [WARNING] requirements[0]: Requirement text is very long (>500 characters). ...
✓ spec/index  ✓ spec/ingest  ✓ spec/layers  ✓ spec/mcp  ✓ spec/providers
✓ spec/retrieval-eval  ✓ spec/search  ✓ spec/semantic-search  ✓ spec/sources
✗ spec/store
  ⚠ [WARNING] requirements[0]: Requirement text is very long (>500 characters). ...
  ⚠ [WARNING] requirements[1]: Requirement text is very long (>500 characters). ...
✓ spec/web
Totals: 16 passed, 2 failed (18 items)
EXIT=1
```
`[VERIFIED: scratch dry run]` This is exactly the allowed set: EMB-001 is `embeddings requirements[0]`, and STO-001 and STO-002 are `store requirements[0]` and `[1]`. **`openspec validate` still exits 1.** The acceptance check must assert the failure set, not the exit code (see Validation Architecture).

The INFO lines on `add-answers-and-evals` were already in the baseline. They are not warnings, and that change is out of scope.

Baseline before any change: `Totals: 17 passed, 1 failed (18 items)` (embeddings only) `[VERIFIED: run in worktree]`.

### Evidence for ticking the 8 boxes of `tasks.md`
Box text quoted from `openspec/changes/add-collections-and-hybrid-search/tasks.md:6-17` `[VERIFIED: Read]`:

| Line | Box (verbatim) | Evidence |
|---|---|---|
| 6 | `STO-001, STO-002, LAY-001, LAY-003 (modified), including the \`terms\` table build of SEM-002` | Phase 38, PR #101. The 38-VERIFICATION frontmatter says `status: human_needed`, `score: 21/21 must-haves verified`. The STO-002 query part for `mnv find` came in PR #110. |
| 7 | `LAY-004, LAY-005, LAY-006 (LAY-002 removed)` | Phase 38, PR #101. |
| 8 | ``Fixtures `tests/fixtures/topics.txt` and a synthetic Ukrainian meeting`` | `tests/fixtures/topics.txt` and `tests/fixtures/ukrainian-meeting.txt` exist (`ls`). |
| 9 | ``Check that milestone 5's `mnv eval` thresholds still pass on the new store; report the numbers in the PR`` | The PR #101 body section "Milestone 5 eval on the new store" has a table with hash 0.80 / 1.00 / 0.75 and model2vec 0.95 / 1.00 / 0.80 (`gh pr view 101`). |
| 12 | ``COL-001 to COL-006, `mnv build`, `mnv route`, `mnv review` `` | Phase 39 (PR #103) and phase 39.1 (PR #108). |
| 13 | `README: a worked routing example with two collections; which folders to back up` | README `## Collections and routing` (line 77) and `### What to back up` (line 117). |
| 16 | ``SEM-001 (modified), SEM-002 ranking, SEM-003 to SEM-005, `mnv find`, `mnv show` `` | Phase 40, PR #106. |
| 17 | `README: add this milestone's keys to the configuration table (CFG-001)` | README Configuration table rows such as `layers.window_max_tokens` and `routing.rules[].source` (README lines 55-65). |

## Q2. Tests that read planning or OpenSpec content

Every `openspec/changes/add-collections-and-hybrid-search` mention in `src/` and `tests/` is in a docstring or comment. There are 12 src files and about 19 test files, for example `tests/test_layers.py:3`, `tests/test_gdrive.py:770` and `src/mnv/cli.py:14`. None opens the path. `[VERIFIED: grep this session]`

The only tests that read repo docs at runtime:

| Test | What it reads | Affected by the closeout? |
|---|---|---|
| `tests/test_no_local_paths.py` | every `git ls-files` file, regex `/(?:Users\|home)/(?!<)[A-Za-z0-9._-]+/` | **Yes, for new files.** No new planning file may contain a local user folder. gsd-tools JSON output has absolute paths, so never paste it. |
| `tests/test_eval.py:167-171` | `openspec/changes/add-mcp-retrieval/specs/retrieval-eval/spec.md`, falling back to `openspec/specs/retrieval-eval/spec.md` | No. retrieval-eval is not in this change. |
| `tests/test_config_docs.py:121-122` | `openspec/config.yaml` | No. |
| `tests/test_pr_media_workflow.py:136` | AGENTS.md rule line has no `openspec/changes/` | No. AGENTS.md is unchanged. |
| `tests/test_readme_collections.py` | README | No. README is unchanged. |

Simulation: a scratch `git clone` of HEAD, then the archive, then `git mv` of phases 38, 39, 39.1 and 40 into `.planning/milestones/v7.0-phases/`, then `git add -A`:
- `pytest tests/test_no_local_paths.py tests/test_eval.py tests/test_config_docs.py tests/test_pr_media_workflow.py tests/test_readme_collections.py` gave `41 passed, 2 deselected`.
- Full `pytest -q` gave `2119 passed, 5 deselected in 171.99s`. `[VERIFIED: scratch clone run]`
- Worktree baseline: `uv run ruff check .` gave `All checks passed!`, and `uv run pytest -q` gave `2119 passed, 5 deselected in 178.01s`.

The simulation did not include the new planning documents. The executor must re-run both gates after writing them.

## Architecture Patterns

### System flow
```
tasks.md boxes ticked ──► openspec archive --yes ──► specs/{collections(new),layers,semantic-search,store}
                                   │                         │
                                   ▼                         ▼
              changes/archive/<date>-add-collections-...   collections Purpose placeholder ──► one sentence (hand)
                                   │
                                   ▼
REQUIREMENTS.md (tick STO-002, COL-001..004) ──► milestones/v7.0-REQUIREMENTS.md (openspec/specs paths; LAY-002 → archive path)
                                   │                         └─► live REQUIREMENTS.md removed (v5.0 d2057fe)
ROADMAP.md (v7.0 details) ──► milestones/v7.0-ROADMAP.md (links rewritten) ──► ROADMAP.md = shipped list only
phases/38,39,39.1,40 ──git mv──► milestones/v7.0-phases/   (phase 41 stays live; see Pattern 5)
audit + MILESTONES + RETROSPECTIVE + PROJECT + STATE + state.json
                                   │
                                   ▼
             gates: openspec validate (exact failure set) · ruff · pytest · scope diff
```

### Pattern 1: Shape of each file after closeout

The model is 65f5643 without its "start v7.0" half, plus the v5.0 "no next milestone" lines from 8b8bf2f and d2057fe. `[VERIFIED: git show 65f5643, 8b8bf2f, d2057fe]`

| File | After closeout | Precedent |
|---|---|---|
| `.planning/ROADMAP.md` | Title plus `## Milestones` with only ✅ lines. Add `- ✅ **v7.0 Collections, turn windows and hybrid search** — Phases 38–41 (shipped <date>) — [archive](milestones/v7.0-ROADMAP.md)`. Drop the blank line before it, the 🚧 line, `## v7.0 Phases`, `## Phase Details` and all `<canonical_refs>`. | v5.0 ROADMAP at cf16b14 |
| `.planning/REQUIREMENTS.md` | **Removed** (`git rm`). | d2057fe "remove the completed v5.0 requirement index". `git ls-tree cf16b14 .planning/` has no REQUIREMENTS.md. |
| `.planning/milestones/v7.0-REQUIREMENTS.md` | Header `# Requirements Archive: v7.0 Collections, turn windows and hybrid search`, `**Archived:** <date>`, `**Status:** SHIPPED`, "The current requirement text is in `openspec/specs/`.", `---`, then the 19 lines, all `[x]`, with paths `openspec/specs/<cap>/spec.md`. LAY-002 points at `openspec/changes/archive/<date>-add-collections-and-hybrid-search/specs/layers/spec.md`, because the archive removes it from `openspec/specs/`. | v6.0-REQUIREMENTS.md |
| `.planning/milestones/v7.0-ROADMAP.md` | Copy of the v7.0 part of the current ROADMAP with an `## Overview`. Milestones list with v7.0 ✅ and no archive link on its own line. `## v7.0 Phases` all `[x]`. Phase details for 38, 39, 39.1, 40 and 41. Links rewritten (Pattern 4). | v6.0-ROADMAP.md |
| `.planning/milestones/v7.0-MILESTONE-AUDIT.md` | See Pattern 2. | v6.0 audit |
| `.planning/milestones/v7.0-phases/` | 38, 39, 39.1 and 40 moved byte-identical (`git mv`, no content edits). | 65f5643 (renames with 0 changed lines) |
| `.planning/MILESTONES.md` | New top entry `## v7.0 Collections, turn windows and hybrid search (Shipped: <date>)` with **Delivered**, **Phases completed:** `5 phases (38–41), <N> plans` (see Pitfall 5), **Key accomplishments** (3–5 bullets, behaviour words and command names, no SHALL text), **Closeout:** status, link to the audit, PRs, debt, then `---`. | v6.0 entry |
| `.planning/RETROSPECTIVE.md` | New top section `## Milestone v7.0 — Collections, turn windows and hybrid search` with "Shipped …", `### What worked`, `### What took longer`, `### Lesson`. | v6.0 section |
| `.planning/PROJECT.md` | Add a `**v7.0 …** shipped <date>.` paragraph at the top of `## Current State`, linking `milestones/v7.0-ROADMAP.md`, `milestones/v7.0-REQUIREMENTS.md` and `../openspec/changes/archive/<date>-add-collections-and-hybrid-search/proposal.md`. Replace `## Current Milestone: v7.0 …` and its link into `openspec/changes/add-collections-and-hybrid-search/` with `## Next milestone` / `Awaiting milestone planning.` Footer `*Last updated: <date> after milestone v7.0*`. Do not name milestone 8 as started. | 8b8bf2f PROJECT.md |
| `.planning/STATE.md` | Frontmatter: `milestone: v7.0`, `status: Awaiting next milestone` (v5.0 wording), `stopped_at: Milestone v7.0 completed and archived`, progress showing all v7.0 phases complete. `## Current Position` shows `Phase: Milestone v7.0 complete` / `Plan: —` / `Status: Awaiting next milestone`. Keep Decisions. Add a quick-task row status for 261215-3w1 if desired. Add rows to `## Deferred Items` (Pattern 2 debt). Operator Next Steps: "Start the next milestone with /gsd-new-milestone". Drop the stale "Plan phase 38" line. | 8b8bf2f STATE.md |
| `.planning/state.json` | `"phases": []`, `next` → `/gsd-new-milestone` ("Milestone v7.0 is complete and archived"). | 8b8bf2f state.json |
| `.planning/WINDOWS.md`, `config.json` | Unchanged. | 65f5643 |

### Pattern 2: Audit content (facts verified this session)

Phase to PR mapping, from `gh pr list --state all` and `git log --first-parent main` `[VERIFIED]`. Verification values are quoted from the frontmatter lines 4-5 of each file:
- `38-VERIFICATION.md:4-5`: `status: human_needed` / `score: 21/21 must-haves verified`
- `39-VERIFICATION.md:4-5`: `status: passed` / `score: 8/8 must-haves verified`
- `39.1-VERIFICATION.md:4-5`: `status: human_needed` / `score: 29/30 must-haves verified`
- `40-VERIFICATION.md:4-5`: `status: human_needed` / `score: 24/24 must-haves verified`

`[VERIFIED: Read]` The v6.0 audit frontmatter that serves as the model is `status: tech_debt`, with `scores:` / `requirements: 21/21` / `phases: 6/6` and a `tech_debt:` list of `- phase:` / `items:` (`v6.0-MILESTONE-AUDIT.md:1-16`, `[VERIFIED: Read]`).

| Phase | Requirement IDs (current ROADMAP) | PR (merge commit) | Verification (frontmatter) | Plans |
|---|---|---|---|---|
| 38 | STO-001, STO-002, LAY-001, LAY-002 (removed), LAY-003 to LAY-006, SEM-002 (terms build) | #101 (e495b81) | human_needed, 21/21 | 8 |
| 39 | COL-001 to COL-006 | #103 (962c4fc) | passed, 8/8 | 8 |
| 39.1 | COL-005, COL-006 | #108 (0a37d96) | human_needed, 29/30 | 4 |
| 40 | SEM-001 to SEM-005 | #106 (3dfac17) | human_needed, 24/24 | 5 |
| 41 | none (closeout) | this closeout PR, ticket #111 (the number is not known when the files are written; see Open Question 1) | this phase's VERIFICATION | this phase's plans |

Non-phase v7.0 work for the audit text:
- Quick task 261215-3w1 (ticket #107, STO-002 `mnv find` prefix refusal) is PR #110 (6d10da7).
- Docs-only PRs #102 and #109 changed AGENTS.md rules.

Requirement status, with 19 IDs in the current REQUIREMENTS.md `[VERIFIED: Read .planning/REQUIREMENTS.md:3-21]`:
- Unticked now: STO-002 (line 4) and COL-001, COL-002, COL-003, COL-004 (lines 11-14).
- COL-001 to COL-004: tick them. 39-VERIFICATION.md lines 175-178 read `| COL-001 | ... | SATISFIED |`, `| COL-002 | ... | SATISFIED |`, `| COL-003 | ... | SATISFIED |`, `| COL-004 | ... | SATISFIED |` `[VERIFIED: Read 39-VERIFICATION.md:171-181]`.
- STO-002: tick it, with debt recorded. Its scenarios are covered: phase 38 covers ingest and the 40-04 model case, and PR #110 covers the `mnv find` prefix refusal (261215-3w1-SUMMARY "status: complete"). But the 261215-3w1 SUMMARY "Follow-up ticket idea" says the MCP query paths (`make_query_embedder` in `src/mnv/mcp_query.py`, `_prepare_store_embedder` in `src/mnv/mcp_query_safety.py` with `src/mnv/mcp_embed_worker.py`) do not compare prefixes yet. **No open issue tracks this** (`gh issue list --state open`: #111, #105, #96, #88, #82, #81, #80, #42). `[ASSUMED]` that the owner accepts tick-plus-debt, as v6.0 did for the phase 36 gap. See Open Question 2.
- Scores: `requirements: 19/19` (LAY-002 counts as delivered by its removal, phase 38 criterion 9). `phases: 5/5` if phase 41 is counted, or `4/4` for the implementation phases only (Open Question 3).

Audit frontmatter `status: tech_debt` with `tech_debt` items:
1. **STO-002 MCP prefix check.** Phases 38, 40 and quick task 261215-3w1. No issue yet.
2. **#105.** A Google Doc renamed to a `.txt` title (probe P9). This is the reason phase 39.1 is 29/30. 39.1-VERIFICATION frontmatter says it was "filed as #105 (operator decision ...)".
3. **Leftover-WAL advisory from phase 39.** A crashed writer's committed WAL is folded in by `mnv route --dry-run`. 39-VERIFICATION line 64 says "no test covers it". This is optional and advisory only.

`## Open items` lists the human-review items: the judgment-tier prohibitions in 38, 39.1 and 40 (40 has 4, including P2 on STO-002). `## Closeout checks` gives the gate outputs. Copy the v6.0 paragraph shape for the accepted strict warnings, citing the ticket #111 acceptance text and #96. Open issues outside the milestone stay open: #42, #80, #81, #82, #88, #96, #105.

### Pattern 3: v7.0-REQUIREMENTS.md lines (titles only, no requirement text)
Take IDs and titles verbatim from current `.planning/REQUIREMENTS.md:3-21` and change only the box (`[x]`) and the path:
- STO-*: `openspec/specs/store/spec.md`
- LAY-001, LAY-003 to LAY-006: `openspec/specs/layers/spec.md`
- LAY-002: `openspec/changes/archive/<date>-add-collections-and-hybrid-search/specs/layers/spec.md`
- COL-*: `openspec/specs/collections/spec.md`
- SEM-*: `openspec/specs/semantic-search/spec.md`

### Pattern 4: Link rewriting

| Where | Old target | New target |
|---|---|---|
| v7.0-ROADMAP.md (now in `.planning/milestones/`) | `../openspec/changes/add-collections-and-hybrid-search/tasks.md` | `../../openspec/changes/archive/<date>-add-collections-and-hybrid-search/tasks.md` |
| v7.0-ROADMAP.md scenario links | `../openspec/changes/add-collections-and-hybrid-search/specs/<cap>/spec.md#requirement-…` | `../../openspec/specs/<cap>/spec.md#requirement-…`. The anchors are unchanged because the headings are copied. The LAY-002 link goes to the archived delta. |
| v7.0-ROADMAP.md `<canonical_refs>` | `openspec/changes/add-collections-and-hybrid-search/...` | `openspec/changes/archive/<date>-add-collections-and-hybrid-search/...` (repo-root relative, as in v6.0-ROADMAP) |
| v7.0-ROADMAP.md other relative links (`phases/...`) | — | Check each with the link check in Validation Architecture. |
| PROJECT.md | `../openspec/changes/add-collections-and-hybrid-search/proposal.md` | archive path |
| ROADMAP.md, REQUIREMENTS.md | many | gone (ROADMAP is rewritten, REQUIREMENTS is removed) |
| Phase files in v7.0-phases, quick task files, STATE.md decisions | historical links | **Do not edit.** v6.0 (65f5643) moved phase files with 0 changed lines. These are history records. |

`openspec/changes/add-enrichment-and-access/tasks.md:3` names `add-collections-and-hybrid-search` as a prerequisite. That is the milestone-8 change, and the plan must not edit it.

### Pattern 5: Phase archive and the in-flight phase 41

Two approaches were tried:

- **`gsd-tools milestone complete v7.0 --dry-run`** on a scratch copy of `.planning/` gave `"phases": 5, "plans": 25`, 21 auto-generated accomplishment bullets, and `would_archive.phases` = `38-…`, `39-…`, `39.1-…`, `40-…`, **`41-close-milestone-v7-0-ticket-111`**, plus a verbatim ROADMAP copy and a STATE rewrite. A real run needs `--confirm` and is irreversible. **Do not use it.** It moves the folder this phase is executing from, and its output does not match the precedent shape.
- **Lookup tests in scratch:**
  - With the ROADMAP reduced to shipped lines only and 41 still in `.planning/phases/`, `init phase-op 41`, `init execute-phase 41` and `init verify-work 41` all return `phase_found: true` with the live phase_dir.
  - With 41 also moved to `milestones/v7.0-phases/`, they fall back to the archived dir.
  - With the old ROADMAP still listing 41 and the folder moved, `init phase-op` gave `phase_dir: null`. `[VERIFIED: scratch]`

**Recommendation (needs a decision, Open Question 1):**
- Archive 38, 39, 39.1 and 40 with `git mv` inside the plan.
- Do not move `.planning/phases/41-close-milestone-v7-0-ticket-111/` during execution. The executor writes its SUMMARY there, and the verifier and ship step run after it.
- Ticket scope item 2 ("any later v7.0 phase … the phase archive") covers phase 41. There are two ways to meet it:
  - **(a)** Add a last step after verification passes. It runs `git mv` on the phase 41 folder into `milestones/v7.0-phases/` and commits it as its own commit. GSD lookups still resolve the phase there once ROADMAP.md is shipped-only (tested above). This step falls outside the executor's run, so a person or the harness finalize step must own it.
  - **(b)** Leave the folder in this PR. Record in STATE.md Operator Next Steps that the milestone-8 start sweeps it in with `gsd-tools phases clear --confirm --archive-version v7.0`. `phases clear` archives every leftover phase dir into `milestones/<label>-phases/` and adds a `.1` suffix when the name exists. This is a deviation from the ticket scope, and the audit must say so.
- In both cases, the v7.0-ROADMAP and the audit list phase 41.

The harness flow for phases 38 to 40 never ran `phase complete`: the current ROADMAP still shows `- [ ] Phase 38` … `- [ ] Phase 40`. The risk is low that a later flow step rewrites the closed ROADMAP or STATE. Even so, the final check re-asserts both files after the flow. `[ASSUMED]` what `phase complete 41` would write. Its ROADMAP writes are scoped to the current milestone's `- [ ] Phase N` checklist line, which will not exist. The probe stopped at the verification gate.

### Anti-Patterns to Avoid
- **Hand-merging delta specs into `openspec/specs/`.** Use `openspec archive`. Do not edit requirement text, even to fix the three length warnings.
- **Writing requirement sentences into the audit, MILESTONES or RETROSPECTIVE.** Cite ID and title only.
- **Hardcoding `2026-12-15-` in plan checks.** Glob it.
- **Moving phase 41 mid-execution.**
- **Re-indexing for milestone 8.** That means no new REQUIREMENTS.md, no 🚧 line and no PROJECT "Current Milestone".

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Promoting deltas to specs | manual copy of ADDED/MODIFIED/REMOVED blocks | `openspec archive add-collections-and-hybrid-search --yes` | The tool applies MODIFIED and REMOVED exactly and moves the change with its date. |
| Moving phase dirs | copy + delete | `git mv` | Keeps the rename history, as 65f5643 did. |
| PR numbers | guessing | `gh pr list --state all` / `git log --first-parent main` | Already resolved above. |
| Checking the allowed warning set | reading by eye | the script in Validation Architecture | The exit code is 1 even when the result is correct. |

## Runtime State Inventory

| Category | Items Found | Action Required |
|----------|-------------|------------------|
| Stored data | None. No database or store holds planning or openspec paths. Verified: `src/` reads no `openspec/` or `.planning/` path, and grep hits are docstrings only. | none |
| Live service config | The GitHub issue #111 label `harness:in-progress` is managed by the harness. Issue #96 stays open. No other issue changes. | none (the harness owns the labels) |
| OS-registered state | None. Verified: there is no cron, launchd or hook tied to these paths in the repo. | none |
| Secrets/env vars | None. | none |
| Build artifacts | `uv run` created `.venv` in the worktree (gitignored; `git status` clean). Git tags: `v2.0`, `v3.0`, `v4.0`, `v5.0` exist and there is **no `v6.0` tag**, although `config.json` says `"create_tag": true`. | Decide on tagging (Open Question 5). Recommended: no tag in this PR. |

## Common Pitfalls

### Pitfall 1: The fourth strict warning (collections Purpose)
**What goes wrong:** After the archive, `spec/collections` fails on the placeholder Purpose. The ticket allows only the three length warnings.
**How to avoid:** Replace the placeholder line in `openspec/specs/collections/spec.md` with one sentence on what the capability is for. 65f5643 did the same for nine specs ("Write a Purpose for the nine specs that still had the archive placeholder"). The Purpose is the spec overview, not requirement text. The wording is the planner's choice. The trial sentence above validated.
**Warning signs:** The `Totals:` line shows 3 failed.

### Pitfall 2: `openspec validate` exit code
It exits 1 even in the accepted state. Do not gate on `$? -eq 0`. Gate on the exact failure list.

### Pitfall 3: Local user paths in new files
gsd-tools, `openspec` and pytest output can contain absolute home paths. `tests/test_no_local_paths.py` fails the suite. Write repo-relative paths only.

### Pitfall 4: Broken relative links after moving the ROADMAP
`.planning/ROADMAP.md` links use `../openspec/...`. The same links in `.planning/milestones/v7.0-ROADMAP.md` need `../../openspec/...`. v6.0-ROADMAP.md shows the pattern.

### Pitfall 5: Plan count
Phases 38 to 40 have 25 plans (8 + 8 + 4 + 5) `[VERIFIED: ls *-PLAN.md]`. Phase 41 adds its own plans. Write the final number after phase 41 planning is known, for example 26 with one plan.

### Pitfall 6: Range wording
The shipped line, MILESTONES and v7.0-ROADMAP must use the same range. Recommended: "Phases 38–41". The audit maps every phase, so it includes 41. v5.0 excluded only an empty placeholder phase.

### Pitfall 7: STATE.md and a later flow step
Something may rewrite STATE.md after execution. The final verification must re-read ROADMAP.md and STATE.md (checks 3a, 3b and 6).

### Pitfall 8: The ROADMAP rewrite removes phase 41's goal from GSD lookups
**What goes wrong:** On the current ROADMAP, `gsd-tools roadmap get-phase 41` returns `"found": true` with the goal and section. On the shipped-only ROADMAP (scratch), it returns `{"found": false, "phase_number": "41"}`. `init phase-op 41` then reports `phase_name` as the folder slug. The verifier can then no longer read the phase goal from ROADMAP.md. `[VERIFIED: scratch probe]`
**How to avoid:** Make the ROADMAP.md rewrite the last content task of the plan. Put the goal and every acceptance check in the plan's `must_haves`, quoting the ticket criteria. The goal and details of phase 41 also live in `milestones/v7.0-ROADMAP.md`, which the verifier can read.

## Code Examples

### Archive sequence
```bash
# 1. tick the 8 boxes (only "- [ ]" -> "- [x]" in tasks.md lines 6-17)
sed -i '' 's/^- \[ \]/- [x]/' openspec/changes/add-collections-and-hybrid-search/tasks.md   # BSD sed on macOS
# 2. archive
openspec archive add-collections-and-hybrid-search --yes
ARCH=$(ls -d openspec/changes/archive/*-add-collections-and-hybrid-search)
# 3. replace the placeholder Purpose line in openspec/specs/collections/spec.md (Edit tool)
# 4. move the finished phases
mkdir -p .planning/milestones/v7.0-phases
for d in 38-store-format-2-windows-and-segments 39-collections-routing-and-duplicates \
         39.1-fix-duplicate-links-after-build-for-unreadable-kept-meetings 40-keyword-and-hybrid-search; do
  git mv ".planning/phases/$d" ".planning/milestones/v7.0-phases/$d"
done
git rm .planning/REQUIREMENTS.md   # after v7.0-REQUIREMENTS.md is written
```
Phase dir names are from `ls .planning/phases` `[VERIFIED]`.

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| v5.0: close, then a separate PR to start | v6.0: close and start in one PR (#97) | 2026-12-14 | Ticket #111 asks for the v5.0 half only (no milestone 8). |
| Archive left 9 placeholder Purposes (v1.0 to v5.0) | Write a Purpose at archive time (65f5643) | 2026-12-14 | Needed again for `collections`. |

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | The owner accepts ticking STO-002 with the MCP prefix gap recorded as tech debt and no new issue. | Pattern 2 | The audit status or requirement tick needs a change. Alternative: leave STO-002 `[ ]` in v7.0-REQUIREMENTS and say so in the audit. |
| A2 | Phase 41's own folder may stay in `.planning/phases/` until milestone 8 starts. This deviates from ticket scope item 2. | Pattern 5 | Scope item 2 is not met. Use option (a): a post-verification `git mv` commit outside the executor's run. |
| A3 | `phase complete 41`, if any flow step runs it, does not break the closed ROADMAP or STATE. | Pattern 5 | Re-assert both files at the end (Validation checks 3a, 3b and 6). |
| A4 | Writing one Purpose sentence in `openspec/specs/collections/spec.md` is allowed under "GSD never edits openspec/". | Pitfall 1 | Without it, acceptance criterion 1 fails. The precedent is 65f5643. |

## Open Questions (RESOLVED)

1. **Phase 41 folder (A2). This one is a decision, not a default.**
   - Known: ticket scope item 2 covers "any later v7.0 phase" in "the phase archive". The executor cannot move its own folder mid-run (Pattern 5).
   - Options: (a) a separate post-verification `git mv` commit, or (b) leave the folder and let milestone 8 sweep it, recording the deviation in the audit.
   - Recommendation: (a) if the harness or a person can run a step after verification; otherwise (b), with the deviation stated.
   - RESOLVED: orchestrator decision 1. The phase 41 folder moves into `.planning/milestones/v7.0-phases/` with `git mv` as the last task of plan 41-04 (Task 3), after every other check passed, and `find-phase 41` must print the archived path.
2. **Phase 41 PR number in the audit.**
   - Known: the PR does not exist when the files are written. The next free number is probably #112, but that is not certain.
   - Recommendation: write "this closeout PR (ticket #111)" in the audit row and in MILESTONES. Do not guess a number.
   - RESOLVED: orchestrator decision 3. The audit row for phase 41 says "this closeout PR (ticket #111)" (plan 41-02 Task 1).
3. **STO-002 tick (A1).** Recommendation: tick it and record the debt (as v6.0 did for phase 36). Name the MCP prefix follow-up in STATE Deferred Items as "no issue yet".
   - RESOLVED: orchestrator decision 2. STO-002 and COL-001 to COL-004 are ticked (plan 41-01 Task 2). The MCP prefix gap and #105 are recorded as tech debt in the audit (plan 41-02) and in STATE.md Deferred Items (plan 41-04).
4. **Audit score for phases.** Recommendation: `phases: 5/5` and range 38–41, because 41 is a v7.0 roadmap phase.
   - RESOLVED: orchestrator decision 4. The range is "Phases 38–41" and the audit scores phases 5/5.
5. **Git tag `v7.0`.** `create_tag: true`, but v6.0 was not tagged, and a tag on a lane branch would point at a pre-merge commit. Recommendation: no tag in this phase. Mention in the audit or STATE that a person may tag the merge commit.
   - RESOLVED: orchestrator decision 5. No git tag. The audit and STATE.md say a person may tag the merge commit.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| openspec CLI | archive, validate | ✓ | 1.16.0 | — |
| uv | ruff, pytest | ✓ | 0.13.8 | — |
| gh | PR numbers | ✓ | authenticated (pr list worked) | `git log --first-parent main` |
| node + gsd-tools | optional `find-phase` checks | ✓ | — | — |

No missing dependencies.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest (via `uv run`), ruff, openspec CLI 1.16.0 |
| Config file | `pyproject.toml` (existing) |
| Quick run command | `uv run pytest -q tests/test_no_local_paths.py tests/test_eval.py tests/test_config_docs.py` (about 6 s) |
| Full suite command | `uv run ruff check . && uv run pytest -q` (about 3 min; baseline 2119 passed, 5 deselected) |

### Acceptance criterion → check ID

| Check ID | Ticket criterion / guard |
|---|---|
| 1a | strict validation fails only on the EMB-001, STO-001, STO-002 length warnings (`Totals: 16 passed, 2 failed (18 items)`) |
| 1b | change is under `openspec/changes/archive/`; collections spec has a real Purpose |
| 1c | `openspec/specs/` equals a fresh archive of `origin/main`, except the one Purpose line (no requirement text changed) |
| 1d | the 8 `tasks.md` boxes are ticked |
| 2a | MILESTONES.md has one v7.0 entry, at the top |
| 2b | `v7.0-MILESTONE-AUDIT.md`, `v7.0-REQUIREMENTS.md`, `v7.0-ROADMAP.md` exist |
| 2c | the audit maps phases 38, 39, 39.1, 40, 41 and PRs #101, #103, #108, #106 |
| 2d | the requirement index has 19 ticked IDs, no SHALL/MUST, no live change path |
| 2e | phases 38, 39, 39.1, 40 are in `milestones/v7.0-phases/` and not live |
| 3a, 3b | ROADMAP shows v7.0 shipped; no 🚧, no phase details, no open box, no live change link |
| 3c | live REQUIREMENTS.md removed; PROJECT.md has no current milestone |
| 4a, 4b | `uv run ruff check .` gives `All checks passed!`; `uv run pytest -q` passes with 0 failed (at least 2119 passed) |
| 5, 8 | no product code changed; milestone-8 changes untouched |
| 6 | STATE.md is closed (re-run at the very end of the flow) |
| 7 | relative links in the new and edited planning files resolve |
| 9 | `git diff --check` is clean |

Run the script below from the repo root after execution, then run 4a and 4b. No `FAIL` line means every check passed. The script was tested in a scratch clone with the archive, the Purpose fix, the ticks and the phase moves applied, before any planning file was written:
- 1a, 1b, 1c, 1d, 2e, 5, 8 and 9 printed no FAIL.
- 2a to 3c, 6 and 7 printed FAIL, as expected, because those files were not written yet.
- Check 7 listed the 27 now-broken `../openspec/changes/add-collections-and-hybrid-search/...` links in the old ROADMAP.md, plus the PROJECT.md proposal link. This confirms Pitfall 4. `[VERIFIED: scratch run]`

```bash
#!/usr/bin/env bash
# Phase 41 closeout checks. Run from the repo root. Prints "FAIL <id> ..." lines; no FAIL means OK.
set -u
fail() { echo "FAIL $*"; }
ARCH=$(ls -d openspec/changes/archive/*-add-collections-and-hybrid-search 2>/dev/null | head -1)

# 1a strict validation: exactly the three allowed length warnings
out=$(openspec validate --all --strict 2>&1)
echo "$out" | grep -q 'Totals: 16 passed, 2 failed (18 items)' || fail 1a totals
[ "$(echo "$out" | grep -c '^✗')" = 2 ] || fail 1a failed-count
echo "$out" | grep -q '^✗ spec/embeddings' || fail 1a embeddings
echo "$out" | grep -q '^✗ spec/store' || fail 1a store
[ "$(echo "$out" | grep -c 'WARNING')" = 3 ] || fail 1a warning-count
[ "$(echo "$out" | grep -c 'very long (>500')" = 3 ] || fail 1a length-warnings

# 1b change archived, collections spec has a real Purpose
[ -n "$ARCH" ] || fail 1b no-archive-dir
[ ! -e openspec/changes/add-collections-and-hybrid-search ] || fail 1b live-change-left
[ -f openspec/specs/collections/spec.md ] || fail 1b no-collections-spec
! grep -q '^TBD' openspec/specs/collections/spec.md || fail 1b placeholder-purpose

# 1c specs equal a fresh archive of origin/main, except the collections Purpose line
tmp=$(mktemp -d)
git archive origin/main openspec | tar -x -C "$tmp"
( cd "$tmp" && openspec archive add-collections-and-hybrid-search --yes >/dev/null 2>&1 ) || fail 1c fresh-archive
d=$(diff -r "$tmp/openspec/specs" openspec/specs)
[ "$(echo "$d" | grep -c '^[<>]')" = 2 ] || { fail 1c spec-diff; echo "$d"; }
echo "$d" | grep -q '^< TBD - created by archiving change add-collections-and-hybrid-search' || fail 1c purpose-only
rm -rf "$tmp"

# 1d all 8 task boxes ticked
[ -n "$ARCH" ] && ! grep -q '^- \[ \]' "$ARCH/tasks.md" || fail 1d unticked
[ -n "$ARCH" ] && [ "$(grep -c '^- \[x\]' "$ARCH/tasks.md")" = 8 ] || fail 1d count

# 2a MILESTONES entry at the top
[ "$(grep -c '^## v7.0' .planning/MILESTONES.md)" = 1 ] || fail 2a count
head -5 .planning/MILESTONES.md | grep -q '^## v7.0' || fail 2a not-top

# 2b archive files
for f in MILESTONE-AUDIT REQUIREMENTS ROADMAP; do
  [ -f ".planning/milestones/v7.0-$f.md" ] || fail 2b "$f"
done

# 2c audit maps every phase to a PR
A=.planning/milestones/v7.0-MILESTONE-AUDIT.md
for p in 38 39 39.1 40 41; do grep -qE "^\| *$p *\|" "$A" || fail 2c "phase $p"; done
for pr in '#101' '#103' '#108' '#106'; do grep -q "$pr" "$A" || fail 2c "$pr"; done

# 2d requirement index: 19 ticked IDs, no requirement text, no live change path
R=.planning/milestones/v7.0-REQUIREMENTS.md
[ "$(grep -c '^- \[x\] \*\*' "$R")" = 19 ] || fail 2d count
! grep -q '^- \[ \]' "$R" || fail 2d unticked
! grep -Eq 'SHALL|MUST' "$R" || fail 2d requirement-text
! grep -q 'openspec/changes/add-collections-and-hybrid-search' "$R" || fail 2d live-path

# 2e finished phases archived
for p in 38 39 39.1 40; do
  ls -d .planning/milestones/v7.0-phases/$p-* >/dev/null 2>&1 || fail 2e "missing $p"
  [ -z "$(ls -d .planning/phases/$p-* 2>/dev/null)" ] || fail 2e "still live $p"
done

# 3a/3b ROADMAP: v7.0 shipped, no active milestone
grep -q '^- ✅ \*\*v7.0 .*shipped.*(milestones/v7.0-ROADMAP.md)' .planning/ROADMAP.md || fail 3a shipped-line
! grep -q '🚧' .planning/ROADMAP.md || fail 3b active-marker
! grep -q '^### Phase' .planning/ROADMAP.md || fail 3b phase-details
! grep -q '^- \[ \]' .planning/ROADMAP.md || fail 3b open-box
! grep -q 'openspec/changes/add-' .planning/ROADMAP.md || fail 3b live-change-link

# 3c live REQUIREMENTS removed; PROJECT has no current milestone
[ ! -e .planning/REQUIREMENTS.md ] || fail 3c requirements-left
! grep -q '^## Current Milestone' .planning/PROJECT.md || fail 3c project-current
! grep -q 'changes/add-collections-and-hybrid-search/' .planning/PROJECT.md || fail 3c project-link

# 5 and 8 scope
[ -z "$(git diff --name-only origin/main...HEAD -- src tests README.md pyproject.toml uv.lock)" ] || fail 5 product-code
[ -z "$(git diff --name-only origin/main...HEAD -- openspec/changes/add-enrichment-and-access openspec/changes/add-answers-and-evals)" ] || fail 8 milestone-8

# 6 STATE closed
grep -q '^status: Awaiting next milestone' .planning/STATE.md || fail 6 status
grep -q '^milestone: v7.0' .planning/STATE.md || fail 6 milestone

# 7 relative links in new and edited planning files resolve
python3 - <<'PY' || fail 7 links
import re, sys, pathlib
files = [".planning/ROADMAP.md", ".planning/PROJECT.md", ".planning/MILESTONES.md",
         ".planning/milestones/v7.0-ROADMAP.md", ".planning/milestones/v7.0-MILESTONE-AUDIT.md",
         ".planning/milestones/v7.0-REQUIREMENTS.md"]
bad = []
for f in files:
    p = pathlib.Path(f)
    if not p.exists():
        continue
    for target in re.findall(r"\]\(([^)\s]+)\)", p.read_text(encoding="utf-8")):
        if target.startswith(("http://", "https://", "#", "mailto:")):
            continue
        path = target.split("#", 1)[0]
        if path and not (p.parent / path).exists():
            bad.append(f"{f}: {target}")
print("\n".join(bad))
sys.exit(1 if bad else 0)
PY

# 9 whitespace
[ -z "$(git diff --check origin/main...HEAD)" ] || fail 9 whitespace
```

### Sampling Rate
- **Per task commit:** `openspec validate --all --strict` (check 1a) and the quick pytest command.
- **Plan end:** the whole check script, then 4a and 4b.
- **Phase gate:** the full suite (4a, 4b) green, and checks 3a, 3b and 6 re-run after the last flow step, before `/gsd-verify-work`.

### Wave 0 Gaps
None. The existing test infrastructure covers the gates, and this phase adds no code or test.

## Security Domain

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | — |
| V3 Session Management | no | — |
| V4 Access Control | no | — |
| V5 Input Validation | no (docs only) | — |
| V6 Cryptography | no | — |
| V8 Data Protection (information leakage) | yes | `tests/test_no_local_paths.py`; no secrets or tokens in planning files |

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Local user name leaked through absolute paths pasted from tool output | Information disclosure | Repo-relative paths only; the test scans every tracked file |
| Requirement drift (closeout rewording specs) | Tampering | Only `openspec archive` writes specs; check 1c diffs against a fresh archive |

## Sources

### Primary (HIGH confidence)
- Scratch dry runs this session: `openspec archive` and `validate` (before and after the Purpose fix), and `gsd-tools milestone complete v7.0 --dry-run`, `find-phase`, `init phase-op|execute-phase|verify-work` in three layouts.
- Scratch clone with the archive and the phase moves: full `pytest` gave 2119 passed.
- `git show` 65f5643, 7e0c1aa, 8b8bf2f, d2057fe; `git ls-tree cf16b14 .planning/`; `git tag -l`.
- Files read: `.planning/{ROADMAP,REQUIREMENTS,STATE,PROJECT,MILESTONES,RETROSPECTIVE}.md`, `.planning/state.json`, `.planning/config.json`, `.planning/milestones/v6.0-*`, `v5.0-MILESTONE-AUDIT.md`, `openspec/changes/add-collections-and-hybrid-search/{tasks,proposal}.md`, the 39-VERIFICATION requirements table, the 38/39/39.1/40-VERIFICATION frontmatter, the 261215-3w1 SUMMARY, the 261214-c7m PLAN, `tests/test_no_local_paths.py`, and `tests/test_eval.py:167-171`.
- `gh pr list --state all`, `gh issue list`, `gh issue view 96`, `gh issue view 111`, `gh pr view 101`.

### Secondary
- The `~/.claude/gsd-core/bin/lib/milestone.cjs` and `phase.cjs` source (reading the dry-run, `phases clear` and `phase complete` behaviour).

## Metadata

**Confidence breakdown:**
- OpenSpec archive and validation: HIGH. Run end to end in scratch.
- File shapes: HIGH. Taken from three precedent commits.
- Phase 41 handling and `phase complete` side effects: MEDIUM. Lookups were tested, and the `phase complete` write path is assumed.

**Research date:** 2026-12-15
**Valid until:** until the next openspec CLI upgrade or the next merge to main. The archive date prefix changes daily.
