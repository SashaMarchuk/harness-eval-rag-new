---
phase: 19-mnv-serve-run-the-web-app-locally-ticket-29
reviewed: 2026-12-06T07:26:42Z
depth: standard
files_reviewed: 5
files_reviewed_list:
  - pyproject.toml
  - src/mnv/cli.py
  - tests/test_cli_serve.py
  - tests/test_console_script.py
  - uv.lock
findings:
  critical: 0
  warning: 0
  info: 0
  total: 0
  necessity: 0
status: clean
---

# Phase 19 Code Review

## Summary

The second review covered the CLI and dependency changes across the original five files. The default is `127.0.0.1:8000`, explicit valid overrides reach Uvicorn, and the factory uses `./index`. All four original findings are resolved.

## Narrative Findings (AI reviewer)

No open findings.

## Findings resolved

- CR-01 was fixed in `ad13a25`. The parser rejects an empty host with exit code 2 before calling the factory or Uvicorn.
- WR-01 was fixed in `0101211`. The command passes `workers=1` to Uvicorn, which prevents the ambient worker setting from overriding the in-process server.
- WR-02 was fixed in `ad5f7a0`. The parser rejects ports outside 0 through 65535. The regression cases cover both adjacent invalid values and port 0.
- WR-03 was fixed in `060f737`. The mocked startup test compares the factory result and the app Uvicorn receives by identity.

All six mocked serve cases passed with `WEB_CONCURRENCY=2`. Ruff passed on both changed Python files, and `git diff --check b63d39f HEAD` passed.
