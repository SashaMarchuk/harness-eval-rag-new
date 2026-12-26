# Retrieval metrics audit

The decision is pending. The current scorer matched the CLI exactly on all 240 questions and all four metrics. The three library runs and paired comparisons await human package review.

## Reference

Measured on 2026-12-26 with macOS 26.5.2 (arm64), Python 3.13.18 and uv 0.13.8. The local hash embedder used the synthetic milestone 10 set. The [current scorer](../../src/mnv/retrieval_eval.py) ships with mini-mnv 0.1.0 under MIT. The [result](../../bench/results/metrics/current.json) includes a fingerprint of each question’s gold ranges and ordered hits.

```sh
MNV_EMBEDDER=hash uv run python bench/run.py --area metrics --candidate current --set tests/eval/bench --json
```

| Scope | recall@5 | recall@10 | mrr@10 | ndcg@10 |
| --- | ---: | ---: | ---: | ---: |
| Overall | 0.4667 | 0.5250 | 0.3916 | 0.3754 |
| cross-language | 0.0000 | 0.0556 | 0.0075 | 0.0180 |
| multi | 0.7750 | 0.7750 | 0.7333 | 0.4562 |
| paraphrase | 0.1746 | 0.2619 | 0.0806 | 0.1232 |
| speaker | 0.9200 | 0.9600 | 0.7700 | 0.8177 |
| time | 0.1579 | 0.2105 | 0.0658 | 0.1009 |

| Build (s) | Query median (ms) | Query p95 (ms) | Peak RSS (bytes) | Index (bytes) | Extra packages (bytes) |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 0.8121 | 16.4171 | 25.4112 | 150093824 | 3420160 | 0 |

## Package review

The registry links point to the upstream projects below. Licenses reflect upstream repository metadata. The declared Python ranges include 3.13.18. Runtime compatibility and release provenance remain unverified.

| Release | Upstream | License | Distribution | Measurements |
| --- | --- | --- | --- | --- |
| [ranx 0.3.21](https://pypi.org/project/ranx/0.3.21/) | [AmenRa/ranx](https://github.com/AmenRa/ranx) | MIT | Python ≥3.8, universal wheel | Unmeasured |
| [pytrec-eval 0.5](https://pypi.org/project/pytrec-eval/0.5/) | [cvangysel/pytrec_eval](https://github.com/cvangysel/pytrec_eval) | MIT | Python ≥3, source only | Unmeasured |
| [ir-measures 0.4.3](https://pypi.org/project/ir-measures/0.4.3/) | [terrierteam/ir_measures](https://github.com/terrierteam/ir_measures) | Apache-2.0 | Python ≥3.9, universal wheel | Unmeasured |

The package check flagged missing download counts for all three and missing repository metadata for ir-measures. PyPI lists its repository directly. The upstream tag lists included 0.5 and v0.4.3. The returned ranx tag list lacked 0.3.21. The execution plan requires explicit human verification before installation.
