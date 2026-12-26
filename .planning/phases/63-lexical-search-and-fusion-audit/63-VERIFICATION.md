---
phase: 63-lexical-search-and-fusion-audit
verified: 2026-12-26T13:43:54Z
status: passed
score: 10/10 must-haves verified
covered_files: [".planning/phases/63-lexical-search-and-fusion-audit/63-01-PLAN.md",".planning/phases/63-lexical-search-and-fusion-audit/63-01-SUMMARY.md",".planning/phases/63-lexical-search-and-fusion-audit/63-02-PLAN.md",".planning/phases/63-lexical-search-and-fusion-audit/63-02-SUMMARY.md",".planning/phases/63-lexical-search-and-fusion-audit/63-03-PLAN.md",".planning/phases/63-lexical-search-and-fusion-audit/63-03-SUMMARY.md","bench/candidates/embeddings/current.py","bench/candidates/lexical-fusion/bm25s.py","bench/candidates/lexical-fusion/convex.py","bench/candidates/lexical-fusion/current.py","bench/candidates/lexical-fusion/fts5.py","bench/candidates/lexical-fusion/tantivy.py","bench/compare.py","bench/lexical_search.py","bench/results/lexical-fusion/bm25s.json","bench/results/lexical-fusion/convex.json","bench/results/lexical-fusion/current.json","bench/results/lexical-fusion/fts5.json","bench/results/lexical-fusion/tantivy.json","bench/run.py","bench/test_compare.py","bench/test_lexical_fusion.py","bench/test_run.py","docs/audit/baseline.json","docs/audit/lexical-fusion.md"]
covered_digest: "v4:sha256:ce4003907c393a5beb651dfe65f4809a6293dff5a0e5d4c7821f78add8c47251"
behavior_unverified: 0
overrides_applied: 0
---

# Phase 63: Lexical search and fusion audit verification

Initial verification of ticket 157 (lexical audit). The roadmap names the goal without a separate success list. I checked all ten plan truths and the shared prohibition against the code, results and OpenSpec. The audit supports **convex fusion**. Only convex cleared the quality threshold.

## Observable truths

| Plan | Check | Status | Evidence |
|---|---|---|---|
| 01 | Reference parity | Verified | `bench/test_run.py::test_lexical_reference` compared spans and metrics. `test_spans` compared the shared and production query paths. A separate six-query hash check matched ordered item IDs, fused scores, vector scores and keyword flags against `mnv.find.find`. All four current metrics also equal `docs/audit/baseline.json` exactly. |
| 01 | Area name | Verified | `bench/run.py:27-32` allows only the lexical-fusion exception. `test_invalid_adapter_name` rejected traversal and other hyphenated names. |
| 01 | Tuning | Verified | The cached model rerun of `bench/lexical_search.py` returned 1.0 for all eleven weights and chose 0.0. The script reads only the 20 older questions. `convex.py` fixes that value before evaluation. |
| 02 | Scoring path | Verified | The three backends override lexical indexing and scoring only. `bench/lexical_search.py` uses the shared embeddings, dot product, `hits_for_store` and `merge_hits`. `src/mnv/find.py:202-249` confirms top 50 per list and rank offset 60. |
| 02 | Input handling | Verified | The real SQLite, bm25s and Tantivy adapters each handled six hash queries. The ordered spans matched the shared ranker's item positions. See fixture details below. |
| 02 | Package isolation | Verified | The offline tests used the base environment. `test_missing_package` checked exit 2 and the exact installation hint. The two optional imports occur inside the adapters. |
| 03 | Audit tables | Verified | `docs/audit/lexical-fusion.md` identifies all five sources, versions and licenses. `test_audit_report` rebuilt all 45 quality rows and five cost rows from the committed files and gold. |
| 03 | Comparisons | Verified | Four reference-first CLI runs matched the document. `bench/compare.py` pairs sorted question IDs and uses 10,000 samples, seed 0 and percentiles 2.5 and 97.5. |
| 03 | Decision | Verified | The lower bounds and cost reductions below yield one eligible candidate. `test_decision_boundaries` covers strict thresholds and tie order. |
| 03 | Replay | Verified | All 240 FTS5 rows, counts, exclusions, overall metrics and tag metrics matched exactly. Fresh costs appear below. |

## Artifacts and links

GSD `verify.artifacts` passed 6/6, 4/4 and 7/7 plan entries. The static link checker found both literal report links. I checked the six remaining links directly.

| Source | Target | Evidence |
|---|---|---|
| `bench/run.py` | `current.py` | `load_adapter` builds the path from area and candidate. The reference test executed it and compared spans with the embeddings adapter. |
| `convex.py` | `lexical_search.py` | Inherits the shared query and overrides ranking. The tuning run exercised this path. |
| `fts5.py`, `bm25s.py`, `tantivy.py` | `lexical_search.py` | All three import the shared adapter by module name. The fixture executed all three via the actual loader. |
| `current.json` | `bench/run.py` | The documented command redirects runner JSON to this file. The runner emits the same six fields checked by the reference test and the audit table extraction. |

The data trace runs from synthetic meetings and gold through `evaluate` in `bench/run.py:66-93` to per-question metrics, tag aggregates and measured costs. The report test checks question IDs, aggregates, zero exclusions, language groups, costs and comparison text. All five JSON files are tracked under `bench/results/lexical-fusion/`.

## Requirements and decisions

The three plans cover BEN-004 (area audits), task group 6. I checked BEN-001 (benchmark set), BEN-003 (runner), and design decisions D3–D5 in `openspec/changes/audit-open-alternatives/`. The audit records the Apple M4 Pro, macOS, Python and library versions, pinned local model and 2026-12-26 date. The source table lists mini-mnv and convex 0.1.0, SQLite 3.53.1, bm25s 0.3.17 and Tantivy 0.27.0. The SQLite version matched the runtime. Both optional versions match the operator-approved pins.

Each configuration reports all four quality metrics overall and by five tags. The 54 English questions about non-English meetings split into 18 each for German, Spanish and French. Cross-language recall@5 was 0.018519 for all five. The reference has zero extra package bytes, so relative installation changes are undefined. The report gives absolute sizes.

I ran `uv run python bench/compare.py bench/results/lexical-fusion/current.json bench/results/lexical-fusion/NAME.json` for each candidate. Each run returned ten lines matching the report. A separate NumPy check sampled the paired differences with `default_rng(0).choice` in a 10,000 × 240 array per metric. Its percentiles, means and independently computed cost changes matched all 40 lines.

| Candidate | Recall@5 gain | 95% interval | Largest reduction among D4 cost metrics | Decision |
|---|---:|---|---|---|
| fts5 | −0.008333 | [−0.029167, +0.012500] | p95 15.76% | Ineligible |
| bm25s | −0.012500 | [−0.029167, +0.000000] | p95 20.17% | Ineligible |
| tantivy | −0.016667 | [−0.033333, −0.004167] | p95 30.16% | Ineligible |
| convex | +0.108333 | [+0.066667, +0.154167] | Build 30.73% | Eligible |

Convex improves recall@5 from 0.562500 to 0.670833. Its lower bound exceeds zero. Every other lower bound falls below −0.02, including Tantivy despite its latency saving. The report discloses that the alternatives cache candidates and vectors during build. This affects the interpretation of costs.

## Replay and checks

I ran the committed SQLite command with a temporary output path, checked the parsed JSON fields and removed the temporary file.

```sh
HF_HUB_OFFLINE=1 MNV_EMBEDDER=model2vec uv run python bench/run.py --area lexical-fusion --candidate fts5 --set tests/eval/bench --json > .verify-fts5-157.json
```

| Cost | Committed | Verification |
|---|---:|---:|
| Build (s) | 1.829813 | 1.697254 |
| Median query (ms) | 105.208770 | 93.267146 |
| p95 query (ms) | 191.812592 | 143.577785 |
| Peak memory (bytes) | 245743616 | 260816896 |
| Index (bytes) | 3473408 | 3473408 |
| Extra packages (bytes) | 0 | 0 |

The replay had faster queries and higher peak memory. The decision uses the committed measurements.

I also ran an inline Python fixture under `UV_OFFLINE=1 HF_HUB_OFFLINE=1 MNV_EMBEDDER=hash uv run --with bm25s==0.3.17 --with tantivy==0.27.0 python -c ...`. It built two short meetings with repeated ferry tokens, Café and Київ. The queries were `ferry`, `Київ`, `missing`, `!!!`, the empty string and `Café!`. The initial full-object equality check failed across two separate stores. Comparing IDs and scores directly confirmed reference parity across all six queries.

| Check | Result |
|---|---|
| `HF_HUB_OFFLINE=1 MNV_EMBEDDER=model2vec uv run python bench/lexical_search.py` | Passed, weight 0.0 |
| `uv run pytest -q` | 2673 passed, 5 deselected in 402.81 s |
| `uv run pytest -q bench/test_lexical_fusion.py bench/test_run.py bench/test_compare.py` | 25 passed |
| `uv run pytest -q bench/test_ci.py` | 1 passed |
| `uv run ruff check .` | All checks passed |
| `openspec validate --all --strict` | Exit 0 |
| `git diff --exit-code 64a2b930 HEAD -- src/mnv pyproject.toml uv.lock` | Empty diff from classification |
| `git diff --exit-code 8d75cfa7 HEAD -- src/mnv pyproject.toml uv.lock` | Empty diff from discussion |
| `git diff --check 64a2b930 HEAD -- bench docs/audit/lexical-fusion.md` | Exit 0 |

All pytest invocations used `UV_OFFLINE=1 HF_HUB_OFFLINE=1 MNV_EMBEDDER=hash`. The default selector excludes real-model tests. The focused runs cover all four bench test files.

## Test quality and manual checks

The phase tests contain active value assertions. The report test checks consistency, and the separate replay verifies retrieval directly. The empty returns in the adapters handle empty inputs. The shared no-op index hook uses the existing BM25 store. No unresolved debt markers or declared probe scripts surfaced. The audit has no interactive checks or deferred human items.


## Gaps summary

No gaps or human decisions remain for this phase.
