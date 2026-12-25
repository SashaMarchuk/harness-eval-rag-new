---
phase: 55-retrieval-evals-and-comparison
verified: 2026-12-25T20:24:01Z
status: passed
score: 3/3 must-haves verified
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: passed
  previous_score: 3/3
  gaps_closed: []
  gaps_remaining: []
  regressions: []
"covered_files": [
    ".github/workflows/ci.yml",
    ".planning/phases/55-retrieval-evals-and-comparison/55-01-PLAN.md",
    ".planning/phases/55-retrieval-evals-and-comparison/55-01-SUMMARY.md",
    ".planning/phases/55-retrieval-evals-and-comparison/55-02-PLAN.md",
    ".planning/phases/55-retrieval-evals-and-comparison/55-02-SUMMARY.md",
    ".planning/phases/55-retrieval-evals-and-comparison/55-03-PLAN.md",
    ".planning/phases/55-retrieval-evals-and-comparison/55-03-SUMMARY.md",
    ".planning/phases/55-retrieval-evals-and-comparison/55-VALIDATION.md",
    "README.md",
    "openspec/changes/add-answers-and-evals/specs/eval/spec.md",
    "openspec/changes/add-answers-and-evals/tasks.md",
    "openspec/specs/retrieval-eval/spec.md",
    "pyproject.toml",
    "src/mnv/cli.py",
    "src/mnv/config.py",
    "src/mnv/find.py",
    "src/mnv/openai_embeddings.py",
    "src/mnv/retrieval_eval.py",
    "tests/eval/retrieval-gold.jsonl",
    "tests/eval/retrieval.json",
    "tests/test_ci_workflow.py",
    "tests/test_eval.py",
    "tests/test_retrieval_compare.py",
    "tests/test_retrieval_eval.py",
    "tests/test_retrieval_gate.py"
  ]
"covered_digest": "v4:sha256:ea6d2753f81165f7f5ea0cbc5a9f57b364c773c733d771cc8be3536264386242"
---

# Phase 55 retrieval evaluation and comparison

Reverified group 2 in `openspec/changes/add-answers-and-evals/tasks.md` after the fixes in `1c6a902` and `bd0f91b`. The active eval delta and `openspec/specs/retrieval-eval/spec.md` supplied the scenarios. The roadmap assigns judged stages and replay to phase 56.

## Observable results

| Plan | Status | Evidence |
| --- | --- | --- |
| 55-01 | VERIFIED | `test_rechunk_and_types` rebuilt at 100 tokens and checked identical gold bytes, custom cutoffs and explicit types. |
| 55-02 | VERIFIED | `test_compare_missing_store` exercised both sides across four cases. The build and embedding traps stayed idle. Each run returned 1 with one stderr line naming the YAML file, empty stdout and an unchanged file inventory. |
| 55-03 | VERIFIED | `test_live_baseline` passed on fresh data. `test_gate_accepts_equality` passed. `test_gate_rejects_independent_regressions` caught each assertion at 0.8999 and 0.8499 with the other metric at 1.0. |

## Requirements coverage

| Source | Plan | Status | Observed evidence |
| --- | --- | --- | --- |
| EVAL-001 legacy evaluation | 55-01, 55-03 | VERIFIED | `tests/test_eval.py` checked the canonical questions and default and overridden console output. `test_gold_parity` joined all 20 legacy utterance IDs to stored positions and compared every query, meeting, endpoint and row ID. |
| EVAL-002 stage command | 55-01 | VERIFIED | `mnv eval --help` printed all ten listed switches. `test_invalid_third_line` checked one diagnostic and status 1 for malformed JSON, UTF-8 and fields. `test_config_options_and_formats` parsed the six-key envelope with a Unicode ID and checked text, limit and both config placements. |
| EVAL-002 configuration and dry run | 55-01 | VERIFIED | `config_hash` in `src/mnv/retrieval_eval.py:114` removes credential metadata and environment references before sorted compact JSON and SHA-256. `test_config_hash` checked 32 bytes, stable ordering and credential changes, and sensitivity to settings. `test_dry_run`, `test_dry_run_uses_stored_backend`, `test_collection` and `test_compare_dry_run` checked call counts, selection and call traps. |
| EVAL-003 scoring | 55-01 | VERIFIED | `score` at line 64 credits range indices on inclusive same-meeting matches, defaults grade to 1 and takes the largest new grade. `test_graded_overlap` and `test_reciprocal_cutoff` checked reuse, ideal order and the rank-ten boundary. `test_rank_two` yielded 0.50, 0.00 and 0.63 for MRR at 10, recall at 1 and discounted gain at 5. |
| EVAL-003 aggregation | 55-01 | VERIFIED | `test_metric_exclusions` and `test_exclusions_in_report` checked undefined and mixed rows. The mixed mean was 0.5 with one exclusion. `test_config_options_and_formats` checked the default five metrics. |
| EVAL-007 comparison | 55-02 | VERIFIED | `test_compare_matches_separate_runs` built hash and scripted model2vec stores. Both reports matched standalone runs. Text and JSON showed every B minus A delta, including +1.00 for recall at 1. `test_compare_redacts_both_configs` checked both error paths. |
| EVAL-007 retrieval gate | 55-03 | VERIFIED | The default CI pytest step ran all five cases in `tests/test_retrieval_gate.py`. `test_pytest_step_runs_pytest` and `test_failures_are_not_swallowed` checked the workflow. |

### Regression evidence

- `test_eval_usage_error_hides_configured_credentials` checked three argument errors. `test_compare_redacts_early_file_errors` checked four failures before store access. `_compare_configs` collects diagnostic values from both files before reporting the first error.

- `test_invalid_third_line` rejected NaN and both infinities. `test_short_credential_preserves_report` and `test_json_redacts_only_sensitive_id` parsed intact JSON. `test_store_override_changes_hash` returned distinct hashes for distinct stores.
- `test_dry_run_counts_only_submitted_queries` checked one and two calls for an oversized word and a query retaining one word. The dry run and embedding backend both use `prepare_input` from `src/mnv/openai_embeddings.py`.
- `test_retrieval_cli` matched the rank from explicit window search and stored positions. `test_long_turn_segments` scored a 3,200-word turn at recall 1.0. The segment query groups window endpoints by segment ID.
- `test_large_grades` checked two grades of 1e308. `test_graded_overlap` credited two ranges at rank 1, then held recall at 0.5 through rank 3. The fourth hit raised it to 0.75.

## Artifacts, links and data flow

GSD `verify.artifacts` passed all three plans. The literal `verify.key-links` lookup returned 1 for each plan. Direct inspection and execution verified the Python imports and pytest discovery.

- `src/mnv/cli.py:752` dispatches to `mnv.retrieval_eval.run` for retrieval and `mnv.eval.evaluate` for the legacy path.
- `src/mnv/retrieval_eval.py:190` calls `mnv.find.find` with the default window type from `src/mnv/find.py:34`. Stored utterance positions feed the scorer and per-metric means. The evaluator uses standard library arithmetic.
- `_compare` at line 232 loads explicit index directories and prepares both stores before evaluation. The same parsed rows feed each report.
- `.github/workflows/ci.yml` runs pytest. The gate reads `tests/eval/retrieval-gold.jsonl` and checks the live JSON metrics.

## Measurement and documentation

Git history shows fixture commit `987122f`, measurement record `a151135` in `55-VALIDATION.md`, OpenSpec threshold edit `6b6ec45` and gate implementation `409ccd9` in that order. The fixture matches the original commit byte for byte.

I ran the README commands with the installed CLI in a temporary directory. The weekly sync showed the verification link at position 4. The example produced one row. The comparison printed five differences of 0.00.

I also ran `mnv eval retrieval --gold tests/eval/retrieval-gold.jsonl --store index --json` with the fresh hash index. All 20 rows contributed to each metric. Only q04 and q19 ranked second. Recall at 5 was 1.00 and mean reciprocal rank at 10 was 0.95. Subtracting 0.10 gave 0.90 and 0.85, matching the delta and both assertions.

## Checks

| Command | Result |
| --- | --- |
| `uv run --offline pytest -q tests/test_retrieval_{eval,compare,gate}.py tests/test_eval.py tests/test_ci_workflow.py` | 90 passed, 2 model tests deselected |
| `uv run --offline pytest -q tests/test_retrieval_eval.py::test_rechunk_and_types` | 1 passed |
| `uv run --offline pytest -q tests/test_retrieval_compare.py::test_compare_missing_store` | 8 passed |
| `uv run --offline pytest -q tests/test_retrieval_gate.py::test_gate_rejects_independent_regressions` | 2 passed |
| `uv run --offline ruff check .` | All checks passed |
| `openspec validate add-answers-and-evals --strict` | Valid |
| `uv run --offline pytest -q` | 2567 passed, 5 model tests deselected in 301.59 seconds |

No declared shell probes or unresolved debt markers surfaced. No human checks, gaps or advisory findings remain.
