---
phase: 56-judged-evals-and-replay
fixed_at: 2026-12-25T21:29:17.753Z
review_path: .planning/phases/56-judged-evals-and-replay/56-REVIEW.md
iteration: 2
findings_in_scope: 6
fixed: 6
skipped: 0
status: all_fixed
---

# Phase 56 review fixes

All six findings have fixes and regression tests. The third review found no open issues.

## First review

### CR-01 Replay credential checks

Commit `b27f192` checks decoded strings before duplicate fields can hide a credential. The tests cover escaped keys, quoted values and overwritten fields.

Files `src/mnv/role_chat.py` and `tests/test_eval_replay.py`.

### WR-01 Gold Unicode validation

Commit `d4f1606` rejects lone surrogates at the gold reader. The test accepts a valid pair and reports the invalid third line.

Files `src/mnv/retrieval_eval.py` and `tests/test_eval_answer.py`.

### WR-02 Replay Unicode validation

Commit `5d86e8c` checks encoding before writing. The test reopens the cache after a rejected reply.

Files `src/mnv/role_chat.py` and `tests/test_eval_replay.py`.

### WR-03 Answer dry runs

Commit `288a5b0` counts embedding calls and reference judgments. The test uses two stores and two rows with one reference.

Files `src/mnv/retrieval_eval.py` and `tests/test_eval_ci.py`.

### WR-04 Summary dry runs

Commit `912b8ee` counts remote probes and applies the shared input preparation logic. The test covers both submitted and empty inputs.

Files `src/mnv/retrieval_eval.py`, `src/mnv/summary_eval.py` and `tests/test_eval_summary.py`.

## Second review

### CR-02 Malformed replay strings

Commit `236b734` stops recording if the credential check cannot decode a string. The regression test places an escaped synthetic credential after a malformed escape and verifies that the writer creates no file.

Files `src/mnv/role_chat.py` and `tests/test_eval_replay.py`.

## Verification

The final review passed 151 focused tests, Ruff and strict OpenSpec validation.
