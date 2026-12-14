---
task: 261214-c7m
ticket: 95
reviewed: 2026-12-14
scope: diff of harness/20261214-021519-9eace4/t95 against ho/20261214-021519-9eace4 (897644c)
status: clean
findings:
  critical: 0
  warning: 0
  info: 11
  fixed: 5
  declined: 6
---

# Code review — quick task 261214-c7m (close v6.0, start v7.0)

Ticket 95 has no GSD phase (classify and plan steps), so `/gsd-code-review <phase>` does not apply. This review covers the branch diff against the run base. The diff touches only `.planning/` and `openspec/`; no source, test, HTML, CSS or JS file changed, so the PRC-001 media check (`.github/scripts/check_pr_media.py`) does not trigger.

## Checks

- Promoted specs: the requirement blocks of `openspec/specs/providers` and `openspec/specs/sources` are identical to the archived delta specs. The EMB-001, ING-001 and ING-002 blocks in the canonical specs are byte-identical to the archived MODIFIED blocks (each `### Requirement:` block extracted and compared).
- The archived `tasks.md` differs from the change only by ticked boxes.
- `openspec validate --all --strict`: 17 passed, 1 failed (`spec/embeddings`). `openspec validate embeddings --type spec --strict` reports one issue only: `requirements[0]` (EMB-001) text over 500 characters. The ticket #95 acceptance criterion allows that one warning, and the v6.0 audit records it.
- v7.0 `REQUIREMENTS.md`: 18 IDs, each once, title and spec path only; the set equals the ADDED/MODIFIED headings of `add-collections-and-hybrid-search` (LAY-002 is REMOVED and not indexed; no CFG delta).
- `ROADMAP.md`: phases 38, 39 and 40 map to task groups 1, 2 and 3 of `tasks.md` in order. The requirement lists match the group lines after the IN-05 fix.
- v6.0 archive: 37 PLAN and 37 SUMMARY files under `milestones/v6.0-phases/`, matching "37 plans" in MILESTONES.md and the audit.
- Relative links in the new and changed top-level planning files resolve.

## Findings

### IN-01 (fixed): Deferred gap status contradicted the audit
`.planning/STATE.md` Deferred Items said `gaps_found, follow-up ticket`, which reads as if a ticket exists. The audit and Operator Next Steps say no issue tracks the gap. Fixed: the status now reads `gaps_found, needs a follow-up ticket (none open yet)`.

### IN-02 (declined): Archived phase files link to `openspec/changes/add-providers-and-readers/`
Files under `milestones/v6.0-phases/` link to the change path that moved to the archive. Declined: these are historical records moved unchanged, and the v5.0 archive (`v5.0-phases/`) has the same links to its pre-archive change path. Rewriting phase history is out of scope.

### IN-03 (declined): Phase 35 summaries name `.planning/phases/35-readers/ui-check/*.png`
The screenshots moved with the phase folder. Declined: the paths are historical text; PR #90 links its screenshots on its own branch (`harness/76-readers`), which this move does not touch.

### IN-04 (declined): Phase 39 canonical_refs list only the collections spec
Phase 39 may also read the store spec for COL-006 (collection stores). Declined: the refs list each spec that holds the phase's requirements, the same rule as phases 38 and 40; the planner for phase 39 reads design.md, which is listed.

### IN-05 (fixed): Phase 38 did not name the SEM-002 `terms` table build
`tasks.md` group 1 says it includes "the `terms` table build of SEM-002", but ROADMAP.md listed SEM-002 only under phase 40. Phase 38 already had the semantic-search spec in its refs. Fixed: phase 38 lists SEM-002 with the note "the `terms` table build only" and a success criterion that points at the SEM-002 spec and task group 1, with no requirement text. This follows the v6.0 roadmap, which listed SRC-005 under both phases 35 and 37. REQUIREMENTS.md still lists SEM-002 once.

### IN-06 (declined): Live files still name `openspec/changes/add-providers-and-readers/`
`git grep` outside the archive and `v6.0-phases/` finds the path in module and test docstrings under `src/` and `tests/`, and in the quick-task PLAN.md. Declined: the docstrings are product code, which the ticket excludes (the plan recorded this, and no test reads those paths at runtime). The PLAN.md lines describe the state before the archive. No live `.planning` state file or `openspec/` file names the old path.

## Gates after fixes

- `uv run ruff check .`: All checks passed!
- `uv run pytest`: 1714 passed, 4 deselected

## Re-review after commit 2078aa0 (execute corrective round)

Scope: `git diff d8bb9e1..HEAD`. Commit 7600921 added the quick-task VERIFICATION.md. Commit 2078aa0 changed one line of `.planning/milestones/v6.0-MILESTONE-AUDIT.md`: the audit now cites the ticket #95 acceptance criterion, not comment 8, as the basis for the accepted EMB-001 warning.

### IN-07 (fixed): SUMMARY.md and this review still cited comment 8
`261214-c7m-SUMMARY.md` and the Checks list above named "comment 8" as the basis for the accepted warning. The audit now cites the acceptance criterion. Fixed: both lines now cite the ticket #95 acceptance criterion.

### IN-08 (declined): VERIFICATION.md quotes the earlier audit line
`261214-c7m-VERIFICATION.md` (lines 46, 119 and 379) quotes the audit text from before 2078aa0, with "comment 8". Declined: it is the verify step's record of commit 7600921, and the quote was exact at that commit. The verify step rewrites this file when it runs again. The meaning is unchanged: one EMB-001 length warning, accepted and recorded.

### Re-checks on the current branch
- `openspec validate --all --strict`: 17 passed, 1 failed (`spec/embeddings`, the allowed EMB-001 length warning only).
- `.planning/REQUIREMENTS.md`: 18 IDs, each once; the v7.0 change has 19 `### Requirement:` headings, and the one extra is the REMOVED LAY-002.
- `.planning/MILESTONES.md` has the v6.0 entry; the three `v6.0-*.md` files and `v6.0-phases/` (32 to 37) exist.
- `.planning/ROADMAP.md`: v7.0 active, phases 38, 39 and 40.
- No local user folder path in the quick-task files.

## Re-review after commit 2496403 (LAY-002 corrective round)

Scope: `git diff 86453cc..2496403`. Commits c5c5f21 and ec71613 touch only the verify and ship records. Commit 2496403 adds LAY-002 (Topic segment layer, removed) to `.planning/REQUIREMENTS.md` and to the phase 38 requirement list, after the validator found the index short of the change's 19 `### Requirement:` headings.

### IN-09 (fixed): Phase 38 maps LAY-002 but has no success criterion for it
Every other ID on the phase 38 requirement line has a success criterion, so the phase 38 verifier had nothing to check for LAY-002. Fixed: criterion 9 says to remove the old topic segment layer and links the LAY-002 heading in the layers delta spec. No requirement text is copied.

### IN-10 (fixed): SUMMARY.md task 4 still said 18 IDs
The corrective-round section said 19, but the task 4 line still said 18. Fixed: task 4 now says 18 at first and 19 after the corrective round.

### IN-11 (declined): PLAN.md D-04, this review's earlier checks and VERIFICATION.md say 18 IDs
They record the state when each was written. SUMMARY.md records that D-04 changed. The verify step rewrites VERIFICATION.md when it runs again. The earlier re-checks above are history; the current count is below.

### Re-checks on the current branch
- `.planning/REQUIREMENTS.md`: 19 IDs, each once, equal to the 19 `### Requirement:` headings of `add-collections-and-hybrid-search` (titles and spec paths match). No line contains SHALL.
- `.planning/ROADMAP.md`: phase 38 lists LAY-002 (removed), matching tasks.md group 1 "(LAY-002 removed)". The new criterion's anchor matches the heading.
- Gates: `uv run ruff check .` All checks passed!; `uv run pytest` 1714 passed, 4 deselected; `openspec validate --all --strict` 17 passed, 1 failed (`spec/embeddings`, the allowed EMB-001 length warning only).
