---
phase: 41-close-milestone-v7-0-ticket-111
fixed_at: 2026-12-15
review_path: .planning/milestones/v7.0-phases/41-close-milestone-v7-0-ticket-111/41-REVIEW.md
iteration: 1
fix_scope: critical_warning
findings_in_scope: 1
fixed: 1
skipped: 0
declined_info: 2
status: all_fixed
---

# Phase 41: Code Review Fix Report

## Fixed

### WR-01: the STO-002 box is ticked, but the MCP prefix check is still open

- **Fix:** line 6 of `openspec/changes/archive/2026-12-15-add-collections-and-hybrid-search/tasks.md` now says that the STO-002 prefix check on the MCP query paths is open tech debt. It points at `.planning/milestones/v7.0-MILESTONE-AUDIT.md`. So the ticked box no longer claims more than the code does.
- **Why the box stays ticked:** orchestrator decision 2 (41-01-PLAN.md, 41-RESEARCH.md) ticks STO-002. Phase 38, phase 40 and quick task 261215-3w1 (PR #110) cover its scenarios. The remaining gap is tracked in the v7.0 audit `tech_debt` and in STATE.md Deferred Items, the same way v6.0 recorded its phase 36 gap.
- **Not done here:** filing a GitHub issue for the gap. That is an outward action, and this unattended run has no authority for it. A person should file it and cite it in the audit and in STATE.md. The STO-002 requirement text is unchanged.

## Declined (Info, outside the fix scope)

- **IN-01** (collections Purpose says "one collection"): optional wording in a hand-written Purpose line. Routing can also hold or exclude a meeting, but the requirements state that exactly. Left unchanged to keep this closeout minimal.
- **IN-02** (SEM-005 cites EVAL-003 from the active change `add-answers-and-evals`): the text matches the archived delta, and this ticket may not change requirement text. The reference resolves when that change is archived.

## Gates after the fix

- `openspec validate --all --strict`: 16 passed, 2 failed. The only warnings are the accepted length warnings on EMB-001, STO-001 and STO-002 (#96). The two INFO lines concern `add-answers-and-evals` and exist on the base.
- `uv run ruff check .`: All checks passed.
- `uv run pytest`: 2119 passed, 5 deselected.
