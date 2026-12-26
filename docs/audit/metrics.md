# Retrieval metrics audit

Keep the current scorer. All three alternatives had zero recall@5 gain with a 95% interval of [0, 0]. The largest eligible saving was 10.88% in peak memory with pytrec_eval. The design rule D4 requires a positive lower bound or a saving of at least 30% with a lower bound above −0.02. The zero baseline for extra packages makes that percentage undefined.

## Runs

Measured on 2026-12-26 with macOS 26.5.2 (arm64), Python 3.13.18 and uv 0.13.8. The local hash embedder used the synthetic milestone 10 set. The [current scorer](../../src/mnv/retrieval_eval.py) ships with mini-mnv 0.1.0 under MIT. The [result](../../bench/results/metrics/current.json) includes a fingerprint of each question’s gold ranges and ordered hits.

```sh
MNV_EMBEDDER=hash uv run python bench/run.py --area metrics --candidate current --set tests/eval/bench --json
```

## Package review

The operator verified the published files against PyPI SHA-256 digests, checked upstream versions, licenses and Python support, and approved these three pins for isolated tests. All three imported on Python 3.13.18. The GSD package check flagged unknown download counts for all three, including the substitute. It lacked repository metadata for ir-measures, which PyPI links directly. The ranx tag list lacked this release. The operator matched its wheel to the linked commit. The maintained pytrec_eval fork provides a macOS universal2 wheel and avoids the original source build’s separate archive download.

| Result | Release | License | Source |
| --- | --- | --- | --- |
| [current](../../bench/results/metrics/current.json) | mini-mnv 0.1.0 | MIT | [scorer](../../src/mnv/retrieval_eval.py) |
| [rx](../../bench/results/metrics/rx.json) | [ranx 0.3.21](https://pypi.org/project/ranx/0.3.21/) | MIT | [commit](https://github.com/AmenRa/ranx/commit/7363db0c35e92e90d6fa6fe73907b760678f765e) |
| [trec](../../bench/results/metrics/trec.json) | [pytrec-eval-terrier 0.5.11](https://pypi.org/project/pytrec-eval-terrier/0.5.11/) | MIT | [tag](https://github.com/terrierteam/pytrec_eval/tree/v0.5.11) |
| [measures](../../bench/results/metrics/measures.json) | [ir-measures 0.4.3](https://pypi.org/project/ir-measures/0.4.3/) | Apache-2.0 | [tag](https://github.com/terrierteam/ir_measures/tree/v0.4.3) |

ir-measures shares the pytrec_eval backend. ranx emitted Python escape warnings and a Numba integer cast warning. The ranks here span 1 through 10. The ranx run used one Numba thread.

```sh
NUMBA_NUM_THREADS=1 MNV_EMBEDDER=hash uv run --with ranx==0.3.21 python bench/run.py --area metrics --candidate rx --set tests/eval/bench --json > bench/results/metrics/rx.json
MNV_EMBEDDER=hash uv run --with pytrec-eval-terrier==0.5.11 python bench/run.py --area metrics --candidate trec --set tests/eval/bench --json > bench/results/metrics/trec.json
MNV_EMBEDDER=hash uv run --with ir-measures==0.4.3 --with pytrec-eval-terrier==0.5.11 python bench/run.py --area metrics --candidate measures --set tests/eval/bench --json > bench/results/metrics/measures.json
```

## Quality

The current scorer matched the retrieval CLI on all 240 questions. Every candidate matched the question IDs, input fingerprints, tag coverage and exclusion counts. All four metrics included every question.

| Component | Scope | recall@5 | recall@10 | mrr@10 | ndcg@10 |
| --- | --- | ---: | ---: | ---: | ---: |
| current | Overall | 0.4667 | 0.5250 | 0.3916 | 0.3754 |
| current | cross-language | 0.0000 | 0.0556 | 0.0075 | 0.0180 |
| current | multi | 0.7750 | 0.7750 | 0.7333 | 0.4562 |
| current | paraphrase | 0.1746 | 0.2619 | 0.0806 | 0.1232 |
| current | speaker | 0.9200 | 0.9600 | 0.7700 | 0.8177 |
| current | time | 0.1579 | 0.2105 | 0.0658 | 0.1009 |
| rx | Overall | 0.4667 | 0.5250 | 0.3916 | 0.4233 |
| rx | cross-language | 0.0000 | 0.0556 | 0.0075 | 0.0180 |
| rx | multi | 0.7750 | 0.7750 | 0.7333 | 0.7440 |
| rx | paraphrase | 0.1746 | 0.2619 | 0.0806 | 0.1232 |
| rx | speaker | 0.9200 | 0.9600 | 0.7700 | 0.8177 |
| rx | time | 0.1579 | 0.2105 | 0.0658 | 0.1009 |
| trec | Overall | 0.4667 | 0.5250 | 0.3916 | 0.4233 |
| trec | cross-language | 0.0000 | 0.0556 | 0.0075 | 0.0180 |
| trec | multi | 0.7750 | 0.7750 | 0.7333 | 0.7440 |
| trec | paraphrase | 0.1746 | 0.2619 | 0.0806 | 0.1232 |
| trec | speaker | 0.9200 | 0.9600 | 0.7700 | 0.8177 |
| trec | time | 0.1579 | 0.2105 | 0.0658 | 0.1009 |
| measures | Overall | 0.4667 | 0.5250 | 0.3916 | 0.4233 |
| measures | cross-language | 0.0000 | 0.0556 | 0.0075 | 0.0180 |
| measures | multi | 0.7750 | 0.7750 | 0.7333 | 0.7440 |
| measures | paraphrase | 0.1746 | 0.2619 | 0.0806 | 0.1232 |
| measures | speaker | 0.9200 | 0.9600 | 0.7700 | 0.8177 |
| measures | time | 0.1579 | 0.2105 | 0.0658 | 0.1009 |

All three libraries agree with the CLI to four decimals for both recalls and reciprocal rank. Only nDCG differs. The [current scorer](../../src/mnv/retrieval_eval.py) credits each range at its first inclusive overlap in the same meeting. Each hit earns the maximum grade among newly credited ranges. The ideal ranking counts every range separately.

The [projection](../../bench/candidates/metrics/projection.py) assigns one document per hit with descending scores. It keeps missed ranges as unreturned documents. Multiple ranges credited at one rank share one document and one maximum grade. The libraries compute ideal gain over these documents. For each of the 31 differences, two unit ranges share one hit. The CLI ideal is 1 + 1/log₂(3). The library ideal is 1. Multiplying the CLI value by that factor reproduced every difference within 10⁻¹². For example, r-harbor-west-6 scored 0.6131 in the CLI and 1.0000 in each library.

Affected questions

r-harbor-west-6, r-harbor-east-6, r-pine-school-6, r-oak-school-6, r-north-garden-6, r-south-garden-6, r-ice-core-6, r-roof-solar-6, r-library-loans-6, r-hill-radio-6, r-otter-count-6, r-pottery-kiln-6, r-orchard-frost-6, r-canal-lock-6, r-reef-dive-6, r-winter-shelter-6, r-brass-rehearsal-6, r-glass-show-6, r-shadow-puppets-6, r-clay-studio-6, r-mural-planning-6, r-river-relay-6, r-indoor-league-6, r-trail-cycling-6, r-swim-trials-6, r-market-stall-6, r-shoe-shop-6, r-book-counter-6, r-ceramic-line-6, r-bottle-plant-6, r-lamp-assembly-6

## Costs

Query times cover all 240 retrievals. The runner times retrieval before scoring. The same index and search code ran in separate processes, so timing variation includes machine load. Peak resident memory covers the process. Extra bytes count the named distributions only. Transitive dependencies were unmeasured because the runner counts files from the declared packages. Real-model costs were unmeasured because this audit used the local hash embedder throughout.

| Component | Build (s) | Median (ms) | p95 (ms) | Peak RSS (bytes) | Index (bytes) | Extra packages (bytes) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| current | 0.8121 | 16.4171 | 25.4112 | 150093824 | 3420160 | 0 |
| rx | 1.8498 | 19.2821 | 30.4439 | 299188224 | 3420160 | 250238 |
| trec | 2.0469 | 21.4956 | 39.4121 | 133758976 | 3420160 | 465498 |
| measures | 1.2014 | 19.3852 | 30.1297 | 142131200 | 3420160 | 639388 |
| trec replay | 1.5640 | 20.2294 | 39.8170 | 121929728 | 3420160 | 465498 |

The trec replay matched every stable field exactly, including the two sizes. The table shows timing and memory variation separately.

## Paired comparisons

Each comparison ran twice with identical output. The paired bootstrap used 10,000 resamples and seed 0. The decision used unrounded values.

### rx

```text
$ uv run python bench/compare.py bench/results/metrics/current.json bench/results/metrics/rx.json
mrr@10 +0.000000 (95% CI [+0.000000, +0.000000])
ndcg@10 +0.047973 (95% CI [+0.032660, +0.064093])
recall@10 +0.000000 (95% CI [+0.000000, +0.000000])
recall@5 +0.000000 (95% CI [+0.000000, +0.000000])
build_seconds +127.77%
extra_bytes undefined
index_bytes +0.00%
peak_rss_bytes +99.33%
query_p50_ms +17.45%
query_p95_ms +19.81%
```

### trec

```text
$ uv run python bench/compare.py bench/results/metrics/current.json bench/results/metrics/trec.json
mrr@10 +0.000000 (95% CI [+0.000000, +0.000000])
ndcg@10 +0.047973 (95% CI [+0.032660, +0.064093])
recall@10 +0.000000 (95% CI [+0.000000, +0.000000])
recall@5 +0.000000 (95% CI [+0.000000, +0.000000])
build_seconds +152.04%
extra_bytes undefined
index_bytes +0.00%
peak_rss_bytes -10.88%
query_p50_ms +30.93%
query_p95_ms +55.10%
```

### measures

```text
$ uv run python bench/compare.py bench/results/metrics/current.json bench/results/metrics/measures.json
mrr@10 +0.000000 (95% CI [+0.000000, +0.000000])
ndcg@10 +0.047973 (95% CI [+0.032660, +0.064093])
recall@10 +0.000000 (95% CI [+0.000000, +0.000000])
recall@5 +0.000000 (95% CI [+0.000000, +0.000000])
build_seconds +47.93%
extra_bytes undefined
index_bytes +0.00%
peak_rss_bytes -5.31%
query_p50_ms +18.08%
query_p95_ms +18.57%
```
