---
phase: 20-mnv-search-limit-n-option-ticket-38-srch-002
plan: 01
subsystem: cli
tags: [argparse, cli, search, srch-002]

requires:
  - phase: 13
    provides: "MAX_K = 20 and the 1-9 ASCII-digit rule for the API k (decision 13-02)"
provides:
  - "`mnv search \"<query>\" --limit N` (N = 1..20, default 5)"
  - "`_parse_limit` validator in src/mnv/cli.py that turns any other value into an argparse usage error (exit 2) before the index is read"
affects: [search, cli]

actuals:
  tokens: 1780
  tasks: 3
  commits: 4
plan_head_before: b84317f731f7c12780d7dc7913993ea6de40d6dc
plan_head_after: a0aeb7e047ac286cc899b6ce60dc1ede375058a3

tech-stack:
  added: []
  patterns:
    - "argparse `type=` callable raising ArgumentTypeError for parse-time validation of CLI options"
    - "CLI range bound imported from mnv.api (MAX_K), so CLI and API ranges stay equal by construction"

key-files:
  created: []
  modified:
    - src/mnv/cli.py
    - tests/test_cli_search.py

key-decisions:
  - "--limit is validated by an argparse type= callable, so a bad value exits 2 before load_index or search runs"
  - "--limit uses the same whole-number rule as the API k: 1-9 ASCII digits valued 1..MAX_K; 05 is accepted as 5; signs, spaces, underscores and non-ASCII digits are rejected"
  - "The mnv.search import stays on one line (97 chars, under ruff's 100 limit), so the parenthesized form the plan allowed was not needed"

patterns-established:
  - "Tests for result caps use a 25-chunk synthetic index (save_many) because the sample data has only 4 chunks"

requirements-completed: [SRCH-002]

coverage:
  - id: D1
    description: "`mnv search \"the\" --limit 1` on the sample data prints exactly the first result of `mnv search \"the\"`"
    requirement: "SRCH-002"
    verification:
      - kind: unit
        ref: "tests/test_cli_search.py::test_search_limit_one_prints_only_the_first_result"
        status: pass
    human_judgment: false
  - id: D2
    description: "Without --limit, at most 5 results are printed; --limit N prints exactly N for every N from 1 to 20"
    requirement: "SRCH-002"
    verification:
      - kind: unit
        ref: "tests/test_cli_search.py::test_search_without_limit_prints_5_results"
        status: pass
      - kind: unit
        ref: "tests/test_cli_search.py::test_search_limit_prints_at_most_n (20 cases)"
        status: pass
      - kind: unit
        ref: "tests/test_cli_search.py::test_search_limit_with_leading_zero_is_accepted"
        status: pass
    human_judgment: false
  - id: D3
    description: "0, 21, abc, 2.5 and other non-conforming values give a usage error on stderr, no stdout and exit 2, before the index is read"
    requirement: "SRCH-002"
    verification:
      - kind: unit
        ref: "tests/test_cli_search.py::test_search_bad_limit_is_a_usage_error (10 cases)"
        status: pass
      - kind: unit
        ref: "tests/test_cli_search.py::test_search_bad_limit_is_checked_before_the_index"
        status: pass
    human_judgment: false

duration: 3min
completed: 2026-12-06
status: complete
---

# Phase 20 Plan 01: mnv search --limit N Summary

**`mnv search` gets an optional `--limit N` (1 to 20, default 5), validated at parse time by an argparse `type=` callable that mirrors the API k rule, so a bad value exits 2 with a usage error and never prints a misleading result.**

## Performance

- **Duration:** about 3 min (2026-12-06T10:17:56Z to 2026-12-06T10:20Z)
- **Tasks:** 3 of 3
- **Files modified:** 2

## Accomplishments

- `--limit N` added to the search subparser with `type=_parse_limit`, `default=MAX_RESULTS`, `metavar="N"`. `mnv search -h` shows `--limit N   most results to print, 1 to 20 (default: 5)`.
- `_parse_limit` accepts only 1 to 9 ASCII digits valued 1..MAX_K (imported from mnv.api). Anything else raises `argparse.ArgumentTypeError("must be a whole number from 1 to 20")`. The message does not echo the value.
- `_run_search` passes `args.limit` to `search()`. SRCH-001 output, the no-match message and error handling are unchanged.
- 34 new test cases in tests/test_cli_search.py. Existing lines are byte-identical (numstat: 105 added, 0 deleted).

## Task Commits

1. **Task 1 (tracer, TDD): `--limit 1` end to end**
   - RED `7a84e69` test(20-01): add failing test for mnv search --limit 1
   - GREEN `b04be27` feat(20-01): add --limit N option to mnv search
2. **Task 2: default cap and 1..20 range** `069883a` test(20-01): cover default of 5 and accepted --limit range 1 to 20
3. **Task 3: rejected values and phase gate** `a0aeb7e` test(20-01): reject bad --limit values with a usage error before search

## TDD Gate Compliance

- RED: `uv run pytest tests/test_cli_search.py -q -k limit_one` failed before the implementation with `SystemExit: 2` and stderr `mnv: error: unrecognized arguments: --limit 1` (`1 failed, 9 deselected`). Committed as `7a84e69`.
- GREEN: after `b04be27`, the same command reports `1 passed, 9 deselected`; the file reports `10 passed`.
- REFACTOR: not needed.
- Tracer gate: `<verify>` re-run after GREEN passed (automated-only verify, end-of-phase mode), so expansion continued.

## Verification Results

| Check | Result |
|-------|--------|
| `uv run pytest tests/test_cli_search.py -q -k limit_one` | 1 passed |
| `uv run pytest tests/test_cli_search.py -q -k "without_limit or at_most_n or leading_zero"` | 22 passed |
| `uv run pytest tests/test_cli_search.py -q -k bad_limit` | 11 passed |
| `uv run pytest tests/test_cli_search.py -q` | 43 passed |
| `uv run pytest -q` (full suite) | 441 passed, 0 failed, 0 errors |
| `uv run ruff check .` | All checks passed! |
| `git diff --name-only 9f23be5 -- . ':(exclude).planning'` | src/mnv/cli.py, tests/test_cli_search.py |
| `git diff --numstat 9f23be5 -- tests/test_cli_search.py` | 105 added, 0 deleted |
| search.py, api.py, web.py, openspec/, pyproject.toml, uv.lock | unchanged |
| `os.environ` / `getenv` in cli.py; `skip` / `xfail` in the test file | 0 / 0 |
| `grep -c '^def test_' tests/test_cli_search.py` | 12 |

The negative assertion in `test_search_bad_limit_is_checked_before_the_index` (`mnv: error: no index` absent) was checked against the real message: without an index, `mnv search outage` prints `mnv: error: no index at index/index.json; ...` and exits 1. The assertion is meaningful.

## Deviations from Plan

None. The plan was executed as written. The only choice point: the plan allowed a parenthesized `mnv.search` import "if the line would pass 100 characters". The one-line form is 97 characters, so it stays on one line.

## Follow-up Ideas (new tickets, not done here)

1. One shared whole-number parser for `api.parse_k` and `cli._parse_limit` (today both carry the `[0-9]{1,9}` rule).
2. After `openspec archive add-search-limit --yes`, repoint the SRCH-002 spec path in the src/mnv/cli.py and tests/test_cli_search.py docstrings to openspec/specs/search/spec.md.

## Known Stubs

None.

## Next Phase Readiness

SRCH-002 is complete. The milestone can move to verification and PR. PRC-001 (PR screenshot rule) does not apply: no user-facing page changed.

## Self-Check: PASSED

- FOUND: src/mnv/cli.py, tests/test_cli_search.py
- FOUND commits: 7a84e69, b04be27, 069883a, a0aeb7e (all ancestors of HEAD)
