# Phase 62: Vector store audit - Context

**Gathered:** 2026-12-26
**Status:** Ready for planning

<domain>
## Phase Boundary

Ticket 156 (vector store audit) covers task group 5 under BEN-004 (area audits).
</domain>

<decisions>
## Implementation Decisions

### Exact search

See ticket 156, comments 2–3, BEN-003 (benchmark runner), BEN-004 (area audits), EVAL-003 (retrieval metrics) and SEM-001 (semantic search). The discussion log records the comparison options.

### Recommendation

See design D4 and BEN-005 (decision report). The discussion log records the operator decision. The audit in `docs/audit/store.md` reports the measured outcome.

### Agent discretion

See ticket comment 2 and BEN-004 for candidate selection.
</decisions>

<canonical_refs>
## Canonical References

- openspec/changes/audit-open-alternatives/proposal.md
- openspec/changes/audit-open-alternatives/design.md (D3–D5)
- openspec/changes/audit-open-alternatives/tasks.md (group 5)
- openspec/changes/audit-open-alternatives/specs/benchmark/spec.md (BEN-001 through BEN-005)
- openspec/specs/eval/spec.md (EVAL-003)
- openspec/specs/semantic-search/spec.md (SEM-001)
</canonical_refs>

<code_context>
## Existing Code Insights

- Use the synthetic set explicitly with `--set tests/eval/bench`. See BEN-001 (benchmark set), BEN-002 (baseline) and ticket comment 3.
- See `bench/candidates/embeddings/current.py` for span mapping and `src/mnv/find.py` for exhaustive dot products and rank fusion.
- `bench/run.py` retains scores by question ID but omits hit identities. `bench/compare.py` marks zero-baseline cost changes undefined.
</code_context>

<deferred>
## Deferred Ideas

Any replacement belongs to a separate ticket under design D3.
</deferred>
