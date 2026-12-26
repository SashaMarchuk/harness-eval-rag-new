# Reranking audit

**Recommend l6** for a follow-up replacement. Eligible options in order are l6.

The decision covers the optional classify path with the audit proxy. The default setting is off. Off serves as the latency baseline and is also compared with current.

## Decision

The paired bootstrap uses 10,000 question resamples with seed 0. A recall@5 gain with a 95% lower bound above zero qualifies on quality. A bound above -0.02 qualifies on cost with a reduction of at least 30% in build time, query p95, peak memory or installed size. Zero baseline bytes make the installed-size comparison undefined. Rank by highest lower bound, then largest qualifying cost reduction, then ascending candidate name.

| Option | Recall@5 lower bound | Cost reductions of at least 30% | Qualifies |
|---|---:|---|---|
| off | -0.150000 | query_p95_ms 82.99% | No |
| l2 | -0.116667 | query_p95_ms 78.70% | No |
| l4 | -0.020833 | query_p95_ms 76.24% | No |
| l6 | 0.012500 | query_p95_ms 70.16% | Quality |

## Sources and setup

Measured on 2026-12-26 on an Apple M4 Pro, macOS 26.5.2, Python 3.13.18, uv 0.13.8 and NumPy 2.5.5. All runs used CPU and cached weights. The 240 synthetic questions come from `tests/eval/bench`. Each arm uses the same fused retrieval with the pinned Potion embedder and the top 20 full hits. Ties preserve retrieval order. Scores use the ordered spans before the answer gate.

| Arm | Source | Version | License |
|---|---|---|---|
| off | [Fused retrieval](../../src/mnv/find.py) | mini-mnv 0.1.0 | MIT |
| current | [Classify](../../src/mnv/answer.py) with [audit proxy](../../bench/candidates/reranking/proxy.py) | mini-mnv 0.1.0 | MIT |
| Shared retrieval and proxy | [minishlab/potion-base-8M](https://huggingface.co/minishlab/potion-base-8M/tree/bf8b056651a2c21b8d2565580b8569da283cab23) | bf8b056651a2c21b8d2565580b8569da283cab23 | MIT |
| l2 | [cross-encoder/ms-marco-MiniLM-L2-v2](https://huggingface.co/cross-encoder/ms-marco-MiniLM-L2-v2/tree/1b5cd67b15209f24824c50370e0397743aa9b787) | 1b5cd67b15209f24824c50370e0397743aa9b787 | Apache-2.0 |
| l4 | [cross-encoder/ms-marco-MiniLM-L4-v2](https://huggingface.co/cross-encoder/ms-marco-MiniLM-L4-v2/tree/777b2f369bc1c2f850df8bd367ed1654bda4497b) | 777b2f369bc1c2f850df8bd367ed1654bda4497b | Apache-2.0 |
| l6 | [cross-encoder/ms-marco-MiniLM-L6-v2](https://huggingface.co/cross-encoder/ms-marco-MiniLM-L6-v2/tree/233902d25c440f23af6f7d6e94d2946bac0bee0a) | 233902d25c440f23af6f7d6e94d2946bac0bee0a | Apache-2.0 |

The pinned model cards supply the licenses. The three MiniLM checkpoints differ in depth. Each scores question and passage pairs in a batch using raw logits, with padding and truncation at 512 tokens. BGE reranker v2 M3 and FlashRank were unmeasured because their weights were absent from the offline cache.

All arms use model2vec 0.12.1 and safetensors 0.8.0. Baselines use tokenizers 0.23.3 and huggingface-hub 2.6.0. MiniLM uses torch 2.9.1, transformers 4.57.3, tokenizers 0.22.2 and huggingface-hub 0.36.2. The initial offline package check lacked a compatible torch wheel. I cached the pinned runtime packages before measurements.

The command provider starts a Python client per hit. It extracts the original question and passage and uses a private Unix socket to reach a single cached model in the runner. The proxy returns `p_yes = clip((1 + cosine) / 2, 0, 1)`. This preserves similarity order. It measures semantic similarity and can miss whether a passage answers the question. The score has no probability calibration.

## Quality

| Arm | Group | recall@5 | recall@10 | mrr@10 | ndcg@10 |
|---|---|---:|---:|---:|---:|
| off | overall | 0.562500 | 0.662500 | 0.470536 | 0.467003 |
| off | cross-language | 0.018519 | 0.018519 | 0.003704 | 0.007164 |
| off | multi | 0.775000 | 0.775000 | 0.750000 | 0.463874 |
| off | paraphrase | 0.325397 | 0.507937 | 0.189777 | 0.264144 |
| off | speaker | 1.000000 | 1.000000 | 0.913333 | 0.935712 |
| off | time | 0.210526 | 0.684211 | 0.181579 | 0.294022 |
| current | overall | 0.666667 | 0.725000 | 0.565848 | 0.554669 |
| current | cross-language | 0.000000 | 0.018519 | 0.003086 | 0.006596 |
| current | multi | 0.775000 | 0.775000 | 0.762500 | 0.469532 |
| current | paraphrase | 0.507937 | 0.619048 | 0.343415 | 0.409203 |
| current | speaker | 1.000000 | 1.000000 | 0.980000 | 0.985237 |
| current | time | 0.526316 | 0.736842 | 0.454386 | 0.517940 |
| l2 | overall | 0.600000 | 0.658333 | 0.524782 | 0.506578 |
| l2 | cross-language | 0.000000 | 0.037037 | 0.005732 | 0.012769 |
| l2 | multi | 0.775000 | 0.775000 | 0.775000 | 0.475189 |
| l2 | paraphrase | 0.404762 | 0.500000 | 0.279063 | 0.331347 |
| l2 | speaker | 1.000000 | 1.000000 | 0.920000 | 0.940949 |
| l2 | time | 0.421053 | 0.578947 | 0.294799 | 0.360131 |
| l4 | overall | 0.691667 | 0.750000 | 0.583464 | 0.574149 |
| l4 | cross-language | 0.000000 | 0.037037 | 0.004938 | 0.011949 |
| l4 | multi | 0.775000 | 0.775000 | 0.762500 | 0.469532 |
| l4 | paraphrase | 0.571429 | 0.658730 | 0.379614 | 0.446970 |
| l4 | speaker | 1.000000 | 1.000000 | 0.953333 | 0.965237 |
| l4 | time | 0.684211 | 0.842105 | 0.392607 | 0.500631 |
| l6 | overall | 0.720833 | 0.766667 | 0.617804 | 0.604027 |
| l6 | cross-language | 0.018519 | 0.055556 | 0.009333 | 0.019723 |
| l6 | multi | 0.775000 | 0.775000 | 0.775000 | 0.475189 |
| l6 | paraphrase | 0.619048 | 0.690476 | 0.436880 | 0.498720 |
| l6 | speaker | 1.000000 | 1.000000 | 0.946667 | 0.960000 |
| l6 | time | 0.789474 | 0.842105 | 0.485673 | 0.572247 |

## Cost

Query percentiles cover all 240 rows. Added latency subtracts the corresponding off percentile. Build includes indexing and model setup. Peak resident memory covers the runner only. Child memory was unmeasured because the runner samples only its own process. Extra bytes count declared distributions only, excluding transitive dependencies and cached weights.

| Arm | Build (s) | p50 (ms) | p95 (ms) | Added p50 (ms) | Added p95 (ms) | Peak memory (bytes) | Index (bytes) | Extra (bytes) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| off | 2.445 | 119.577 | 229.172 | 0.000 | 0.000 | 272285696 | 3420160 | 0 |
| current | 2.806 | 865.800 | 1346.947 | 746.223 | 1117.774 | 279953408 | 3420160 | 0 |
| l2 | 7.174 | 156.128 | 286.846 | 36.552 | 57.673 | 535625728 | 3420160 | 381769749 |
| l4 | 3.998 | 178.369 | 320.022 | 58.793 | 90.850 | 599212032 | 3420160 | 381769749 |
| l6 | 3.081 | 207.630 | 401.960 | 88.054 | 172.788 | 577093632 | 3420160 | 381769749 |

## Reproduce

Run from a clean checkout with no local `mnv.yaml` or `MNV_*` environment overrides. Set `AUDIT_CACHE` to the prepared Hugging Face cache root. The default configuration leaves `answer.min_similarity` unset. Setting it can bypass classification for some queries while MiniLM still scores them.

```sh
mkdir -p bench/results/reranking
export HF_HOME="$AUDIT_CACHE"
export HF_HUB_CACHE="$HF_HOME/hub" HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 MNV_EMBEDDER=model2vec OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 TOKENIZERS_PARALLELISM=false
uv run --offline python bench/run.py --area reranking --candidate off --set tests/eval/bench --json > bench/results/reranking/off.json
uv run --offline python bench/run.py --area reranking --candidate current --set tests/eval/bench --json > bench/results/reranking/current.json
uv run --offline --with torch==2.9.1 --with transformers==4.57.3 python bench/run.py --area reranking --candidate l2 --set tests/eval/bench --json > bench/results/reranking/l2.json
uv run --offline --with torch==2.9.1 --with transformers==4.57.3 python bench/run.py --area reranking --candidate l4 --set tests/eval/bench --json > bench/results/reranking/l4.json
uv run --offline --with torch==2.9.1 --with transformers==4.57.3 python bench/run.py --area reranking --candidate l6 --set tests/eval/bench --json > bench/results/reranking/l6.json
```

## Paired comparisons

Changes are option minus current. Costs are relative to current.

### off

```sh
uv run --offline python bench/compare.py bench/results/reranking/current.json bench/results/reranking/off.json
```

```text
mrr@10 -0.095312 (95% CI [-0.131920, -0.059147])
ndcg@10 -0.087666 (95% CI [-0.120691, -0.056468])
recall@10 -0.062500 (95% CI [-0.100000, -0.029167])
recall@5 -0.104167 (95% CI [-0.150000, -0.062500])
build_seconds -12.86%
extra_bytes undefined
index_bytes +0.00%
peak_rss_bytes -2.74%
query_p50_ms -86.19%
query_p95_ms -82.99%
```

### l2

```sh
uv run --offline python bench/compare.py bench/results/reranking/current.json bench/results/reranking/l2.json
```

```text
mrr@10 -0.041066 (95% CI [-0.078652, -0.003940])
ndcg@10 -0.048091 (95% CI [-0.083875, -0.013159])
recall@10 -0.066667 (95% CI [-0.112500, -0.020833])
recall@5 -0.066667 (95% CI [-0.116667, -0.016667])
build_seconds +155.65%
extra_bytes undefined
index_bytes +0.00%
peak_rss_bytes +91.33%
query_p50_ms -81.97%
query_p95_ms -78.70%
```

### l4

```sh
uv run --offline python bench/compare.py bench/results/reranking/current.json bench/results/reranking/l4.json
```

```text
mrr@10 +0.017616 (95% CI [-0.016527, +0.053028])
ndcg@10 +0.019480 (95% CI [-0.009507, +0.049354])
recall@10 +0.025000 (95% CI [-0.004167, +0.058333])
recall@5 +0.025000 (95% CI [-0.020833, +0.070833])
build_seconds +42.46%
extra_bytes undefined
index_bytes +0.00%
peak_rss_bytes +114.04%
query_p50_ms -79.40%
query_p95_ms -76.24%
```

### l6

```sh
uv run --offline python bench/compare.py bench/results/reranking/current.json bench/results/reranking/l6.json
```

```text
mrr@10 +0.051956 (95% CI [+0.014739, +0.090423])
ndcg@10 +0.049358 (95% CI [+0.018049, +0.081955])
recall@10 +0.041667 (95% CI [+0.016667, +0.070833])
recall@5 +0.054167 (95% CI [+0.012500, +0.095937])
build_seconds +9.80%
extra_bytes undefined
index_bytes +0.00%
peak_rss_bytes +106.14%
query_p50_ms -76.02%
query_p95_ms -70.16%
```

## Replay

I repeated the L2 command on the same machine and date with a temporary output path. All 240 unique question IDs matched on all four metrics. Counts, exclusions, overall scores and every tag matched exactly. Both runs had zero exclusions. Each of the four comparisons reproduced twice from the original files.

| Run | Build (s) | p50 (ms) | p95 (ms) | Peak memory (bytes) | Index (bytes) | Extra (bytes) |
|---|---:|---:|---:|---:|---:|---:|
| L2 replay | 4.060 | 199.569 | 263.451 | 578076672 | 3420160 | 381769749 |

Build and query times vary with filesystem caching and CPU scheduling. Peak memory depends on allocation and page residency. The replay measured these costs afresh. Index and package sizes matched.

## Cross-language replay

On 2026-12-27 we repeated the full 240-question run on a Mac16,8 CPU (macOS 26.5.2, Python 3.13.18, uv 0.13.8) with the pinned versions above. The original results at `144d956` remain available. All per-question metrics matched. We recomputed the 54 tagged rows by question ID and ran each paired comparison twice. The linked comparisons include the full cost changes. Concurrent runs can affect timing.

| Candidate | Overall recall@5 | Hits | Cross-language recall@5 | Overall gain and 95% interval |
|---|---:|---:|---:|---|
| [current](../../bench/results/reranking/cross-language/current.json) | 0.666667 | 0/54 | 0.000000 | Reference |
| [l2](../../bench/results/reranking/cross-language/l2.json) | 0.600000 | 0/54 | 0.000000 | [-0.066667 (95% CI [-0.116667, -0.016667])](../../bench/results/reranking/cross-language/l2.txt) |
| [l4](../../bench/results/reranking/cross-language/l4.json) | 0.691667 | 0/54 | 0.000000 | [+0.025000 (95% CI [-0.020833, +0.070833])](../../bench/results/reranking/cross-language/l4.txt) |
| [l6](../../bench/results/reranking/cross-language/l6.json) | 0.720833 | 1/54 | 0.018519 | [+0.054167 (95% CI [+0.012500, +0.095937])](../../bench/results/reranking/cross-language/l6.txt) |
| [off](../../bench/results/reranking/cross-language/off.json) | 0.562500 | 1/54 | 0.018519 | [-0.104167 (95% CI [-0.150000, -0.062500])](../../bench/results/reranking/cross-language/off.txt) |

Only three correct windows reached the shared pool of 20. The other 51 questions had no answer available to rerank. The classifier moved the German stargazing answer from fifth to sixth. MiniLM L6 promoted the French folding-table answer from eighteenth to fourth. These changes explain the different hits at the cutoff.

| Question | Pool rank | Classify | L2 | L4 | L6 |
|---|---:|---:|---:|---:|---:|
| Lighthouse tour, r-faros-3 | 20 | 15 | 6 | 10 | 9 |
| Folding tables, r-velos-5 | 18 | 20 | 7 | 6 | 4 |
| Stargazing, r-sternwarte-1 | 5 | 6 | 20 | 14 | 7 |

The MiniLM commands load packaging 26.4 before adding the bench directory. Otherwise Python resolves the local packaging audit script and Transformers fails at `version.parse`. The wrapper runs the same runner and adapters with the pinned packages.

Set `AUDIT_CACHE` to the prepared cache root. Run from the repository root.

```sh
export HF_HOME="$AUDIT_CACHE" HF_HUB_CACHE="$AUDIT_CACHE/hub" HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 MNV_EMBEDDER=model2vec
mkdir -p bench/results/reranking/cross-language
uv run --offline python bench/run.py --area reranking --candidate off --set tests/eval/bench --json > bench/results/reranking/cross-language/off.json
uv run --offline python bench/run.py --area reranking --candidate current --set tests/eval/bench --json > bench/results/reranking/cross-language/current.json
uv run --offline --with torch==2.9.1 --with transformers==4.57.3 python -c 'import packaging.version,runpy,sys;sys.path.insert(0,"bench");runpy.run_path("bench/run.py",run_name="__main__")' --area reranking --candidate l2 --set tests/eval/bench --json > bench/results/reranking/cross-language/l2.json
uv run --offline --with torch==2.9.1 --with transformers==4.57.3 python -c 'import packaging.version,runpy,sys;sys.path.insert(0,"bench");runpy.run_path("bench/run.py",run_name="__main__")' --area reranking --candidate l4 --set tests/eval/bench --json > bench/results/reranking/cross-language/l4.json
uv run --offline --with torch==2.9.1 --with transformers==4.57.3 python -c 'import packaging.version,runpy,sys;sys.path.insert(0,"bench");runpy.run_path("bench/run.py",run_name="__main__")' --area reranking --candidate l6 --set tests/eval/bench --json > bench/results/reranking/cross-language/l6.json
for file in bench/results/reranking/cross-language/*.json; do
  if [ "$file" != "bench/results/reranking/cross-language/current.json" ]; then
    uv run --offline python bench/compare.py bench/results/reranking/cross-language/current.json "$file"
  fi
done
```
