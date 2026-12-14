---
task: 261214-c7m
ticket: 95
verified: 2026-12-14T03:12:40Z
status: passed
score: 4/4 acceptance criteria verified (plus 3/3 extra checks)
covered_files:
  - ".planning/MILESTONES.md"
  - ".planning/PROJECT.md"
  - ".planning/REQUIREMENTS.md"
  - ".planning/RETROSPECTIVE.md"
  - ".planning/ROADMAP.md"
  - ".planning/STATE.md"
  - ".planning/milestones/v6.0-MILESTONE-AUDIT.md"
  - ".planning/milestones/v6.0-REQUIREMENTS.md"
  - ".planning/milestones/v6.0-ROADMAP.md"
  - ".planning/quick/261214-c7m-close-v6-0-and-start-v7-0/261214-c7m-PLAN.md"
  - ".planning/quick/261214-c7m-close-v6-0-and-start-v7-0/261214-c7m-REVIEW.md"
  - ".planning/quick/261214-c7m-close-v6-0-and-start-v7-0/261214-c7m-SUMMARY.md"
  - ".planning/state.json"
  - "openspec/changes/archive/2026-12-14-add-providers-and-readers/tasks.md"
  - "openspec/specs/api/spec.md"
  - "openspec/specs/ci/spec.md"
  - "openspec/specs/contributing/spec.md"
  - "openspec/specs/embeddings/spec.md"
  - "openspec/specs/index/spec.md"
  - "openspec/specs/ingest/spec.md"
  - "openspec/specs/providers/spec.md"
  - "openspec/specs/search/spec.md"
  - "openspec/specs/sources/spec.md"
  - "openspec/specs/web/spec.md"
covered_digest: "v4:sha256:31e20eef65bebccd26303c669b66fd1eb0f60a2edff09edb32545d60f275905b"
behavior_unverified: 0
overrides_applied: 0
---

# Quick task 261214-c7m (ticket #95): close v6.0, start v7.0 — verification

**Goal:** Close milestone v6.0 (audit, archive the OpenSpec change `add-providers-and-readers`, archive the GSD milestone) and start milestone v7.0 (requirement index and a three-phase roadmap for `add-collections-and-hybrid-search`). Planning and OpenSpec files only.
**Verified:** 2026-12-14T03:12:40Z, branch `harness/20261214-021519-9eace4/t95` at HEAD `86453cc`, against base `ho/20261214-021519-9eace4` = `897644c`.
**Status:** passed
**Re-verification:** No. This report replaces a stale record of commit `d8bb9e1`.
**Method:** The verifier ran every command below on HEAD. SUMMARY.md and REVIEW.md claims were not used as evidence. Commands ran from the repository root; scratchpad paths are shortened to `<scratch>`.

The PLAN.md has no `must_haves`, no prohibitions and no `<human-check>` blocks, so the checks are the four ticket acceptance criteria and the three extra checks the verification request named.

## Verdicts

| # | Check (as the ticket states it) | Verdict |
| --- | --- | --- |
| 1 | `openspec validate --all --strict` passes, except the one length warning on EMB-001 in `openspec/specs/embeddings/spec.md`; `add-providers-and-readers` is under `openspec/changes/archive/` | VERIFIED |
| 2 | `.planning/MILESTONES.md` has a v6.0 entry; `v6.0-MILESTONE-AUDIT.md`, `v6.0-REQUIREMENTS.md` and `v6.0-ROADMAP.md` exist | VERIFIED |
| 3 | ROADMAP.md shows v7.0 active with phases 38, 39, 40, one per task group in order; REQUIREMENTS.md lists every v7.0 ID once, with spec path, no requirement text | VERIFIED |
| 4 | `uv run ruff check .` and `uv run pytest` pass | VERIFIED |
| A | No product code (`src/`, `tests/`) changed vs base | VERIFIED |
| B | The v6.0 audit records the accepted EMB-001 warning | VERIFIED |
| C | Issues #42 #80 #81 #82 #88 #92 untouched; no file closes them | VERIFIED |

## 1. Strict validation and the archive

```
$ openspec --version
1.16.0
$ openspec validate --all --strict; echo "EXIT=$?"
✓ change/add-answers-and-evals
  ℹ [INFO] access/spec.md: Archive would refuse this delta: access: target spec does not exist; only ADDED requirements are allowed for new specs. MODIFIED and RENAMED operations require an existing spec.
  ℹ [INFO] mcp/spec.md: Archive would refuse this delta: mcp MODIFIED failed for header "### Requirement: MCP-010 Shared HTTP server" - not found
✓ change/add-collections-and-hybrid-search
✓ change/add-enrichment-and-access
✓ spec/api
✓ spec/ci
✓ spec/contributing
✗ spec/embeddings
  ⚠ [WARNING] requirements[0]: Requirement text is very long (>500 characters). Move examples and edge cases into scenarios, or split it into separate requirements that each state one behavior.
✓ spec/index
✓ spec/ingest
✓ spec/layers
✓ spec/mcp
✓ spec/providers
✓ spec/retrieval-eval
✓ spec/search
✓ spec/semantic-search
✓ spec/sources
✓ spec/store
✓ spec/web
Totals: 17 passed, 1 failed (18 items)
Details: openspec validate embeddings --type spec
EXIT=1

$ openspec validate embeddings --type spec --strict; echo "EXIT=$?"   (abridged: "Next steps" lines omitted)
Specification 'embeddings' has issues
⚠ [WARNING] requirements[0]: Requirement text is very long (>500 characters). ...
EXIT=1
```

The command exits 1. The only failing item is `spec/embeddings`, and it has exactly one issue. That issue is the allowed exception:
- `requirements[0]` is EMB-001: `grep -n "^### Requirement:" openspec/specs/embeddings/spec.md` gives `8:### Requirement: EMB-001 Embedders` first.
- The EMB-001 body is 889 characters (`awk` extract of the paragraph after the heading, `wc -c` = `889`).
- The EMB-001 text in HEAD equals the MODIFIED block in the base change `openspec/changes/add-providers-and-readers/specs/embeddings/spec.md` (`git show` of base compared with `git diff`). It was promoted by the archive, not reworded.

The two INFO lines belong to other, not-yet-active changes and are not warnings or failures.

Archive location:
```
$ ls openspec/changes/ openspec/changes/archive/   (abridged: older archive entries shown as ...)
openspec/changes/:
add-answers-and-evals  add-collections-and-hybrid-search  add-enrichment-and-access  archive
openspec/changes/archive/:
2026-12-06-add-search-core ... 2026-12-10-add-mcp-retrieval  2026-12-14-add-providers-and-readers
$ test ! -e openspec/changes/add-providers-and-readers; echo $?
0
```

**Archive reproduced from base.** The verifier exported `openspec/` at base into `<scratch>/arch` with `git archive`, ran `openspec archive add-providers-and-readers --yes` there (`Totals: + 18, ~ 3, - 0, → 0`), and diffed against HEAD:
- `diff -r <scratch>/arch/openspec/specs openspec/specs`: the only differences are line 4 (`## Purpose` body) of nine specs: api, ci, contributing, index, ingest, providers, search, sources and web. Each `TBD - created by archiving change ...` placeholder is replaced by one sentence. No requirement or scenario line differs.
- `diff -r <scratch>/arch/openspec/changes openspec/changes`: the only difference is the archived `tasks.md`, where the 15 `- [ ]` items are `- [x]`.
- `openspec validate --all --strict` on the fresh archive (no Purpose edits) gives `Totals: 8 passed, 10 failed (18 items)`: nine "Purpose section is still a placeholder" warnings plus EMB-001. So the Purpose edits are what makes criterion 1 reachable. They are planned as D-03 in PLAN.md and are not requirement text.

## 2. v6.0 milestone records

```
$ grep -n "v6.0" .planning/MILESTONES.md | head -2
3:## v6.0 Providers and readers (Shipped: 2026-12-14)
16:**Closeout:** tech_debt. All 21 requirements are covered; see the [milestone audit](milestones/v6.0-MILESTONE-AUDIT.md). ...
$ grep -c '^## v6.0' .planning/MILESTONES.md
1
$ wc -l .planning/milestones/v6.0-MILESTONE-AUDIT.md .planning/milestones/v6.0-REQUIREMENTS.md .planning/milestones/v6.0-ROADMAP.md
      43 .planning/milestones/v6.0-MILESTONE-AUDIT.md
      32 .planning/milestones/v6.0-REQUIREMENTS.md
     205 .planning/milestones/v6.0-ROADMAP.md
$ grep -nE "^#+ Phase 3[2-7]" .planning/milestones/v6.0-ROADMAP.md
29:### Phase 32: Configuration and roles
49:### Phase 33: OpenAI-compatible provider
70:### Phase 34: Command provider, classify and judge
99:### Phase 35: Readers
142:### Phase 36: Sources and the manifest
175:### Phase 37: Wire readers into sync and add
```

The files have real content. The audit has frontmatter `milestone: v6.0`, `status: tech_debt`, `requirements: 21/21`, and a phase table for 32 to 37. `v6.0-REQUIREMENTS.md` lists 21 ticked IDs (CFG-001..009, EMB-001, ING-001, ING-002, SRC-001..009), each with a path under `openspec/specs/`. The phase folders moved to `.planning/milestones/v6.0-phases/` (32 to 37); 37 PLAN and 37 SUMMARY files there (`find ... | wc -l` = 37 and 37), matching "37 plans" in MILESTONES.md.

## 3. v7.0 roadmap and requirement index

### Requirement headings in the change (grep)

```
$ for f in openspec/changes/add-collections-and-hybrid-search/specs/*/spec.md; do echo "== $f"; grep -nE "^## (ADDED|MODIFIED|REMOVED|RENAMED)|^### Requirement:" $f; done
(file names after == shortened to <cap>/spec.md)
== collections/spec.md
1:## ADDED Requirements
3:### Requirement: COL-001 Routing rules
25:### Requirement: COL-002 Classifier pre-score
38:### Requirement: COL-003 Review and the privacy gate
51:### Requirement: COL-004 Duplicate recordings
74:### Requirement: COL-005 Primary of a duplicate group
87:### Requirement: COL-006 Collection stores
== layers/spec.md
1:## MODIFIED Requirements
3:### Requirement: LAY-001 Utterance layer
16:### Requirement: LAY-003 Meeting layer
44:## ADDED Requirements
46:### Requirement: LAY-004 Turn windows
79:### Requirement: LAY-005 Window rows and headers
97:### Requirement: LAY-006 Topic segments over windows
135:## REMOVED Requirements
137:### Requirement: LAY-002 Topic segment layer
== semantic-search/spec.md
1:## MODIFIED Requirements
3:### Requirement: SEM-001 Semantic search across layers
40:## ADDED Requirements
42:### Requirement: SEM-002 Keyword index for any script
60:### Requirement: SEM-003 Hybrid ranking
68:### Requirement: SEM-004 Find command
100:### Requirement: SEM-005 Show a meeting with positions
== store/spec.md
1:## MODIFIED Requirements
3:### Requirement: STO-001 Layer store and mnv ingest
35:### Requirement: STO-002 Re-ingest is idempotent
```

The change has four delta specs (collections, layers, semantic-search, store) and no providers delta, so CFG-001 is not indexed. LAY-002 is under `## REMOVED`.

### Mechanical comparison with REQUIREMENTS.md

A scratchpad script (`<scratch>/check_reqs.py`, not committed) parsed the delta headings by section and every `- [ ] **ID**: Title — path` line. For each line it checked that the path exists and has a `### Requirement: <ID> ` heading. It also checked that the title equals the heading, the path equals the delta file, and the count is exactly 1. It flagged any SHALL/MUST on any line.

```
$ python3 -I <scratch>/check_reqs.py .; echo "CHECK_EXIT=$?"
delta-spec IDs (ADDED/MODIFIED): 18 ['COL-001', 'COL-002', 'COL-003', 'COL-004', 'COL-005', 'COL-006', 'LAY-001', 'LAY-003', 'LAY-004', 'LAY-005', 'LAY-006', 'SEM-001', 'SEM-002', 'SEM-003', 'SEM-004', 'SEM-005', 'STO-001', 'STO-002']
delta-spec IDs (REMOVED): ['LAY-002']
providers delta present: False
REQUIREMENTS.md entries: 18
  COL-001: count=1 expected=1 OK
  ... (all 18 IDs: count=1 expected=1 OK)
  STO-002: count=1 expected=1 OK
missing: []
extra: []
PROBLEMS: 0
CHECK_EXIT=0

$ grep -oE "\*\*[A-Z]+-[0-9]+\*\*" .planning/REQUIREMENTS.md | sort | uniq -c | awk '$1!=1'
(no output)
$ grep -nE "SHALL|MUST" .planning/REQUIREMENTS.md; echo "EXIT=$?"
EXIT=1
```

The file has one heading line and 18 entries. Each entry carries only the ID, the heading title and the spec path.

### Roadmap

```
$ grep '🚧 \*\*v7.0' .planning/ROADMAP.md
- 🚧 **v7.0 Collections, turn windows and hybrid search** — Phases 38–40 (active)
$ grep -c '^### Phase 3[89]\|^### Phase 40' .planning/ROADMAP.md
3
$ gsd-tools query roadmap.analyze --raw   (summarised)
38 Store format 2, windows and segments  empty
39 Collections, routing and duplicates    empty
40 Keyword and hybrid search              empty
phase_count 3, completed_phases 0, next_phase '38', checkbox_conflict []
```

Phase-to-task-group mapping against `openspec/changes/add-collections-and-hybrid-search/tasks.md`:

| tasks.md group | Roadmap phase | Phase requirements | Match |
| --- | --- | --- | --- |
| 1. Store format 2, windows and segments (STO-001, STO-002, LAY-001, LAY-003, `terms` table build of SEM-002, LAY-004..006) | 38, same name, goal links task group 1 | STO-001, STO-002, LAY-001, LAY-003..006, SEM-002 (`terms` build only) | yes |
| 2. Collections, routing and duplicates (COL-001..006) | 39, same name, goal links task group 2, depends on 38 | COL-001..006 | yes |
| 3. Keyword and hybrid search (SEM-001, SEM-002 ranking, SEM-003..005) | 40, same name, goal links task group 3, depends on 39 | SEM-001..005 | yes |

Success criteria only link scenarios; `grep -cE "SHALL|MUST" .planning/ROADMAP.md` = `0`. A link check over all 24 `../openspec/...` links in ROADMAP.md (path exists, `#anchor` matches a heading slug) gave `links 24 bad 0`. The phase folders `.planning/phases/38-...`, `39-...` and `40-...` exist. STATE.md (`milestone: v7.0`, `current_phase: 38`, `total_phases: 3`) and `state.json` (phases 38/39/40 `pending`, next `/gsd-plan-phase 38`) agree.

## 4. Lint and tests

```
$ uv run ruff check . ; echo "RUFF_EXIT=$?"
All checks passed!
RUFF_EXIT=0

$ uv run pytest -q -p no:cacheprovider 2>&1 | tail -1; echo "PYTEST_EXIT=${pipestatus[1]}"
1714 passed, 4 deselected in 105.18s (0:01:45)
PYTEST_EXIT=0
```

The 4 deselected tests come from `pyproject.toml` line 44, `addopts = "-m 'not model'"`: the opt-in real-model tests (AGENTS.md).

## Extra checks

### A. No product code changed

```
$ git diff --name-only ho/20261214-021519-9eace4 HEAD -- src tests | wc -l
       0
$ git diff --name-only ho/20261214-021519-9eace4 HEAD | grep -vE '^(\.planning|openspec)/'
(no output)
```

### B. The audit records the accepted EMB-001 warning

`.planning/milestones/v6.0-MILESTONE-AUDIT.md`, "Closeout checks": "`openspec validate --all --strict` reports 17 passed and 1 failed: the promoted EMB-001 text in `openspec/specs/embeddings/spec.md` is 889 characters, over the tool's 500-character limit." It quotes the ticket acceptance criterion and states that the warning is accepted and the requirement text is not changed. It names #96 as the follow-up for a person. The 17/1 totals and the 889 characters match the verifier's own runs. `gh issue view 96` gives `96 OPEN Requirements over OpenSpec's 500-character limit: EMB-001 now, STO-001 and STO-002 at the v7.0 archive`.

### C. Issues untouched

```
$ for i in 42 80 81 82 88 92; do gh issue view $i --json number,state,title -q '"\(.number) \(.state) \(.title)"'; done
42 OPEN v4.0: Add layered embeddings
80 OPEN Protect credential values in successful ingest summaries
81 OPEN Identify unknown YAML keys containing tabs in diagnostics
82 OPEN Redact configured credentials from Uvicorn access logs
88 OPEN Define timeout containment for commands that replace their environment
92 OPEN Plans restate requirements in must_haves.truths (AGENTS.md rule)
```

A grep for `close[sd]?|fix(e[sd])?|resolve[sd]?` followed by `#42|#80|#81|#82|#88|#92` found nothing in the branch diff (exit 1) and nothing in the commit messages `ho/20261214-021519-9eace4..HEAD` (exit 1). The only added lines that name these issues say they stay open (the audit line "Open issues outside this milestone stay open", and the PLAN.md out-of-scope list).

## Anti-patterns and plan gates

| File | Line | Finding | Severity | Impact |
| --- | --- | --- | --- | --- |
| `.planning/quick/261214-c7m-close-v6-0-and-start-v7-0/261214-c7m-REVIEW.md` | 70 | `git diff --check ho/20261214-021519-9eace4 HEAD` reports "new blank line at EOF" (exit 2); the file ends in `\n\n`. `git diff --check 2078aa0 86453cc` reports the same line (exit 2) and `git diff --check d8bb9e1 2078aa0` is clean (exit 0), so commit `86453cc` added it. | Warning | The PLAN.md gate is the bare `git diff --check` (working tree), which passes: exit 0. Only the stricter range form fails. No CI workflow or AGENTS.md rule runs `git diff --check` (`grep -rn "diff --check" .github AGENTS.md`: exit 1). Not a ticket criterion; no content impact. Fix: remove the last empty line. |
| PLAN.md Task 2 step 4 | — | Says strict validation "must report 0 failed"; HEAD reports 1 failed. | Info | Superseded by the ticket acceptance criterion, which allows the one EMB-001 warning. Recorded in the audit. |
| changed planning and OpenSpec files (excluding this report) | — | No `TBD`, `FIXME` or `XXX` markers (grep exit 1). | — | — |

## Human verification

None required. Every acceptance criterion was checked by a command. The EMB-001 length decision is already routed to a person in #96 and is outside this ticket.

## Gaps

None. The trailing blank line in REVIEW.md is a whitespace warning that no gate enforces, not a gap in the ticket goal.

---

_Verified: 2026-12-14T03:12:40Z_
_Verifier: Claude (gsd-verifier)_
