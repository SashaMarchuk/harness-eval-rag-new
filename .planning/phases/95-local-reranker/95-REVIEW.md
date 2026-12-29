---
phase: 95-local-reranker
reviewed: 2026-12-29T00:57:45Z
depth: standard
files_reviewed: 12
files_reviewed_list:
  - README.md
  - pyproject.toml
  - uv.lock
  - src/mnv/answer.py
  - src/mnv/cli.py
  - src/mnv/config.py
  - src/mnv/rerank.py
  - tests/test_cli_answer.py
  - tests/test_config.py
  - tests/test_config_docs.py
  - tests/test_console_script.py
  - tests/test_eval_ci.py
findings:
  critical: 1
  warning: 0
  info: 0
  total: 1
  necessity: 0
status: issues_found
---

# Phase 95: Code Review Report

**Reviewed:** 2026-12-29T00:57:45Z
**Depth:** standard
**Files Reviewed:** 12
**Status:** issues_found

## Summary

Reviewed the local reranker against ANS-003 and ONB-003. The stable sort preserves ties. The package changes match the approved revision. A corrupt cached tokenizer can escape the CLI error handler.

## Narrative Findings (AI reviewer)

## Critical Issues

### CR-01: Corrupt tokenizer bypasses the CLI error handler

**File:** `src/mnv/rerank.py:29-51`

**Issue:** BLOCKER. An offline probe of `Tokenizer.from_file` with a temporary file containing invalid JSON raised plain `Exception`. The handler at line 51 misses it. The CLI at `src/mnv/cli.py:632-639` also misses it, exposing a traceback.

**Fix:** Keep the existing `ProviderError` branch. Catch `Exception` at the model boundary and translate it into the existing sanitized `RerankError`, following `src/mnv/embeddings.py:75`. Add an offline CLI regression test with a fake loader raising plain `Exception`.

---

_Reviewed: 2026-12-29T00:57:45Z_
_Reviewer: the agent (gsd-code-reviewer)_
_Depth: standard_
