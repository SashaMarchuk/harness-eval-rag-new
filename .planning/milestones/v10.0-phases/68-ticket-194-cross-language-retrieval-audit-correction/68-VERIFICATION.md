---
phase: 68-ticket-194-cross-language-retrieval-audit-correction
verified: 2026-12-26T20:42:08Z
status: passed
score: 3/3 must-haves verified
covered_files: [".planning/phases/68-ticket-194-cross-language-retrieval-audit-correction/68-01-PLAN.md",".planning/phases/68-ticket-194-cross-language-retrieval-audit-correction/68-01-SUMMARY.md","bench/compare.py","bench/results/embeddings/cross-language/current.json","bench/results/embeddings/cross-language/pair-1/current.json","bench/results/embeddings/cross-language/pair-1/potion_base_32m.json","bench/results/embeddings/cross-language/pair-1/potion_base_32m.txt","bench/results/embeddings/cross-language/pair-2/current.json","bench/results/embeddings/cross-language/pair-2/potion_base_32m.json","bench/results/embeddings/cross-language/pair-2/potion_base_32m.txt","bench/results/embeddings/cross-language/potion_base_32m.json","bench/results/embeddings/cross-language/potion_base_32m.txt","bench/results/embeddings/cross-language/potion_multilingual_128m.json","bench/results/embeddings/cross-language/potion_multilingual_128m.txt","bench/results/embeddings/cross-language/potion_retrieval_32m.json","bench/results/embeddings/cross-language/potion_retrieval_32m.txt","bench/results/embeddings/cross-language/ranks.csv","bench/results/lexical-fusion/cross-language/bm25s.json","bench/results/lexical-fusion/cross-language/bm25s.txt","bench/results/lexical-fusion/cross-language/convex.json","bench/results/lexical-fusion/cross-language/convex.txt","bench/results/lexical-fusion/cross-language/current.json","bench/results/lexical-fusion/cross-language/fts5.json","bench/results/lexical-fusion/cross-language/fts5.txt","bench/results/lexical-fusion/cross-language/tantivy.json","bench/results/lexical-fusion/cross-language/tantivy.txt","bench/results/reranking/cross-language/current.json","bench/results/reranking/cross-language/l2.json","bench/results/reranking/cross-language/l2.txt","bench/results/reranking/cross-language/l4.json","bench/results/reranking/cross-language/l4.txt","bench/results/reranking/cross-language/l6.json","bench/results/reranking/cross-language/l6.txt","bench/results/reranking/cross-language/off.json","bench/results/reranking/cross-language/off.txt","bench/run.py","docs/audit/REPORT.md","docs/audit/embeddings.md","docs/audit/lexical-fusion.md","docs/audit/reranking.md","openspec/changes/audit-open-alternatives/design.md","openspec/changes/audit-open-alternatives/specs/benchmark/spec.md","openspec/specs/semantic-search/spec.md","src/mnv/find.py","src/mnv/retrieval_eval.py","tests/eval/bench/retrieval-gold.jsonl","tests/test_cross_language.py"]
covered_digest: "v4:sha256:591ff67545fa36f9a01c4d1ad92036df08548ee3f0f7d78a5c04dd7f275c5852"
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: passed
  previous_score: 3/3
  gaps_closed: []
  gaps_remaining: []
  regressions: []
---

# Phase 68 verification

The cross-language audit passed under SashaMarchuk's decision in ticket 194, comment 8. The lead accepted the diagnosis and reserved the ranking change for milestone 13. The original failure remains reproducible.

## Observable truths

| Check | Status | Evidence |
| --- | --- | --- |
| Regression and diagnosis | VERIFIED | The active test records SEM-003 (hybrid ranking). The strict expected failure cites comment 8 and reproduces the wrong first result. |
| Full and tagged results | VERIFIED | I recomputed 54 tagged scores from each of 14 reports with 240 questions. Both audit tables list all four vector-only counts. |
| Decisions | VERIFIED | All 13 paired comparisons matched their saved text byte for byte. The merged report preserves the three decisions and marks the embedding choice provisional. |

## Behavioral checks and test quality

`uv run --offline pytest -q -rx tests/test_cross_language.py` returned one pass and one expected failure. The active test checks all 54 gold rows for window coverage. It verifies that the strongest vector match for the Spanish question lacks a keyword match and ranks outside the first ten. All ten higher results have keyword matches. Only then does the test isolate vector retrieval and check both Spanish answers and the runner's scoring controls.

`uv run --offline pytest -q --runxfail tests/test_cross_language.py::test_perfect_cross_language_match_should_rank_first` failed at line 58 with actual `roof-solar` and expected `faros`. The strict marker accepts only an assertion failure. The active test uses independent gold spans and explicit expected ranks. No existing tests changed outside this file.

## Artifacts, links and data

- BEN-001 and BEN-003. The test imports the current adapter, builds an index and calls the search path. In `bench/run.py` lines 21 and 68–101, the runner imports `score` and `aggregate` from `mnv.retrieval_eval` and uses them for per-question and grouped metrics.
- BEN-004. The three area audits link their committed results. I joined the gold question IDs to each report and summed recall@5. All four embeddings and five lexical configurations returned one hit each. Reranking returned zero for current, L2 and L4 and one for L6 and off.
- SEM-003. In `src/mnv/find.py` lines 202–226, positive keyword matches contribute a second term. With 40 windows, two terms give at least 0.02. A vector match alone earns at most 1/61. Both audit documents explain this ordering.
- The vector-only counts in `docs/audit/embeddings.md` and `docs/audit/lexical-fusion.md` agree. In model order base 8M, retrieval 32M, base 32M and multilingual 128M, the counts are 1, 4, 1 and 14 out of 54. I counted the current and multilingual ranks in `bench/results/embeddings/cross-language/ranks.csv`. Each had one fused hit. The two 32M counts are documented measurements. In the previous verification, the local cache lacked the pinned retrieval 32M snapshot, so the independent offline replay stopped at model loading.
- BEN-005. I ran `bench/compare.py` against each sibling reference, including two timing controls. The code uses 10,000 paired resamples and seed 0. D4 selected convex and MiniLM L6 with lower bounds of +0.066667 and +0.012500. Base 32M had a lower bound of −0.012500. Its controlled builds saved 3.64% and cost 92.03% more. Neither control qualified on another cost. The other encoders missed the margin.
- The merged `docs/audit/REPORT.md` now includes the cross-language section. I compared each of its 11 candidate entries for the affected areas with fresh `bench/compare.py` output from the original results. All gains, intervals and build, query p95 and peak memory changes match. The report retains potion-base-8M, convex and MiniLM L6. Its cross-language section explains the second term, gives the same four vector-only counts and recalls as both area documents, and marks the embedding choice provisional until milestone 13.
- I compared the complete question rows in each of the 18 replay and timing-control JSON files with the original result for that candidate. All matched. The 13 saved comparisons matched fresh CLI output byte for byte. I verified the stored measurements without rerunning model inference in this pass.

The GSD artifact checker accepted four files and rejected the results directory as a file. The link checker missed the Python import and could not read a directory. Direct inspection and comparison runs verified both links. No dynamic UI or declared shell probes apply.

## Other checks

`uv run --offline ruff check .` passed. `openspec validate --all --strict` passed all 23 checks. The full amended suite passed in 298.11 seconds with 2,683 passes, five deselected model tests and one expected failure under `uv run --offline pytest -q`. The diff from classification shows only the new regression file under tests and no changes to production code or dependencies. No unresolved debt markers surfaced.

## Advisory

The two 32M vector counts lack individual rank rows in the committed trace. Both audit tables record them. No human check remains under the amended acceptance.
