# Phase 64: Reranking audit - Context

**Gathered:** 2026-12-26
**Status:** Ready for planning

<domain>
## Phase boundary

Ticket 158 (reranking audit), task group 7 only. Use the working brief in comment 3 and the accepted operator audit guidance. Revert the phase commits to roll back.
</domain>

<decisions>
## Reference

- **D-01:** [auto] Reference choice — Use the operator's audit-only command provider with `minishlab/potion-base-8M` at `bf8b056651a2c21b8d2565580b8569da283cab23` (pinned model revision in `src/mnv/embeddings.py`). Use cached weights on CPU. Configure the classify role for the benchmark and exercise `src/mnv/answer.py::_rank` on the same retrieval pool as the other adapters. The defaults in `src/mnv/config.py` explain why the command needs explicit configuration. See ANS-003 (optional reranking), CFG-002 (roles), CFG-007 (command provider), CFG-008 (classify contract) and BEN-004 (area audits).
- **D-02:** Use the original question inside the reranking prompt and the passage from the delimited data block. Map cosine similarity to `p_yes` with `clip((1 + cosine) / 2, 0, 1)`. This linear mapping preserves order. Document the command and the limits of this relevance proxy. It measures embedding similarity and has no probability calibration. Source — operator audit guidance, CFG-008 and the normalization in `src/mnv/embeddings.py`.
- **D-03:** Use the separate off run for latency deltas and the command run as the first input to each comparison. Source — ticket comment 2, ANS-003 and BEN-003 (runner).

## Replay and recommendation

- **D-04:** [auto] Replay criterion — Match `rows` by question ID, `metrics`, `tags`, `n` and `excluded` exactly. Record fresh `costs` and explain changes. Use the committed pair for repeat comparisons. Source — operator replay guidance and BEN-003, with field names from `bench/run.py`.
- **D-05:** Apply design D4 under BEN-005 (decision report). For multiple eligible candidates, list all and select by descending recall@5 lower bound, then descending largest qualifying relative cost reduction, then ascending candidate name. State the tie-break in the area report. Source — operator audit guidance.

### Planner discretion

Ticket comments 2 and 3 leave model selection open within BEN-004 and design D3–D5. Start with the three examples in the ticket and check local availability.
</decisions>

<canonical_refs>
## Sources

- openspec/changes/audit-open-alternatives/proposal.md
- openspec/changes/audit-open-alternatives/design.md
- openspec/changes/audit-open-alternatives/tasks.md
- openspec/changes/audit-open-alternatives/specs/benchmark/spec.md
- openspec/specs/answer/spec.md
- openspec/specs/providers/spec.md
</canonical_refs>

<code_context>
## Existing paths

Use `bench/candidates/embeddings/current.py` for retrieval context and `src/mnv/role_contracts.py` for the command payload. Check `bench/compare.py` against the saved results.
</code_context>

<deferred>
Any replacement belongs in a follow-up ticket under design D3.
</deferred>
