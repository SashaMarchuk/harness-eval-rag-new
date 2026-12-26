---
phase: 59-benchmark-runner-and-ci
plan: "01"
requirements-completed: [BEN-003]
completed: 2026-12-26
---

# Phase 59 benchmark runner and CI

The hash runner matched the independent CLI on both datasets, including every question and all four aggregate values. The comparison tests verified seeded intervals, reversed inputs, exclusions, zero costs and byte-identical output. The runner tests covered package diagnostics, tags, timing and file sizes.

## Local checks

- `uv run pytest` passed 2,673 tests with 5 model tests deselected in 330.60 seconds.

- `uv run pytest bench/test_run.py bench/test_compare.py bench/test_ci.py -x` passed 11 tests.
- `uv run pytest tests/test_ci_workflow.py bench/test_ci.py -x` passed 8 tests.
- `uv run pytest tests/test_benchmark.py -x` passed 20 tests, including BEN-002.
- `uv run ruff check .` passed.
- `openspec validate --all --strict` passed all 23 checks.
- `git diff --exit-code 19a44f9 -- pyproject.toml uv.lock` passed.

The workflow selectors covered all 2,684 offline tests once. Local pytest durations exclude hosted setup.

| Matrix order | Passed | Seconds |
| --- | ---: | ---: |
| 1 | 649 | 161.26 |
| 2 | 227 | 27.22 |
| 3 | 315 | 100.69 |
| 4 | 1493 | 120.42 |

## Hosted evidence

Pull request 183 [first CI run](https://github.com/SashaMarchuk/harness-eval-rag-new/actions/runs/51937815335) at revision `47f0cda`. All four jobs passed on 2026-12-26 with a 20-minute timeout per job.

| Matrix selector | Start (UTC) | Finish (UTC) | Duration | Timeout | Spare |
| --- | --- | --- | ---: | ---: | ---: |
| CLI and MCP | 10:57:34 | 11:01:51 | 4:17 | 20:00 | 15:43 |
| HTTP, web and eval | 10:57:34 | 10:58:39 | 1:05 | 20:00 | 18:55 |
| Build, enrich, store, retrieval and find | 10:57:34 | 11:00:27 | 2:53 | 20:00 | 17:07 |
| Remaining tests | 10:57:34 | 11:00:18 | 2:44 | 20:00 | 17:16 |

The [second CI run](https://github.com/SashaMarchuk/harness-eval-rag-new/actions/runs/51938494972) at revision `0f2eb33` passed all four jobs on 2026-12-26. The third run remains pending for BEN-006.

| Matrix selector | Start (UTC) | Finish (UTC) | Duration | Timeout | Spare |
| --- | --- | --- | ---: | ---: | ---: |
| CLI and MCP | 11:03:43 | 11:07:07 | 3:24 | 20:00 | 16:36 |
| HTTP, web and eval | 11:03:44 | 11:04:37 | 0:53 | 20:00 | 19:07 |
| Build, enrich, store, retrieval and find | 11:03:45 | 11:06:46 | 3:01 | 20:00 | 16:59 |
| Remaining tests | 11:03:44 | 11:07:02 | 3:18 | 20:00 | 16:42 |
