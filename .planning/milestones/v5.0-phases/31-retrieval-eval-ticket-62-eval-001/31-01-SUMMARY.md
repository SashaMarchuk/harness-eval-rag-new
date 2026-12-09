---
phase: 31-retrieval-eval-ticket-62-eval-001
plan: "01"
subsystem: retrieval
tags: [cli, evaluation, duckdb, hash, model2vec, pytest]
requires:
  - phase: "24"
    provides: DuckDB layer store with linked utterances and segments
  - phase: "25"
    provides: SEM-001 ordering and persisted backend selection
provides:
  - Installed retrieval evaluation CLI and canonical question file
  - Default hash and opt-in model2vec quality gates
  - Measured CLI output and reproduction commands for PR validation
affects: [mcp-retrieval, retrieval-eval]
commits: 4
plan_head_before: 07ba09ef6f955f18366ed0e2fddf2bf619ee80b3
plan_head_after: 217ef306e1f674a5e72ab8f66a18b51594887932
actuals:
  tokens: 4276
  tasks: 3
  commits: 4
tech-stack:
  added: []
  patterns: [independent SEM-001 rankings, read-only parent lookup]
key-files:
  created: [src/mnv/eval.py, tests/eval/retrieval.json, tests/test_eval.py]
  modified: [src/mnv/cli.py]
key-decisions:
  - Read the parent map once and close the connection before running the existing ranker.
  - Use the existing pinned cache for offline measurements and the model suite.
requirements-completed: [EVAL-001]
coverage:
  - id: D1
    description: Ordered retrieval fixture checked against the OpenSpec question list
    requirement: EVAL-001
    verification:
      - kind: unit
        ref: tests/test_eval.py::test_fixture_matches_canonical_questions
        status: pass
    human_judgment: false
  - id: D2
    description: Installed evaluation command and independent metrics
    requirement: EVAL-001
    verification:
      - kind: e2e
        ref: tests/test_eval.py::test_eval_console_with_file_override
        status: pass
      - kind: e2e
        ref: tests/test_eval.py::test_eval_console_defaults_and_store_override
        status: pass
      - kind: integration
        ref: tests/test_eval.py::test_layer_cutoffs_stored_parent_and_partial_store
        status: pass
    human_judgment: false
  - id: D3
    description: Hash and model2vec quality gates on fresh sample stores
    requirement: EVAL-001
    verification:
      - kind: integration
        ref: tests/test_eval.py::test_hash_thresholds
        status: pass
      - kind: integration
        ref: tests/test_eval.py::test_model2vec_thresholds
        status: pass
    human_judgment: false
duration: 5 min 29 sec
completed: 2026-12-09
status: complete
---

# Phase 31 Plan 01 — Retrieval Eval Summary

The installed `mnv eval` command evaluates the checked-in questions through the existing semantic ranker and reports utterance, segment, and meeting hits. The hash and pinned model2vec stores both passed their quality gates.

## Performance

- Duration 5 min 29 sec
- Started 2026-12-09T15:33:59Z
- Completed 2026-12-09T15:39:28Z
- Three tasks across four implementation and test files

## Accomplishments

- Transcribed the ordered question set into [tests/eval/retrieval.json](../../../tests/eval/retrieval.json). A test compares each row directly with the [EVAL-001 question list](../../../openspec/changes/add-mcp-retrieval/specs/retrieval-eval/spec.md#scenario-the-questions).
- Wired the installed CLI to the read-only parent lookup and SEM-001 rankings. Tests cover exact output, explicit and default paths, rank boundaries, repeated targets, partial stores, and input errors.
- Verified both backends on stores built from the sample transcripts. The ordinary test suite exercises hash with a conflicting environment selection. The marked suite exercises the cached pinned model.

## Task Commits

| Task | Commit | Change |
| --- | --- | --- |
| 31-01-01 | `a376167` | Failing console test and retrieval checks |
| 31-01-01 | `f1e504c` | Evaluation command, fixture, and semantic ranker integration |
| 31-01-02 | `f091d64` | Hash quality test in the default suite |
| 31-01-03 | `217ef30` | Opt-in model2vec quality test |

## Validation

Run the following from the repository root. The model runs used the cached `minishlab/potion-base-8M` snapshot at `bf8b056651a2c21b8d2565580b8569da283cab23`. On a machine with an empty cache, run the model ingest without `HF_HUB_OFFLINE` to populate the pinned snapshot first.

```sh
set -e
eval_stores=$(mktemp -d "$PWD/.retrieval-eval.XXXXXX")
trap 'rm -r -- "$eval_stores"' EXIT
uv run mnv ingest data --embedder hash --store "$eval_stores/hash"
uv run mnv eval --store "$eval_stores/hash"
HF_HUB_OFFLINE=1 uv run mnv ingest data --embedder model2vec --store "$eval_stores/model2vec"
HF_HUB_OFFLINE=1 uv run mnv eval --store "$eval_stores/model2vec"
```

Hash stdout from `mnv eval`

```text
utterance_hit@5: 0.80
segment_hit@3: 0.90
meeting_hit@1: 0.75
```

Model2vec stdout from `mnv eval`

```text
utterance_hit@5: 0.95
segment_hit@3: 1.00
meeting_hit@1: 0.80
```

Both ingests and both eval invocations exited 0. The model loader displayed cached snapshot progress on stderr.

| Check | Result | Exit |
| --- | --- | --- |
| `uv run pytest -q tests/test_eval.py` after task 1 and on the tracer rerun | 12 passed in each run | 0 |
| `uv run pytest -q tests/test_eval.py::test_hash_thresholds` | 1 passed | 0 |
| `uv run pytest -q tests/test_eval.py` after task 2 | 13 passed | 0 |
| `uv run pytest --collect-only -q -m model tests/test_eval.py::test_model2vec_thresholds` | 1 test collected | 0 |
| `HF_HUB_OFFLINE=1 uv run pytest -m model` | 3 passed, 558 deselected | 0 |
| `uv run pytest --collect-only -q tests/test_eval.py::test_model2vec_thresholds` | 1 deselected, as expected | 5 |
| `uv run pytest` after task 2 | 558 passed, 2 deselected | 0 |
| `uv run pytest` after task 3 | 558 passed, 3 deselected | 0 |
| `uv run ruff check .` after tasks 2 and 3 | All checks passed | 0 |
| `git diff --check` | Passed | 0 |

## TDD Evidence

- The test `test_eval_console_with_file_override` ingested the sample data, ran the installed CLI, and failed on the exact stdout assertion before the evaluator existed. Pytest exited 1. The SDK read its JUnit report, matched the target test, and returned `RED_EVIDENCE_OK`. The same test passed after the feature commit.
- Tasks 2 and 3 added test assertions against the implemented evaluator. The genuine backend results passed on their first runs. Separate in-memory checks confirmed that both utterance and segment assertions fail immediately below their respective thresholds.

## Deviations from Plan

None. Both CLI stores used a fresh temporary directory under the checkout, which the shell removed after validation.

## User Setup Required

The shipped hash path runs with the installed project dependencies. The marked suite and model measurements use the pinned model snapshot.

## Next Phase Readiness

The two stdout transcripts and reproduction commands are ready for the ticket's PR Validation section.

## Self-Check: PASSED

Confirmed all four files exist, the four task commits are ancestors of the execution head, and the measured commit count matches the plan ledger.
