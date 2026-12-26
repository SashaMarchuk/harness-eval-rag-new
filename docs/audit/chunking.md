# Chunking audit

**Recommend fixed chunking with semchunk** under the stated ranking rule. Fixed and semantic both qualify on cost. Each matched all four scores on every question. Their recall@5 gain intervals were [0, 0]. Fixed wins the tie with a 76.32% build time reduction against 69.85% for semantic. Query P95 rose by 11.40% for fixed and 50.53% for semantic.

Sentence chunking lost 6.25 percentage points of recall@5. Its lower bound of −0.108333 rules out both paths. No candidate won on quality.

## Setup

On 2026-12-26, all four runs used a Mac16,8 with Apple M4 Pro, 24 GiB RAM and macOS 26.5.2 (arm64). Each ran in a fresh process on CPU with the default configuration and cached minishlab/potion-base-8M weights at revision `bf8b056651a2c21b8d2565580b8569da283cab23`. Python 3.13.18, uv 0.13.8, model2vec 0.12.1, model2vec-rs 0.6.0, DuckDB 2.0.1, NumPy 2.5.5, huggingface-hub 2.6.0 and tokenizers 0.23.3.

| Candidate | Source | Version | License | Boundaries |
|---|---|---|---|---|
| current | [mnv windows](../../src/mnv/windows.py) | mini-mnv 0.1.0 at `0310fc3` | MIT | Whole turns, up to 60 tokens of overlap |
| fixed | [semchunk](https://github.com/isaacus-dev/semchunk) | 4.1.1 | MIT | Token budget with separator-aware splits |
| sentence | [pySBD](https://github.com/nipunsadvilkar/pySBD) | 0.3.4 | MIT | One sentence per window, English rules for all languages |
| semantic | [Chonkie](https://github.com/chonkie-inc/chonkie) | 1.7.0 | MIT | Cosine similarity, threshold 0.8, context of three sentences |

All use the 200-token project budget, including speaker labels. The alternatives join utterances with newlines and use disjoint spans. They restore speaker labels and split overflow with the project’s long-turn logic. Chonkie uses the same local model for grouping, with newline and English and CJK sentence delimiters. All runs retain the original layers, window search and utterance mapping.

The [synthetic set](../../tests/eval/bench/README.md) supplied 240 questions. All question IDs matched the gold file. No scores were excluded. The reference matched all four baseline metrics. Tags can overlap.

## Quality

| Candidate | Tag | recall@5 | recall@10 | mrr@10 | ndcg@10 |
|---|---|---:|---:|---:|---:|
| current | overall | 0.562500 | 0.662500 | 0.470536 | 0.467003 |
| current | cross-language | 0.018519 | 0.018519 | 0.003704 | 0.007164 |
| current | multi | 0.775000 | 0.775000 | 0.750000 | 0.463874 |
| current | paraphrase | 0.325397 | 0.507937 | 0.189777 | 0.264144 |
| current | speaker | 1.000000 | 1.000000 | 0.913333 | 0.935712 |
| current | time | 0.210526 | 0.684211 | 0.181579 | 0.294022 |
| fixed | overall | 0.562500 | 0.662500 | 0.470536 | 0.467003 |
| fixed | cross-language | 0.018519 | 0.018519 | 0.003704 | 0.007164 |
| fixed | multi | 0.775000 | 0.775000 | 0.750000 | 0.463874 |
| fixed | paraphrase | 0.325397 | 0.507937 | 0.189777 | 0.264144 |
| fixed | speaker | 1.000000 | 1.000000 | 0.913333 | 0.935712 |
| fixed | time | 0.210526 | 0.684211 | 0.181579 | 0.294022 |
| sentence | overall | 0.500000 | 0.547917 | 0.414471 | 0.441462 |
| sentence | cross-language | 0.000000 | 0.037037 | 0.004630 | 0.011684 |
| sentence | multi | 0.725000 | 0.762500 | 0.750000 | 0.724009 |
| sentence | paraphrase | 0.230159 | 0.293651 | 0.111360 | 0.154755 |
| sentence | speaker | 1.000000 | 1.000000 | 0.726000 | 0.792795 |
| sentence | time | 0.105263 | 0.105263 | 0.065789 | 0.075299 |
| semantic | overall | 0.562500 | 0.662500 | 0.470536 | 0.467003 |
| semantic | cross-language | 0.018519 | 0.018519 | 0.003704 | 0.007164 |
| semantic | multi | 0.775000 | 0.775000 | 0.750000 | 0.463874 |
| semantic | paraphrase | 0.325397 | 0.507937 | 0.189777 | 0.264144 |
| semantic | speaker | 1.000000 | 1.000000 | 0.913333 | 0.935712 |
| semantic | time | 0.210526 | 0.684211 | 0.181579 | 0.294022 |

## Costs

Build time includes model loading and indexing. Query times cover all 240 rows. Peak resident memory covers the process. Extra bytes count the declared packages beyond the project. Chonkie adds chonkie-core, tokie and tenacity. The reference has no extras, so the relative install change is undefined.

| Candidate | Build (s) | Median (ms) | P95 (ms) | Peak memory (bytes) | Index (bytes) | Extras (bytes) |
|---|---:|---:|---:|---:|---:|---:|
| current | 4.2371 | 86.7969 | 105.6763 | 285016064 | 3420160 | 0 |
| fixed | 1.0032 | 91.3805 | 117.7281 | 280248320 | 3420160 | 65405 |
| sentence | 1.0932 | 100.3100 | 187.8673 | 278216704 | 3420160 | 198199 |
| semantic | 1.2773 | 91.7644 | 159.0712 | 307314688 | 3420160 | 6688019 |

## Reproduction

Run from the repository root with no local configuration overrides. Cache the pinned packages and weights first. The commands below write the original reports.

```sh
HF_HUB_OFFLINE=1 MNV_EMBEDDER=model2vec uv run --offline python bench/run.py --area chunking --candidate current --set tests/eval/bench --json > bench/results/chunking/current.json
HF_HUB_OFFLINE=1 MNV_EMBEDDER=model2vec uv run --offline --with semchunk==4.1.1 python bench/run.py --area chunking --candidate fixed --set tests/eval/bench --json > bench/results/chunking/fixed.json
HF_HUB_OFFLINE=1 MNV_EMBEDDER=model2vec uv run --offline --with pysbd==0.3.4 python bench/run.py --area chunking --candidate sentence --set tests/eval/bench --json > bench/results/chunking/sentence.json
HF_HUB_OFFLINE=1 MNV_EMBEDDER=model2vec uv run --offline --with chonkie==1.7.0 --with chonkie-core==0.10.2 --with tokie==0.3.0 --with tenacity==9.2.1 python bench/run.py --area chunking --candidate semantic --set tests/eval/bench --json > bench/results/chunking/semantic.json
```

## Paired comparisons

Each comparison uses 10,000 paired bootstrap resamples with seed 0. The decision uses full precision. Quality requires a 95% recall@5 gain interval with lower bound above zero. Cost requires a lower bound above −0.02 and a reduction of at least 30% in build time, query P95, peak memory or extras. Rank qualifiers by highest lower bound, then largest qualifying reduction, then candidate name in ascending order.

### fixed

```sh
uv run python bench/compare.py bench/results/chunking/current.json bench/results/chunking/fixed.json
```

```text
mrr@10 +0.000000 (95% CI [+0.000000, +0.000000])
ndcg@10 +0.000000 (95% CI [+0.000000, +0.000000])
recall@10 +0.000000 (95% CI [+0.000000, +0.000000])
recall@5 +0.000000 (95% CI [+0.000000, +0.000000])
build_seconds -76.32%
extra_bytes undefined
index_bytes +0.00%
peak_rss_bytes -1.67%
query_p50_ms +5.28%
query_p95_ms +11.40%
```

### sentence

```sh
uv run python bench/compare.py bench/results/chunking/current.json bench/results/chunking/sentence.json
```

```text
mrr@10 -0.056065 (95% CI [-0.089013, -0.024255])
ndcg@10 -0.025540 (95% CI [-0.062609, +0.010688])
recall@10 -0.114583 (95% CI [-0.166667, -0.064583])
recall@5 -0.062500 (95% CI [-0.108333, -0.016667])
build_seconds -74.20%
extra_bytes undefined
index_bytes +0.00%
peak_rss_bytes -2.39%
query_p50_ms +15.57%
query_p95_ms +77.78%
```

### semantic

```sh
uv run python bench/compare.py bench/results/chunking/current.json bench/results/chunking/semantic.json
```

```text
mrr@10 +0.000000 (95% CI [+0.000000, +0.000000])
ndcg@10 +0.000000 (95% CI [+0.000000, +0.000000])
recall@10 +0.000000 (95% CI [+0.000000, +0.000000])
recall@5 +0.000000 (95% CI [+0.000000, +0.000000])
build_seconds -69.85%
extra_bytes undefined
index_bytes +0.00%
peak_rss_bytes +7.82%
query_p50_ms +5.72%
query_p95_ms +50.53%
```

## Repeat runs

I reran fixed and current on the same machine and date, redirecting the commands above to temporary files. All 240 question IDs and scores, counts, exclusions, overall metrics and tag metrics matched exactly. The three comparisons reproduced verbatim from the committed files.

| Candidate | Build (s) | Median (ms) | P95 (ms) | Peak memory (bytes) | Index (bytes) | Extras (bytes) |
|---|---:|---:|---:|---:|---:|---:|
| fixed | 1.3780 | 86.8540 | 112.0440 | 286130176 | 3420160 | 65405 |
| current | 0.7489 | 88.7573 | 116.3146 | 286818304 | 3420160 | 0 |

The build advantage reversed. The initial reference ran first and included model startup. A warmer file cache can shorten later loads. System load and allocation timing can also change query latency and peak memory. These runs did not isolate those effects. The ranking uses the original measurements. The repeats leave the build advantage uncertain.
