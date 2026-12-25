---
phase: 55-retrieval-evals-and-comparison
reviewed: 2026-12-25T18:38:16Z
depth: standard
files_reviewed: 9
files_reviewed_list:
  - README.md
  - openspec/changes/add-answers-and-evals/specs/eval/spec.md
  - src/mnv/cli.py
  - src/mnv/config.py
  - src/mnv/retrieval_eval.py
  - tests/eval/retrieval-gold.jsonl
  - tests/test_retrieval_eval.py
  - tests/test_retrieval_compare.py
  - tests/test_retrieval_gate.py
findings:
  critical: 1
  warning: 2
  info: 0
  total: 3
  necessity: 0
status: issues_found
---

# Phase 55 retrieval evaluation review

## Summary

I traced ranking, store selection, output handling and the offline gate against EVAL-002, EVAL-003 and EVAL-007. Three edge cases affect scoring, dry-run counts and JSON output.

## Narrative Findings (AI reviewer)

## Critical Issues

### CR-01: Large grades crash scoring

**File:** `src/mnv/retrieval_eval.py:26-33,55-56`

**Issue:** A JSON integer with 321 digits passes the grade check. Calling `score` with that grade and no hits raised `OverflowError` during ideal ranking. Two grades of 1e308 can also produce an infinite sum and a NaN ratio.

**Fix:** Reject unrepresentable grades during line validation and scale both gain lists by their shared maximum before discounting. Test both cases.

## Warnings

### WR-01: Dry runs count probes for local stores

**File:** `src/mnv/retrieval_eval.py:147-149`

**Issue:** A hash store with an OpenAI embed role reports two calls per row. The live search uses the local backend in `src/mnv/semantic.py:132-150` and makes only one embedding call.

**Fix:** Read stored embedder metadata when available. Keep a configuration fallback for an absent store during a standalone dry run.

### WR-02: Redaction replaces the entire JSON report

**File:** `src/mnv/cli.py:169-178,749-751`

**Issue:** A row ID that matches a configured credential value causes the output helper to replace the entire serialized object with a plain marker. Consumers cannot parse it.

**Fix:** Redact affected string fields before serialization and retain the final safety check. Exercise this path with a synthetic credential.
