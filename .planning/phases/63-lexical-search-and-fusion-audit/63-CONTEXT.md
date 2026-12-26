# Phase 63: Lexical search and fusion audit - Context

**Gathered:** 2026-12-26
**Status:** Ready for planning

<domain>
## Phase Boundary

Ticket 157 covers the lexical-fusion audit in task group 6. Phase 67 owns the consolidated report.
</domain>

<decisions>
## Implementation Decisions

### Fusion tuning

- Use the 20 older questions in `tests/eval/retrieval-gold.jsonl` with `data/`. The operator chose this separate set. The current eval spec and `bench/run.py` confirm the pairing.
- Use mean recall@5 as the tuning objective because design D4 uses that metric. Check for ties because design D1 records saturation. Document the grid and tie handling. Freeze the weight before evaluating the 240 milestone 10 questions.

### Recommendation

- Apply design D4 first. The operator's update ranks qualifying candidates by highest recall@5 lower confidence bound, then largest qualifying relative cost reduction, then candidate name. List all qualifiers and explain the tie-break.

### Runner integration

- Use the working brief's one-change comparisons against current BM25 and reciprocal rank fusion. Pass `--set tests/eval/bench` explicitly. Allow the exact area `lexical-fusion` in `bench/run.py` while retaining candidate name checks.
- Use the `cross-language` tag for non-English meetings. The benchmark README identifies 54 rows and English questions throughout.
- Follow the operator's repeat-run guidance for individual questions, aggregates and tags. Record fresh costs separately.
</decisions>

<canonical_refs>
## Canonical References

- `openspec/changes/audit-open-alternatives/proposal.md`
- `openspec/changes/audit-open-alternatives/design.md` — D1 and D3–D5
- `openspec/changes/audit-open-alternatives/tasks.md` — group 6
- `openspec/changes/audit-open-alternatives/specs/benchmark/spec.md` — BEN-001 through BEN-004
- `openspec/specs/eval/spec.md` — EVAL-003 and CI gates
- Ticket 157 working brief and accepted operator updates
</canonical_refs>

<code_context>
## Existing Code

- `src/mnv/find.py` supplies the reference search path.
- `bench/candidates/embeddings/current.py` illustrates the adapter interface.
- `bench/compare.py` supplies paired comparisons.
</code_context>

<deferred>
## Deferred Ideas

Replacement work belongs to a separate ticket.
</deferred>
