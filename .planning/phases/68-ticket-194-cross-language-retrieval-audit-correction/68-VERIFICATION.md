---
phase: 68-ticket-194-cross-language-retrieval-audit-correction
verified: 2026-12-26T18:59:05Z
status: gaps_found
score: 2/3 must-haves verified
covered_files: [".planning/phases/68-ticket-194-cross-language-retrieval-audit-correction/68-01-PLAN.md",".planning/phases/68-ticket-194-cross-language-retrieval-audit-correction/68-01-SUMMARY.md","bench/compare.py","bench/results/embeddings/cross-language/current.json","bench/results/embeddings/cross-language/pair-1/current.json","bench/results/embeddings/cross-language/pair-1/potion_base_32m.json","bench/results/embeddings/cross-language/pair-1/potion_base_32m.txt","bench/results/embeddings/cross-language/pair-2/current.json","bench/results/embeddings/cross-language/pair-2/potion_base_32m.json","bench/results/embeddings/cross-language/pair-2/potion_base_32m.txt","bench/results/embeddings/cross-language/potion_base_32m.json","bench/results/embeddings/cross-language/potion_base_32m.txt","bench/results/embeddings/cross-language/potion_multilingual_128m.json","bench/results/embeddings/cross-language/potion_multilingual_128m.txt","bench/results/embeddings/cross-language/potion_retrieval_32m.json","bench/results/embeddings/cross-language/potion_retrieval_32m.txt","bench/results/embeddings/cross-language/ranks.csv","bench/results/lexical-fusion/cross-language/bm25s.json","bench/results/lexical-fusion/cross-language/bm25s.txt","bench/results/lexical-fusion/cross-language/convex.json","bench/results/lexical-fusion/cross-language/convex.txt","bench/results/lexical-fusion/cross-language/current.json","bench/results/lexical-fusion/cross-language/fts5.json","bench/results/lexical-fusion/cross-language/fts5.txt","bench/results/lexical-fusion/cross-language/tantivy.json","bench/results/lexical-fusion/cross-language/tantivy.txt","bench/results/reranking/cross-language/current.json","bench/results/reranking/cross-language/l2.json","bench/results/reranking/cross-language/l2.txt","bench/results/reranking/cross-language/l4.json","bench/results/reranking/cross-language/l4.txt","bench/results/reranking/cross-language/l6.json","bench/results/reranking/cross-language/l6.txt","bench/results/reranking/cross-language/off.json","bench/results/reranking/cross-language/off.txt","bench/run.py","docs/audit/embeddings.md","docs/audit/lexical-fusion.md","docs/audit/reranking.md","openspec/changes/audit-open-alternatives/design.md","src/mnv/find.py","src/mnv/retrieval_eval.py","tests/test_cross_language.py"]
covered_digest: "v4:sha256:0a0724ccff00acd69c911b0fa150fc209cf287e93409b723bddda58882bd10a5"
behavior_unverified: 0
overrides_applied: 0
gaps:
  - truth: "Ticket 194 regression and correction"
    status: failed
    reason: "The initial first-place assertion still fails. The final test expects displacement and then bypasses keyword retrieval."
    artifacts:
      - path: tests/test_cross_language.py
        issue: "The test confirms existing ranking behavior."
    missing:
      - "Evidence of a failing regression passing after a source correction, or an explicit acceptance of the diagnosis alone."
---

# Phase 68 verification

The cross-language audit traced the misses and reconciled all three decisions. The diagnostic branch of plan 68-01 succeeded. Ticket 194 still lacks a demonstrated fix.

## Observable truths

| Check | Status | Evidence |
| --- | --- | --- |
| Regression and fix | FAILED | The first-place check still fails on the current search path. The committed test passes with a different expectation. |
| Full and tagged results | VERIFIED | All 14 saved replays match the original per-question metrics and tag aggregates. The three audit documents link their results. |
| Decision comparison | VERIFIED | All 13 saved comparisons match fresh output. The decisions agree with the phase 67 report. |

## Behavioral checks

`uv run --offline pytest -q tests/test_cross_language.py::test_cross_language_windows_and_scores` passed in 2.80 seconds. The test checks coverage of all 54 tagged rows, the two Spanish spans, isolated vector retrieval and scoring controls.

I ran the same test through Python's runpy with an in-memory wrapper around find. I asserted that the first fused hit belonged to faros. The run failed with `AssertionError: roof-solar`. The committed test at lines 46–57 instead expects faros outside the first ten and disables BM25 before checking first place. The diff from the classification commit through review contains no search, adapter, runner or data fix.

The ranking matches SEM-003 (hybrid ranking). In src/mnv/find.py lines 202–224, positive keyword matches receive a second rank contribution. With 40 windows a dual match earns at least 2/100. An unmatched keyword leaves at most 1/61. The multilingual trace in bench/results/embeddings/cross-language/ranks.csv has 54 rows. I counted 14 vector hits in the top five, one positive keyword match and one fused hit in the top five. The mechanism explains the result without evidence of an implementation defect.

## Artifacts and links

The GSD artifact check passed four files and rejected the results directory as a file. I checked its contents directly. The link checker missed the Python module import and could not read the directory. Manual checks confirmed both links.

- BEN-001 (benchmark set) and BEN-003 (runner). bench/run.py imports score and aggregate from mnv.retrieval_eval. The test exercises evaluate with controlled hits and checks the tag aggregate.
- BEN-004 (area audits). The three cross-language tables link the 14 JSON files under bench/results. Each has 240 rows. Embeddings and lexical fusion each returned one hit in 54 per configuration. Reranking returned zero for current, L2 and L4 and one for L6 and off. The reranking audit identifies three correct windows in the shared pool.
- BEN-005 (decision report). I ran bench/compare.py with Python under uv run --offline for each saved comparison against its sibling current.json. All 11 candidates and two timing controls matched their text files byte for byte. The comparator uses 10,000 paired resamples with seed 0. I inspected the phase 67 report using `git show 51e281f:docs/audit/REPORT.md`. This worktree lacks that report. No decision changed, so no row edit was due.

## Decision evidence

D4 (comparison rule) selects convex and MiniLM L6 on quality. Their lower bounds were +0.066667 and +0.012500. The 32M base embedding cleared the cost margin at −0.012500. Its initial build saving was 61.08%. Controlled repeats showed a 3.64% saving and a 92.03% increase. Neither repeat qualified on another cost. The remaining alternatives missed the quality margin. The original embedding decision stands.

## Other checks

The parent worker confirmed Ruff and 23 strict OpenSpec checks passed. Full offline pytest runs separately. I verified saved model outputs and reran comparisons using those files. The model runs themselves are execution evidence. No declared probes or unresolved debt markers surfaced. Original results, dependencies and production components stayed intact.

No human test is pending. The regression gap concerns the explicit ticket acceptance check.
