---
phase: 54-ticket-143-answer-mode-and-cited-responses
fixed_at: 2026-12-25T15:44:53Z
review_path: 54-REVIEW.md
iteration: 1
findings_in_scope: 3
fixed: 3
skipped: 0
status: all_fixed
---

# Phase 54 Code Review Fix Report

## Fixed Issues

### CR-01: Claim formatting

**Commit:** 010b7bb
**Files:** `src/mnv/cli.py`, `tests/test_cli_answer.py`

The terminal renderer preserves tabs and newlines and filters escape sequences. The regression test checks both text and JSON output.

### CR-02: Invalid Unicode

**Commit:** 2bfc26a
**Files:** `src/mnv/role_contracts.py`, `tests/test_answer.py`

The reply check rejects lone surrogates before rendering. The recorded reply test verifies the correction attempt and provider error.

### WR-01: Calls after timeout

**Commit:** 39bd89a
**Files:** `src/mnv/answer.py`, `tests/test_answer.py`

The builder checks the HTTP deadline before each role call. The regression test cancels the request during the first ranking call and confirms that the second call never starts.

## Verification

The checks ran in the assigned ticket worktree. Python syntax checks, Ruff and Git diff checks passed for each fix. All 30 focused tests passed with `uv run pytest -q tests/test*answer*.py`.

## Command deadline correction

Review finding 5056201423 (command work after an HTTP timeout) on PR 146 (answer mode) covered the shared command provider. The worker used its own timeout for both slot acquisition and execution after the HTTP handler stopped waiting.

`src/mnv/command_provider.py` now limits each wait to the remaining request time and checks the budget before launch. An expired budget raises `TimeoutError` for the existing HTTP 504 handler. The provider retains its own timeout for calls outside HTTP and for shorter provider limits. The existing cleanup path stops the command and quarantines the slot if termination remains unconfirmed.

`tests/test_command_provider.py` covers both roles waiting for a slot, expiration before acquisition, cancellation during the attempt callback, child termination, slot reuse and the shorter provider timeout. `tests/test_http_answer.py` checks HTTP 504 and worker completion with a local Python child. See the [verification run](54-VERIFICATION.md#verification-run).
