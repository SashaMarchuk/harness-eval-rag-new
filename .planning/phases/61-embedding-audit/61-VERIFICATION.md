---
phase: 61-embedding-audit
verified: 2026-12-26T15:37:44Z
status: passed
score: 6/6 must-haves verified
covered_files: [".planning/phases/61-embedding-audit/61-01-PLAN.md",".planning/phases/61-embedding-audit/61-01-SUMMARY.md","bench/candidates/embeddings/current.py","bench/candidates/embeddings/potion_base_32m.py","bench/candidates/embeddings/potion_multilingual_128m.py","bench/candidates/embeddings/potion_retrieval_32m.py","bench/candidates/embeddings/static.py","bench/compare.py","bench/results/embeddings/current.json","bench/results/embeddings/potion_base_32m.json","bench/results/embeddings/potion_multilingual_128m.json","bench/results/embeddings/potion_retrieval_32m.json","bench/run.py","docs/audit/embeddings.md","src/mnv/embeddings.py","tests/eval/bench/README.md","tests/eval/bench/retrieval-gold.jsonl","tests/test_embedding_audit.py"]
covered_digest: "v4:sha256:517b768ea6803d3a13221d176baf75fe8033b10b59f1095d4c1a1dcf167393ae"
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: passed
  previous_score: 6/6
  gaps_closed: []
  gaps_remaining: []
  regressions: []
---

> **Timing correction, 2026-12-27.** This record describes the earlier run. The [corrected audit](../../../docs/audit/embeddings.md) supersedes its cost figures and recommendation. After aligning dependency imports, the 32M base build took 14.05% longer than the reference. Keep potion-base-8M. All quality scores and size measurements matched.

# Phase 61 embedding audit verification

## Re-verification

Ticket 155 (embedding audit) has one qualifying alternative. The measured build time supports the recommendation to replace potion-base-8M with potion-base-32M in a later milestone.

### Observable truths

| Check | Verdict | Evidence |
| --- | --- | --- |
| Provenance | Verified | The four model IDs and full revisions in audit lines 17–20 match the baseline constants in `src/mnv/embeddings.py` and the three adapter classes. I checked each publisher revision through `https://huggingface.co/api/models/minishlab/{model}/revision/{revision}`. All four responses matched the full revision and reported `cardData.license=mit`. |
| Retrieval | Verified | I joined each result to the gold file by question ID. The 40 group counts and means for all four metrics matched lines 28–67 to six decimal places. |
| Cost and context | Verified | All 24 cost entries matched the saved measurements at displayed precision. Lines 9–13 and 69–89 record the CPU, date, versions and commands. The zero baseline for extra bytes explains the undefined percentage. |
| Comparisons | Verified | I ran each command at lines 98, 114 and 130 twice. All six outputs matched the report exactly. |
| Decision | Verified | The full-precision results below identify the same sole qualifier as audit lines 3–7. |
| Replay | Verified | The current candidate reproduced all 240 rows, aggregates, exclusions and sizes. Fresh timings and memory use appear below. |

### Artifacts, links and data flow

The benchmark set (BEN-001) contains 240 English queries. The Overall row gives the English query aggregate. The cross-language tag covers 54 English queries against non-English meetings. The evidence language groups contain 186 English rows and 18 each for German, Spanish and French. Each question's relevant ranges identify one meeting language.

The benchmark runner (BEN-003) resolves the adapter from the area and candidate in `bench/run.py`. It builds the index and queries each gold row. The three alternative classes inherit `StaticAdapter` in `static.py`. This class substitutes a cached encoder during build and query and delegates to `current.py`. The audit links all four tracked results and passes the baseline to each comparison. The runner reads `retrieval-gold.jsonl` from the documented set. I used the meeting IDs in this file and the language map in its README to reproduce the language groups.

The GSD artifact check passed seven of seven. Its literal link scan recognized the baseline JSON. The dynamic adapter path, inherited methods and set-relative gold path account for the other three links. The encoder tests and the data join exercised these links.

The area audit (BEN-004, embeddings only) covers the sole phase requirement. The roadmap lists one plan and no additional success criteria. The diff from the planning commit shows no production or dependency changes. Each adapter declares an empty package map. The audit pins the three alternatives to the locked model2vec version through `uv run --with`. Tests substitute a fake model and check local-only loading. I found no unresolved debt markers, declared probes or deferred human checks.

### Decision under D4 (model selection)

I used `bench.compare.bootstrap` on paired differences sorted by question ID. The implementation draws 10,000 samples with seed 0 and takes the 2.5th and 97.5th percentiles.

| Candidate | Recall@5 gain lower bound | Build time reduction | Outcome |
| --- | ---: | ---: | --- |
| potion-retrieval-32M | −0.0291666667 | 65.67% | Outside the quality margin |
| potion-base-32M | −0.0125 | 40.55% | Qualifies on build time |
| potion-multilingual-128M | −0.0541666667 | −13.77% | Outside the quality margin |

The winner's query p95 increased 919.87% and peak memory increased 114.47%. The audit reports both costs.

### Offline replay

I ran the four commands from the audit with the default local cache. I captured stdout in memory to preserve the tracked files.

```sh
env UV_OFFLINE=1 HF_HUB_OFFLINE=1 MNV_EMBEDDER=model2vec OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 RAYON_NUM_THREADS=1 uv run python bench/run.py --area embeddings --candidate current --set tests/eval/bench --json
```

The current candidate exited zero. The fields `rows`, `metrics`, `tags`, `excluded` and `n` matched `current.json` exactly. The same question scores reproduce every language group.

| Cost | Committed | Replay | Difference |
| --- | ---: | ---: | ---: |
| Build (s) | 7.983 | 0.965 | −7.018 |
| Median query (ms) | 103.199 | 96.766 | −6.433 |
| Query p95 (ms) | 176.297 | 127.869 | −48.428 |
| Peak memory (bytes) | 277594112 | 288178176 | +10584064 |
| Index (bytes) | 3420160 | 3420160 | 0 |
| Extra packages (bytes) | 0 | 0 | 0 |

### Automated checks

- `UV_OFFLINE=1 HF_HUB_OFFLINE=1 uv run pytest -q` passed 2,681 tests in 345.98 seconds. The default marker excluded five real-model tests.
- `UV_OFFLINE=1 HF_HUB_OFFLINE=1 uv run pytest -q tests/test_embedding_audit.py::test_candidate_reproduction_commands` passed.
- `UV_OFFLINE=1 HF_HUB_OFFLINE=1 uv run pytest -q 'tests/test_embedding_audit.py::test_local_encoder[potion_retrieval_32m-32]'` passed. The three encoder cases also passed together.
- `uv run --offline ruff check .` passed.
- `openspec validate --all --strict` passed all 23 checks.

### Notes

The local cache contained only potion-base-8M. Each alternative command reached the encoder and exited with `LocalEntryNotFoundError` before indexing. The audit records two earlier potion-retrieval-32M replays. This verification reproduced the current candidate defined in BEN-003.

No human checks remain. No new advisory findings.

_Verifier: gsd-verifier_
