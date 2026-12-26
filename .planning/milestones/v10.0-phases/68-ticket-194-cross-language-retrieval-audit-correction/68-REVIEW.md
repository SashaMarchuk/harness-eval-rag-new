---
phase: 68-ticket-194-cross-language-retrieval-audit-correction
reviewed: 2026-12-26T20:29:36Z
depth: standard
files_reviewed: 37
files_reviewed_list:
  - bench/results/embeddings/cross-language/current.json
  - bench/results/embeddings/cross-language/pair-1/current.json
  - bench/results/embeddings/cross-language/pair-1/potion_base_32m.json
  - bench/results/embeddings/cross-language/pair-1/potion_base_32m.txt
  - bench/results/embeddings/cross-language/pair-2/current.json
  - bench/results/embeddings/cross-language/pair-2/potion_base_32m.json
  - bench/results/embeddings/cross-language/pair-2/potion_base_32m.txt
  - bench/results/embeddings/cross-language/potion_base_32m.json
  - bench/results/embeddings/cross-language/potion_base_32m.txt
  - bench/results/embeddings/cross-language/potion_multilingual_128m.json
  - bench/results/embeddings/cross-language/potion_multilingual_128m.txt
  - bench/results/embeddings/cross-language/potion_retrieval_32m.json
  - bench/results/embeddings/cross-language/potion_retrieval_32m.txt
  - bench/results/embeddings/cross-language/ranks.csv
  - bench/results/lexical-fusion/cross-language/bm25s.json
  - bench/results/lexical-fusion/cross-language/bm25s.txt
  - bench/results/lexical-fusion/cross-language/convex.json
  - bench/results/lexical-fusion/cross-language/convex.txt
  - bench/results/lexical-fusion/cross-language/current.json
  - bench/results/lexical-fusion/cross-language/fts5.json
  - bench/results/lexical-fusion/cross-language/fts5.txt
  - bench/results/lexical-fusion/cross-language/tantivy.json
  - bench/results/lexical-fusion/cross-language/tantivy.txt
  - bench/results/reranking/cross-language/current.json
  - bench/results/reranking/cross-language/l2.json
  - bench/results/reranking/cross-language/l2.txt
  - bench/results/reranking/cross-language/l4.json
  - bench/results/reranking/cross-language/l4.txt
  - bench/results/reranking/cross-language/l6.json
  - bench/results/reranking/cross-language/l6.txt
  - bench/results/reranking/cross-language/off.json
  - bench/results/reranking/cross-language/off.txt
  - docs/audit/REPORT.md
  - docs/audit/embeddings.md
  - docs/audit/lexical-fusion.md
  - docs/audit/reranking.md
  - tests/test_cross_language.py
findings:
  critical: 0
  warning: 0
  info: 0
  total: 0
  necessity: 0
status: clean
---

# Phase 68 cross-language retrieval review

## Summary

All 18 replay files match the original 240 question rows. The 13 saved comparisons match fresh comparator output. The merged report's gains, intervals and three cost changes match the original comparisons. The embedding decision remains provisional.

The rank trace covers all 54 tagged questions for the reference and multilingual models. The reference found one answer before fusion. The multilingual model found 14. Both retained one after fusion. The two 32M vector counts agree across the three documents. The trace contains no individual ranks for those models, so this review could only check their reported totals for consistency.

The active test checks the current SEM-003 ordering before disabling keyword scoring. The strict expected failure cites the lead decision on ticket 194. The prior replay warning is resolved. All three replay blocks use fresh temporary directories and stop on error.

## Narrative Findings (AI reviewer)

No open findings.

---

_Reviewed: 2026-12-26T20:29:36Z_
_Reviewer: the agent (gsd-code-reviewer)_
_Depth: standard_
