---
phase: 56-judged-evals-and-replay
verified: 2026-12-25T21:41:39Z
status: passed
score: 19/19 must-haves verified
behavior_unverified: 0
overrides_applied: 0
human_verification: []
decision_coverage:
  honored: 5
  total: 5
  not_honored: []
re_verification:
  previous_status: passed
  previous_score: 19/19
  gaps_closed: []
  gaps_remaining: []
  regressions: []
covered_files:
  - .github/workflows/ci.yml
  - .planning/phases/56-judged-evals-and-replay/56-01-PLAN.md
  - .planning/phases/56-judged-evals-and-replay/56-01-SUMMARY.md
  - .planning/phases/56-judged-evals-and-replay/56-02-PLAN.md
  - .planning/phases/56-judged-evals-and-replay/56-02-SUMMARY.md
  - .planning/phases/56-judged-evals-and-replay/56-03-PLAN.md
  - .planning/phases/56-judged-evals-and-replay/56-03-SUMMARY.md
  - .planning/phases/56-judged-evals-and-replay/56-04-PLAN.md
  - .planning/phases/56-judged-evals-and-replay/56-04-SUMMARY.md
  - .planning/phases/56-judged-evals-and-replay/56-05-PLAN.md
  - .planning/phases/56-judged-evals-and-replay/56-05-SUMMARY.md
  - README.md
  - openspec/changes/add-answers-and-evals/specs/answer/spec.md
  - openspec/changes/add-answers-and-evals/specs/eval/spec.md
  - openspec/changes/add-answers-and-evals/tasks.md
  - openspec/specs/providers/spec.md
  - src/mnv/answer.py
  - src/mnv/answer_eval.py
  - src/mnv/cli.py
  - src/mnv/config.py
  - src/mnv/enrich_store.py
  - src/mnv/extraction_eval.py
  - src/mnv/provider_json.py
  - src/mnv/retrieval_eval.py
  - src/mnv/role_chat.py
  - src/mnv/semantic.py
  - src/mnv/summary_eval.py
  - tests/eval/answer-gold.jsonl
  - tests/eval/extraction-gold.jsonl
  - tests/eval/replay/replies.jsonl
  - tests/eval/retrieval-gold.jsonl
  - tests/eval/summary-gold.jsonl
  - tests/test_ci_workflow.py
  - tests/test_eval.py
  - tests/test_eval_answer.py
  - tests/test_eval_ci.py
  - tests/test_eval_extraction.py
  - tests/test_eval_replay.py
  - tests/test_eval_summary.py
  - tests/test_retrieval_compare.py
  - tests/test_retrieval_eval.py
  - tests/test_retrieval_gate.py
covered_digest: "v4:sha256:bab07da9735c80d98c31a80abeab5162b1c1008df245bf2e5ea930f369660b81"
---

# Phase 56 — Judged evaluations and replay

Goal reference: [Group 3](../../../openspec/changes/add-answers-and-evals/tasks.md). Fresh verification at 2026-12-25T21:41:39Z. All 19 checks passed.

## Observable truths

| Plan | Check | Status | Evidence |
| --- | --- | --- | --- |
| 01 | EVAL-007 §1 | Verified | `role_chat.py:22–26` and `test_replay_key` compare a canonical UTF-8 digest and vary each input. |
| 01 | EVAL-007 §2 | Verified | `test_missing_answer_reply` checks status 1, empty output, role and exact digest with both constructors guarded. |
| 01 | EVAL-007 §3 | Verified | `test_record_miss_and_replay` checks four roles on both providers. Request counts stayed at two on a hit and rose to three after a partial cache. Fresh replay blocked both constructors. |
| 01 | CFG-003 | Verified | `role_chat.py:36–49, 85–102` checks raw and decoded content. `test_scope_reset_and_secret_guard` checks that the file stays absent. `test_retrieval_compare.py:130–184` checks redaction. |
| 02 | EVAL-004 §1 | Verified | `test_sent_context_and_citations` measures 2/3 with an uncited passage and duplicate window IDs across stores. |
| 02 | EVAL-004 §2 | Verified | `test_judgments` checks 0.67 in text. The evidence assertion in `test_sent_context_and_citations` excludes the third passage. |
| 02 | EVAL-004 §3 | Verified | `test_judgments` checks each verdict and the reference in the prompt. `test_abstention_and_exclusions` checks three missing scores. |
| 02 | EVAL-004 §4 | Verified | `test_abstention_and_exclusions` checks both classes and two omitted scores. |
| 03 | EVAL-005 §1 | Verified | `test_coverage` checks the four judge inputs and 0.75. |
| 03 | EVAL-005 §2 | Verified | `test_sentences` checks punctuation, decimals, blank lines and trailing text. |
| 03 | EVAL-005 §3 | Verified | `test_sentence_evidence` checks each evidence list and the shorter meeting. |
| 04 | EVAL-006 §1 | Verified | `test_overlap_too_small` checks the exact fraction. `test_store_scores_and_aggregation` checks all three commitment scores at zero. |
| 04 | EVAL-006 §2 | Verified | `test_competing_ranges` checks ties, duplicates, different types and the inclusive boundary. |
| 04 | EVAL-006 §3 | Verified | `test_empty_inputs` checks zero denominators. `test_store_scores_and_aggregation` checks 4/7 and 2/7. |
| 05 | EVAL-007 CI | Verified | `test_offline_stage` used all three fixtures with constructors blocked. `git ls-files tests/eval` confirmed all four gold files and `replay/replies.jsonl` are tracked. `test_ci_workflow.py` verified the default suite runs and failures propagate. |
| 05 | EVAL-007 retrieval | Verified | `test_retrieval_gate.py:19–66` builds from data and tests the baseline, equality and independent failures. |
| 05 | EVAL-007 comparison | Verified | `test_compare_matches_separate_runs` checks both reports and their differences. `test_compare_missing_store` checks one diagnostic and an unchanged directory. |
| 05 | EVAL-002 | Verified | `test_offline_stage`, `test_bad_gold` and `test_summary_dry_run_and_bad_line` check both formats, counts, exclusions and errors. |
| 05 | CFG-001 | Verified | `test_milestone_configuration` checks defaults directly against the schema in `config.py`. |

## Artifacts, links and data flow

All five artifact checks passed. The generic link checker reported five missing literal paths. It missed Python imports, a database table and a composed path. Direct inspection confirmed each connection below.

| Artifact | Link and evidence | Status |
| --- | --- | --- |
| `src/mnv/role_chat.py` | Lines 18 and 181 import and call `provider_json.validated_json_reply`. The request callback reads the keyed reply before construction. | Verified |
| `src/mnv/answer_eval.py` | Lines 4 and 21 call `answer.answer_result`. Its context and evidence come from retrieved passages and resolved citations at `answer.py:81–128`. | Verified |
| `src/mnv/summary_eval.py` | Lines 34–88 read `meeting_notes` and call `semantic.rank_vector` with the meeting ID. The database predicate and ranking are at `semantic.py:169–201`. | Verified |
| `src/mnv/extraction_eval.py` | Lines 59–82 query the `items` table written by `enrich_store.py:180–205`. The query binds the meeting ID. | Verified |
| `tests/test_eval_ci.py` | Lines 17–53 and 57–122 pass the replay directory to the CLI. `role_chat.py:54` resolves `replies.jsonl`. | Verified |

The CLI routes all four stages through `retrieval_eval.py:187–220, 289–315`. The stage functions produce the metrics. The runner aggregates those values and prints the report.

## Behavioral spot checks

| Command | Result |
| --- | --- |
| `uv run --offline pytest -q 'tests/test_eval_replay.py::test_record_miss_and_replay[command-answer]'` | 1 passed |
| `uv run --offline pytest -q 'tests/test_eval_ci.py::test_missing_answer_reply'` | 1 passed |
| `uv run --offline pytest -q 'tests/test_eval_summary.py::test_sentence_evidence'` | 1 passed |
| `uv run --offline pytest -q 'tests/test_eval_extraction.py::test_store_scores_and_aggregation'` | 1 passed |

### Offline checks

| Command | Result |
| --- | --- |
| `uv run --offline pytest -q tests/test_eval*.py tests/test_retrieval*.py` | 168 passed, 2 model cases deselected |
| `uv run --offline pytest -q tests/test_ci_workflow.py` | 7 passed |
| `uv run --offline pytest -q` | 2652 passed, 5 model cases deselected in 288.07s |
| `uv run --offline ruff check .` | All checks passed |
| `openspec validate add-answers-and-evals --strict` | Valid |

A separate `uv run --offline python -` check loaded the synthetic index fixture from `tests/test_eval_ci.py`. A scripted command provider decoded the committed replies by key. The first CLI run with `--record` made four answer-stage requests, two summary-stage requests and zero extraction requests. With both provider constructors blocked, reruns with and without `--record` produced identical JSON reports for each stage.

The live retrieval check built the hash store from `data/` and scored 20 rows with no exclusions. Both gates accepted equality. The tests caught independent failures at 0.8999 and 0.8499. `test_rank_two` and `test_rechunk_and_types` passed.

## Requirements coverage

| ID | Plan | Evidence | Status |
| --- | --- | --- | --- |
| EVAL-004 | 02 | `test_eval_answer.py` | Satisfied |
| EVAL-005 | 03 | `test_eval_summary.py` | Satisfied |
| EVAL-006 | 04 | `test_eval_extraction.py` | Satisfied |
| EVAL-007 | 01, 05 | `test_eval_replay.py`, `test_eval_ci.py`, retrieval gate and comparison tests | Satisfied |

The supporting checks for EVAL-002, EVAL-003, CFG-001 and CFG-003 also passed inspection. All four phase IDs appear in the requirements index.

### Decision coverage

The comparison and retrieval tests cover the baseline. The tracked fixtures and stage tests cover the data sources. The recording check covers provider fallback. The configuration test checked all eight answer defaults and the chat roles against README lines 17–54.

### Test quality audit

| Tests | IDs | Active | Skipped | Circular | Assertions | Verdict |
| --- | --- | --- | --- | --- | --- | --- |
| Replay | EVAL-007 | 22 | 0 | 0 | Behavioral | Pass |
| Answer | EVAL-004 | 14 | 0 | 0 | Value and behavior | Pass |
| Summary | EVAL-005 | 17 | 0 | 0 | Value and behavior | Pass |
| Extraction | EVAL-006 | 20 | 0 | 0 | Value and behavior | Pass |
| Offline CI | EVAL-007 | 12 | 0 | 0 | Behavioral | Pass |
| Retrieval comparison and gate | EVAL-007 | 24 | 0 | 0 | Behavioral | Pass |

The 109 collected cases check scripted replies, explicit expected values and independent arithmetic. Temporary files supply inputs. No disabled checks or insufficient assertions surfaced.

### Probe execution

The phase declares no shell probes. The named Python tests exercised the runtime paths.

### Advisory

None.

### Anti-patterns and gaps

No blocker markers, disconnected data sources or stub implementations surfaced. Extraction returns an empty call map because its scorer reads stored items directly. The offline checks cover all phase criteria. No manual checks remain.

_Verifier: gsd-verifier_

## Corrective round one

Review finding 5057338656 on PR 149 exposed missing per-type metrics. The regression failed on the original candidate because the two reports had different metric keys.

The scorer now uses the shared item types. For EVAL-006 (extraction metrics) and EVAL-002 (row means), one matching quote and one empty meeting gave 0.5 for precision, recall and F1. Replacing the predicted quote with a decision gave zero for all three quote metrics. Both reports counted both meetings for every metric with zero exclusions. The existing matching and micro checks passed.

- `uv run --offline pytest -q tests/test_eval*.py tests/test_retrieval*.py tests/test_ci_workflow.py` passed 176 tests with 2 model cases deselected.
- `uv run --offline pytest -q` passed 2653 tests with 5 model cases deselected.
- `uv run --offline ruff check .`, `openspec validate add-answers-and-evals --strict` and `git diff --check` passed.
