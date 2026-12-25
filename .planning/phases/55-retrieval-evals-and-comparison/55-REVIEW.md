---
phase: 55-retrieval-evals-and-comparison
reviewed: 2026-12-25T19:37:36Z
depth: standard
files_reviewed: 10
files_reviewed_list:
  - README.md
  - openspec/changes/add-answers-and-evals/specs/eval/spec.md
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

I reviewed the retrieval command, scoring, comparison, fixture and offline gate against EVAL-002, EVAL-003 and EVAL-007. The existing CI job runs the gate through pytest. The earlier grade, local backend and report redaction findings are resolved.

## Narrative Findings (AI reviewer)

The follow-up review found no open issues. Segment spans now use window endpoints, including windows that contain only pieces of a long turn. The new CLI test covers the 3,200-word case. The live backend and dry run share the same input limit and truncation logic. The new dry-run cases check one call for a dropped word and two for a retained word.

## Resolved findings from the first pass

### CR-01: A long turn can crash segment evaluation

**File:** `src/mnv/retrieval_eval.py:134-139,180-183`

**Issue:** The segment lookup groups utterances by owner. A segment can contain windows without owning any utterance. The 3,200-word case in `tests/test_segments.py:77-121` produces such segments. The search projection in `src/mnv/find.py:68-72` ranks all segments. With this single meeting and the default cutoff, the evaluator looks up a missing segment key and raises `KeyError`.

**Fix:** Derive the span for these segments from their windows. Add a CLI regression using the long-turn fixture and `--type segment`.

## Warnings

### WR-01: Dry runs overcount remote calls for long words

**File:** `src/mnv/retrieval_eval.py:163,176-177`

**Issue:** With an OpenAI store, an empty query prefix and `max_input_chars: 4`, the query `abcdef` produces only the dimension probe. The backend drops the entire word in `src/mnv/openai_embeddings.py:57-72`. The evaluator counts two calls.

**Fix:** Share the backend's input preparation with the dry run. Count the probe and add a query call only when the prepared input is nonempty. Test both cases offline.
