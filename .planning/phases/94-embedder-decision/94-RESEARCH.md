# Phase 94 research

<canonical_refs>
@openspec/changes/ranking-for-every-language/proposal.md
@openspec/changes/ranking-for-every-language/design.md
@openspec/changes/ranking-for-every-language/specs/benchmark/spec.md
@openspec/changes/ranking-for-every-language/tasks.md
@openspec/changes/archive/2026-12-27-audit-open-alternatives/design.md
</canonical_refs>

StaticAdapter.query patches semantic.get_embedder with _load, which constructs a fresh Encoder. The build already loads the same revision. Keep the instance on the adapter.

The audit lists four commands. Use bench/compare.py for paired estimates and bench/tune_fusion.py for the shared store. Check the phase 93 summary before replay. Carry the lead decision from ticket 199 (embedder selection) into OpenSpec before measurement.

The ingest CLI resolves the provider early. Trace that fallback and build.embedder_name before changing defaults. Check semantic.store_embedder and the MCP worker independently because a provider alias can represent multiple revisions.

Replay inputs for RNK-003 verification

- Check BEN-001 by tag, including the 54 cross-language and 186 remaining questions. Verify the English replay against recorded translations.
- Check BEN-007 across de, es, fr and uk. Verify the pooled calculation against the 114 individual outcomes.
- Check all 481 QMSum questions against one index of 70 validation and test meetings. Compare the trial at keyword weight 0.5 with the phase 93 configuration.
- Keep the ticket trial as a comparison fixture only. Calculate decisions from the new paired observations against potion-base-8M.
