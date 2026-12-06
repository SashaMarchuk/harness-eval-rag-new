---
phase: 19-mnv-serve-run-the-web-app-locally-ticket-29
reviewed: 2026-12-06T07:24:42Z
depth: standard
files_reviewed: 5
files_reviewed_list:
  - pyproject.toml
  - src/mnv/cli.py
  - tests/test_cli_serve.py
  - tests/test_console_script.py
  - uv.lock
findings:
  critical: 1
  warning: 3
  info: 0
  total: 4
  necessity: 0
status: issues_found
---

# Phase 19 Code Review

## Summary

Reviewed the entry point, FastAPI factory handoff, saved index path, mocked startup cases, and dependency changes. The default addresses the loopback interface, the factory uses the existing index directory, and the lock change adds Uvicorn and Click while retaining the prior H11 pin. The findings concern argument handling, ambient worker settings, and the app identity assertion.

## Narrative Findings (AI reviewer)

## Critical Issues

### CR-01: An empty host exposes the listener on all interfaces

**File** `src/mnv/cli.py:32`

**Issue** An empty argument can come from an unset shell variable. The parser accepts it as a host override and forwards it directly to Uvicorn. Uvicorn passes the value to the asyncio server, which interprets an empty host as a wildcard. That can expose the unauthenticated search and meeting routes without the operator supplying a non-local address.

**Fix** Reject an empty host as an argument error before building the app. Continue to accept valid explicit host overrides.

## Warnings

### WR-01: An inherited worker setting prevents startup

**File** `src/mnv/cli.py:75`

**Issue** Uvicorn reads `WEB_CONCURRENCY` when its `workers` argument is omitted. With a value greater than one, it exits because it requires an import string for multiple workers. The command intentionally supplies the app object and exposes no worker-count option. Confirmed the effective worker count with Uvicorn configuration alone, without opening a listener.

**Fix** Pass `workers=1` explicitly for the in-process app and update the mock expectation to cover it.

### WR-02: The parser accepts out-of-range ports

**File** `src/mnv/cli.py:35`

**Issue** The parser accepts any integer and forwards it to the socket startup path. Values outside the TCP port range can produce an uncaught exception instead of a CLI usage error.

**Fix** Reject port values outside 0 through 65535 with the argument parser before building the app. Preserve port 0 for an OS-assigned port.

### WR-03: The test can pass when Uvicorn receives a different app

**File** `tests/test_cli_serve.py:45`

**Issue** The test confirms the factory received the right index path and Uvicorn received a FastAPI instance. It would also pass if the command called the factory and then gave Uvicorn a separate, empty FastAPI instance.

**Fix** Record the factory result and compare object identity with the value passed to Uvicorn in the same parameterized test.
