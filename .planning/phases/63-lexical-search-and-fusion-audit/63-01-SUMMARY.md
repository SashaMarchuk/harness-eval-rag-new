---
phase: 63-lexical-search-and-fusion-audit
plan: "01"
requirements-completed: []
---

# Reference and tuning

The lexical CLI reuses the embeddings reference. Hash fixtures matched ordered spans and scores. The convex adapter freezes the lexical weight at 0.0.

On 2026-12-26, Apple M4 Pro, macOS 26.5.2, Python 3.13.18, model2vec 0.12.1, cached minishlab/potion-base-8M revision bf8b056651a2c21b8d2565580b8569da283cab23.

```sh
HF_HUB_OFFLINE=1 MNV_EMBEDDER=model2vec uv run python bench/lexical_search.py
```

The 20 distinct questions in `tests/eval/retrieval-gold.jsonl` used `data/`. Mean recall@5 by lexical weight was

| Weight | 0.0 | 0.1 | 0.2 | 0.3 | 0.4 | 0.5 | 0.6 | 0.7 | 0.8 | 0.9 | 1.0 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Recall | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |

The smallest maximizing weight won. The full grid tied.
