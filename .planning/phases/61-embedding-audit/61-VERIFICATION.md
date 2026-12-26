---
phase: 61-embedding-audit
verified: 2026-12-26T13:52:42Z
status: passed
score: 6/6 must-haves verified
covered_files: [".planning/phases/61-embedding-audit/61-01-PLAN.md",".planning/phases/61-embedding-audit/61-01-SUMMARY.md","bench/candidates/embeddings/current.py","bench/candidates/embeddings/potion_base_32m.py","bench/candidates/embeddings/potion_multilingual_128m.py","bench/candidates/embeddings/potion_retrieval_32m.py","bench/candidates/embeddings/static.py","bench/compare.py","bench/results/embeddings/current.json","bench/results/embeddings/potion_base_32m.json","bench/results/embeddings/potion_multilingual_128m.json","bench/results/embeddings/potion_retrieval_32m.json","bench/run.py","docs/audit/embeddings.md","tests/eval/bench/README.md","tests/eval/bench/retrieval-gold.jsonl","tests/test_embedding_audit.py"]
covered_digest: "v4:sha256:409906253461de9f447b8ef561568fda208bc889eb73c23613463311eb7c39b4"
behavior_unverified: 0
overrides_applied: 0
---

# Phase 61 embedding audit verification

Initial verification for ticket 155 (embedding audit). The only qualifying model was potion-base-32M. The data supports the recommendation in the audit.

## Observable truths

| Check | Verdict | Evidence |
| --- | --- | --- |
| Model provenance | Verified | The four sources, revisions, MIT licenses and result links in `docs/audit/embeddings.md` lines 9–20 agree with the baseline pin in `src/mnv/embeddings.py` and the three adapter pins. The publisher lists MIT for all four. |
| Retrieval quality | Verified | I joined the gold questions to each JSON file by question ID and grouped the scores by tag and meeting language. All 40 rows matched the audit to six decimal places, including counts and all four metrics. |
| Costs and run details | Verified | All 24 cost entries matched the four JSON files at displayed precision. Lines 9–13 and 69–89 record the Mac16,8 CPU, date, package versions and commands. Every run used zero extra bytes. The comparison explains the undefined percentage for that zero baseline. |
| Paired comparisons | Verified | I ran each command at lines 98, 114 and 130 twice. All six outputs matched the corresponding text exactly. `bench/compare.py` lines 28–56 use matched question IDs, seed 0, 10,000 draws and the 2.5th and 97.5th percentiles. |
| Decision | Verified | The full-precision calculation below reproduces the single winner and the tradeoff in lines 3–7. |
| Replay | Verified | The current candidate reproduced all 240 rows, all aggregates and exclusions. The replay used the cached model2vec snapshot. |

## Evidence and wiring

The benchmark set (BEN-001) contains 240 English queries. The audit's Overall row is the English query aggregate. Its cross-language tag covers 54 English queries against non-English meetings. The other 186 queries target English meetings. The evidence groups split the 54 into 18 each for German, Spanish and French. Each question's relevant ranges identify one language.

The benchmark runner (BEN-003) loads the selected file dynamically in `bench/run.py` lines 27–56. Each alternative inherits `StaticAdapter`, which delegates build and query to `current.Adapter` with scoped encoder patches. The tests exercise all three adapters and check restoration after cache misses. The runner reads `retrieval-gold.jsonl` and scores the returned spans. The audit's commands point to the four tracked result files, which the comparison tool reads directly.

The GSD artifact check passed seven of seven. Its literal link scan found the baseline JSON reference. I verified the other three links through dynamic loading, inheritance and the gold join above. The area audit (BEN-004, embeddings only) covers the sole phase requirement. The roadmap lists one plan and no additional success criteria.

The diff from the planning commit touches no production or dependency files. Each adapter declares an empty package map. The encoder uses local-only snapshots. Tests substitute a fake model. I found no unresolved debt markers or declared shell probes.

## Decision under D4 (model selection)

| Candidate | Recall@5 gain lower bound | Build time reduction | Outcome |
| --- | ---: | ---: | --- |
| potion-retrieval-32M | −0.0291666667 | 65.67% | Outside the quality margin |
| potion-base-32M | −0.0125 | 40.55% | Qualifies on build time |
| potion-multilingual-128M | −0.0541666667 | −13.77% | Outside the quality margin |

The winner's query p95 increased 919.87% and peak memory increased 114.47%. The audit reports both costs.

## Offline replay

I used the audit's thread settings and the default local cache. I captured stdout in memory to preserve the committed JSON.

```sh
env UV_OFFLINE=1 HF_HUB_OFFLINE=1 MNV_EMBEDDER=model2vec OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 RAYON_NUM_THREADS=1 uv run python bench/run.py --area embeddings --candidate current --set tests/eval/bench --json
```

The command exited zero. The fields `rows`, `metrics`, `tags`, `excluded` and `n` matched `current.json` exactly. The identical question scores also reproduce every language group.

| Cost | Committed | Replay | Difference |
| --- | ---: | ---: | ---: |
| Build (s) | 7.983 | 1.022 | −6.961 |
| Median query (ms) | 103.199 | 103.658 | +0.459 |
| Query p95 (ms) | 176.297 | 172.287 | −4.010 |
| Peak memory (bytes) | 277594112 | 288063488 | +10469376 |
| Index (bytes) | 3420160 | 3420160 | 0 |
| Extra packages (bytes) | 0 | 0 | 0 |

## Automated checks

- `UV_OFFLINE=1 HF_HUB_OFFLINE=1 uv run pytest -q` — 2,680 passed, five model tests deselected by the repository default.
- `UV_OFFLINE=1 HF_HUB_OFFLINE=1 MNV_EMBEDDER=hash uv run pytest bench/test_run.py bench/test_compare.py -q` — 10 passed.
- `uv run --offline ruff check .` — all checks passed.
- `openspec validate --all --strict` — 23 passed, zero failures.

## Notes

The local cache contained only potion-base-8M. Attempts to replay each alternative returned `LocalEntryNotFoundError` before indexing. The audit includes its own retrieval model replay. This verification used the current candidate defined in BEN-003.

The pinned publisher cards for the baseline and multilingual model list MIT. The web reader returned errors for both pinned 32M pages. The verification worker checked those revisions through `https://huggingface.co/api/models/minishlab/{model}/revision/{revision}`. Both responses matched the full revision and reported `cardData.license=mit`.

No human checks remain.
