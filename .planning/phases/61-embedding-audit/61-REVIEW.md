---
phase: 61-embedding-audit
reviewed: 2026-12-26T15:19:18Z
depth: standard
iteration: 1
files_reviewed: 11
files_reviewed_list:
  - bench/candidates/embeddings/current.py
  - bench/candidates/embeddings/potion_base_32m.py
  - bench/candidates/embeddings/potion_multilingual_128m.py
  - bench/candidates/embeddings/potion_retrieval_32m.py
  - bench/candidates/embeddings/static.py
  - bench/results/embeddings/current.json
  - bench/results/embeddings/potion_base_32m.json
  - bench/results/embeddings/potion_multilingual_128m.json
  - bench/results/embeddings/potion_retrieval_32m.json
  - docs/audit/embeddings.md
  - tests/test_embedding_audit.py
findings:
  critical: 0
  warning: 0
  info: 0
  total: 0
  necessity: 0
status: clean
---

> **Timing correction, 2026-12-27.** This record describes the earlier run. The [corrected audit](../../../docs/audit/embeddings.md) supersedes its cost figures and recommendation. After aligning dependency imports, the 32M base build took 14.05% longer than the reference. Keep potion-base-8M. All quality scores and size measurements matched.

# Phase 61 embedding audit review

## Summary

Reviewed the embedding audit through the package pin and replay update in `fef673f`. No findings.

## Narrative Findings (AI reviewer)

The three candidate commands select the project's model2vec version. Each command names the adapter and output file for the same model. The adapters resolve pinned snapshots locally and share the production normalization logic. The indexing and search patches restore the original functions on exit.

I grouped the 240 saved scores for each model using the gold tags and meeting languages. All 40 quality rows and four cost rows match the audit at the displayed precision. The benchmark guide identifies English as the query language. The report labels the evidence language groups accordingly.

The reported lower bound for potion-base-32M is −0.0125. Its build time fell 40.55%. Only this candidate qualified under D4 (decision rule).
