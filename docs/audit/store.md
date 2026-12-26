# Vector store audit

## Scope and sources

Measured on 2026-12-26 using a Mac16,8 (arm64, macOS 26.5.2), Python 3.13.18 and uv 0.13.8. All four runs used the same synthetic milestone 10 set (40 meetings, 240 questions). CPU inference used model2vec 0.12.1 with cached minishlab/potion-base-8M at revision `bf8b056651a2c21b8d2565580b8569da283cab23`, NumPy 2.5.5, Hugging Face Hub 2.6.0 and tokenizers 0.23.3.

| Store and result | License | Source | Windows x64 wheel |
| --- | --- | --- | --- |
| [DuckDB 2.0.1](../../bench/results/store/current.json) | MIT | [DuckDB](https://github.com/duckdb/duckdb) | [cp312-abi3](https://pypi.org/project/duckdb/2.0.1/#files) |
| [Faiss CPU 1.16.1](../../bench/results/store/faiss.json) | MIT | [Faiss](https://github.com/facebookresearch/faiss) | [cp313](https://pypi.org/project/faiss-cpu/1.16.1/#files) |
| [LanceDB 0.42.1](../../bench/results/store/lancedb.json) | Apache-2.0 | [LanceDB](https://github.com/lancedb/lancedb) | [cp311-abi3](https://pypi.org/project/lancedb/0.42.1/#files) |
| [USearch 2.26.6](../../bench/results/store/usearch.json) | Apache-2.0 | [USearch](https://github.com/unum-cloud/USearch) | [cp313](https://pypi.org/project/usearch/2.26.6/#files) |

Windows support comes from published wheels. Windows execution was unmeasured because the test machine runs macOS. The runner uses the Unix resource module. SQLite-vec 0.1.9 lacked a native inner product function in the installed extension, so the audit used Faiss instead.

## Retrieval quality

Each alternative matched DuckDB on every question, all four metrics, exclusions, overall scores and each tag before rounding. All 240 questions counted for every metric. The table applies to all four stores.

An untimed replay compared the ordered meeting IDs and utterance ranges returned by each adapter. Faiss, LanceDB and USearch each differed on 0 of 240 questions. With the first window vector and a zero vector as queries, all 40 scores matched direct dot products within an absolute tolerance of 0.000001.

| Group | Recall@5 | Recall@10 | MRR@10 | NDCG@10 |
| --- | ---: | ---: | ---: | ---: |
| Overall | 0.562500 | 0.662500 | 0.470536 | 0.467003 |
| cross-language | 0.018519 | 0.018519 | 0.003704 | 0.007164 |
| multi | 0.775000 | 0.775000 | 0.750000 | 0.463874 |
| paraphrase | 0.325397 | 0.507937 | 0.189777 | 0.264144 |
| speaker | 1.000000 | 1.000000 | 0.913333 | 0.935712 |
| time | 0.210526 | 0.684211 | 0.181579 | 0.294022 |

## Costs

Each command ran in a fresh process. Query percentiles cover all 240 rows and include loading the query embedder, keyword search, vector search and fusion. Peak resident memory covers the entire process. Disk counts files in the finished index. Extras count installed files for additional distributions, including transitive dependencies outside the project.

| Store | Build (s) | p50 (ms) | p95 (ms) | Peak RSS (bytes) | Index (bytes) | Extras (bytes) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| current | 2.361 | 158.337 | 383.941 | 254115840 | 3420160 | 0 |
| faiss | 2.456 | 143.563 | 601.113 | 273203200 | 1888301 | 20154019 |
| lancedb | 6.353 | 114.296 | 230.099 | 311099392 | 1889817 | 327400887 |
| usearch | 1.163 | 95.902 | 143.701 | 260308992 | 1894264 | 3699912 |

DuckDB uses the production search path and stores all layers. Each alternative runs the same ingestion in a temporary directory, then transfers the window vectors to its native index. The build includes this work. A DuckDB file retains metadata and keyword tables with null embedding columns. The adapter keeps the key and span maps in memory. The smaller disk footprint also reflects omitted layers and constraints. These are single-process search measurements. Reopening an index after restart was outside this benchmark.

Faiss uses IndexFlatIP. LanceDB scans a flat table with dot distance. USearch uses exact search with float32 inner product. The latter two convert distance to similarity with one minus distance. All request every window before applying the project's tie ordering and fusion.

## Reproduce

Use the project root, default configuration and cached weights. The extra distributions were NumKong 7.8.7 for USearch and PyArrow 27.0.0, lance-namespace and lance-namespace-urllib3-client 0.13.0, urllib3 2.8.0, tzdata 2026.6, deprecation 2.1.0 and python-dateutil 4.0.0 for LanceDB.

```sh
HF_HUB_OFFLINE=1 MNV_EMBEDDER=model2vec uv run --locked python bench/run.py --area store --candidate current --set tests/eval/bench --json > bench/results/store/current.json
HF_HUB_OFFLINE=1 MNV_EMBEDDER=model2vec uv run --locked --with faiss-cpu==1.16.1 python bench/run.py --area store --candidate faiss --set tests/eval/bench --json > bench/results/store/faiss.json
HF_HUB_OFFLINE=1 MNV_EMBEDDER=model2vec uv run --locked --with lancedb==0.42.1 python bench/run.py --area store --candidate lancedb --set tests/eval/bench --json > bench/results/store/lancedb.json
HF_HUB_OFFLINE=1 MNV_EMBEDDER=model2vec uv run --locked --with usearch==2.26.6 python bench/run.py --area store --candidate usearch --set tests/eval/bench --json > bench/results/store/usearch.json
```

## Paired comparisons

Each gain uses 10,000 paired bootstrap resamples with seed 0. Changes are relative to DuckDB. Its zero extra bytes make the relative install change undefined.

```sh
uv run python bench/compare.py bench/results/store/current.json bench/results/store/faiss.json
mrr@10 +0.000000 (95% CI [+0.000000, +0.000000])
ndcg@10 +0.000000 (95% CI [+0.000000, +0.000000])
recall@10 +0.000000 (95% CI [+0.000000, +0.000000])
recall@5 +0.000000 (95% CI [+0.000000, +0.000000])
build_seconds +4.01%
extra_bytes undefined
index_bytes -44.79%
peak_rss_bytes +7.51%
query_p50_ms -9.33%
query_p95_ms +56.56%
```

```sh
uv run python bench/compare.py bench/results/store/current.json bench/results/store/lancedb.json
mrr@10 +0.000000 (95% CI [+0.000000, +0.000000])
ndcg@10 +0.000000 (95% CI [+0.000000, +0.000000])
recall@10 +0.000000 (95% CI [+0.000000, +0.000000])
recall@5 +0.000000 (95% CI [+0.000000, +0.000000])
build_seconds +169.07%
extra_bytes undefined
index_bytes -44.74%
peak_rss_bytes +22.42%
query_p50_ms -27.81%
query_p95_ms -40.07%
```

```sh
uv run python bench/compare.py bench/results/store/current.json bench/results/store/usearch.json
mrr@10 +0.000000 (95% CI [+0.000000, +0.000000])
ndcg@10 +0.000000 (95% CI [+0.000000, +0.000000])
recall@10 +0.000000 (95% CI [+0.000000, +0.000000])
recall@5 +0.000000 (95% CI [+0.000000, +0.000000])
build_seconds -50.73%
extra_bytes undefined
index_bytes -44.61%
peak_rss_bytes +2.44%
query_p50_ms -39.43%
query_p95_ms -62.57%
```

## Decision

Recommend USearch for a separate replacement task. Its p95 fell from 383.941 ms to 143.701 ms (62.57% lower). Build time fell 50.73%. LanceDB also qualified with a 40.07% p95 reduction. Faiss missed the cost threshold.

All three recall@5 lower bounds were zero. None exceeded zero for a quality win. All exceeded -0.02 for the cost test. We ranked exact matches by highest lower bound, then largest qualifying reduction of at least 30% in build time, p95, peak memory or extra install size, then ascending candidate name. We used unrounded values and omitted undefined ratios.

## Repeat run

The USearch command above reproduced every question score, exclusion count, aggregate and tag. The fresh build took 5.842 s. Query p50 was 112.586 ms and p95 was 415.327 ms. Peak RSS reached 268500992 bytes. The index used 1894264 bytes and extras used 3699912 bytes.

The repeat missed the cost threshold. Both build time and p95 exceeded DuckDB's committed measurements. The shared machine ran other workloads during the audit. Scheduling, filesystem caching and allocation can affect elapsed time and peak memory. The decision uses the committed samples. The repeat shows that the measured speedup was unstable.
