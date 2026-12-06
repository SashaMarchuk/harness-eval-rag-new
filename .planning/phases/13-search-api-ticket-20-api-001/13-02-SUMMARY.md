---
phase: 13-search-api-ticket-20-api-001
plan: 02
subsystem: api
tags: [fastapi, error-handling, input-validation, bm25]
requires: [13-01]
provides:
  - "503 with one fixed message for a missing, unreadable, damaged or old index"
  - "400 for a missing, empty or blank q"
  - "k parameter (default 5, 1 to 20, else 400) and search(limit)"
affects: [WEB-001, WEB-003]
actuals:
  tokens: 3000
  tasks: 3
  commits: 3
plan_head_before: 26fe71d9b0ad4a155dc2d85cd42bb6a56026bbe0
plan_head_after: f46380946ba3178ddf82771b453c071cf6185b67
tech-stack:
  added: []
  patterns: ["checks in fixed order: q, then k, then the index", "error details are module constants, never exception text"]
key-files:
  created: []
  modified: [src/mnv/api.py, src/mnv/search.py, tests/test_api.py, tests/test_search.py]
key-decisions:
  - "Only SearchError, KeyError, TypeError, AttributeError, ValueError, ZeroDivisionError and IndexError become 503; other errors stay visible"
  - "k accepts 1 to 9 ASCII digits with a value from 1 to 20; empty k gives 400, leading zeros are accepted (05 is 5), nothing is clamped"
  - "search() does not validate limit; the API is the only caller that passes it"
requirements-completed: [API-001]
status: complete
---

# Phase 13 Plan 02: Bad requests and unusable index Summary

`GET /api/search` now answers 400 for a bad `q` or `k`, 503 with the fixed `INDEX_UNAVAILABLE` text for any unusable index, and serves up to 20 results through `k`, while `mnv search` still prints at most 5.

Requirement text for API-001 is in `openspec/changes/add-web-ui/specs/api/spec.md`.

## Tasks

| Task | Name | Commit |
| ---- | ---- | ------ |
| 1 | 503 for a missing or damaged index | 7922bbf |
| 2 | 400 for a missing, empty or blank q; no match gives 200 [] | 284f200 |
| 3 | k limits the results; bad k gives 400; search(limit) | f463809 |

## Red runs

- Task 1: `uv run pytest tests/test_api.py -q` before the change: 15 failed, 7 passed. The 14 damaged states failed except `json_object_empty` (already covered by the 13-01 version check), plus the start test and the lazy test.
- Task 2: `uv run pytest tests/test_api.py -q` before the change: collection error, `BAD_QUERY` could not be imported (1 error). The no-match cases pin D-03 and passed once `BAD_QUERY` existed, as the plan expected.
- Task 3: `uv run pytest tests/test_search.py -q` before the change: 2 failed (TypeError, unexpected keyword `limit`), 24 passed. `tests/test_api.py` gave a collection error, `BAD_K` could not be imported.

## k rules chosen (Claude's discretion)

- `k` is declared as optional text, so FastAPI never gives 422.
- Accepted: 1 to 9 ASCII digits (`[0-9]{1,9}`) whose value is 1 to 20. `05` is 5.
- Rejected with 400: empty `k=`, `0`, `-1`, `21`, `abc`, `1_0`, `5.0`, ` 5`, `+5`, the Arabic-Indic digit U+0665, and a string of 5000 nines. No clamping.
- Check order: q, then k, then the index.

## Verification

- `uv run pytest -q`: 209 passed (166 after 13-01, 182 after Task 1, 189 after Task 2).
- `uv run pytest tests/test_api.py tests/test_search.py tests/test_cli_search.py -q`: 82 passed. `-k "k_"`: 17 passed. `-k bad_q`: 6 passed. `-k unavailable`: 16 passed. `-k lazy`: 1 passed. `-k no_match`: 2 passed.
- `tests/test_search.py::test_results_are_capped_at_max_results` and `tests/test_cli_search.py`: 10 passed (CLI still at most 5).
- `uv run ruff check .`: All checks passed!
- `uv sync --locked`: exit 0. `test ! -e index`: true.
- `git diff --quiet 3830f1d -- src/mnv/cli.py openspec/`: exit 0.
- Outside `.planning/`, exactly 9 files differ from 3830f1d (pyproject.toml, src/mnv/api.py, src/mnv/index.py, src/mnv/search.py, tests/test_api.py, tests/test_console_script.py, tests/test_index.py, tests/test_search.py, uv.lock).
- `git diff --numstat 3830f1d -- tests/test_search.py`: 24 added, 0 deleted; no existing test changed.

## Deviations from Plan

None - plan executed as written. The Arabic-Indic digit test id uses the escape `"٥"` so the source stays ASCII.

## Known Stubs

None.

## Threat Flags

None beyond the plan's threat model. All 400 and 503 details are module constants; the 503 is raised `from None`.

## Self-Check: PASSED

- src/mnv/api.py, src/mnv/search.py, tests/test_api.py, tests/test_search.py: found.
- Commits 7922bbf, 284f200 and f463809: found in HEAD history.
