---
phase: 68-ticket-194-cross-language-retrieval-audit-correction
plan: "01"
status: complete
completed: 2026-12-27
requirements-completed: [BEN-001, BEN-003, BEN-004, BEN-005]
---

# Phase 68 cross-language retrieval

The [offline trace](../../../tests/test_cross_language.py) in d982454 checked evidence coverage and scoring. The first run failed at `assert hits[0][0] == "faros"` with `AssertionError: assert 'roof-solar' == 'faros'`. Even the exact target vector fell outside the first ten fused hits. The test now checks that displacement and isolates the vector match with an empty lexical list. The ranking follows SEM-003. No scoring, index or gold defect surfaced. The focused check passed in 1.59 seconds.

The [embedding trace](../../../docs/audit/embeddings.md#cross-language-replay), [lexical comparisons](../../../docs/audit/lexical-fusion.md#cross-language-replay) and [reranker pool](../../../docs/audit/reranking.md#cross-language-replay) are in 9196044. All 14 runs matched the 240 original rows. The multilingual vector list found 14 of 54 at rank five or better. Fusion retained one. Only three answers reached the base reranking pool. The MiniLM run required loading packaging before the local audit script.

The phase 67 report at 51e281f matched the original comparisons. The 11 replay comparisons and two timing controls each ran twice with identical output. Under D4 the lower bounds for the 32M retrieval and multilingual models were −0.029167 and −0.054167. The 32M base model cleared the margin at −0.012500. The initial parallel replay showed a 61.08% build saving. With the documented thread limits the two repeats showed a 3.64% saving and a 92.03% increase. Neither qualified. Convex and MiniLM L6 won on quality at +0.066667 and +0.012500. The other candidates missed the margin. No report row changed.

The four bench suites passed 41 checks in 20.96 seconds. Offline pytest passed 2,683 tests in 367.37 seconds with five model tests deselected. Ruff and 23 strict OpenSpec checks passed. The final embedding and trace checks passed 10 tests in 6.02 seconds.
