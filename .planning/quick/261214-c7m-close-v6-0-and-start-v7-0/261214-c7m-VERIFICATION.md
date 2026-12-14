---
task: 261214-c7m
ticket: 95
verified: 2026-12-14T03:33:44Z
status: passed
score: 4/4 acceptance criteria met (plus 3/3 extra checks)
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
covered_digest: "v4:sha256:1f7a956737cdb706ce3613c907a81b3c3f9ecc0ddcd9a7f7cca54a04f2eae26e"
behavior_unverified: 0
overrides_applied: 0
---

# Quick task 261214-c7m (ticket #95): close v6.0, start v7.0 — verification

**Goal:** Close milestone v6.0 (audit, archive the OpenSpec change `add-providers-and-readers`, archive the GSD milestone). Start milestone v7.0 (a requirement index and a three-phase roadmap for `add-collections-and-hybrid-search`). Planning and OpenSpec files only.
**Verified:** 2026-12-14T03:33:44Z, branch `harness/20261214-021519-9eace4/t95` at HEAD `968cca0`. Base = `git merge-base HEAD main` = `897644c`.
**Status:** passed
**Re-verification:** Yes. This report replaces the record written at `86453cc`. That record counted 18 IDs; commit `2496403` (index the removed LAY-002) made it 19.
**Method:** The verifier ran every command below on HEAD `968cca0` in this session. No number is carried over from the earlier report, SUMMARY.md or REVIEW.md. Commands ran from the repository root. The scratchpad folder is shortened to `<scratch>`. Outputs are abridged only where marked.

## Verdicts

| # | Acceptance criterion | Verdict |
| --- | --- | --- |
| 1 | `openspec validate --all --strict` passes, except the one EMB-001 length warning; `add-providers-and-readers` is archived and its requirements are promoted | MET |
| 2 | MILESTONES.md has a v6.0 entry; the v6.0 audit, requirements and roadmap files exist, with the phase 32-37 archive; the audit records the EMB-001 warning | MET |
| 3 | ROADMAP.md shows v7.0 active with phases 38, 39, 40, one per task group, in order; REQUIREMENTS.md lists all 19 IDs once, with spec path, no requirement text; each ID maps to a phase | MET (two recorded deviations, see 3d and Notes 1-2) |
| 4 | `uv run ruff check .` and `uv run pytest` pass | MET |
| A | Only `.planning/` and `openspec/` change; no product code | MET |
| B | No tracked file names a local user folder | MET |
| C | STATE.md, state.json and PROJECT.md agree: v6.0 closed, v7.0 active | MET |

## 1. Strict validation, the archive and the promotion — MET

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

$ openspec validate embeddings --type spec --strict; echo "EXIT=$?"   ("Next steps" lines omitted)
Specification 'embeddings' has issues
⚠ [WARNING] requirements[0]: Requirement text is very long (>500 characters). ...
EXIT=1

$ grep -n "^### Requirement:" openspec/specs/embeddings/spec.md | head -2
8:### Requirement: EMB-001 Embedders
45:### Requirement: EMB-002 Offline tests and a clear model failure
```

The command exits 1 on one item only: `spec/embeddings`, with one issue. That issue is the allowed exception. `requirements[0]` is EMB-001 (line 8). Its text, from the heading to the first `#### Scenario`, is 889 characters (a `python3` slice of the file). The two INFO lines belong to other changes that are not active, and they are neither warnings nor failures.

Archive location:
```
$ ls openspec/changes/   (abridged: joined onto one line)
add-answers-and-evals  add-collections-and-hybrid-search  add-enrichment-and-access  archive
$ ls openspec/changes/archive/ | grep providers
2026-12-14-add-providers-and-readers
$ test ! -e openspec/changes/add-providers-and-readers; echo "absent=$?"
absent=0
```

Promotion to canonical specs. A `python3` script split each archived delta spec and each canonical spec into `### Requirement:` blocks and compared them as strings:
```
embeddings EMB-001 identical
ingest ING-001 identical
ingest ING-002 identical
providers CFG-001 ... CFG-009 identical   (9 lines, abridged)
sources SRC-001 ... SRC-009 identical     (9 lines, abridged)
promoted 21 mismatch 0
```
`git diff --stat -M 897644c HEAD -- openspec/` shows the proposal, design and four delta specs as pure renames (0 lines changed). Only the archived `tasks.md` changed (ticked boxes). `openspec/specs/providers` and `openspec/specs/sources` are new, and `embeddings` and `ingest` take the promoted blocks. In api, ci, contributing, index, search and web, the only changed line is line 4, the placeholder `## Purpose` body (`git diff -U0` shows one `@@ -4 +4 @@` hunk each). Ingest has the same Purpose edit plus the promoted ING-001 and ING-002 blocks. No requirement block in `openspec/` changed since `86453cc`: `git diff --stat 86453cc HEAD` lists no file under `openspec/`.

## 2. v6.0 milestone records — MET

```
$ grep -n '^## v6.0' .planning/MILESTONES.md; grep -c '^## v6.0' .planning/MILESTONES.md
3:## v6.0 Providers and readers (Shipped: 2026-12-14)
1
$ ls -l .planning/milestones/v6.0-{MILESTONE-AUDIT,REQUIREMENTS,ROADMAP}.md   (abridged: sizes and names only)
3898  v6.0-MILESTONE-AUDIT.md
1731  v6.0-REQUIREMENTS.md
12916 v6.0-ROADMAP.md
$ ls .planning/milestones/v6.0-phases/   (abridged: joined onto two lines)
32-configuration-and-roles  33-openai-compatible-provider  34-command-provider-classify-and-judge
35-readers  36-sources-and-the-manifest  37-wire-readers-into-sync-and-add
$ find .planning/milestones/v6.0-phases -name '*-PLAN.md' | wc -l; find .planning/milestones/v6.0-phases -name '*-SUMMARY.md' | wc -l
37
37
$ ls .planning/phases/   (abridged: joined onto one line)
38-store-format-2-windows-and-segments  39-collections-routing-and-duplicates  40-keyword-and-hybrid-search
```

The audit frontmatter has `milestone: v6.0`, `status: tech_debt`, `requirements: 21/21`, `phases: 6/6`, and the phase 36 tech-debt item. The audit records the accepted EMB-001 warning:
```
$ grep -n "889" .planning/milestones/v6.0-MILESTONE-AUDIT.md   (abridged with ...)
41:`openspec validate --all --strict` reports 17 passed and 1 failed: the promoted EMB-001 text in `openspec/specs/embeddings/spec.md` is 889 characters, over the tool's 500-character limit. ... The acceptance criterion of ticket #95 (this closeout) allows this one warning ... So this one strict-validation warning is accepted for the v6.0 closeout, and the requirement text is not changed here. Shortening or splitting EMB-001, and STO-001/STO-002 before the v7.0 archive, is tracked in #96 for a person.
```
Its totals (17 passed, 1 failed) and the 889 characters match this session's runs.

## 3. v7.0 roadmap and requirement index — MET

### 3a. Script: delta-spec headings against REQUIREMENTS.md and ROADMAP.md

`<scratch>/check_reqs.py` (not committed) does the following:
- It reads every `### Requirement: ID Title` heading in `openspec/changes/add-collections-and-hybrid-search/specs/**/spec.md`, with its `## ADDED/MODIFIED/REMOVED` section.
- It parses every `- [ ] **ID**: Title — path` line in REQUIREMENTS.md, and reports any other non-blank line.
- It checks set equality, a count of exactly 1 per ID, path equal to the delta file (and the file exists), and title equal to the heading. The one allowed form is heading + ` (removed)` for a REMOVED requirement, and the script reports it separately.
- It flags SHALL/MUST.
- It reads each `### Phase N` `**Requirements**:` line of ROADMAP.md and maps IDs to phases.

```
$ python3 -I <scratch>/check_reqs.py .; echo "CHECK_EXIT=$?"
delta-spec headings: 19
  COL-001 [ADDED] Routing rules -- .../specs/collections/spec.md
  ... COL-002..COL-006 [ADDED]
  LAY-001 [MODIFIED] Utterance layer -- .../specs/layers/spec.md
  LAY-002 [REMOVED] Topic segment layer -- .../specs/layers/spec.md
  LAY-003 [MODIFIED] Meeting layer
  ... LAY-004..LAY-006 [ADDED]
  SEM-001 [MODIFIED] Semantic search across layers -- .../specs/semantic-search/spec.md
  ... SEM-002..SEM-005 [ADDED]
  STO-001 [MODIFIED] Layer store and mnv ingest -- .../specs/store/spec.md
  STO-002 [MODIFIED] Re-ingest is idempotent
REQUIREMENTS.md entries: 19
REQUIREMENTS.md non-entry, non-blank lines: [(1, '# Requirements — v7.0 Collections, turn windows and hybrid search')]
  STO-001: line 3, count=1, path match, title exact
  STO-002: line 4, count=1, path match, title exact
  LAY-001: line 5, count=1, path match, title exact
  LAY-002: line 6, count=1, path match, title = heading + ' (removed)' marker
  LAY-003 .. SEM-005: lines 7-21, count=1, path match, title exact   (15 lines, abridged)
missing: []
extra: []
set equal: True
SHALL/MUST lines in REQUIREMENTS.md: 0
phases with a Requirements line: ['38', '39', '40']
  COL-001..COL-006 -> phases ['39']
  LAY-001..LAY-006 -> phases ['38']   (LAY-002 included)
  STO-001, STO-002 -> phases ['38']
  SEM-001, SEM-003, SEM-004, SEM-005 -> phases ['40']
  SEM-002 -> phases ['38', '40']  <-- not exactly one phase
unmapped: []  multi-phase: ['SEM-002']  IDs in roadmap not in change: []
ROADMAP SHALL/MUST lines: 0
PROBLEMS (index check): 0
CHECK_EXIT=0

$ grep -oE "\*\*[A-Z]+-[0-9]+\*\*" .planning/REQUIREMENTS.md | sort | uniq -c | awk '$1!=1'
(no output)
$ grep -nE "SHALL|MUST" .planning/REQUIREMENTS.md .planning/ROADMAP.md; echo "EXIT=$?"
EXIT=1
```

Result: 19 = 19 IDs, set equal, each exactly once, every path equals its delta file. 18 titles equal the heading. LAY-002 is the heading plus ` (removed)` (Note 2). No line copies requirement text. Every ID maps to a phase. 18 of 19 map to exactly one phase; SEM-002 maps to 38 and 40 (see 3d).

### 3b. Roadmap: v7.0 active, three phases in task-group order

```
$ grep '🚧' .planning/ROADMAP.md
- 🚧 **v7.0 Collections, turn windows and hybrid search** — Phases 38–40 (active)
$ grep -n '^### Phase' .planning/ROADMAP.md
24:### Phase 38: Store format 2, windows and segments
49:### Phase 39: Collections, routing and duplicates
69:### Phase 40: Keyword and hybrid search
$ grep -n "^## \|LAY-002\|SEM-002" openspec/changes/add-collections-and-hybrid-search/tasks.md
5:## 1. Store format 2, windows and segments
6:- [ ] STO-001, STO-002, LAY-001, LAY-003 (modified), including the `terms` table build of SEM-002
7:- [ ] LAY-004, LAY-005, LAY-006 (LAY-002 removed)
11:## 2. Collections, routing and duplicates
15:## 3. Keyword and hybrid search
16:- [ ] SEM-001 (modified), SEM-002 ranking, SEM-003 to SEM-005, `mnv find`, `mnv show`
```

| tasks.md group | Phase | Goal link | Depends on | Requirements line |
| --- | --- | --- | --- | --- |
| 1. Store format 2, windows and segments | 38, same name | task group 1 | Phase 37 | STO-001, STO-002, LAY-001, LAY-002 (removed), LAY-003..006, SEM-002 (`terms` table build only) |
| 2. Collections, routing and duplicates | 39, same name | task group 2 | Phase 38 | COL-001..006 |
| 3. Keyword and hybrid search | 40, same name | task group 3 | Phase 39 | SEM-001..005 |

Each requirement on a phase line has a success criterion that only links its spec heading. Phase 38 criterion 9 links the LAY-002 removal. A link check over ROADMAP.md (every `../openspec/...` and `milestones/...` link: the file exists, and the `#anchor` matches a heading slug) gave `links 31 bad 0`.

### 3c. Verdict

MET. The ticket's criterion 3 holds in full: v7.0 is active with three phases, one per task group, in order. Every one of the 19 IDs is listed exactly once with its spec path, and no requirement text is copied.

### 3d. Deviations from the stricter checks in the verification request

- **SEM-002 maps to two phases (38 and 40).** `tasks.md` itself splits SEM-002: group 1 has "the `terms` table build of SEM-002" and group 3 has "SEM-002 ranking". With one phase per task group, the double mapping follows from tasks.md, and `openspec/` may not change here. Phase 38 marks it "(the `terms` table build only)". The v6.0 roadmap has the same pattern: `grep -n "SRC-005" .planning/milestones/v6.0-ROADMAP.md` shows SRC-005 on the requirement lines of phase 35 (line 103) and phase 37 (line 179). REQUIREMENTS.md still lists SEM-002 once. Not counted as a gap; a person can overrule this.
- **LAY-002 title carries a ` (removed)` marker.** See Note 2.

## 4. Lint and tests — MET

```
$ uv run ruff check . ; echo "RUFF_EXIT=$?"
All checks passed!
RUFF_EXIT=0

$ uv run pytest -q -p no:cacheprovider; echo "PYTEST_EXIT=$?"   (last lines)
1714 passed, 4 deselected in 105.99s (0:01:45)
PYTEST_EXIT=0
```

The 4 deselected tests are the opt-in real-model tests (`grep -n addopts pyproject.toml` gives `44:addopts = "-m 'not model'"`; AGENTS.md). After this report was written, `uv run pytest -q tests/test_no_local_paths.py` ran again on the new file: `2 passed` (check B).

## Extra checks

### A. Scope: planning and OpenSpec files only — MET

```
$ git diff --name-only $(git merge-base HEAD main) HEAD | grep -vE '^(\.planning|openspec)/'; echo "EXIT=$?"
EXIT=1
$ git diff --name-only $(git merge-base HEAD main) HEAD -- src tests | wc -l
       0
$ git diff --check $(git merge-base HEAD main) HEAD; echo "EXIT=$?"
EXIT=0
```

### B. No local user folder in a tracked file — MET

```
$ git grep -nE '/(Users|home)/[A-Za-z0-9._-]+/' -- . ':!tests/test_no_local_paths.py'; echo "EXIT=$?"
EXIT=1
```
`tests/test_no_local_paths.py` passed in the full run above (1714 passed), and again on this report (`2 passed`). Its pattern skips placeholders such as `/Users/<name>/`.

### C. State files agree: v6.0 closed, v7.0 active — MET

- `.planning/STATE.md` frontmatter: `milestone: v7.0`, `milestone_name: Collections, turn windows and hybrid search`, `current_phase: 38`, `status: Ready to plan`, `stopped_at: Milestone v6.0 completed and archived; milestone v7.0 initialized`, `progress.total_phases: 3`, `completed_phases: 0`.
- `.planning/state.json`: `milestone: "v7.0 — Collections, turn windows and hybrid search"`, phases 38/39/40 `pending`, `next.command: "/gsd-plan-phase 38"`.
- `.planning/PROJECT.md`: "Current State" says v6.0 Providers and readers shipped 2026-12-14, with links to the v6.0 archive, the requirement index and the archived OpenSpec change. "Current Milestone: v7.0 Collections, turn windows and hybrid search" links the v7.0 proposal.
- `.planning/ROADMAP.md`: v6.0 is a ✅ line (Phases 32–37, shipped 2026-12-14, archive link); v7.0 is the only 🚧 line.

## Anti-patterns

| File | Finding | Severity |
| --- | --- | --- |
| changed planning and OpenSpec files | `git diff --check` over the branch range is clean (exit 0). The trailing blank line in REVIEW.md that the earlier report found is gone. | — |
| PLAN.md Task 2 step 4 | Says strict validation "must report 0 failed"; HEAD reports 1 failed. The ticket criterion allows the one EMB-001 warning, and the audit records it. | Info |

## Notes

These are not gaps in the four acceptance criteria.

1. **SEM-002 maps to phases 38 and 40.** The request asked for exactly one phase per ID. This holds for 18 of 19 IDs. The split follows tasks.md (group 1 builds the `terms` table; group 3 ranks), and v6.0 did the same with SRC-005 (phases 35 and 37). A person can overrule this.
2. **The LAY-002 entry title is "Topic segment layer (removed)".** The heading is "Topic segment layer". AGENTS.md gives the format `**ID**: Title — path`, so the ` (removed)` suffix is a small format deviation. It follows the validator's suggested fix ("index LAY-002 once with its title and spec path, marked as removed"). ID, path and "no requirement text" all hold.
3. **Older records still say 18 IDs.** PLAN.md D-04 ("v7.0 indexes 18 IDs. LAY-002 (REMOVED) and CFG-001 ... are not indexed"), PLAN.md Task 4 (LAY-002 not in the layers list) and the PLAN acceptance map ("headings outside `## REMOVED`") describe the plan before commit `2496403`. REVIEW.md's earlier sections ("18 IDs") are history; its last section and SUMMARY.md say 19. This report replaces the stale VERIFICATION.md.
4. **CFG-001 is not indexed.** tasks.md group 3 names CFG-001 for a README table update, but the change has no providers delta spec, so CFG-001 is not a requirement of this change. This matches the ticket rule "every requirement ID of the v7.0 change".
5. **The phase 36 gap has no tracking issue.** Two first `mnv sync` runs at once on an empty data folder fail with "database is locked". The audit (`tech_debt`) and STATE.md "Deferred Items" record it as "needs a follow-up ticket (none open yet)". It predates this ticket.
6. **No human verification is needed for the four criteria.** Every criterion was checked by a command. Whether SEM-002 may sit in two phases, and whether the ` (removed)` marker is wanted, are judgement items for a person (Notes 1 and 2). The EMB-001 length fix is with a person in #96.

## Gaps

None.

---

_Verified: 2026-12-14T03:33:44Z_
_Verifier: Claude (gsd-verifier)_
