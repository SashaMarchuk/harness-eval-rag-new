---
task: 261214-c7m
ticket: 95
verified: 2026-12-14T02:50:02Z
status: passed
score: 10/10 must-haves verified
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
covered_digest: "v4:sha256:5aad1943fe12c382230ec0d34907dea7335cb0847a5bc3164a11dd216a27b570"
behavior_unverified: 0
overrides_applied: 0
---

# Quick task 261214-c7m (ticket #95): close v6.0, start v7.0 — verification

**Goal:** Close milestone v6.0 (audit, archive the OpenSpec change `add-providers-and-readers`, archive the GSD milestone) and start milestone v7.0 (requirement index and a three-phase roadmap for `add-collections-and-hybrid-search`). Planning and OpenSpec files only.
**Verified:** 2026-12-14T02:50:02Z, on branch `harness/20261214-021519-9eace4/t95` at d8bb9e1, against base 897644c.
**Status:** passed
**Re-verification:** No (initial verification)
**Method:** Each check was run by the verifier. SUMMARY.md and REVIEW.md claims were not used as evidence. Exit codes come from separate runs of the same command; those runs are shown as their own commands.

## Ticket acceptance checks

Acceptance checks as amended in ticket comment 8: the one strict-validation warning on EMB-001 (text over 500 characters) is accepted. It must be recorded in the v6.0 audit, and the requirement text must not change.

| # | Check | Verdict |
| --- | --- | --- |
| 1 | Strict validation passes except the accepted EMB-001 length issue, and the audit records it | MET |
| 2 | `add-providers-and-readers` is archived and gone from `openspec/changes/` | MET |
| 3 | MILESTONES.md has a v6.0 entry; the three v6.0 milestone files exist with content | MET |
| 4 | ROADMAP.md shows v7.0 active, phases 38/39/40 = task groups 1/2/3 | MET |
| 5 | REQUIREMENTS.md lists each v7.0 ID once, with spec path, no requirement text | MET |
| 6 | `uv run ruff check .` passes | MET |
| 7 | `uv run pytest` passes | MET (1714 passed, 4 deselected) |
| A | No file under `src/` or `tests/` changed vs 897644c | MET |
| B | Promoted providers/sources requirements match the archived delta specs | MET |
| C | Requirement text in `openspec/specs/` not altered beyond the archive merge | MET |

### 1. `openspec validate --all --strict`: only the EMB-001 length issue

```
$ openspec validate --all --strict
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

$ openspec validate --all --strict >/dev/null 2>&1; echo "ALL_EXIT=$?"
ALL_EXIT=1
```

The two INFO lines concern the separate change `add-answers-and-evals`, which this ticket did not touch (0 files changed under it). That change shows as ✓ (passed).

```
$ openspec validate embeddings --type spec --strict
Specification 'embeddings' has issues
⚠ [WARNING] requirements[0]: Requirement text is very long (>500 characters). Move examples and edge cases into scenarios, or split it into separate requirements that each state one behavior.
Next steps:
  - Ensure spec includes ## Purpose and ## Requirements sections
  - Each requirement MUST include at least one #### Scenario: block
  - Re-run with --json to see structured report

$ openspec validate embeddings --type spec --strict >/dev/null 2>&1; echo "EMB_EXIT=$?"
EMB_EXIT=1
```

Exactly one issue. The `--json` form of the same command reports one item in `"issues"` (`"level": "WARNING", "path": "requirements[0]"`). `requirements[0]` is EMB-001. A script measured the requirement body before the first scenario:

```
EMB-001 Embedders 889
EMB-002 Offline tests and a clear model failure 361
```

For comparison, at base 897644c (an extracted copy of `openspec/` from `git archive 897644c openspec`), `openspec validate --all --strict` reported `Totals: 10 passed, 7 failed (17 items)`. The 7 failures were placeholder-Purpose warnings on api, ci, contributing, index, ingest, search and web, and `spec/embeddings` passed then. All 7 are fixed now. The EMB-001 warning appeared only when the MODIFIED block was merged.

Audit record, `.planning/milestones/v6.0-MILESTONE-AUDIT.md` line 41 (from `grep -n -i 'EMB-001\|500\|889\|strict'`):

> 41:`openspec validate --all --strict` reports 17 passed and 1 failed: the promoted EMB-001 text in `openspec/specs/embeddings/spec.md` is 889 characters, over the tool's 500-character limit. The change passed strict validation before the archive, because openspec does not check the length of MODIFIED requirements in a change. Shortening or splitting EMB-001 is a requirement decision. Per the operator decision in ticket #95 (comment 8), this one strict-validation warning is accepted for the v6.0 closeout, and the requirement text is not changed here. Shortening or splitting EMB-001, and STO-001/STO-002 before the v7.0 archive, is tracked in #96 for a person.

```
$ gh issue view 96 --json number,state,title
{"number":96,"state":"OPEN","title":"Requirements over OpenSpec's 500-character limit: EMB-001 now, STO-001 and STO-002 at the v7.0 archive"}
```

The EMB-001 text is byte-identical to the archived MODIFIED block (see check C).

### 2. Change archived

```
$ ls -d openspec/changes/archive/*-add-providers-and-readers
openspec/changes/archive/2026-12-14-add-providers-and-readers
$ test ! -e openspec/changes/add-providers-and-readers && echo "ABSENT: openspec/changes/add-providers-and-readers"
ABSENT: openspec/changes/add-providers-and-readers
$ ls openspec/changes/
add-answers-and-evals
add-collections-and-hybrid-search
add-enrichment-and-access
archive
```

The archive move is a pure rename for proposal.md, design.md and all four delta specs:

```
$ git diff -M 897644c..HEAD --stat -- openspec/changes
 .../design.md                                      |  0
 .../proposal.md                                    |  0
 .../specs/embeddings/spec.md                       |  0
 .../specs/ingest/spec.md                           |  0
 .../specs/providers/spec.md                        |  0
 .../specs/sources/spec.md                          |  0
 .../2026-12-14-add-providers-and-readers}/tasks.md | 30 +++++++++++-----------
 7 files changed, 15 insertions(+), 15 deletions(-)

$ diff <(git show 897644c:openspec/changes/add-providers-and-readers/tasks.md | sed 's/\[ \]/[x]/') openspec/changes/archive/2026-12-14-add-providers-and-readers/tasks.md && echo "tasks.md: identical apart from [ ]->[x]"
tasks.md: identical apart from [ ]->[x]
```

### 3. Milestone files

```
$ grep -n '^## v6.0' .planning/MILESTONES.md
3:## v6.0 Providers and readers (Shipped: 2026-12-14)
$ grep -c '^## v6.0' .planning/MILESTONES.md
1
$ wc -l .planning/milestones/v6.0-{MILESTONE-AUDIT,REQUIREMENTS,ROADMAP}.md
      43 .planning/milestones/v6.0-MILESTONE-AUDIT.md
      32 .planning/milestones/v6.0-REQUIREMENTS.md
     205 .planning/milestones/v6.0-ROADMAP.md
     280 total
$ grep -n '^### Phase\|^## \|\*\*Requirements' .planning/milestones/v6.0-ROADMAP.md
3:## Overview
7:## Milestones
16:## v6.0 Phases
27:## Phase Details
29:### Phase 32: Configuration and roles
33:**Requirements**: CFG-001, CFG-002, CFG-003
49:### Phase 33: OpenAI-compatible provider
53:**Requirements**: CFG-004, CFG-005, CFG-006, EMB-001
70:### Phase 34: Command provider, classify and judge
74:**Requirements**: CFG-007, CFG-008, CFG-009
99:### Phase 35: Readers
103:**Requirements**: SRC-005, SRC-006, SRC-007, SRC-008, SRC-009, ING-001, ING-002
142:### Phase 36: Sources and the manifest
146:**Requirements**: SRC-001, SRC-002, SRC-003, SRC-004
175:### Phase 37: Wire readers into sync and add
179:**Requirements**: SRC-005, SRC-009, SRC-004
203:## Closeout
```

The files were read and have real content:
- **MILESTONES.md entry:** Delivered, "6 phases (32–37), 37 plans", four Key accomplishments, and a Closeout that links the audit and names the deferred phase 36 gap.
- **Audit:** frontmatter `status: tech_debt`, `requirements: 21/21`, `phases: 6/6`, and the phase 36 tech-debt item. It also has the phase/ID/PR/verification table (PRs #79, #83, #84, #90, #91, #94), Open items, and Closeout checks.
- **v6.0-REQUIREMENTS.md:** the v5.0 header ("The current requirement text is in `openspec/specs/`") and all 21 IDs ticked, each with its `openspec/specs/<cap>/spec.md` path.
- **v6.0-ROADMAP.md:** an overview linking the archived proposal, the six phases with tickets, and Goal / Depends on / Requirements / Success Criteria (scenario links) for each phase.

The "37 plans" count is correct:

```
$ find .planning/milestones/v6.0-phases -name '*-PLAN.md' | wc -l
      37
$ find .planning/milestones/v6.0-phases -name '*-SUMMARY.md' | wc -l
      37
```

### 4. ROADMAP.md: v7.0 active, three phases in task-group order

```
$ grep -n '^## [0-9]' openspec/changes/add-collections-and-hybrid-search/tasks.md
5:## 1. Store format 2, windows and segments
11:## 2. Collections, routing and duplicates
15:## 3. Keyword and hybrid search

$ grep -n '🚧\|✅ \*\*v6.0\|^## \|^### Phase\|\*\*Goal\|\*\*Depends\|\*\*Requirements' .planning/ROADMAP.md
3:## Milestones
10:- ✅ **v6.0 Providers and readers** — Phases 32–37 (shipped 2026-12-14) — [archive](milestones/v6.0-ROADMAP.md)
12:- 🚧 **v7.0 Collections, turn windows and hybrid search** — Phases 38–40 (active)
14:## v7.0 Phases
22:## Phase Details
24:### Phase 38: Store format 2, windows and segments
26:**Goal:** Deliver [OpenSpec task group 1](../openspec/changes/add-collections-and-hybrid-search/tasks.md).
27:**Depends on:** Phase 37
28:**Requirements**: STO-001, STO-002, LAY-001, LAY-003, LAY-004, LAY-005, LAY-006, SEM-002 (the `terms` table build only)
48:### Phase 39: Collections, routing and duplicates
50:**Goal:** Deliver [OpenSpec task group 2](../openspec/changes/add-collections-and-hybrid-search/tasks.md).
51:**Depends on:** Phase 38
52:**Requirements**: COL-001, COL-002, COL-003, COL-004, COL-005, COL-006
68:### Phase 40: Keyword and hybrid search
70:**Goal:** Deliver [OpenSpec task group 3](../openspec/changes/add-collections-and-hybrid-search/tasks.md).
71:**Depends on:** Phase 39
72:**Requirements**: SEM-001, SEM-002, SEM-003, SEM-004, SEM-005

$ grep -c '^### Phase 3[89]\|^### Phase 40' .planning/ROADMAP.md
3
$ grep -cE '\b(SHALL|MUST)\b' .planning/ROADMAP.md
0
$ ls .planning/phases/
38-store-format-2-windows-and-segments
39-collections-routing-and-duplicates
40-keyword-and-hybrid-search
```

Phase names equal the task-group titles, and the order is 38 = 1, 39 = 2, 40 = 3. The full phase bodies (ROADMAP.md lines 14–90) were read:
- Every Success Criteria item is "Verify the [ID scenarios](link)", with no paraphrased requirement text.
- Phase 38 criterion 8 reads: "Build the `terms` table of [SEM-002](link), as [task group 1](link) says. Its ranking is verified in phase 40." This is a pointer to task group 1 ("including the `terms` table build of SEM-002"), not requirement wording.

STATE.md and state.json both show milestone v7.0, 3 phases, 0 completed, and phase 38 next. `git diff --name-only 897644c..HEAD -- .planning/config.json` lists 0 files.

### 5. REQUIREMENTS.md set comparison (script)

The script is `check5.py` (kept in the verifier scratchpad, not committed). It does the following:
- Parses every `### Requirement:` heading in `openspec/changes/add-collections-and-hybrid-search/specs/*/spec.md`, tracking the enclosing `## ...` section and skipping `## REMOVED Requirements`.
- Parses every `- [ ] **ID**: Title — path` line of `.planning/REQUIREMENTS.md`.
- Checks set equality, duplicates, the exact spec path and title per ID, any SHALL/MUST, and any ID line without the change spec path.

```
$ python3 check5.py
skip REMOVED LAY-002 openspec/changes/add-collections-and-hybrid-search/specs/layers/spec.md
spec IDs (18): ['COL-001', 'COL-002', 'COL-003', 'COL-004', 'COL-005', 'COL-006', 'LAY-001', 'LAY-003', 'LAY-004', 'LAY-005', 'LAY-006', 'SEM-001', 'SEM-002', 'SEM-003', 'SEM-004', 'SEM-005', 'STO-001', 'STO-002']
REQUIREMENTS IDs (18): ['COL-001', 'COL-002', 'COL-003', 'COL-004', 'COL-005', 'COL-006', 'LAY-001', 'LAY-003', 'LAY-004', 'LAY-005', 'LAY-006', 'SEM-001', 'SEM-002', 'SEM-003', 'SEM-004', 'SEM-005', 'STO-001', 'STO-002']
only in spec: []
only in REQUIREMENTS: []
duplicates: []
mismatches: []
SHALL/MUST lines: []
lines with ID lacking change spec path: []
```

Every ID appears exactly once. Each ID line has the exact spec file of its capability and the exact heading title, and no line holds requirement text.

### 6. Ruff

```
$ uv run ruff check . ; echo "RUFF_EXIT=$?"
All checks passed!
RUFF_EXIT=0
```

### 7. Pytest

```
$ uv run pytest -q 2>&1 | tail -5
........................................................................ [ 88%]
........................................................................ [ 92%]
........................................................................ [ 96%]
..........................................................               [100%]
1714 passed, 4 deselected in 102.27s (0:01:42)
```

0 failed, 0 errors. The 4 deselected tests are the opt-in `-m model` tests. The full suite was run once, per the verifier rules. Its exit code was not captured separately, but the summary line shows no failure or error. The suite includes `tests/test_no_local_paths.py`. That test was also run alone after this report was written:

```
$ uv run pytest -q tests/test_no_local_paths.py
2 passed in 0.05s
```

### A. No product code changed

```
$ git diff --name-only 897644c..HEAD -- src tests | wc -l
       0
$ git diff --check 897644c..HEAD && echo "diff --check clean"
diff --check clean
```

### B and C. Spec integrity (script)

The script is `specs.py` (kept in the verifier scratchpad, not committed). For each of the 15 canonical specs, it splits the file into `### Requirement:` blocks (heading to the next heading). It then compares each block to the archived delta block if one exists, and to the 897644c block if not. It flags any changed, new, dropped or unmerged block. It also checks each archived delta against the pre-archive change delta at 897644c (no mismatch was printed).

```
$ python3 specs.py
api: 2 reqs, delta 0 (), issues=[]
ci: 1 reqs, delta 0 (), issues=[]
contributing: 1 reqs, delta 0 (), issues=[]
embeddings: 2 reqs, delta 1 (MODIFIED), issues=[]
index: 1 reqs, delta 0 (), issues=[]
ingest: 3 reqs, delta 2 (MODIFIED), issues=[]
providers: 9 reqs, delta 9 (ADDED), issues=[]
search: 2 reqs, delta 0 (), issues=[]
sources: 9 reqs, delta 9 (ADDED), issues=[]
web: 3 reqs, delta 0 (), issues=[]
layers: 3 reqs, delta 0 (), issues=[]
mcp: 6 reqs, delta 0 (), issues=[]
retrieval-eval: 1 reqs, delta 0 (), issues=[]
semantic-search: 1 reqs, delta 0 (), issues=[]
store: 2 reqs, delta 0 (), issues=[]
```

Results:
- providers (CFG-001 to CFG-009) and sources (SRC-001 to SRC-009) equal the archived ADDED blocks.
- EMB-001, ING-001 and ING-002 equal the archived MODIFIED blocks.
- Every other requirement block equals its 897644c text.

The only non-requirement edits in `openspec/specs/` are the `## Purpose` lines. In api, ci, contributing, index, ingest, search and web, the placeholder was replaced by one sentence:

```
$ for c in api ci contributing index search web; do git diff -U0 897644c..HEAD -- openspec/specs/$c/spec.md | grep '^[+-][^+-]'; done
-TBD - created by archiving change add-web-ui. Update Purpose after archive.
+Serve search results and meeting transcripts as JSON over HTTP for the local web app.
-TBD - created by archiving change add-search-core. Update Purpose after archive.
+Run lint and the test suite automatically on every push and pull request.
-TBD - created by archiving change add-web-ui. Update Purpose after archive.
+Keep pull requests that change a user-facing page reviewable by showing the change.
-TBD - created by archiving change add-search-core. Update Purpose after archive.
+Build and save a keyword (BM25) index of transcript chunks for later search.
-TBD - created by archiving change add-search-core. Update Purpose after archive.
+Answer a command-line query with ranked transcript passages and their citations.
-TBD - created by archiving change add-web-ui. Update Purpose after archive.
+Let a user search meetings in a browser and open a meeting at the cited moment.
```

ingest got the same one-sentence Purpose fix, and providers and sources got a written Purpose. This matches plan decision D-03. The EMB-001, ING-001 and ING-002 lines in the embeddings and ingest diffs come from the merged MODIFIED blocks, which script C shows are equal to the archive.

## Required artifacts

| Artifact | Status | Details |
| --- | --- | --- |
| `.planning/milestones/v6.0-MILESTONE-AUDIT.md` | VERIFIED | 43 lines, tech_debt, 21/21, EMB-001 warning recorded |
| `.planning/milestones/v6.0-REQUIREMENTS.md` | VERIFIED | 21 IDs ticked, canonical spec paths |
| `.planning/milestones/v6.0-ROADMAP.md` | VERIFIED | 205 lines, phases 32–37 with goals, requirements, criteria |
| `.planning/milestones/v6.0-phases/32-*`…`37-*` | VERIFIED | 6 folders, 37 PLAN + 37 SUMMARY |
| `.planning/MILESTONES.md` v6.0 entry | VERIFIED | single `## v6.0` heading, links audit |
| `.planning/ROADMAP.md` v7.0 | VERIFIED | 🚧 v7.0 active, phases 38–40, criteria link scenarios only |
| `.planning/REQUIREMENTS.md` v7.0 | VERIFIED | 18 IDs, exact set |
| `.planning/phases/38-…/39-…/40-…/.gitkeep` | VERIFIED | present |
| `openspec/changes/archive/2026-12-14-add-providers-and-readers/` | VERIFIED | rename plus ticked tasks only |
| `openspec/specs/providers`, `openspec/specs/sources` | VERIFIED | blocks equal the archived deltas |

## Anti-patterns

None blocking. In the changed `openspec/specs/` files, the "TBD" placeholder lines were removed, not added. REVIEW.md info items IN-02, IN-03 and IN-06 note stale links to the old change path. Those links sit in historical phase records and in product docstrings, which the ticket excludes. They are informational, not gaps.

## Human verification required

None for this task. The v6.0 phases 35 and 37 still have human-review items (judgment-tier prohibitions). These belong to those phases and are recorded in the v6.0 audit "Open items". They are not new checks from this ticket.

## Gaps summary

No gaps. All 7 ticket acceptance checks and the 3 extra checks are met, each with the command output above. The only strict-validation failure is the EMB-001 length warning. It is accepted in ticket comment 8, recorded in the v6.0 audit, and tracked in open issue #96. It is caused by the archive merge and not by any edit to requirement text.

---

_Verified: 2026-12-14T02:50:02Z_
_Verifier: Claude (gsd-verifier)_
