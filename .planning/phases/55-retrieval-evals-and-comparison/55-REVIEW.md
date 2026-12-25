---
phase: 55-retrieval-evals-and-comparison
reviewed: 2026-12-25T20:09:59Z
depth: standard
files_reviewed: 11
files_reviewed_list:
  - README.md
  - openspec/changes/add-answers-and-evals/specs/eval/spec.md
  - openspec/changes/add-answers-and-evals/tasks.md
  - src/mnv/cli.py
  - src/mnv/config.py
  - src/mnv/openai_embeddings.py
  - src/mnv/retrieval_eval.py
  - tests/eval/retrieval-gold.jsonl
  - tests/test_retrieval_eval.py
  - tests/test_retrieval_compare.py
  - tests/test_retrieval_gate.py
findings:
  critical: 0
  warning: 0
  info: 0
  total: 0
  necessity: 0
status: clean
---

# Phase 55 retrieval evaluation review

## Summary

I reviewed the retrieval command, scoring, comparison, fixture and offline gate against EVAL-002, EVAL-003 and EVAL-007. The phase resolver used the commit range because task commit rows were absent. The latest argument handling protects parser errors. The comparison fix passed all four new regression cases. No findings remain open.

## Narrative Findings (AI reviewer)

## Resolved critical issue

### CR-02: Comparison exposes credentials before loading both configurations

**Severity:** BLOCKER (fixed)

**File:** `src/mnv/retrieval_eval.py:218-225,264-267`, `src/mnv/cli.py:408-419`

**Issue:** The CLI starts comparison with an empty redaction set. A missing gold file raises an error containing its path before either configuration loads. A failed first configuration also prints its path before reading the second. I reproduced both cases with a synthetic environment value in the failing path. Both returned 1 and exposed the value on stderr. This violates the provider secret rule.

**Fix:** Load both configurations and collect diagnostic credentials before opening gold. Defer configuration errors until both loads finish. Label the failed configuration by side and redact its filename. Test missing gold with either credential owner and a failing first configuration with the second owner.

## Resolved findings from the first pass

### CR-01: A long turn can crash segment evaluation

**File:** `src/mnv/retrieval_eval.py:134-139,180-183`

**Issue:** The segment lookup groups utterances by owner. A segment can contain windows without owning any utterance. The 3,200-word case in `tests/test_segments.py:77-121` produces such segments. The search projection in `src/mnv/find.py:68-72` ranks all segments. With this single meeting and the default cutoff, the evaluator looks up a missing segment key and raises `KeyError`.

**Fix:** Derive the span for these segments from their windows. Add a CLI regression using the long-turn fixture and `--type segment`.

## Resolved warnings

### WR-01: Dry runs overcount remote calls for long words

**File:** `src/mnv/retrieval_eval.py:163,176-177`

**Issue:** With an OpenAI store, an empty query prefix and `max_input_chars: 4`, the query `abcdef` produces only the dimension probe. The backend drops the entire word in `src/mnv/openai_embeddings.py:57-72`. The evaluator counts two calls.

**Fix:** Share the backend's input preparation with the dry run. Count the probe and add a query call only when the prepared input is nonempty. Test both cases offline.
