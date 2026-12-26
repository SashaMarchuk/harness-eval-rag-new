---
phase: 59-benchmark-runner-and-ci
verified: 2026-12-26T10:55:28Z
status: gaps_found
score: 5/6 must-haves verified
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
covered_digest: "v4:sha256:562408acabd88f20b24da9a5b3053642a9179aa2fc4b79c6a59753ea4b285aa7"
behavior_unverified: 0
overrides_applied: 0
gaps:
  - truth: BEN-006
    status: failed
    reason: GitHub returned zero pull request runs for the ticket branch.
    artifacts:
      - path: .github/workflows/ci.yml
        issue: No hosted job timestamps for this branch.
    missing:
      - Three pull request run records with job timings and revision-specific timeouts.
---

# Phase 59 verification

Initial verification of ticket 153 against plan 59-01 and the [benchmark specification](../../../openspec/changes/audit-open-alternatives/specs/benchmark/spec.md). Both phase IDs appear in the roadmap, requirements index and plan. No override or later phase covers the missing evidence.

## Observed results

| Plan check | Status | Evidence |
| --- | --- | --- |
| BEN-003, parity | Verified | `bench/test_run.py::test_current_parity` invoked both CLIs on independent hash indexes. All four aggregate and per-question scores matched for 20 and 240 rows. |
| BEN-003, measurements | Verified | `test_measurements` returned 2 s build, 2000 ms median and 3800 ms p95 for three timed queries. A shared package file counted once at 3 bytes. |
| BEN-003, package diagnostic | Verified | `test_adapter` observed exit 2, empty stdout and exactly one stderr line. The dotted import case preserved the quoted set path and JSON flag. |
| BEN-003, D4 | Verified | `test_paired` matched an independent seeded NumPy draw across reversed question order. `test_repeatable` checked every cost field and byte equality across two CLI invocations. |
| BEN-002 | Verified | `test_shard_coverage` proved disjoint and exhaustive collection, including `test_ci_floors` and both regression cases. `test_floor_equality` passed at the boundary. Each 0.0201 drop triggered the expected assertion. |
| BEN-006 | Failed | Zero branch runs. No job duration or margin could be verified. |

### CLI evidence

Both commands used `MNV_EMBEDDER=hash HF_HUB_OFFLINE=1` and the prefix `uv run --offline --locked python bench/run.py --area embeddings --candidate current`.

| Arguments | recall@5 | recall@10 | mrr@10 | ndcg@10 |
| --- | ---: | ---: | ---: | ---: |
| `--json` | 1 | 1 | 0.95 | 0.9630929753571458 |
| `--set tests/eval/bench` | 0.4666666666666667 | 0.525 | 0.3915839947089947 | 0.37536096994189183 |

The second run printed cross-language, multi, paraphrase, speaker and time groups. It measured 0.575 s build, 14.458 ms median, 17.065 ms p95, 145473536 bytes peak RSS, 3420160 bytes on disk and zero extra bytes. The hash values matched the recorded baseline.

### Artifacts, wiring and data flow

GSD `verify.artifacts` passed all four files. `verify.key-links` found zero literal path matches. Source inspection and runtime tests confirmed all four connections.

- `bench/run.py` loads the selected module from its area. The current adapter calls `ingest` and `find` and maps hits to utterance spans.
- The runner imports `read_gold`, `score` and `aggregate` from `mnv.retrieval_eval`. It groups measured rows by tag and reads costs from the clock, filesystem, package metadata and process resource counters.
- `bench/compare.py` reads the runner's JSON, pairs by question ID and draws 10,000 samples with seed 0. A zero cost denominator prints `undefined`.
- The CI matrix passes selectors through `PYTEST_ADDOPTS` to pytest. The floor tests read the hash baseline and evaluate live scores. The workflow sets both offline model flags.

The source scan found no unresolved debt markers. The empty query response belongs to a test fixture. No shell probes or deferred human checks were declared.

### Commands

- `uv run --offline --locked pytest -q bench/test_run.py bench/test_compare.py bench/test_ci.py tests/test_benchmark.py` — 31 passed in 25.77 s.
- `uv run --offline --locked pytest -q` — 2673 passed, 5 model tests deselected in 307.57 s.
- `uv run --offline --locked ruff check .` — passed.
- `openspec validate --all --strict` — 23 passed.
- `git diff --exit-code 19a44f9 -- pyproject.toml uv.lock` — clean. The comparison against classification revision `5e6727c9` also showed no dependency changes (D3).

### Hosted evidence

`gh pr list --head harness/20261226-074915-bb6881/t153 --state all --json number` and `gh run list --workflow ci.yml --branch harness/20261226-074915-bb6881/t153 --event pull_request --limit 3 --json databaseId,headSha,status,conclusion` both returned `[]`. The current workflow sets 10 minutes for each of four jobs.

Historical context from the parent review of repository-wide workflow runs, job timestamps and workflow revisions follows. These runs belong to other branches.

| Run | Revision | Job | Duration | Timeout | Spare |
| --- | --- | --- | ---: | ---: | ---: |
| 51930931947 | 191b97be | check | 10:05 | 20:00 | 9:55 |
| 51926791066 | f4e86fc0 | check | 6:46 | 10:00 | 3:14 |
| 51920136366 | f03c4b89 | check | 9:55 | 10:00 | 0:05 |

BEN-006 remains open because the ticket has no hosted measurements.
