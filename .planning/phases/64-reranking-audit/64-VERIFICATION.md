---
phase: 64-reranking-audit
verified: 2026-12-26T13:26:04Z
status: gaps_found
score: 7/8 must-haves verified
covered_files: [".planning/phases/64-reranking-audit/64-01-PLAN.md",".planning/phases/64-reranking-audit/64-01-SUMMARY.md",".planning/phases/64-reranking-audit/64-02-PLAN.md",".planning/phases/64-reranking-audit/64-02-SUMMARY.md","bench/candidates/reranking/common.py","bench/candidates/reranking/current.py","bench/candidates/reranking/l2.py","bench/candidates/reranking/l4.py","bench/candidates/reranking/l6.py","bench/candidates/reranking/minilm.py","bench/candidates/reranking/off.py","bench/candidates/reranking/proxy.py","bench/compare.py","bench/results/reranking/current.json","bench/results/reranking/l2.json","bench/results/reranking/l4.json","bench/results/reranking/l6.json","bench/results/reranking/off.json","bench/run.py","bench/test_reranking.py","docs/audit/reranking.md","src/mnv/answer.py","tests/eval/bench/retrieval-gold.jsonl"]
covered_digest: "v4:sha256:2f698158398fe10855affe78ecafb4e2851421008dc7071359ce352a0fd2c030"
behavior_unverified: 0
overrides_applied: 0
gaps:
  - truth: "Plan 02, task 3 (D-04 alternative replay)"
    status: failed
    reason: "The MiniLM L2 replay exited before indexing. The prepared cache was unavailable."
    artifacts:
      - path: "docs/audit/reranking.md"
        issue: "The recorded L2 replay lacks an independent match in this environment."
    missing:
      - "A fresh alternative run using the prepared offline cache and a match against its saved quality fields."
---

# Phase 64 reranking audit verification

Initial verification of ticket 158 (reranking audit). Both plans map to BEN-004 (area audits), group 7. The roadmap lists no separate success criteria. No overrides, deferred gaps or human checks apply.

## Observable truths

| Plan | Check | Verdict | Evidence |
| --- | --- | --- | --- |
| 01 | Shared retrieval and stable ordering | Verified | `common.py:10-16` passes the top 20 full hits to each ranker before mapping spans. `minilm.py:38-45` and `answer.py:39-41` use stable descending sorts. `test_cross_encoder_order` checks tied results for all depths. |
| 01 | Classify command | Verified | `current.py:33-48` sets the command and calls the production ranker. `test_cli_baselines` counts 20 distinct passages for classify and zero for off. The fake command test verifies ordering and the answer gate. |
| 01 | Local adapters | Verified | The runner loads local modules by name and checks package declarations at `bench/run.py:27-56`. The three MiniLM modules declare torch and transformers. Tests cover all three with local doubles and check missing packages and snapshots. |
| 02 | Saved runs and provenance | Verified | `git ls-files bench/results/reranking` lists five JSON records. The audit at lines 18–35 lists machine, date, versions, sources and licenses. Revisions match the adapter constants. The audit explains missing BGE and FlashRank weights, child memory and the proxy limits. |
| 02 | Comparison inputs and recommendation | Verified | All four comparisons use current first. Each output matched twice and appears verbatim at audit lines 99–177. |
| 02 | Alternative replay | Failed | The L2 command failed on the missing snapshot. Baseline results below provide separate evidence. |
| 02 | Quality and costs | Verified | All 1,200 rows match the 240 unique gold IDs per arm. All exclusions are zero. Recomputed four means per group matched every overall and tag value. All 30 quality rows and five cost rows match the audit, including both latency deltas from off. |
| 02 | Decision thresholds | Verified | Independent bootstrap calculations agree with the printed recall bounds. Only L6 qualifies. |

## Artifacts and data flow

GSD `verify.artifacts` passed both artifacts in each plan. The current adapter and its tests exercise the command path. The runner times each query, scores the returned spans, aggregates by tag and records costs at `bench/run.py:65-92`. The report uses the resulting JSON and the output of `bench/compare.py`.

GSD `verify.key-links` passed the audit-to-reference link. Its path search missed the Python import in `current.py:41`. Running `uv run --offline python -c "import mnv.answer;print(mnv.answer.__file__,mnv.answer._rank.__name__)"` resolved `src/mnv/answer.py` and `_rank`. The command test and baseline CLI exercise the callable.

`git diff 065caba..HEAD --stat -- src/mnv pyproject.toml uv.lock .github` returned no changes since the phase plan commit. The CI workflow sets offline mode. The test fixture selects hash retrieval and mocks model loaders. The adapters require local weights. The scope and offline restrictions in design D3 and D5 hold. The scan found no debt markers or stubs. Empty lists handle empty hits. No phase probes were declared.

## Paired comparisons

I ran each documented command twice with `uv run --offline python bench/compare.py bench/results/reranking/current.json bench/results/reranking/NAME.json`, using off, l2, l4 and l6 as NAME. I also calculated the lower percentile from paired differences in sorted question order using NumPy's seed 0, 10,000 draws of 240 rows and the 2.5th percentile. The code in `bench/compare.py:30-67` computes both interval limits and relative costs. The zero reference package size leaves its percentage undefined.

| Arm | Recall@5 lower bound | Query p95 reduction | Decision |
| --- | ---: | ---: | --- |
| Off | -0.150000 | 82.99% | Fails cost route |
| L2 | -0.116667 | 78.70% | Fails cost route |
| L4 | -0.020833 | 76.24% | Fails cost route |
| L6 | +0.012500 | 70.16% | Passes quality route |

The L4 bound falls below -0.02 despite its latency reduction. L6 clears zero. The audit selects the sole eligible option for follow-up.

## Replay

I used the environment in `docs/audit/reranking.md:86-96` with temporary output in the worktree. The prepared cache variable was unset. No MiniLM snapshot appeared in the worktree, default cache or temporary cache search. I used an empty worktree-local cache for the L2 attempt and the default cached Potion revision for the two baselines.

```sh
uv run --offline --with torch==2.9.1 --with transformers==4.57.3 python bench/run.py --area reranking --candidate l2 --set tests/eval/bench --json
uv run --offline python bench/run.py --area reranking --candidate off --set tests/eval/bench --json
uv run --offline python bench/run.py --area reranking --candidate current --set tests/eval/bench --json
```

L2 exited 1 with zero output bytes. The missing snapshot error at `minilm.py:15` was `FileNotFoundError: Missing L2 1b5cd67b15209f24824c50370e0397743aa9b787 config.json`. Both pinned Python packages loaded offline. The documented L2 replay at audit lines 179–187 remains a prior run.

Both baseline candidates exited 0. After sorting by question ID, all 240 rows matched exactly for each. The count, exclusions, overall metrics, per-tag metrics, index bytes and extra bytes also matched. The fresh timings and peak memory vary with scheduling, caches and page residency.

| Candidate | Build (s) | p50 (ms) | p95 (ms) | Peak memory (bytes) | Index (bytes) | Extra (bytes) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| off | 1.337 | 96.650 | 147.219 | 284639232 | 3420160 | 0 |
| current | 1.373 | 637.659 | 809.571 | 292864000 | 3420160 | 0 |

The ticket's one-candidate replay check passed for both baseline candidates. Plan 02 task 3 specifically calls for an alternative, which remains unverified.

## Automated checks

- `uv run --offline pytest -q` — 2,673 passed, 5 deselected by the default model filter in 370.69 seconds.
- `uv run --offline pytest bench -q` — 27 passed.
- `uv run --offline pytest -q bench/test_reranking.py::test_command_order_and_gate` — 1 passed.
- `uv run --offline ruff check .` — all checks passed.
- `openspec validate --all --strict` — 23 passed, zero failures.
- `git diff --check 065caba..HEAD` — clean.

The independent alternative replay remains the phase gap. No later phase covers it.
