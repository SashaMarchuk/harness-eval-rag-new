---
phase: 13-search-api-ticket-20-api-001
plan: 01
subsystem: api
tags: [fastapi, starlette, httpx2, bm25, index-format]
requires: []
provides:
  - "GET /api/search served by mnv.api.create_app(index_dir)"
  - "Index format 2 with a title per meetings row"
affects: [13-02, WEB-001, WEB-003]
actuals:
  tokens: 2800
  tasks: 2
  commits: 2
plan_head_before: 8ff04a3ed8f9d659031557d066956effbbb79000
plan_head_after: 08b79115ea2c627feb70f4c904739af4671fcba0
tech-stack:
  added: [fastapi 0.165.2, starlette 1.10.0, httpx2 2.18.0 (dev)]
  patterns: ["app factory create_app(index_dir) with no module-level app", "index loaded on every request"]
key-files:
  created: [src/mnv/api.py, tests/test_api.py]
  modified: [src/mnv/index.py, tests/test_index.py, tests/test_console_script.py, pyproject.toml, uv.lock]
key-decisions:
  - "FORMAT_VERSION is 2; the API answers 503 for any other version, the CLI still reads old indexes"
  - "The title fallback (meeting id) is applied only in result_fields; the index stores Transcript.title as read"
  - "Test client is httpx2 (the one starlette.testclient imports first); no httpx fallback needed"
requirements-completed: [API-001]
status: complete
---

# Phase 13 Plan 01: Search API endpoint Summary

`GET /api/search?q=...` serves six-field results (meeting_id, title, speaker, start_seconds, time, snippet) from the saved BM25 index, with titles stored in a format-2 index and a fixed 503 for old indexes.

Requirement text for API-001 is in `openspec/changes/add-web-ui/specs/api/spec.md`.

## Tasks

| Task | Name | Commit |
| ---- | ---- | ------ |
| 1 | Tracer: charged twice returns the weekly sync first | 7a88fdc |
| 2 | Titles from the saved index, meeting-id fallback, old index gives 503 | 08b7911 |

## Dependencies

- Dependency string written by `uv add`: `fastapi>=0.165.2`.
- Dev group gained `httpx2>=2.18.0`. The httpx fallback was not needed.
- Versions: fastapi 0.165.2, starlette 1.10.0, httpx2 2.18.0.
- `uv.lock` source check printed `lock-ok 0.165.2 httpx2 2.18.0` (fastapi, starlette and httpx2 all from https://pypi.org/simple).
- Starlette probe `'httpx2' in sys.modules` after importing `starlette.testclient` printed `True`.
- `uv sync --locked` exits 0.

## Red runs

- Task 1: `uv run pytest tests/test_api.py -q` before `src/mnv/api.py` existed: `ModuleNotFoundError: No module named 'mnv.api'`, 1 error in collection.
- Task 2: `uv run pytest tests/test_api.py` failed on `ImportError: cannot import name 'INDEX_UNAVAILABLE'`. `tests/test_index.py` alone gave 4 failed, 9 passed (statistics, params, given titles, folder titles).

## Verification

- `uv run pytest -q`: 166 passed (158 before, 159 after Task 1).
- `uv run pytest tests/test_index.py tests/test_api.py tests/test_cli_index.py -q`: 35 passed.
- `uv run ruff check .`: All checks passed!
- `test ! -e index`: true. `git diff 3830f1d -- src/mnv/cli.py openspec/ tests/test_cli_index.py`: empty.
- Old-shape asserts updated with equal strength: `tests/test_console_script.py` line 23 (1 line removed), `tests/test_index.py` lines 75, 76, 85, 90 (4 lines removed). No test removed or weakened.

## Deviations from Plan

None - plan executed as written. Small notes:

- The em dash in the expected titles in `tests/test_api.py` is written as the escape `—`, not the literal character. The value is the same.
- State files `.planning/STATE.md` and `.planning/state.json` (left modified by the orchestrator) are in the metadata commit.

## Notes for later

- Indexes built before this plan must be rebuilt with `mnv index <folder>`. The API gives 503 for them; the CLI still reads them.
- `q` missing or empty is not handled yet (a request without `q` fails inside `search`). Plan 13-02 adds the 400 rules and the 503 cases for missing and damaged indexes.
- Follow-up ticket suggestion: a command that starts the server (needs an ASGI server package). Out of scope here (research A5).

## Known Stubs

None.

## Threat Flags

None beyond the plan's threat model. The 503 detail is the constant `INDEX_UNAVAILABLE`; `FastAPI(...)` is created without `debug`.

## Self-Check: PASSED

- src/mnv/api.py, tests/test_api.py: found.
- Commits 7a88fdc and 08b7911: found in HEAD history.
