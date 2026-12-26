# Embedding audit

**Replace potion-base-8M with potion-base-32M in a later milestone.**

The larger base model cut build time from 7.983 to 4.746 seconds (40.55%). Its recall@5 rose from 56.25% to 57.50%, with a 95% gain interval from −1.25 to +3.75 percentage points. It qualified on build time. Query p95 rose from 176 to 1,798 ms and peak memory rose 114.47%.

The recall@5 gain lower bounds were potion-retrieval-32M -0.029167, potion-base-32M -0.012500, potion-multilingual-128M -0.054167. Qualifiers in rank order were potion-base-32M. We used full precision. A positive lower bound wins on quality. A bound above −0.02 also qualifies with a reduction of at least 30% in build time, query p95, peak memory or extra package size. We rank by highest lower bound, then largest qualifying cost reduction, then name.

## Models and measurements

On 2026-12-26, we ran the 240 synthetic retrieval questions from `tests/eval/bench` on a Mac16,8 (arm64 CPU, macOS 26.5.2). Each run used a fresh process, default layers and the same search and ranking code. The index build and each query include model loading. The runner measured peak resident memory for the whole process.

Versions used were Python 3.13.18, uv 0.13.8, mini-mnv 0.1.0, model2vec 0.12.1, DuckDB 2.0.1, NumPy 2.5.5, huggingface-hub 2.6.0 and tokenizers 0.23.3. The pinned MinishLab model cards list MIT for all four models. The original runs used the project's locked model2vec package. The candidate commands below explicitly select that same version. This adds zero bytes of extra packages.

| Model and source | Revision | License | Result |
| --- | --- | --- | --- |
| [potion-base-8M](https://huggingface.co/minishlab/potion-base-8M/blob/bf8b056651a2c21b8d2565580b8569da283cab23/README.md) | `bf8b056651a2c21b8d2565580b8569da283cab23` | MIT | [current.json](../../bench/results/embeddings/current.json) |
| [potion-retrieval-32M](https://huggingface.co/minishlab/potion-retrieval-32M/blob/6fc8051fab2a1e0ee76689cf08c853792ac285e7/README.md) | `6fc8051fab2a1e0ee76689cf08c853792ac285e7` | MIT | [potion_retrieval_32m.json](../../bench/results/embeddings/potion_retrieval_32m.json) |
| [potion-base-32M](https://huggingface.co/minishlab/potion-base-32M/blob/1e5a03f8eeb2c98b928fbbd846f22f816360919f/README.md) | `1e5a03f8eeb2c98b928fbbd846f22f816360919f` | MIT | [potion_base_32m.json](../../bench/results/embeddings/potion_base_32m.json) |
| [potion-multilingual-128M](https://huggingface.co/minishlab/potion-multilingual-128M/blob/73908c3438cf03b6a01bcb9611d62b23d0726f08/README.md) | `73908c3438cf03b6a01bcb9611d62b23d0726f08` | MIT | [potion_multilingual_128m.json](../../bench/results/embeddings/potion_multilingual_128m.json) |

## Retrieval quality

All questions are in English. Language groups use the relevant meeting IDs and the meeting languages in the [benchmark guide](../../tests/eval/bench/README.md). Each question has one evidence language. Tags can overlap. No scores were excluded.

| Model | Group | Questions | recall@5 | recall@10 | mrr@10 | ndcg@10 |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| potion-base-8M | Overall | 240 | 0.562500 | 0.662500 | 0.470536 | 0.467003 |
| potion-base-8M | de | 18 | 0.055556 | 0.055556 | 0.011111 | 0.021492 |
| potion-base-8M | en | 186 | 0.720430 | 0.849462 | 0.606068 | 0.600504 |
| potion-base-8M | es | 18 | 0.000000 | 0.000000 | 0.000000 | 0.000000 |
| potion-base-8M | fr | 18 | 0.000000 | 0.000000 | 0.000000 | 0.000000 |
| potion-base-8M | tag cross-language | 54 | 0.018519 | 0.018519 | 0.003704 | 0.007164 |
| potion-base-8M | tag multi | 40 | 0.775000 | 0.775000 | 0.750000 | 0.463874 |
| potion-base-8M | tag paraphrase | 126 | 0.325397 | 0.507937 | 0.189777 | 0.264144 |
| potion-base-8M | tag speaker | 25 | 1.000000 | 1.000000 | 0.913333 | 0.935712 |
| potion-base-8M | tag time | 19 | 0.210526 | 0.684211 | 0.181579 | 0.294022 |
| potion-retrieval-32M | Overall | 240 | 0.566667 | 0.666667 | 0.470395 | 0.467969 |
| potion-retrieval-32M | de | 18 | 0.000000 | 0.000000 | 0.000000 | 0.000000 |
| potion-retrieval-32M | en | 186 | 0.725806 | 0.854839 | 0.605169 | 0.601142 |
| potion-retrieval-32M | es | 18 | 0.000000 | 0.000000 | 0.000000 | 0.000000 |
| potion-retrieval-32M | fr | 18 | 0.055556 | 0.055556 | 0.018519 | 0.027778 |
| potion-retrieval-32M | tag cross-language | 54 | 0.018519 | 0.018519 | 0.006173 | 0.009259 |
| potion-retrieval-32M | tag multi | 40 | 0.775000 | 0.775000 | 0.750000 | 0.463874 |
| potion-retrieval-32M | tag paraphrase | 126 | 0.325397 | 0.507937 | 0.197446 | 0.269764 |
| potion-retrieval-32M | tag speaker | 25 | 1.000000 | 1.000000 | 0.863333 | 0.898176 |
| potion-retrieval-32M | tag time | 19 | 0.315789 | 0.736842 | 0.162991 | 0.293262 |
| potion-base-32M | Overall | 240 | 0.575000 | 0.691667 | 0.480994 | 0.481777 |
| potion-base-32M | de | 18 | 0.000000 | 0.000000 | 0.000000 | 0.000000 |
| potion-base-32M | en | 186 | 0.736559 | 0.887097 | 0.619562 | 0.619567 |
| potion-base-32M | es | 18 | 0.000000 | 0.000000 | 0.000000 | 0.000000 |
| potion-base-32M | fr | 18 | 0.055556 | 0.055556 | 0.011111 | 0.021492 |
| potion-base-32M | tag cross-language | 54 | 0.018519 | 0.018519 | 0.003704 | 0.007164 |
| potion-base-32M | tag multi | 40 | 0.775000 | 0.775000 | 0.750000 | 0.463874 |
| potion-base-32M | tag paraphrase | 126 | 0.349206 | 0.571429 | 0.212475 | 0.295919 |
| potion-base-32M | tag speaker | 25 | 1.000000 | 1.000000 | 0.893333 | 0.920949 |
| potion-base-32M | tag time | 19 | 0.210526 | 0.789474 | 0.160777 | 0.303144 |
| potion-multilingual-128M | Overall | 240 | 0.541667 | 0.637500 | 0.469678 | 0.459670 |
| potion-multilingual-128M | de | 18 | 0.000000 | 0.055556 | 0.007937 | 0.018519 |
| potion-multilingual-128M | en | 186 | 0.693548 | 0.811828 | 0.603475 | 0.588642 |
| potion-multilingual-128M | es | 18 | 0.000000 | 0.000000 | 0.000000 | 0.000000 |
| potion-multilingual-128M | fr | 18 | 0.055556 | 0.055556 | 0.018519 | 0.027778 |
| potion-multilingual-128M | tag cross-language | 54 | 0.018519 | 0.037037 | 0.008818 | 0.015432 |
| potion-multilingual-128M | tag multi | 40 | 0.775000 | 0.775000 | 0.762500 | 0.469532 |
| potion-multilingual-128M | tag paraphrase | 126 | 0.277778 | 0.452381 | 0.190038 | 0.250726 |
| potion-multilingual-128M | tag speaker | 25 | 1.000000 | 1.000000 | 0.900000 | 0.924929 |
| potion-multilingual-128M | tag time | 19 | 0.263158 | 0.526316 | 0.162865 | 0.245200 |

## Costs

| Model | Build (s) | Query median (ms) | Query p95 (ms) | Peak RSS (bytes) | Index (bytes) | Extra packages (bytes) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| potion-base-8M | 7.983 | 103.199 | 176.297 | 277594112 | 3420160 | 0 |
| potion-retrieval-32M | 2.740 | 403.634 | 1306.798 | 577601536 | 3682304 | 0 |
| potion-base-32M | 4.746 | 348.451 | 1797.994 | 595361792 | 3682304 | 0 |
| potion-multilingual-128M | 9.082 | 6897.530 | 11710.076 | 4041293824 | 3420160 | 0 |

## Reproduction

Set `CACHE` to the prepared Hugging Face cache root with the four pinned snapshots in its `hub` directory. Run from the repository root with the default configuration.

```sh
export HF_HOME="$CACHE" HF_HUB_CACHE="$CACHE/hub" HF_HUB_OFFLINE=1 MNV_EMBEDDER=model2vec
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 RAYON_NUM_THREADS=1
uv run python bench/run.py --area embeddings --candidate current --set tests/eval/bench --json > bench/results/embeddings/current.json
uv run --with model2vec==0.12.1 python bench/run.py --area embeddings --candidate potion_retrieval_32m --set tests/eval/bench --json > bench/results/embeddings/potion_retrieval_32m.json
uv run --with model2vec==0.12.1 python bench/run.py --area embeddings --candidate potion_base_32m --set tests/eval/bench --json > bench/results/embeddings/potion_base_32m.json
uv run --with model2vec==0.12.1 python bench/run.py --area embeddings --candidate potion_multilingual_128m --set tests/eval/bench --json > bench/results/embeddings/potion_multilingual_128m.json
```

## Paired comparisons

Each gain uses 10,000 paired question resamples with seed 0 and a 95% interval. Positive cost changes mean higher costs. The extra package change is undefined because the baseline uses zero extra bytes.

### potion-retrieval-32M

```sh
uv run python bench/compare.py bench/results/embeddings/current.json bench/results/embeddings/potion_retrieval_32m.json
mrr@10 -0.000141 (95% CI [-0.020638, +0.020100])
ndcg@10 +0.000966 (95% CI [-0.019126, +0.020897])
recall@10 +0.004167 (95% CI [-0.025000, +0.037500])
recall@5 +0.004167 (95% CI [-0.029167, +0.037500])
build_seconds -65.67%
extra_bytes undefined
index_bytes +7.66%
peak_rss_bytes +108.07%
query_p50_ms +291.12%
query_p95_ms +641.25%
```

### potion-base-32M

```sh
uv run python bench/compare.py bench/results/embeddings/current.json bench/results/embeddings/potion_base_32m.json
mrr@10 +0.010458 (95% CI [-0.005713, +0.026635])
ndcg@10 +0.014774 (95% CI [-0.000875, +0.030163])
recall@10 +0.029167 (95% CI [+0.000000, +0.058333])
recall@5 +0.012500 (95% CI [-0.012500, +0.037500])
build_seconds -40.55%
extra_bytes undefined
index_bytes +7.66%
peak_rss_bytes +114.47%
query_p50_ms +237.65%
query_p95_ms +919.87%
```

### potion-multilingual-128M

```sh
uv run python bench/compare.py bench/results/embeddings/current.json bench/results/embeddings/potion_multilingual_128m.json
mrr@10 -0.000858 (95% CI [-0.020869, +0.019180])
ndcg@10 -0.007333 (95% CI [-0.028155, +0.013189])
recall@10 -0.025000 (95% CI [-0.066667, +0.012500])
recall@5 -0.020833 (95% CI [-0.054167, +0.012500])
build_seconds +13.77%
extra_bytes undefined
index_bytes +0.00%
peak_rss_bytes +1355.83%
query_p50_ms +6583.73%
query_p95_ms +6542.25%
```

## Offline replay

On the same machine and date, we repeated the original potion-retrieval-32M command with stdout redirected to a temporary file. All four scores matched exactly for each of the 240 question IDs, overall, by tag and by language. Exclusions also matched. The decision uses the original costs. Scheduling, filesystem caching and memory allocation can change timings and peak memory between processes.

| Run | Build (s) | Query median (ms) | Query p95 (ms) | Peak RSS (bytes) | Index (bytes) | Extra packages (bytes) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Original replay | 2.398 | 251.053 | 409.229 | 615301120 | 3682304 | 0 |
| Replay with `--with model2vec==0.12.1` | 1.382 | 209.927 | 240.090 | 613679104 | 3682304 | 0 |

On 2026-12-26, we ran the corrected command on the same machine with the versions listed above. Both replays matched the saved quality scores and sizes.
