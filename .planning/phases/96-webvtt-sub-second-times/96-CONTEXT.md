# Phase 96: WebVTT sub-second times

<domain>
Ticket 201, task group 4. See SRC-011 for scope.
</domain>

<canonical_refs>
- openspec/changes/ranking-for-every-language/proposal.md
- openspec/changes/ranking-for-every-language/design.md
- openspec/changes/ranking-for-every-language/tasks.md (group 4)
- openspec/changes/ranking-for-every-language/specs/sources/spec.md (SRC-011)
- openspec/specs/ingest/spec.md (ING-002, ING-003)
- openspec/specs/store/spec.md (STO-001)
- openspec/specs/search/spec.md (SRCH-001)
- openspec/specs/benchmark/spec.md (BEN-004, BEN-005)
</canonical_refs>

<decisions>
Ticket 201 comment 5 supersedes D-01 through D-03 below and the discussion log.
Use task 1 of 96-01-PLAN.md to reconcile SRC-011 with that decision before
implementing the tests. The roadmap and requirements index use the old title.

## Historical decisions

## Citation scope

- D-01. Follow the numeric start through stored hits. SRC-011 and ING-003 connect the reader to the chunk. Ticket 201 comments 2 and 3 settle citation scope. Keep the existing store contract under STO-001. Its table scenario leaves numeric types open. Limit any storage adjustment to precision in existing fields within the proposal's non-goals.
- D-02. Keep formatting at the display boundary under SRC-011 and SRCH-001. Use the existing Teams export in tests/fixtures/exports/teams.vtt. Document the behavior in README.md and its configuration table per comments 2 and 3.

## Audit evidence

- D-03. Refresh the live comparison and explain the corrected result alongside the milestone 10 observation in docs/audit/readers.md. BEN-004 covers the current reader. bench/readers.py compares saved bytes in --check mode. Preserve the original evidence in history and keep the candidate decision under BEN-005.
</decisions>

<code_context>
- src/mnv/ingest.py:667 floors the start. src/mnv/store.py:172–200 uses integer columns. src/mnv/search.py:94 casts the hit to an integer before formatting.
- bench/readers.py:80–94 separates verification from measurement. Review the verdict diff before accepting an updated comparison.
</code_context>
