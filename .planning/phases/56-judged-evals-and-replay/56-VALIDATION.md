---
phase: 56
slug: judged-evals-and-replay
status: draft
nyquist_compliant: false
wave_0_complete: false
---

# Phase 56 validation plan

Use the [evaluation delta](../../../openspec/changes/add-answers-and-evals/specs/eval/spec.md) and [provider spec](../../../openspec/specs/providers/spec.md) as the test oracles. Run each command with its implementation task. Record test names, exit codes and observed values during execution.

| Plan | Source | Offline evidence | Command | Status |
| --- | --- | --- | --- | --- |
| 01 | EVAL-007 | Key inputs, role coverage, provider call counts, miss diagnostics and round trip | `uv run pytest tests/test_eval_replay.py -x` | Pending |
| 02 | EVAL-004, ANS-001 | Sent context, citation inputs, scripted verdicts, reference eligibility and abstention counts | `uv run pytest tests/test_eval_answer.py -x` | Pending |
| 03 | EVAL-005, ENR-002 | Scripted arithmetic, sentence boundaries and selected evidence | `uv run pytest tests/test_eval_summary.py -x` | Pending |
| 04 | EVAL-006, ENR-003 | Range boundaries, competing pairs, type isolation, empty inputs and aggregate scores | `uv run pytest tests/test_eval_extraction.py -x` | Pending |
| 05 | EVAL-002, EVAL-007 | CLI reports, committed fixtures, offline replay and missing data | `uv run pytest tests/test_eval_ci.py -x` | Pending |
| 05 | EVAL-001, EVAL-003, EVAL-007 | Live baseline, gate equality, independent failures and comparison | `uv run pytest tests/test_retrieval_gate.py tests/test_retrieval_compare.py tests/test_ci_workflow.py -x` | Pending |
| 05 | CFG-001, CFG-002 | Compare the README table against the configuration schema and answer delta | Manual review | Pending |

## Final checks

```sh
uv run pytest tests/test_eval*.py tests/test_retrieval*.py tests/test_ci_workflow.py -x
uv run pytest
uv run ruff check .
openspec validate add-answers-and-evals --strict
```
