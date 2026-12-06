---
phase: 11-search-output-strip-terminal-control-characters-ticket-16-sr
plan: 01
subsystem: search
tags: [search, output-encoding, control-characters, python, pytest, SRCH-001]
status: complete

requires:
  - phase: 10-command-line-search-with-citations-ticket-6-srch-001
    provides: format_hit and the mnv search command
provides:
  - "strip_control_chars and CONTROL_RE in src/mnv/search.py"
  - "mnv search prints no C0, DEL or C1 character in meeting id, speaker or snippet"
affects: []

actuals:
  tokens: 2500
  tasks: 3
  commits: 1

plan_head_before: e3a185188a87503677254a0e6a045f2b304e347c
plan_head_after: 346b9013403f1e412d1d1a3d5af97fbd0c860aa2

tech-stack:
  added: []
  patterns:
    - "Output encoding in format_hit only; Hit, search() and the stored index stay raw"
    - "CONTROL_RE as explicit ranges (exactly Unicode category Cc), replace each match with one space"

key-files:
  created: []
  modified:
    - src/mnv/search.py
    - tests/test_cli_search.py

key-decisions:
  - "Replace, not remove: each control character becomes one U+0020 space, so words stay apart and the snippet width bound still holds"
  - "Sanitise only inside format_hit (the single print path for hits); no whitespace collapsing, trimming or printable-ness filter"

requirements-completed: [SRCH-001]
---

# Phase 11 Plan 01: Strip terminal control characters from mnv search output (SRCH-001) Summary

`mnv search` now replaces every C0, DEL and C1 control character in the meeting id, speaker and snippet with one space before it prints, so a transcript cannot send escape sequences to the terminal.

Requirement text lives in `openspec/changes/add-search-core/specs/search/spec.md` (not restated here, not edited).

## Task 1 gate result

- Gate passed: 4 of 4 files tracked; `def format_hit(` count 1; `print(format_hit(rank, hit))` count 1 in cli.py; direct Hit field reads in cli.py: 0.
- BASE: `e3a1851`
- N: 157 passed before any change
- M: 5 test functions in tests/test_cli_search.py before; now 6 (M + 1)
- `enter_work` helper exists (count 1); the new test uses it.
- Informational: `git merge-base --is-ancestor harness/20261205-234912-2136b5/t6 HEAD` exit 0 (ticket 6 is an ancestor).
- Task 1 wrote nothing and made no commit.

## Tasks and commits

| Task | Name | Commit |
|------|------|--------|
| 1 | Gate: ticket 6 search code on this branch | none (read-only) |
| 2 (tracer) | Escape sequences never reach mnv search output | 346b901 |
| 3 | Phase gate: suite, ruff, scope guards | none (verification only) |

## TDD runs

- RED (test added, search.py unchanged): `uv run pytest tests/test_cli_search.py -k control_characters` gave `1 failed, 8 deselected`. The assertion diff showed the raw `\x1b` in the actual output (`'1. retro\x1b[31m, Ann\x1b[31m, 00:00:04 ...`) against the expected spaces.
- GREEN (after the fix): `1 passed, 8 deselected`. The expected string in the test was fixed by the plan and was not changed after the fix.

## Final counts and gate

- tests/test_cli_search.py: 6 test functions (M + 1).
- Search suite (`tests/test_cli_search.py tests/test_search.py tests/test_console_script.py`): 37 passed.
- Full suite: 158 passed (N + 1).
- `uv run ruff check .`: All checks passed!
- `test ! -e index` at the repository root: holds.
- Task 2 commit: touches only `src/mnv/search.py` and `tests/test_cli_search.py`; removes 0 lines from the test file and exactly 2 lines from search.py (the old header and return lines of `format_hit`); adds exactly 1 test function.
- Since BASE only those two files differ in src, tests, data, openspec, pyproject.toml and uv.lock. No literal control or non-ASCII byte in search.py. No skip or xfail marker.

## Ticket 16 map

| Item | Task | Proof |
|------|------|-------|
| AC1: no C0/C1 character in snippet, speaker or meeting id | 2 | test_search_output_has_no_control_characters (Cc oracle plus exact stdout) |
| AC2: normal spaces kept | 2 | the exact stdout string in the same test; SCENARIO_OUTPUT and test_format_hit_prints_citation_then_snippet pass unchanged |
| AC3: no other SRCH-001 behaviour changes | 2, 3 | two removed lines only; full suite N + 1; ruff clean; scope guards |
| CHK1: one test with an escape sequence in a transcript | 2 | the new test (file name, speaker and text carry ESC, DEL, BEL, U+009B) |
| CHK2: existing search suite has no regressions | 1, 3 | 157 passed at the gate; 37 passed in the search suite and 158 in the full suite after |

## Deviations from Plan

None - plan executed exactly as written. The plan text quotes HEAD 4fdc0f9 for planning-time numbers; the branch was rebased onto main before execution, so the gate passed with BASE e3a1851.

## Known Stubs

None.

## Threat Flags

None. T-11-01 (escape injection through the three printed fields) is mitigated by `strip_control_chars`. T-11-05 and T-11-06 stay accepted (see below).

## Ideas for new tickets (not done here)

1. `mnv index` error messages still print transcript file names raw to stderr, so a control character in a file name can reach the terminal there.
2. Bidi overrides, zero-width characters and line or paragraph separators are outside C0/C1 and are not handled.

## Self-Check: PASSED

- FOUND: src/mnv/search.py, tests/test_cli_search.py
- FOUND commit: 346b901
