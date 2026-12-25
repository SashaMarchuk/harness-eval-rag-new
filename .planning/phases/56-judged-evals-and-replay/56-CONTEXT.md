# Phase 56: Judged evals and replay - Context

**Gathered:** 2026-12-26
**Status:** Ready for planning

<domain>
## Phase Boundary

Group 3 in openspec/changes/add-answers-and-evals/tasks.md.
</domain>

<decisions>
## Implementation Decisions

- **D-01:** Which baseline? Use the merged retrieval work in phase 55. See group 2 in tasks.md, 55-03-SUMMARY.md and EVAL-002 (stage command), EVAL-003 (retrieval) and EVAL-007 (comparison and CI). Reuse src/mnv/retrieval_eval.py for shared reporting and comparison. Preserve tests/test_retrieval_gate.py.
- **D-02:** Which fixtures? Use tests/eval/retrieval-gold.jsonl and add answer-gold.jsonl, summary-gold.jsonl and extraction-gold.jsonl alongside it. See ticket 145 (judged evaluations), comments 2–3, group 3 and EVAL-004 (answers), EVAL-005 (summaries), EVAL-006 (extraction) and EVAL-007 (CI).
- **D-03:** Which inputs? Use the existing answer pipeline and its sent context for EVAL-004 and ANS-001 (answer command). Use stored meeting notes, segments and items for EVAL-005 and EVAL-006 under ENR-002 (summaries) and ENR-003 (items). Use the judge role for evaluation, independent of ANS-004 (optional support check).
- **D-04:** How to handle recording? Use the existing CLI flags in src/mnv/cli.py. Ticket comment 2 selects provider fallback and persistence on a miss with recording enabled. Use the same lookup for subsequent replay. See EVAL-007 (replay miss and CI) and design.md D2 (offline checks). Use scripted replies for CI.
- **D-05:** What belongs in the table? Check the existing README table against src/mnv/config.py and ANS-001, ANS-003 (reranking), ANS-004 and ANS-005 (abstention). The eight answer settings and chat roles already appear there. Apply CFG-001 (one reference table) and CFG-002 (model roles) with ticket comment 2.

### the agent's Discretion

Replay file layout, stable serialization of the lookup tuple and fixture contents are implementation details under EVAL-007.
</decisions>

<canonical_refs>
## Canonical References

- openspec/changes/add-answers-and-evals/proposal.md
- openspec/changes/add-answers-and-evals/design.md
- openspec/changes/add-answers-and-evals/tasks.md
- openspec/changes/add-answers-and-evals/specs/eval/spec.md
- openspec/changes/add-answers-and-evals/specs/answer/spec.md
- openspec/specs/enrichment/spec.md
- openspec/specs/providers/spec.md
</canonical_refs>

<code_context>
## Existing Code Insights

The stage parser already accepts both replay flags. The retrieval runner owns gold parsing and output formatting.
</code_context>

<deferred>
## Deferred Ideas

None.
</deferred>
