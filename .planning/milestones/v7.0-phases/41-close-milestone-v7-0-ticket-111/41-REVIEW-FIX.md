---
phase: 41-close-milestone-v7-0-ticket-111
fixed_at: 2026-12-15T00:00:00Z
review_path: .planning/milestones/v7.0-phases/41-close-milestone-v7-0-ticket-111/41-REVIEW.md
iteration: 1
findings_in_scope: 1
fixed: 0
skipped: 1
status: none_fixed
---

# Phase 41: Code Review Fix Report

**Fixed at:** 2026-12-15
**Source review:** .planning/milestones/v7.0-phases/41-close-milestone-v7-0-ticket-111/41-REVIEW.md
**Iteration:** 1

**Summary:**
- Findings in scope: 1 (Critical + Warning)
- Fixed: 0
- Skipped: 1 (declined with a reason)
- Out of scope: IN-01 and IN-02 (Info), declined below

## Fixed Issues

None — all findings were skipped.

## Skipped Issues

### WR-01: STO-002 is ticked, but MCP queries on an openai store skip the prefix check, and no issue tracks this

**File:** `openspec/changes/archive/2026-12-15-add-collections-and-hybrid-search/tasks.md:6`
**Reason:** declined. The tick and its record follow a decision already made, and the remaining action needs a person.
- Orchestrator decision 2 (41-01-PLAN.md, 41-RESEARCH.md) ticks STO-002. Phase 38, phase 40 and quick task 261215-3w1 (PR #110) cover its scenarios.
- The gap on the MCP query paths is recorded in the v7.0 audit `tech_debt` and in STATE.md Deferred Items. v6.0 closed its phase 36 gap the same way ("needs a follow-up ticket (none open yet)").
- AGENTS.md says GSD never edits `openspec/`, so the archived `tasks.md` is not annotated. An earlier annotation (56ef548) was reverted (95540fe). No other archived `tasks.md` carries notes beyond ticks.
- The reviewer's fix is to file a follow-up issue. That is an outward action this unattended run may not take. **Open human action:** file an issue for the STO-002 prefix check on the MCP query paths (`src/mnv/mcp_query.py`, `src/mnv/mcp_embed_worker.py`), then cite it in the v7.0 audit and in STATE.md. The STO-002 text stays unchanged.
**Original issue:** STO-002 says a query on an `openai` store SHALL refuse when the configured prefixes differ from the store's. The MCP query path calls `load_openai_store_embedder` without `prefixes=`, so `check_openai_prefixes` is skipped.

### IN-01: The hand-written Purpose of the collections spec overstates routing

**File:** `openspec/specs/collections/spec.md:4`
**Reason:** declined (Info, out of the Critical+Warning fix scope). Optional wording. The requirements state the held and excluded cases exactly, and GSD does not edit `openspec/`.

### IN-02: SEM-005 cites EVAL-003, which no canonical spec defines yet

**File:** `openspec/specs/semantic-search/spec.md`
**Reason:** declined (Info, out of the Critical+Warning fix scope). The text matches the archived delta, and this ticket may not change requirement text. The reference resolves when `add-answers-and-evals` is archived.

## Gates on the final HEAD

See the step result for the runs on the final commit.

---

_Fixed: 2026-12-15_
_Fixer: Claude (orchestrator, by hand)_
_Iteration: 1_
