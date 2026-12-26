# Lexical search and fusion audit

**Replace with convex.** Eligible in order: convex.

Convex improved recall@5 from 0.562500 to 0.670833. Its gain of 0.108333 has a lower bound of +0.066667. Cross-language recall@5 stayed at 0.018519. FTS5 and bm25s each had a lower bound of −0.029167. Tantivy reduced p95 latency by 30.16%, but its lower bound was −0.033333. All three missed the −0.02 quality cutoff for a cost win.

The decision uses the lower 95% bound for recall@5 gain. A positive bound wins on quality. A bound above −0.02 also qualifies with at least 30% savings in build time, p95 latency, peak resident memory or extra install size. Rank by highest lower bound, then largest qualifying reduction, then ascending candidate name.

## Configurations

| Candidate | Source | Version | License | Lexical scorer | Fusion |
|---|---|---|---|---|---|
| current | [mini-mnv](../../src/mnv/find.py) | 0.1.0 | MIT | BM25 | Reciprocal rank |
| fts5 | [SQLite](https://sqlite.org/fts5.html) | 3.53.1 | Public domain | FTS5 BM25 | Reciprocal rank |
| bm25s | [bm25s](https://github.com/xhluca/bm25s/tree/0.3.17) | 0.3.17 | MIT | Lucene variant | Reciprocal rank |
| tantivy | [tantivy-py](https://github.com/quickwit-oss/tantivy-py/tree/0.27.0) | 0.27.0 | MIT | Tantivy BM25 | Reciprocal rank |
| convex | [Local adapter](../../bench/candidates/lexical-fusion/convex.py) | 0.1.0 | MIT | Current BM25 | Weighted sum |

The shared pipeline uses the same windows and dense vectors. Each lexical backend receives lowercase alphanumeric tokens after accent folding. Current BM25 and bm25s use k1 1.5 and b 0.75. bm25s indexes token lists in memory. FTS5 uses unicode61 with diacritic removal disabled, quoted OR terms and negated SQLite scores. Tantivy uses whitespace tokenization and literal term disjunctions. Both disk indexes store the window mapping through row IDs or stored keys.

The scorers handle repeated query tokens differently. bm25s counts each occurrence. Current BM25, FTS5 and Tantivy count each distinct term once. This difference can affect 36 of the 240 questions.

Reciprocal rank fusion sums 1/(60 + rank) from each top 50 list. Lexical scores must be positive. Ties use ascending item IDs. The convex adapter scales each list to [0,1] by its minimum and maximum. Constant lists get 1 and missing entries get 0.

Before evaluation, we maximized mean recall@5 on the 20 older questions in `tests/eval/retrieval-gold.jsonl` with `data/`. Every lexical weight from 0 to 1 in steps of 0.1 scored 1.0. The smallest tied weight won. The frozen weight of 0 gives dense scores full weight.

## Measurements

2026-12-26, Apple M4 Pro CPU, macOS 26.5.2, Python 3.13.18, NumPy 2.5.5, DuckDB 2.0.1, model2vec 0.12.1. All runs used cached minishlab/potion-base-8M revision `bf8b056651a2c21b8d2565580b8569da283cab23`.

All 240 synthetic questions were scored with zero exclusions. Tags overlap. All questions are in English. The 54 cross-language questions cover Spanish (es), French (fr) and German (de) meetings.

| Candidate | Group | N | recall@5 | recall@10 | mrr@10 | ndcg@10 |
|---|---|---:|---:|---:|---:|---:|
| current | overall | 240 | 0.562500 | 0.662500 | 0.470536 | 0.467003 |
| current | cross-language | 54 | 0.018519 | 0.018519 | 0.003704 | 0.007164 |
| current | de | 18 | 0.055556 | 0.055556 | 0.011111 | 0.021492 |
| current | es | 18 | 0.000000 | 0.000000 | 0.000000 | 0.000000 |
| current | fr | 18 | 0.000000 | 0.000000 | 0.000000 | 0.000000 |
| current | multi | 40 | 0.775000 | 0.775000 | 0.750000 | 0.463874 |
| current | paraphrase | 126 | 0.325397 | 0.507937 | 0.189777 | 0.264144 |
| current | speaker | 25 | 1.000000 | 1.000000 | 0.913333 | 0.935712 |
| current | time | 19 | 0.210526 | 0.684211 | 0.181579 | 0.294022 |
| fts5 | overall | 240 | 0.554167 | 0.666667 | 0.462910 | 0.461713 |
| fts5 | cross-language | 54 | 0.018519 | 0.018519 | 0.003704 | 0.007164 |
| fts5 | de | 18 | 0.055556 | 0.055556 | 0.011111 | 0.021492 |
| fts5 | es | 18 | 0.000000 | 0.000000 | 0.000000 | 0.000000 |
| fts5 | fr | 18 | 0.000000 | 0.000000 | 0.000000 | 0.000000 |
| fts5 | multi | 40 | 0.775000 | 0.775000 | 0.750000 | 0.463874 |
| fts5 | paraphrase | 126 | 0.309524 | 0.515873 | 0.179882 | 0.257549 |
| fts5 | speaker | 25 | 1.000000 | 1.000000 | 0.910000 | 0.932939 |
| fts5 | time | 19 | 0.210526 | 0.684211 | 0.173642 | 0.288124 |
| bm25s | overall | 240 | 0.550000 | 0.666667 | 0.464499 | 0.462947 |
| bm25s | cross-language | 54 | 0.018519 | 0.018519 | 0.003704 | 0.007164 |
| bm25s | de | 18 | 0.055556 | 0.055556 | 0.011111 | 0.021492 |
| bm25s | es | 18 | 0.000000 | 0.000000 | 0.000000 | 0.000000 |
| bm25s | fr | 18 | 0.000000 | 0.000000 | 0.000000 | 0.000000 |
| bm25s | multi | 40 | 0.775000 | 0.775000 | 0.750000 | 0.463874 |
| bm25s | paraphrase | 126 | 0.301587 | 0.515873 | 0.183217 | 0.260152 |
| bm25s | speaker | 25 | 1.000000 | 1.000000 | 0.908000 | 0.931186 |
| bm25s | time | 19 | 0.210526 | 0.684211 | 0.183250 | 0.295722 |
| tantivy | overall | 240 | 0.545833 | 0.666667 | 0.464990 | 0.463365 |
| tantivy | cross-language | 54 | 0.018519 | 0.018519 | 0.003704 | 0.007164 |
| tantivy | de | 18 | 0.055556 | 0.055556 | 0.011111 | 0.021492 |
| tantivy | es | 18 | 0.000000 | 0.000000 | 0.000000 | 0.000000 |
| tantivy | fr | 18 | 0.000000 | 0.000000 | 0.000000 | 0.000000 |
| tantivy | multi | 40 | 0.775000 | 0.775000 | 0.750000 | 0.463874 |
| tantivy | paraphrase | 126 | 0.293651 | 0.515873 | 0.182984 | 0.259936 |
| tantivy | speaker | 25 | 1.000000 | 1.000000 | 0.913333 | 0.935712 |
| tantivy | time | 19 | 0.210526 | 0.684211 | 0.183772 | 0.296167 |
| convex | overall | 240 | 0.670833 | 0.720833 | 0.550177 | 0.544519 |
| convex | cross-language | 54 | 0.018519 | 0.018519 | 0.004630 | 0.007975 |
| convex | de | 18 | 0.055556 | 0.055556 | 0.013889 | 0.023926 |
| convex | es | 18 | 0.000000 | 0.000000 | 0.000000 | 0.000000 |
| convex | fr | 18 | 0.000000 | 0.000000 | 0.000000 | 0.000000 |
| convex | multi | 40 | 0.775000 | 0.775000 | 0.716667 | 0.448546 |
| convex | paraphrase | 126 | 0.523810 | 0.619048 | 0.341607 | 0.408390 |
| convex | speaker | 25 | 1.000000 | 1.000000 | 0.980000 | 0.985237 |
| convex | time | 19 | 0.526316 | 0.736842 | 0.424332 | 0.496391 |

Costs cover the full pipeline. The current adapter loads candidates and vectors on each query. The alternatives load them once during index build and reuse them. This difference can affect build time, latency and memory. Index size includes the shared store and any persistent lexical index. Extra bytes count installed files for the declared additional packages. Zero means no extra package. A zero reference makes the relative change undefined.

| Candidate | Build (s) | p50 (ms) | p95 (ms) | Peak RSS (B) | Index (B) | Extra (B) |
|---|---:|---:|---:|---:|---:|---:|
| current | 1.612638 | 107.928084 | 227.69819 | 281329664 | 3420160 | 0 |
| fts5 | 1.829813 | 105.20877 | 191.812592 | 245743616 | 3473408 | 0 |
| bm25s | 1.299415 | 98.268188 | 181.782156 | 252346368 | 3420160 | 274493 |
| tantivy | 2.525987 | 92.581708 | 159.014629 | 251871232 | 3438146 | 30043740 |
| convex | 1.117022 | 107.027521 | 166.690108 | 277413888 | 3420160 | 0 |

## Reproduction

Run from the project root with the pinned cache available.

```sh
HF_HUB_OFFLINE=1 MNV_EMBEDDER=model2vec uv run python bench/lexical_search.py
HF_HUB_OFFLINE=1 MNV_EMBEDDER=model2vec uv run python bench/run.py --area lexical-fusion --candidate current --set tests/eval/bench --json > bench/results/lexical-fusion/current.json
HF_HUB_OFFLINE=1 MNV_EMBEDDER=model2vec uv run python bench/run.py --area lexical-fusion --candidate fts5 --set tests/eval/bench --json > bench/results/lexical-fusion/fts5.json
HF_HUB_OFFLINE=1 MNV_EMBEDDER=model2vec uv run --with bm25s==0.3.17 python bench/run.py --area lexical-fusion --candidate bm25s --set tests/eval/bench --json > bench/results/lexical-fusion/bm25s.json
HF_HUB_OFFLINE=1 MNV_EMBEDDER=model2vec uv run --with tantivy==0.27.0 python bench/run.py --area lexical-fusion --candidate tantivy --set tests/eval/bench --json > bench/results/lexical-fusion/tantivy.json
HF_HUB_OFFLINE=1 MNV_EMBEDDER=model2vec uv run python bench/run.py --area lexical-fusion --candidate convex --set tests/eval/bench --json > bench/results/lexical-fusion/convex.json
```

## Comparisons

Each output uses `uv run python bench/compare.py bench/results/lexical-fusion/current.json bench/results/lexical-fusion/NAME.json` with the candidate name substituted. Gains use 10,000 paired question resamples with seed 0 and percentile 95% intervals. Costs show relative changes from current.

### fts5

```text
mrr@10 -0.007626 (95% CI [-0.015187, -0.001217])
ndcg@10 -0.005289 (95% CI [-0.012544, +0.001343])
recall@10 +0.004167 (95% CI [-0.008333, +0.020833])
recall@5 -0.008333 (95% CI [-0.029167, +0.012500])
build_seconds +13.47%
extra_bytes undefined
index_bytes +1.56%
peak_rss_bytes -12.65%
query_p50_ms -2.52%
query_p95_ms -15.76%
```

### bm25s

```text
mrr@10 -0.006037 (95% CI [-0.013140, -0.000405])
ndcg@10 -0.004056 (95% CI [-0.010156, +0.001094])
recall@10 +0.004167 (95% CI [+0.000000, +0.012500])
recall@5 -0.012500 (95% CI [-0.029167, +0.000000])
build_seconds -19.42%
extra_bytes undefined
index_bytes +0.00%
peak_rss_bytes -10.30%
query_p50_ms -8.95%
query_p95_ms -20.17%
```

### tantivy

```text
mrr@10 -0.005546 (95% CI [-0.012594, -0.000025])
ndcg@10 -0.003637 (95% CI [-0.009774, +0.001447])
recall@10 +0.004167 (95% CI [+0.000000, +0.012500])
recall@5 -0.016667 (95% CI [-0.033333, -0.004167])
build_seconds +56.64%
extra_bytes undefined
index_bytes +0.53%
peak_rss_bytes -10.47%
query_p50_ms -14.22%
query_p95_ms -30.16%
```

### convex

```text
mrr@10 +0.079641 (95% CI [+0.044132, +0.116383])
ndcg@10 +0.077516 (95% CI [+0.046702, +0.109800])
recall@10 +0.058333 (95% CI [+0.020833, +0.100000])
recall@5 +0.108333 (95% CI [+0.066667, +0.154167])
build_seconds -30.73%
extra_bytes undefined
index_bytes +0.00%
peak_rss_bytes -1.39%
query_p50_ms -0.83%
query_p95_ms -26.79%
```

## FTS5 replay

The committed command ran again on the same machine and date with a fresh output file. All 240 rows, counts, exclusions, overall scores and tagged scores matched exactly.

| Cost | Original | Replay |
|---|---:|---:|
| build_seconds | 1.829813 | 2.63245 |
| extra_bytes | 0 | 0 |
| index_bytes | 3473408 | 3473408 |
| peak_rss_bytes | 245743616 | 243597312 |
| query_p50_ms | 105.20877 | 108.299605 |
| query_p95_ms | 191.812592 | 285.9572 |

The fresh process rebuilt the index. Timings and peak memory can vary with CPU scheduling, cache state and allocation. The replay measures one run, so it cannot isolate their contributions.

## Cross-language replay

On 2026-12-27 we repeated the full 240-question run on a Mac16,8 CPU (macOS 26.5.2, Python 3.13.18, uv 0.13.8) with the pinned versions above. The original results at `144d956` remain available. All per-question metrics matched. We recomputed the 54 tagged rows by question ID and ran each paired comparison twice. The linked comparisons include the full cost changes. Concurrent runs can affect timing.

| Candidate | Overall recall@5 | Hits | Cross-language recall@5 | Overall gain and 95% interval |
|---|---:|---:|---:|---|
| [bm25s](../../bench/results/lexical-fusion/cross-language/bm25s.json) | 0.550000 | 1/54 | 0.018519 | [-0.012500 (95% CI [-0.029167, +0.000000])](../../bench/results/lexical-fusion/cross-language/bm25s.txt) |
| [convex](../../bench/results/lexical-fusion/cross-language/convex.json) | 0.670833 | 1/54 | 0.018519 | [+0.108333 (95% CI [+0.066667, +0.154167])](../../bench/results/lexical-fusion/cross-language/convex.txt) |
| [current](../../bench/results/lexical-fusion/cross-language/current.json) | 0.562500 | 1/54 | 0.018519 | Reference |
| [fts5](../../bench/results/lexical-fusion/cross-language/fts5.json) | 0.554167 | 1/54 | 0.018519 | [-0.008333 (95% CI [-0.029167, +0.012500])](../../bench/results/lexical-fusion/cross-language/fts5.txt) |
| [tantivy](../../bench/results/lexical-fusion/cross-language/tantivy.json) | 0.545833 | 1/54 | 0.018519 | [-0.016667 (95% CI [-0.033333, -0.004167])](../../bench/results/lexical-fusion/cross-language/tantivy.txt) |

Under SEM-003, a window with a keyword match earns a second rank contribution. With 40 windows, even the last match in both lists scores at least 2/100. The best vector-only result scores 1/61. English keyword matches therefore outrank foreign evidence with no keyword match.

The [embedding audit](embeddings.md#cross-language-replay) compares all four encoders on the same 54 questions. The fused column uses the reference ranking. The embedding decision is provisional pending the milestone 13 ranking change.

| Embedding model | Vector top 5 | Vector recall@5 | Fused top 5 |
|---|---:|---:|---:|
| potion-base-8M | 1/54 | 0.018519 | 1/54 |
| potion-retrieval-32M | 4/54 | 0.074074 | 1/54 |
| potion-base-32M | 1/54 | 0.018519 | 1/54 |
| potion-multilingual-128M | 14/54 | 0.259259 | 1/54 |

All five arms found the German stargazing answer. The base encoder alone ranked just one correct window in the first five. The zero lexical weight in convex preserved that single hit at rank four. Reciprocal rank fusion moved it to rank five in the reference. Only the French folding-table question had a positive lexical score for its evidence in the reference. Its vector rank was 27 and its fused rank was 18. The [embedding trace](embeddings.md#cross-language-replay) shows how the language mismatch limits keyword evidence. All 11 tuning weights scored 1.0 on the separate 20-question set, so the first weight won.

Set `AUDIT_CACHE` to the prepared cache root. Run from the repository root.

```sh
(
set -e
export HF_HOME="$AUDIT_CACHE" HF_HUB_CACHE="$AUDIT_CACHE/hub" HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 MNV_EMBEDDER=model2vec
out=$(mktemp -d)
printf 'Results directory: %s\n' "$out"
uv run --offline python bench/lexical_search.py
uv run --offline python bench/run.py --area lexical-fusion --candidate current --set tests/eval/bench --json > "$out/current.json"
uv run --offline python bench/run.py --area lexical-fusion --candidate fts5 --set tests/eval/bench --json > "$out/fts5.json"
uv run --offline --with bm25s==0.3.17 python bench/run.py --area lexical-fusion --candidate bm25s --set tests/eval/bench --json > "$out/bm25s.json"
uv run --offline --with tantivy==0.27.0 python bench/run.py --area lexical-fusion --candidate tantivy --set tests/eval/bench --json > "$out/tantivy.json"
uv run --offline python bench/run.py --area lexical-fusion --candidate convex --set tests/eval/bench --json > "$out/convex.json"
for file in "$out"/*.json; do
  if [ "$file" != "$out/current.json" ]; then
    uv run --offline python bench/compare.py "$out/current.json" "$file"
  fi
done
)
```
