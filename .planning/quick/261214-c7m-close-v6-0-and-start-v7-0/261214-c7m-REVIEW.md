---
task: 261214-c7m
ticket: 95
reviewed: 2026-12-14
scope: diff of harness/20261214-021519-9eace4/t95 against ho/20261214-021519-9eace4 (897644c)
status: clean
findings:
  critical: 0
  warning: 0
  info: 6
  fixed: 2
  declined: 4
---

# Code review — quick task 261214-c7m (close v6.0, start v7.0)

Ticket 95 has no GSD phase (classify and plan steps), so `/gsd-code-review <phase>` does not apply. This review covers the branch diff against the run base. The diff touches only `.planning/` and `openspec/`; no source, test, HTML, CSS or JS file changed, so the PRC-001 media check (`.github/scripts/check_pr_media.py`) does not trigger.

## Checks

- Promoted specs: the requirement blocks of `openspec/specs/providers` and `openspec/specs/sources` are identical to the archived delta specs. The EMB-001, ING-001 and ING-002 blocks in the canonical specs are byte-identical to the archived MODIFIED blocks (each `### Requirement:` block extracted and compared).
- The archived `tasks.md` differs from the change only by ticked boxes.
- `openspec validate --all --strict`: 17 passed, 1 failed (`spec/embeddings`). `openspec validate embeddings --type spec --strict` reports one issue only: `requirements[0]` (EMB-001) text over 500 characters. That warning is accepted in ticket comment 8 and recorded in the v6.0 audit.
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
