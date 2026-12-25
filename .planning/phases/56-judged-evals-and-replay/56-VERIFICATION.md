---
phase: 56-judged-evals-and-replay
verified: 2026-12-25T21:21:19Z
status: passed
score: 19/19 must-haves verified
behavior_unverified: 0
overrides_applied: 0
human_verification: []
decision_coverage:
  honored: 5
  total: 5
  not_honored: []
"covered_files": [
    ".github/workflows/ci.yml",
    ".planning/phases/56-judged-evals-and-replay/56-01-PLAN.md",
    ".planning/phases/56-judged-evals-and-replay/56-01-SUMMARY.md",
    ".planning/phases/56-judged-evals-and-replay/56-02-PLAN.md",
    ".planning/phases/56-judged-evals-and-replay/56-02-SUMMARY.md",
    ".planning/phases/56-judged-evals-and-replay/56-03-PLAN.md",
    ".planning/phases/56-judged-evals-and-replay/56-03-SUMMARY.md",
    ".planning/phases/56-judged-evals-and-replay/56-04-PLAN.md",
    ".planning/phases/56-judged-evals-and-replay/56-04-SUMMARY.md",
    ".planning/phases/56-judged-evals-and-replay/56-05-PLAN.md",
    ".planning/phases/56-judged-evals-and-replay/56-05-SUMMARY.md",
    "README.md",
    "src/mnv/answer.py",
    "src/mnv/answer_eval.py",
    "src/mnv/cli.py",
    "src/mnv/config.py",
    "src/mnv/enrich_store.py",
    "src/mnv/extraction_eval.py",
    "src/mnv/provider_json.py",
    "src/mnv/retrieval_eval.py",
    "src/mnv/role_chat.py",
    "src/mnv/semantic.py",
    "src/mnv/summary_eval.py",
    "tests/eval/answer-gold.jsonl",
    "tests/eval/extraction-gold.jsonl",
    "tests/eval/replay/replies.jsonl",
    "tests/eval/summary-gold.jsonl",
    "tests/test_eval_answer.py",
    "tests/test_eval_ci.py",
    "tests/test_eval_extraction.py",
    "tests/test_eval_replay.py",
    "tests/test_eval_summary.py",
    "tests/test_retrieval_compare.py",
    "tests/test_retrieval_gate.py"
  ]
"covered_digest": "v4:sha256:f51546c4dc0f06ab35d6fec85c4dacbff08630c7e2830d4d44dd2766fc804dd7"
---

# Phase 56 — Judged evaluations and replay

Goal reference: [Group 3](../../../openspec/changes/add-answers-and-evals/tasks.md). Initial verification at 2026-12-25T21:21:19Z. All 19 checks passed.

## Observable truths

| Plan | Check | Status | Evidence |
| --- | --- | --- | --- |
| 01 | EVAL-007 §1 | Verified | `role_chat.py:22–26` and `test_replay_key` compare a canonical UTF-8 digest and vary each input. |
| 01 | EVAL-007 §2 | Verified | `test_missing_answer_reply` checks status 1, empty output, role and exact digest with both constructors guarded. |
| 01 | EVAL-007 §3 | Verified | `test_record_miss_and_replay` checks request counts through correction, cache hit, partial cache and fresh replay. |
| 01 | CFG-003 | Verified | `role_chat.py:65–77` checks raw and decoded content. `test_scope_reset_and_secret_guard` checks the absent file. `test_retrieval_compare.py:130–184` checks redaction. |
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
| 05 | EVAL-007 CI | Verified | `test_offline_stage` uses all three fixtures with constructors blocked. The workflow runs the default suite. |
| 05 | EVAL-007 retrieval | Verified | `test_retrieval_gate.py:19–65` builds from data and tests the baseline, equality and independent failures. |
| 05 | EVAL-007 comparison | Verified | `test_compare_matches_separate_runs` checks both reports and their differences. `test_compare_missing_store` checks one diagnostic and an unchanged directory. |
| 05 | EVAL-002 | Verified | `test_offline_stage`, `test_bad_gold` and `test_summary_dry_run_and_bad_line` check both formats, counts, exclusions and errors. |
| 05 | CFG-001 | Verified | `test_milestone_configuration` checks defaults directly against the schema in `config.py`. |

## Artifacts, links and data flow

All five artifact checks passed. The generic link checker missed Python imports, a database table and a composed path. Direct inspection confirmed each connection below.

| Artifact | Link and evidence | Status |
| --- | --- | --- |
| `src/mnv/role_chat.py` | Lines 18 and 164 import and call `provider_json.validated_json_reply`. The request callback reads the keyed reply before construction. | Verified |
| `src/mnv/answer_eval.py` | Lines 4 and 21 call `answer.answer_result`. Its context and evidence come from retrieved passages and resolved citations at `answer.py:81–128`. | Verified |
| `src/mnv/summary_eval.py` | Lines 36–88 read `meeting_notes` and call `semantic.rank_vector` with the meeting ID. The database predicate and ranking are at `semantic.py:169–201`. | Verified |
| `src/mnv/extraction_eval.py` | Lines 59–82 query the `items` table written by `enrich_store.py:180–205`. The query binds the meeting ID. | Verified |
| `tests/test_eval_ci.py` | Lines 17–24 and 57–122 pass the replay directory to the CLI. `role_chat.py:38` resolves `replies.jsonl`. | Verified |

The CLI routes all four stages through `retrieval_eval.py:179–307`. The stage functions produce the metrics. The runner aggregates those values and prints the report.

## Behavioral spot checks

| Command | Result |
| --- | --- |
| `uv run pytest -q 'tests/test_eval_replay.py::test_record_miss_and_replay[command-answer]'` | 1 passed |
| `uv run pytest -q 'tests/test_eval_ci.py::test_missing_answer_reply'` | 1 passed |
| `uv run pytest -q 'tests/test_eval_summary.py::test_sentence_evidence'` | 1 passed |
| `uv run pytest -q 'tests/test_eval_extraction.py::test_store_scores_and_aggregation'` | 1 passed |

The first sentence-evidence run had a temporary directory cleanup warning. The same test passed alone without warnings.

## Requirements coverage

| ID | Plan | Evidence | Status |
| --- | --- | --- | --- |
| EVAL-004 | 02 | `test_eval_answer.py` | Satisfied |
| EVAL-005 | 03 | `test_eval_summary.py` | Satisfied |
| EVAL-006 | 04 | `test_eval_extraction.py` | Satisfied |
| EVAL-007 | 01, 05 | `test_eval_replay.py`, `test_eval_ci.py`, retrieval gate and comparison tests | Satisfied |

The supporting checks for EVAL-002, EVAL-003, CFG-001 and CFG-003 also passed inspection. All four phase IDs appear in the requirements index.

### Decision coverage

All five tracked decisions have implementation evidence.

### Test quality audit

| Tests | IDs | Active | Skipped | Circular | Assertions | Verdict |
| --- | --- | --- | --- | --- | --- | --- |
| Replay | EVAL-007 | 17 | 0 | 0 | Behavioral | Pass |
| Answer | EVAL-004 | 13 | 0 | 0 | Value and behavior | Pass |
| Summary | EVAL-005 | 15 | 0 | 0 | Value and behavior | Pass |
| Extraction | EVAL-006 | 20 | 0 | 0 | Value and behavior | Pass |
| Offline CI | EVAL-007 | 11 | 0 | 0 | Behavioral | Pass |
| Retrieval comparison and gate | EVAL-007 | 24 | 0 | 0 | Behavioral | Pass |

The 100 collected cases use scripted replies, explicit expected values and independent arithmetic. Temporary files supply inputs. No disabled checks or insufficient assertions surfaced.

### Probe execution

The phase declares no shell probes. The named Python tests exercised the runtime paths.

### Anti-patterns and gaps

No blocker markers, disconnected data sources or stub implementations surfaced. Extraction returns an empty call map because its scorer reads stored items directly. The offline checks cover all phase criteria. No manual checks remain.

_Verifier: gsd-verifier_
