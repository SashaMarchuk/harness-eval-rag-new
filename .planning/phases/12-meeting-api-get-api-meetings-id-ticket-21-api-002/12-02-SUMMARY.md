---
phase: 12-meeting-api-get-api-meetings-id-ticket-21-api-002
plan: 02
subsystem: api
tags: [fastapi, index, api-002]
requirements: [API-002]
key-files:
  created: [src/mnv/api.py, tests/test_api_meeting.py]
  modified: [src/mnv/index.py, tests/test_index.py]
completed: 2026-12-06
---

# Phase 12 Plan 02: GET /api/meetings/{meeting_id}

## What was built
- `src/mnv/index.py`: `FORMAT_VERSION = 2`. `build_index(meetings, titles=None,
  utterances=None)`; each meeting row gains `title` (raw: string, None or "") and
  `utterances` (`speaker`, `start_seconds`, `text`) in reader order, unsorted.
  `index_folder` passes both per file name.
- `src/mnv/api.py`: `create_app(index_dir: Path = DEFAULT_INDEX_DIR) -> FastAPI`
  with `GET /api/meetings/{meeting_id}`. The index is loaded per request.
  Response `{"meeting_id", "title", "utterances": [{"speaker", "start_seconds",
  "time", "text"}]}`. Title falls back to the meeting id when the stored title is
  None or "". Unknown id: 404 `{"detail": "meeting not found"}`. Missing, version-1,
  row-without-utterances or damaged index: 503 `{"detail": INDEX_UNAVAILABLE}` with
  no path or OS error text.

## Tests (ticket checks)
- Check 1: `test_known_meeting_returns_title_and_every_utterance`
- Check 2: `test_utterances_keep_transcript_order_not_time_order`
- Check 3: `test_no_such_meeting_returns_404` (2 ids)
- Check 4: `test_meeting_without_utterances_returns_empty_list`
- D-09: `test_missing_title_falls_back_to_meeting_id` (3 ids)
- 503: `test_index_unavailable_returns_503` (5 index states)
- Index: `test_meeting_rows_carry_title_and_utterances_in_reader_order`; old-shape
  asserts updated to exact new values (rows gain `title`/`utterances`, version literal 2).
- Tasks 2 and 3 were written test-first and seen failing before the code change.

## Verification
- `uv run pytest -q`: 172 passed.
- `uv run ruff check .`: All checks passed!
- `uv sync --locked`: exit 0.

## Commits
- 151d1da feat(12-02): serve a known meeting through GET /api/meetings/{meeting_id}
- b2a280a feat(12-02): 404 for unknown ids, meeting-id title fallback, order tests
- a3a8afd feat(12-02): fixed 503 for a missing, old or damaged index

## Notes
- Indexes saved before this phase must be rebuilt with `mnv index` (D-07). The
  CLI search still reads any index; only the API checks the version.
- Expected merge conflicts with phase 13 (ticket 20): src/mnv/api.py,
  src/mnv/index.py, tests/test_index.py, pyproject.toml, uv.lock,
  tests/test_console_script.py. Resolve uv.lock by re-running `uv lock`.
- No server command exists yet (no uvicorn; research A3).

## Deviations
- Executed inline by the execute-phase orchestrator (same reason as 12-01).
