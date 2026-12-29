# Embedding audit

## Milestone 14 under convex fusion

New multilingual stores use potion-multilingual-128M when no selector is set. English keeps potion-base-8M after the training split check.

We measured all four pinned candidates on 2026-12-29 on a Mac16,8 (arm64, macOS 26.5.2). We used Python 3.13.18, uv 0.13.8, mini-mnv 0.1.0, model2vec 0.12.1, DuckDB 2.0.1, NumPy 2.5.5, huggingface-hub 2.6.0 and tokenizers 0.23.3. The keyword weight was 0.5. English mode used recorded translations for the synthetic questions. Both modes searched all 70 QMSum validation and test meetings in one store for each of the 481 questions.

Each cell reports recall@5. The gain columns give the change from potion-base-8M and its paired 95% interval. We resampled questions 10,000 times with seed 0. We used unrounded bounds for the decisions. The pool combines 54 cross-language questions from BEN-001 and 60 questions from BEN-007. Same-language covers the remaining 186 questions of BEN-001.

The weight sizes are decimal MB. The tokenizer and configuration bring the 128M download to 531 MB. We timed the 240-question BEN-001 commands below in listed order and then in reverse. Each pair shows forward and reverse seconds to build and milliseconds at query p95. The current adapter loads its model per query. The other adapters reuse the encoder loaded at build time. The timing columns in both tables refer to this same run. These timings describe the adapters, including their loading costs. All question scores matched across both runs.

### Multilingual mode

**Decision: potion-multilingual-128M.** The pooled gain must have a lower bound above zero and the QMSum bound must exceed -0.03. The largest passing pooled gain wins. The same-language recall loss was 0.086.

| Candidate | Weights MB | Build s | Query p95 ms | BEN-001 | Cross-language | Same-language | BEN-007 | Pool | QMSum | Decision gain | QMSum gain | Pass |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| potion-base-8M | 30.2 | 4.214 / 0.722 | 90.57 / 94.38 | 0.588 | 0.056 | 0.742 | 0.267 | 0.167 | 0.352 | +0.000 [+0.000, +0.000] | +0.000 [+0.000, +0.000] | baseline |
| potion-retrieval-32M | 129.2 | 1.125 / 0.973 | 21.28 / 21.12 | 0.600 | 0.259 | 0.699 | 0.317 | 0.289 | 0.358 | +0.123 [+0.044, +0.211] | +0.006 [-0.015, +0.028] | yes |
| potion-base-32M | 129.2 | 1.110 / 0.986 | 21.85 / 20.34 | 0.596 | 0.056 | 0.753 | 0.333 | 0.202 | 0.356 | +0.035 [-0.018, +0.088] | +0.004 [-0.013, +0.020] | no |
| potion-multilingual-128M | 512.4 | 5.079 / 3.545 | 23.11 / 20.39 | 0.629 | 0.537 | 0.656 | 0.700 | 0.623 | 0.352 | +0.456 [+0.351, +0.553] | +0.000 [-0.021, +0.022] | yes |

- potion-base-8M by tag and language. paraphrase 0.341, speaker 1.000, time 0.316, multi 0.800, de 0.333, es 0.200, fr 0.133, uk 0.400.
- potion-retrieval-32M by tag and language. paraphrase 0.349, speaker 1.000, time 0.316, multi 0.825, de 0.333, es 0.200, fr 0.267, uk 0.467.
- potion-base-32M by tag and language. paraphrase 0.373, speaker 1.000, time 0.316, multi 0.800, de 0.267, es 0.333, fr 0.200, uk 0.533.
- potion-multilingual-128M by tag and language. paraphrase 0.389, speaker 0.960, time 0.158, multi 0.900, de 0.733, es 0.733, fr 0.800, uk 0.533.

### English mode

**Decision: potion-base-8M.** The lower bound must exceed zero on BEN-001 or QMSum and -0.02 on the other. The lead added a training check after potion-base-32M passed those bounds and before measuring the training split. A larger download also needs a positive lower bound on the QMSum training split.

The lead measured recall@5 of 0.3651 for 8M and 0.3642 for 32M on all 1,095 questions from 162 meetings in one store at keyword weight 0.5. The gain was -0.0009 [-0.0114, +0.0096]. The store files were 118 MB and 240 MB. The larger model failed the extra check.

Our independent replay used the pinned training file and one index per model. All 1,095 paired questions gave recall@5 of 0.3651 and 0.3642. The gain was -0.0009 [-0.0114, +0.0096]. Every recall and interval value matched the lead's result to four decimal places. The final DuckDB files occupied 123,482,112 bytes and 238,039,040 bytes respectively.

| Candidate | Weights MB | Build s | Query p95 ms | BEN-001 | Cross-language | Same-language | BEN-007 | Pool | QMSum | Decision gain | QMSum gain | Pass |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| potion-base-8M | 30.2 | 4.214 / 0.722 | 90.57 / 94.38 | 0.725 | 0.796 | 0.704 | 0.950 | 0.877 | 0.352 | +0.000 [+0.000, +0.000] | +0.000 [+0.000, +0.000] | baseline |
| potion-retrieval-32M | 129.2 | 1.125 / 0.973 | 21.28 / 21.12 | 0.742 | 0.833 | 0.715 | 0.967 | 0.904 | 0.358 | +0.017 [-0.021, +0.054] | +0.006 [-0.015, +0.028] | no |
| potion-base-32M | 129.2 | 1.110 / 0.986 | 21.85 / 20.34 | 0.754 | 0.815 | 0.737 | 0.950 | 0.886 | 0.356 | +0.029 [+0.008, +0.054] | +0.004 [-0.013, +0.020] | no |
| potion-multilingual-128M | 512.4 | 5.079 / 3.545 | 23.11 / 20.39 | 0.708 | 0.796 | 0.683 | 0.950 | 0.877 | 0.352 | -0.017 [-0.054, +0.017] | +0.000 [-0.021, +0.022] | no |

- potion-base-8M by tag and language. paraphrase 0.500, speaker 1.000, time 0.263, multi 1.000, de 0.933, es 1.000, fr 0.933, uk 0.933.
- potion-retrieval-32M by tag and language. paraphrase 0.524, speaker 1.000, time 0.263, multi 1.000, de 1.000, es 1.000, fr 0.933, uk 0.933.
- potion-base-32M by tag and language. paraphrase 0.556, speaker 1.000, time 0.316, multi 1.000, de 0.933, es 1.000, fr 0.933, uk 0.933.
- potion-multilingual-128M by tag and language. paraphrase 0.468, speaker 1.000, time 0.211, multi 1.000, de 0.933, es 1.000, fr 0.933, uk 0.933.

### Mixed stores

Each store embeds the query in its own vector space. Convex fusion scales all returned vector scores using the lowest and highest scores across the searched stores. A model with a higher range can rank ahead of another model even when each gives its own best match. The scores are not calibrated across models.

### Reproduction

Use the pinned local snapshots and the verified QMSum validation and test files in DIR. Set HF_HUB_OFFLINE=1, TRANSFORMERS_OFFLINE=1, MNV_EMBEDDER=model2vec, OMP_NUM_THREADS=1, OPENBLAS_NUM_THREADS=1 and RAYON_NUM_THREADS=1. Run the four commands below with outputs in separate temporary directories for the two timing orders. For each candidate and mode run the paired replay with the translation extra installed.

```sh
uv run --offline --extra translate python bench/embedding_decision.py DIR CANDIDATE MODE
uv run --offline python bench/embedding_decision.py DIR current train
uv run --offline python bench/embedding_decision.py DIR potion_base_32m train
```

## Milestone 10 under reciprocal rank fusion

**Keep potion-base-8M.** No alternative qualified.

The 32M base model raised recall@5 from 56.25% to 57.50%. The 95% gain interval ran from −1.25 to +3.75 percentage points. Build time rose 14.05% and query p95 rose 140.37%. Peak memory also rose. The other two models had lower bounds of −2.92 and −5.42 percentage points. Neither cleared the cost test's quality margin.

The first comparison charged dependency startup to the reference alone. We moved the alternative imports into encoder initialization and repeated all four runs. Each build now includes the first imports of Hugging Face Hub and model2vec. The 32M base model's earlier 40.55% build saving disappeared. The decision uses the corrected measurements below.

## Models and measurements

On 2026-12-27, we ran the 240 synthetic retrieval questions from `tests/eval/bench` on a Mac16,8 (arm64 CPU, macOS 26.5.2). Each run used a fresh process, default layers and the same search and ranking code. The index build and each query include model loading. The runner measured peak resident memory for the whole process.

Versions used were Python 3.13.18, uv 0.13.8, mini-mnv 0.1.0, model2vec 0.12.1, DuckDB 2.0.1, NumPy 2.5.5, huggingface-hub 2.6.0 and tokenizers 0.23.3. The pinned MinishLab model cards list MIT for all four models. The alternatives explicitly select the project's locked model2vec version. This adds zero bytes of extra packages.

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
| potion-base-8M | 1.021 | 82.089 | 89.167 | 288964608 | 3420160 | 0 |
| potion-retrieval-32M | 1.200 | 204.274 | 219.775 | 625704960 | 3682304 | 0 |
| potion-base-32M | 1.165 | 201.052 | 214.333 | 620838912 | 3682304 | 0 |
| potion-multilingual-128M | 5.118 | 3663.173 | 5926.794 | 4208852992 | 3420160 | 0 |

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
build_seconds +17.43%
extra_bytes undefined
index_bytes +7.66%
peak_rss_bytes +116.53%
query_p50_ms +148.84%
query_p95_ms +146.48%
```

### potion-base-32M

```sh
uv run python bench/compare.py bench/results/embeddings/current.json bench/results/embeddings/potion_base_32m.json
mrr@10 +0.010458 (95% CI [-0.005713, +0.026635])
ndcg@10 +0.014774 (95% CI [-0.000875, +0.030163])
recall@10 +0.029167 (95% CI [+0.000000, +0.058333])
recall@5 +0.012500 (95% CI [-0.012500, +0.037500])
build_seconds +14.05%
extra_bytes undefined
index_bytes +7.66%
peak_rss_bytes +114.85%
query_p50_ms +144.92%
query_p95_ms +140.37%
```

### potion-multilingual-128M

```sh
uv run python bench/compare.py bench/results/embeddings/current.json bench/results/embeddings/potion_multilingual_128m.json
mrr@10 -0.000858 (95% CI [-0.020869, +0.019180])
ndcg@10 -0.007333 (95% CI [-0.028155, +0.013189])
recall@10 -0.025000 (95% CI [-0.066667, +0.012500])
recall@5 -0.020833 (95% CI [-0.054167, +0.012500])
build_seconds +401.01%
extra_bytes undefined
index_bytes +0.00%
peak_rss_bytes +1356.53%
query_p50_ms +4362.43%
query_p95_ms +6546.87%
```

## Offline replay

We repeated the potion-retrieval-32M command on the same machine on 2026-12-27 with stdout redirected to a temporary file. All four scores matched exactly for each of the 240 question IDs, overall, by tag and by language. Counts, exclusions and both sizes matched. Build time was 1.247 s, median query time was 210.668 ms and p95 was 229.650 ms. Peak memory was 629899264 bytes. Scheduling, file caching and allocation can affect timings and peak memory. The decision uses the four corrected runs above.

## Cross-language replay

On 2026-12-27 we repeated the full 240-question run on a Mac16,8 CPU (macOS 26.5.2, Python 3.13.18, uv 0.13.8) with the pinned versions above. The original results at `144d956` remain available. All per-question metrics matched. We recomputed the 54 tagged rows by question ID and ran each paired comparison twice. The linked comparisons include the full cost changes. Concurrent runs can affect timing.

| Candidate | Overall recall@5 | Hits | Cross-language recall@5 | Overall gain and 95% interval |
|---|---:|---:|---:|---|
| [current](../../bench/results/embeddings/cross-language/current.json) | 0.562500 | 1/54 | 0.018519 | Reference |
| [potion_base_32m](../../bench/results/embeddings/cross-language/potion_base_32m.json) | 0.575000 | 1/54 | 0.018519 | [+0.012500 (95% CI [-0.012500, +0.037500])](../../bench/results/embeddings/cross-language/potion_base_32m.txt) |
| [potion_multilingual_128m](../../bench/results/embeddings/cross-language/potion_multilingual_128m.json) | 0.541667 | 1/54 | 0.018519 | [-0.020833 (95% CI [-0.054167, +0.012500])](../../bench/results/embeddings/cross-language/potion_multilingual_128m.txt) |
| [potion_retrieval_32m](../../bench/results/embeddings/cross-language/potion_retrieval_32m.json) | 0.566667 | 1/54 | 0.018519 | [+0.004167 (95% CI [-0.029167, +0.037500])](../../bench/results/embeddings/cross-language/potion_retrieval_32m.txt) |

We ranked all 40 windows by query dot product for each of the 54 cross-language questions. We used the pinned encoders above and counted the gold meetings in the first five results before fusion.

The D4 decision to keep potion-base-8M is provisional. Reassess it after the milestone 13 ranking change.

| Embedding model | Vector top 5 | Vector recall@5 | Fused top 5 |
|---|---:|---:|---:|
| potion-base-8M | 1/54 | 0.018519 | 1/54 |
| potion-retrieval-32M | 4/54 | 0.074074 | 1/54 |
| potion-base-32M | 1/54 | 0.018519 | 1/54 |
| potion-multilingual-128M | 14/54 | 0.259259 | 1/54 |

The [rank trace](../../bench/results/embeddings/cross-language/ranks.csv) covers all 54 questions. Each of the 40 meetings has one window. Every gold range fell inside its window. We checked the stored encoder identity and re-encoded each header and window together with the same model used for the queries. All vectors matched within 0.000001. The default filters select windows across languages. Direct scoring agreed with the runner.

The multilingual model placed 14 answers in the first five vector results. Reciprocal rank fusion kept only one in the first five. Both lists allow 50 candidates, so all 40 windows entered the vector list. Only one correct window had a positive BM25 score. Each window in both lists earns two terms of the form 1/(60 + rank). Even the last window in both lists earns at least 0.02, above the best vector-only score of 1/61. English lexical matches elsewhere displaced the foreign evidence.

| Evidence language | Questions | Vector top 5 | Vector top 20 | Fused top 5 | Fused top 10 | Fused top 20 |
|---|---:|---:|---:|---:|---:|---:|
| Spanish | 18 | 3 | 13 | 0 | 0 | 0 |
| French | 18 | 5 | 14 | 1 | 1 | 3 |
| German | 18 | 6 | 13 | 0 | 1 | 2 |

For the two lighthouse questions, the Spanish window contains the old pier and the wind damage. Its vector ranks were 15 and 32. Fusion moved them to 33 and 36. The French bicycle clinic question about folding tables was the sole hit. Its window ranked fifth in both lists and third after fusion. The base model found the German stargazing question instead. The trace uses the same scores with the encoder reused across queries and checks the first ten spans against the adapter.

The first parallel replay omitted the single-thread settings above. The 32M base model built in 1.309 s against 3.363 s for the reference. That saving would qualify under the cost rule. We repeated both full runs in alternating order with the documented thread settings. The reference took 1.456 s and 0.807 s. The candidate took 1.403 s and 1.549 s. Neither controlled comparison met the cost threshold. The decision uses these controlled runs. The lower bound stayed at −0.012500. The other models failed the recall margin.

To repeat the two checks, run the current and base-32M commands below in order 32M, current, current, 32M. Set `OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 RAYON_NUM_THREADS=1` for each run. Save each pair in its own directory. Compare current first in both cases. [First pair](../../bench/results/embeddings/cross-language/pair-1/potion_base_32m.txt) and [second pair](../../bench/results/embeddings/cross-language/pair-2/potion_base_32m.txt).

Set `AUDIT_CACHE` to the prepared cache root. Run from the repository root.

```sh
(
set -e
export HF_HOME="$AUDIT_CACHE" HF_HUB_CACHE="$AUDIT_CACHE/hub" HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 MNV_EMBEDDER=model2vec
out=$(mktemp -d)
printf 'Results directory: %s\n' "$out"
uv run --offline python bench/run.py --area embeddings --candidate current --set tests/eval/bench --json > "$out/current.json"
for candidate in potion_retrieval_32m potion_base_32m potion_multilingual_128m; do
  uv run --offline --with model2vec==0.12.1 python bench/run.py --area embeddings --candidate "$candidate" --set tests/eval/bench --json > "$out/$candidate.json"
done
for file in "$out"/*.json; do
  if [ "$file" != "$out/current.json" ]; then
    uv run --offline python bench/compare.py "$out/current.json" "$file"
  fi
done
)
```
