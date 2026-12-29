---
phase: 95-local-reranker
reviewed: 2026-12-29T00:58:58Z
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
  critical: 0
  warning: 0
  info: 0
  total: 0
  necessity: 0
status: clean
---

# Phase 95: Code Review Report

**Reviewed:** 2026-12-29T00:58:58Z
**Depth:** standard
**Files Reviewed:** 12
**Status:** clean

## Summary

Reviewed the local reranker against ANS-003 and ONB-003. The stable sort preserves ties. The package changes match the approved revision. The automatic re-review found no open issues.

## Narrative Findings (AI reviewer)

## Resolved findings

### CR-01: Corrupt tokenizer bypasses the CLI error handler

**File:** `src/mnv/rerank.py:29-51`

**Issue:** BLOCKER in the initial review. An offline probe of `Tokenizer.from_file` with invalid JSON raised plain `Exception`. A separate offline probe with invalid ONNX bytes raised `InvalidProtobuf`, a direct subclass of `Exception`. The original handler missed both. The CLI at `src/mnv/cli.py:632-639` also missed them, exposing a traceback.

**Fixed in b8fc621:** The model boundary now preserves `ProviderError` and converts other exceptions to a sanitized `RerankError`. The regression test at `tests/test_cli_answer.py:158` checks exit code 1, exact stderr and absence of an answer after a fake loader raises plain `Exception`. All nine reranking tests passed offline.

---

_Reviewed: 2026-12-29T00:58:58Z_
_Reviewer: the agent (gsd-code-reviewer)_
_Depth: standard_
