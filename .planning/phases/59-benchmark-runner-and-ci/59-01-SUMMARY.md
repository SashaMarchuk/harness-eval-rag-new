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

## Pending hosted evidence

BEN-006 remains pending publication. Use `gh run list` for the pull request branch, CI workflow and pull_request event. Inspect jobs and headSha with `gh run view` for the last three runs. Match each timeout to the workflow at that revision. Record each run link, job, start, finish, duration, timeout and remaining seconds. Flag missing runs and any margin below 180 seconds.
