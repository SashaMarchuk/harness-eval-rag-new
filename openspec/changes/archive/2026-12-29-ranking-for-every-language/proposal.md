# Ranking that works in every language (milestone 14)

## Why
The milestone 10 audit found that hybrid ranking fails on questions asked in another language than the meeting: every configuration scored 1 of 54 such questions in the top five. Reciprocal rank fusion gives an item found by both keyword and vector search two rank terms, so a meeting in another language, which never matches the question's keywords, loses to unrelated windows with a stray keyword match. With vectors alone the multilingual model finds 14 of 54. The audit also found a tuned score fusion and a small local reranker that win on quality, and a difference in the first Teams start time.

This milestone is the `multilingual` language mode of the two-mode decision; the `english` mode (translate everything to English) is milestone 12, `translate-to-english`.

## What changes
- Score fusion with a tuned keyword weight replaces reciprocal rank fusion as the default when it passes the gate, and a meeting in another language than the question is ranked by meaning alone (SEM-003 modified).
- The keyword weight is chosen by cross-validation on the synthetic benchmark and on real public meetings (RNK-001), and a quality gate checks the change on held-out questions of both (RNK-002).
- The default embedder is decided again under the new ranking, for each language mode on its own (RNK-003).
- An optional local reranker (ANS-003 modified).
- Every reader rounds utterance starts down to whole seconds (SRC-011).

## Impact
- `src/mnv/find.py`, the answer path, the configuration table, `bench/`, `docs/audit/`. The local reranker is an optional extra; the default install does not grow.
- Stores need no rebuild for the fusion change. An embedder change needs a rebuild, which RNK-003 covers.

## Non-goals
- No change to chunking (its audit win did not repeat on replay), to the store or to the metrics.
