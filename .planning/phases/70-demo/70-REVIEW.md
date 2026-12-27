---
phase: 70-demo
reviewed: 2026-12-27T03:18:43Z
depth: standard
files_reviewed: 9
files_reviewed_list:
  - README.md
  - src/mnv/cli.py
  - src/mnv/demo.py
  - src/mnv/demo_data/Design review.txt
  - src/mnv/demo_data/Launch review.txt
  - src/mnv/demo_data/README.md
  - src/mnv/demo_data/Support sync.vtt
  - tests/test_cli_errors.py
  - tests/test_demo.py
findings:
  critical: 1
  warning: 0
  info: 0
  total: 1
  necessity: 0
status: issues_found
---

# Phase 70 Code Review Report

**Reviewed:** 2026-12-27T03:18:43Z
**Depth:** standard
**Files Reviewed:** 9
**Status:** issues_found

## Summary

I traced the demo's two search paths, checked the bundled meetings and reviewed the tests. The command parser accepts a shortened flag that can trigger a model download.

## Narrative Findings (AI reviewer)

## Critical Issues

### CR-01: A partial option enables downloads

**Severity:** BLOCKER
**File:** `src/mnv/cli.py:369-370`
**Issue:** The demo subparser inherits argparse's default option abbreviation. With a stub for `run_demo`, calling `cli.main(["demo", "--d"])` passed `download=True`. The real command then sets `local_files_only=False` in `src/mnv/demo.py:62`, which allows network access. This violates ONB-001 (demo).
**Fix:** Pass `allow_abbrev=False` when creating the demo subparser. Add `["demo", "--d"]` to the error table in `tests/test_cli_errors.py:4`.

---

_Reviewed: 2026-12-27T03:18:43Z_
_Reviewer: the agent (gsd-code-reviewer)_
_Depth: standard_
