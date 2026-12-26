# Phase 61: Embedding audit - Context

**Discussed:** 2026-12-26
**Status:** Ready for planning

<domain>
## Phase Boundary

Ticket 155 covers the embeddings decision in task group 4. Group 10 owns the combined report. A later milestone owns any replacement.
</domain>

<decisions>
## Implementation Decisions

### Reproduction

- **D-01:** Compare scores by question ID and check overall and tagged scores against the committed run. Record fresh costs and explain variation. Source for the match criterion is the operator's rerun guidance. See BEN-003 (benchmark runner), BEN-004 (area audits), design D5 and `bench/run.py` (live timings and peak memory).
- **D-02:** Use the current adapter with `MNV_EMBEDDER=model2vec` and `--set tests/eval/bench` for the pinned baseline. See BEN-001 (benchmark set), BEN-002 (recorded baseline), the working brief and `bench/candidates/embeddings/current.py`.

### Recommendation

- **D-03:** Apply design D4 first. List every qualifier. Rank by highest lower confidence bound for recall@5 gain, then largest qualifying relative cost reduction, then candidate name. Name the first and state the tie-break. Keep the baseline if none qualify. Source for ordering is the operator's ranking guidance. See BEN-003, BEN-004 and BEN-005 (decision report).
- **D-04:** Treat undefined cost changes as unavailable evidence. The current adapter declares no extra packages and `bench/compare.py` prints undefined for a zero baseline. See BEN-003 and design D4.

### Planner discretion

- Choose eligible candidates from the examples or other suitable models under the pickup assumptions. Check licenses and pinned cached weights before measurement. See BEN-004 and design D3–D5.
</decisions>

<canonical_refs>
## Canonical References

- `openspec/changes/audit-open-alternatives/proposal.md`
- `openspec/changes/audit-open-alternatives/design.md`
- `openspec/changes/audit-open-alternatives/tasks.md`
- `openspec/changes/audit-open-alternatives/specs/benchmark/spec.md`
- `.planning/ROADMAP.md` (phase 61)
- `tests/eval/bench/README.md` and `tests/eval/bench/retrieval-gold.jsonl`
- `bench/run.py`, `bench/compare.py` and `bench/candidates/embeddings/current.py`
</canonical_refs>

<code_context>
## Existing Code Insights

The runner returns rows, metrics, tags and costs. For the working brief's language breakdown, join scores by question ID to the evidence meeting language in the benchmark README. All queries are English. See BEN-001.
</code_context>

<deferred>
## Deferred Ideas

Replacement work follows the audit under design D3.
</deferred>
