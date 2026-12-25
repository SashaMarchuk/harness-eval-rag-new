---
phase: 56-judged-evals-and-replay
reviewed: 2026-12-25T21:24:56Z
depth: standard
files_reviewed: 18
files_reviewed_list:
  - README.md
  - src/mnv/answer.py
  - src/mnv/answer_eval.py
  - src/mnv/cli.py
  - src/mnv/extraction_eval.py
  - src/mnv/provider_json.py
  - src/mnv/retrieval_eval.py
  - src/mnv/role_chat.py
  - src/mnv/summary_eval.py
  - tests/eval/answer-gold.jsonl
  - tests/eval/extraction-gold.jsonl
  - tests/eval/replay/replies.jsonl
  - tests/eval/summary-gold.jsonl
  - tests/test_eval_answer.py
  - tests/test_eval_ci.py
  - tests/test_eval_extraction.py
  - tests/test_eval_replay.py
  - tests/test_eval_summary.py
findings:
  critical: 1
  warning: 4
  info: 0
  total: 5
  necessity: 0
status: issues_found
---

# Phase 56 Code Review

## Summary

Reviewed the explicit execution diff against the evaluation and answer specifications. The replay writer can save protected data and produce unreadable records. Gold validation and dry-run reporting also have gaps.

## Narrative Findings (AI reviewer)

## Critical Issues

### CR-01: Recording can retain a credential from a duplicate JSON field

**File:** src/mnv/role_chat.py:65-77

**Issue:** The credential check examines raw text and a reserialized object. With the synthetic credential `synthetic`, the reply `{"reason":"\u0073ynthetic","reason":"ok","verdict":1}` passes both checks. Parsing drops the first value. The original reply still goes to disk and the judge accepts the final value. Reserializing also escapes embedded quotes in credentials.

**Fix:** Inspect decoded keys and string values before duplicate keys collapse. Reject duplicate fields when recording or check every pair with an object hook. Keep the raw check for malformed replies. Add a regression using a synthetic credential and verify that no record is written.

## Warnings

### WR-01: Invalid Unicode in gold bypasses line validation

**File:** src/mnv/retrieval_eval.py:51-61

**Issue:** An answer row with `"reference_answer":"\ud800"` passes the string check in answer_eval.py:9. The judge prompt reaches role_chat.py:26, where UTF-8 encoding raises UnicodeEncodeError outside the CLI error handlers. The same problem affects summary points.

**Fix:** Validate decoded strings for UTF-8 encodability while reading each row. Report the offending line through EvalError. Test an escaped lone surrogate on line 3 and a valid surrogate pair.

### WR-02: A saved chat reply can invalidate the whole replay file

**File:** src/mnv/role_chat.py:49-59,74-87

**Issue:** The OpenAI adapter accepts a string with an unpaired surrogate from an escaped response. The writer escapes it to ASCII and appends it before validation. The reader subsequently rejects it at line 54. Even a successful correction leaves the folder unusable.

**Fix:** Check that string replies encode as UTF-8 before appending. Raise a safe ProviderError for invalid strings or use a reversible encoding with matching read support. Test reopening the folder after an invalid reply.

### WR-03: Answer dry runs omit known calls

**File:** src/mnv/answer_eval.py:50-55

**Issue:** A two-row answer run over one hash store reports no embedding calls even though find.py:436-445 embeds both queries. The early return in retrieval_eval.py:187-188 bypasses the existing retrieval count. The report also omits the known correctness call for each reference row (answer_eval.py:36-40).

**Fix:** Reuse the retrieval dry-run count for answer search, including remote probes. Keep the per-claim estimate and add the reference count. Check a mixed gold file against multiple stores.

### WR-04: Summary dry runs undercount remote embedding requests

**File:** src/mnv/summary_eval.py:94-104

**Issue:** For one sentence on an OpenAI-backed store the report predicts one call. Opening the backend triggers a dimension probe (openai_embeddings.py:39), then the sentence triggers another request. A query truncated to empty can also skip the second request.

**Fix:** Count one probe per row with evidence queries on a remote store. Apply the existing input preparation rules to count submitted sentences. Test the counts without constructing a provider.
