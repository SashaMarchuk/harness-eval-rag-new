---
phase: 59-benchmark-runner-and-ci
verified: 2026-12-26T11:15:02Z
status: passed
score: 6/6 must-haves verified
covered_files:
  - .github/workflows/ci.yml
  - .planning/phases/59-benchmark-runner-and-ci/59-01-PLAN.md
  - .planning/phases/59-benchmark-runner-and-ci/59-01-SUMMARY.md
  - bench/candidates/embeddings/current.py
  - bench/compare.py
  - bench/run.py
  - bench/test_ci.py
  - bench/test_compare.py
  - bench/test_run.py
  - docs/audit/baseline.json
  - src/mnv/retrieval_eval.py
  - tests/test_benchmark.py
covered_digest: "v4:sha256:cdf07138fba0d555b45b443794fd5eaa3653789c88d89e0fe30fff958131a9c1"
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: gaps_found
  previous_score: 5/6
  gaps_closed: [BEN-006]
  gaps_remaining: []
  regressions: []
---

# Phase 59 verification

Re-verification of ticket 153 against plan 59-01 and the [benchmark specification](../../../openspec/changes/audit-open-alternatives/specs/benchmark/spec.md). Both phase IDs appear in the roadmap, requirements index and plan. No overrides applied.

## Observed results

| Plan check | Status | Evidence |
| --- | --- | --- |
| BEN-003, parity | Verified | `bench/test_run.py::test_current_parity` invoked both CLIs on independent hash indexes. All four aggregate and per-question scores matched for 20 and 240 rows. |
| BEN-003, measurements | Verified | `test_measurements` returned 2 s build, 2000 ms median and 3800 ms p95 for three timed queries. A shared package file counted once at 3 bytes. |
| BEN-003, package diagnostic | Verified | `test_adapter` observed exit 2, empty stdout and exactly one stderr line. The dotted import case preserved the quoted set path and JSON flag. |
| BEN-003, D4 | Verified | `test_paired` matched an independent seeded NumPy draw across reversed question order. `test_repeatable` checked every cost field and byte equality across two CLI invocations. |
| BEN-002 | Verified | `test_shard_coverage` proved disjoint and exhaustive collection, including `test_ci_floors` and both regression cases. `test_floor_equality` passed at the boundary. Each 0.0201 drop triggered the expected assertion. |
| BEN-006 | Verified | All 12 CI jobs passed on pull request 183. See the timestamps and margins below. |

### CLI evidence

Both commands used `MNV_EMBEDDER=hash HF_HUB_OFFLINE=1` and the prefix `uv run --offline --locked python bench/run.py --area embeddings --candidate current`.

| Arguments | recall@5 | recall@10 | mrr@10 | ndcg@10 |
| --- | ---: | ---: | ---: | ---: |
| `--json` | 1 | 1 | 0.95 | 0.9630929753571458 |
| `--set tests/eval/bench` | 0.4666666666666667 | 0.525 | 0.3915839947089947 | 0.37536096994189183 |

The second run printed cross-language, multi, paraphrase, speaker and time groups. It measured 0.676 s build, 15.385 ms median, 19.043 ms p95, 140214272 bytes peak RSS, 3420160 bytes on disk and zero extra bytes. The hash values matched the recorded baseline.

### Artifacts, wiring and data flow

GSD `verify.artifacts` passed all four files. `verify.key-links` found zero literal path matches. Source inspection and runtime tests confirmed all four connections.

- `bench/run.py` loads the selected module from its area. The current adapter calls `ingest` and `find` and maps hits to utterance spans.
- The runner imports `read_gold`, `score` and `aggregate` from `mnv.retrieval_eval`. It groups measured rows by tag and reads costs from the clock, filesystem, package metadata and process resource counters.
- `bench/compare.py` reads the runner's JSON, pairs by question ID and draws 10,000 samples with seed 0. A zero cost denominator prints `undefined`.
- The CI matrix passes selectors through `PYTEST_ADDOPTS` to pytest. The floor tests read the hash baseline and evaluate live scores. The workflow sets both offline model flags.

The source scan found no unresolved debt markers. The empty query response belongs to a test fixture. No shell probes or deferred human checks were declared.

### Commands

- `HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 uv run --offline --locked pytest -q bench/test_run.py bench/test_compare.py bench/test_ci.py tests/test_benchmark.py` — 31 passed in 25.71 s.
- `HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 uv run --offline --locked pytest -q` — 2673 passed, 5 model tests deselected in 301.02 s.
- `uv run --offline --locked ruff check .` — passed.
- `openspec validate --all --strict` — 23 passed.
- `git diff --exit-code 19a44f9 HEAD -- pyproject.toml uv.lock` — clean. The comparison against classification revision `5e6727c9` also showed no dependency changes (D3).

### Hosted evidence

`gh pr view 183 --json commits` confirmed all three revisions. `gh run list --branch harness/20261226-074915-bb6881/t153 --event pull_request --limit 12 --json databaseId,workflowName,headSha,conclusion` returned the following runs. For each run, `gh run view ID --json jobs,conclusion,headSha` supplied the timestamps. Duration equals completion minus start. Spare time equals timeout minus duration.

The workflow files at each revision set 20 minutes for CI and 5 minutes for PR media. A Git diff from the first revision to the third showed identical workflows and benchmark code. Job labels below follow the matrix selector order. All jobs succeeded.

| Revision | Run | Job | Duration | Timeout | Spare |
| --- | --- | --- | ---: | ---: | ---: |
| 47f0cda | 51937815335 | CLI and MCP | 4:17 | 20:00 | 15:43 |
| 47f0cda | 51937815335 | HTTP, web and eval | 1:05 | 20:00 | 18:55 |
| 47f0cda | 51937815335 | Build, enrich, store, retrieval and find | 2:53 | 20:00 | 17:07 |
| 47f0cda | 51937815335 | Remaining tests | 2:44 | 20:00 | 17:16 |
| 47f0cda | 51937815337 | Media | 0:05 | 5:00 | 4:55 |
| 0f2eb33 | 51938494972 | CLI and MCP | 3:24 | 20:00 | 16:36 |
| 0f2eb33 | 51938494972 | HTTP, web and eval | 0:53 | 20:00 | 19:07 |
| 0f2eb33 | 51938494972 | Build, enrich, store, retrieval and find | 3:01 | 20:00 | 16:59 |
| 0f2eb33 | 51938494972 | Remaining tests | 3:18 | 20:00 | 16:42 |
| 0f2eb33 | 51938495108 | Media | 0:06 | 5:00 | 4:54 |
| 8550645 | 51939099781 | CLI and MCP | 4:26 | 20:00 | 15:34 |
| 8550645 | 51939099781 | HTTP, web and eval | 0:54 | 20:00 | 19:06 |
| 8550645 | 51939099781 | Build, enrich, store, retrieval and find | 2:51 | 20:00 | 17:09 |
| 8550645 | 51939099781 | Remaining tests | 3:18 | 20:00 | 16:42 |
| 8550645 | 51939099751 | Media | 0:04 | 5:00 | 4:56 |

### Advisory

None. The focused tests use temporary inputs and independently check the paired calculation. No linked test was disabled. No human review remains.
