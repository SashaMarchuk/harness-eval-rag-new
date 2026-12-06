---
phase: 19-mnv-serve-run-the-web-app-locally-ticket-29
fixed_at: 2026-12-06T07:26:17Z
review_path: .planning/phases/19-mnv-serve-run-the-web-app-locally-ticket-29/19-REVIEW.md
iteration: 1
findings_in_scope: 4
fixed: 4
skipped: 0
status: all_fixed
---

# Phase 19 Code Review Fix Report

## Fixed Issues

### CR-01: An empty host exposes the listener on all interfaces

**Files modified:** `src/mnv/cli.py`, `tests/test_cli_serve.py`  
**Commit:** `ad13a25`  
**Applied fix:** Reject an empty host as a usage error before constructing the app. The mock test checks the exit code, error message, and absence of a factory or Uvicorn call.

### WR-01: An inherited worker setting prevents startup

**Files modified:** `src/mnv/cli.py`, `tests/test_cli_serve.py`  
**Commit:** `0101211`  
**Applied fix:** Pass `workers=1` so Uvicorn serves the app object in the current process even when the environment configures multiple workers. The mock test checks the worker argument.

### WR-02: The parser accepts out-of-range ports

**Files modified:** `src/mnv/cli.py`, `tests/test_cli_serve.py`  
**Commit:** `ad5f7a0`  
**Applied fix:** Accept ports from 0 through 65535. The mock test checks both out-of-range boundaries and confirms that port 0 reaches Uvicorn.

### WR-03: The test can pass when Uvicorn receives a different app

**Files modified:** `tests/test_cli_serve.py`  
**Commit:** `060f737`  
**Applied fix:** Assert that Uvicorn receives the exact app built with `Path("index")`.

## Checks

Ran the checks in the assigned `t29` worktree. Python syntax checks and `git diff --check` passed before each commit. The existing parameterized test passed after each change and finished with six passing cases. Ruff passed on both changed Python files.
