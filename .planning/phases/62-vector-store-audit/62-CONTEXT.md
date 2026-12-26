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

- [auto] Quality match — Q: Which comparison decides eligibility? → Selected: exact equality by question ID for all four scores, including missing values, exclusions, overall results and each tag. Report ordered hit differences when available. Source: operator guidance for the store audit, ticket comment 2, BEN-003 (benchmark runner), BEN-004 and EVAL-003 (retrieval metrics).
- Use the current DuckDB pipeline as reference. Keep the same vectors, lexical ranking, fusion and scoring. Compare stored values before display rounding. Apply the same checks to the repeat run and explain fresh cost differences. Source: operator guidance, comments 2–3 and SEM-001 (semantic search).

### Recommendation

- [auto] Multiple winners — Q: Which candidate leads? → Selected: report all eligible winners and name one. Rank by highest recall@5 lower confidence bound, then largest qualifying relative cost reduction, then candidate name in ascending order. State this order in the report. Source: operator guidance, design D4 (decision rule), BEN-003 and BEN-005 (decision report).
- Apply D4 after the quality check. Equal scores yield zero gain, leaving the cost route. Ignore undefined changes for ranking. Keep DuckDB if there is no winner.

### Agent discretion

Choose any three qualifying alternatives under BEN-004. See ticket comment 2.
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
