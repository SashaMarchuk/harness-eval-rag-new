---
phase: 68-ticket-194-cross-language-retrieval-audit-correction
reviewed: 2026-12-26T18:48:35Z
depth: standard
files_reviewed: 36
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
  - docs/audit/embeddings.md
  - docs/audit/lexical-fusion.md
  - docs/audit/reranking.md
  - tests/test_cross_language.py
findings:
  critical: 0
  warning: 1
  info: 0
  total: 1
  necessity: 0
status: issues_found
---

# Phase 68 cross-language retrieval review

## Summary

All 18 replay files match the original 240 question scores. The rank trace covers all 54 tagged questions per model. The multilingual vector list found 14 answers in the top five. Fusion kept one. The offline test isolates this ranking effect and checks the scorer. The controlled comparisons support the decisions in the phase 67 integration report.

## Narrative Findings (AI reviewer)

## Warnings

### WR-01: Replay commands overwrite the audit evidence

**File:** `docs/audit/embeddings.md:179-185`, `docs/audit/lexical-fusion.md:203-210`, `docs/audit/reranking.md:216-223`

**Issue:** Each block redirects output into the committed result files. The shell truncates each file before the runner checks the offline cache. A missing model can leave empty evidence. A successful run replaces the measured costs that the linked comparison files describe.

**Fix:** Run each block in a subshell with `set -e`. Create a fresh directory with `out=$(mktemp -d)` and use `"$out"` for all output paths and comparison inputs.
