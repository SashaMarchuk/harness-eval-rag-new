---
phase: 35-readers
plan: "06"
status: complete
subsystem: store
tags: [ing-002, src-007, src-008, src-009, duckdb, layers, semantic, unknown-display]

requires:
  - phase: 35-01
    provides: "display_speaker and format_time(None) for Unknown and --:--:--"
  - phase: 35-02
    provides: "parse_transcript_bytes, EmptyTranscriptError, Transcript.date"
  - phase: 35-04
    provides: "WebVTT, SRT and Whisper readers inside parse_transcript_bytes"
provides:
  - "store.ingest on parse_transcript_bytes with the error 'cannot read <file>: no utterances'"
  - "nullable speaker, start and duration columns; in-place DROP NOT NULL relax of older stores inside the write transaction"
  - "null-tolerant build_layers order and duration; MeetingItem.date from the reader"
  - "mnv semantic labels built with display_speaker (Unknown) and times through format_time (--:--:--)"
affects: [35-07, 35-08]

actuals:
  tokens: 7333   # chars/4 over the realized diff (29,332 chars)
  tasks: 3
  commits: 6
plan_head_before: 47bf0e39b062fc90562a3af3dd7f0ead15c4f9aa
plan_head_after: 3e03a9023b2e89a5724bae75cd91e4f42f9235dd

tech-stack:
  added: []
  patterns:
    - "Schema relax runs inside the existing write transaction, after the metadata checks and before any insert, and only for columns information_schema reports as NOT NULL"
    - "Display labels for null speakers are built in Python, never in SQL, because a SQL list join drops NULL elements"

key-files:
  created: []
  modified:
    - src/mnv/store.py
    - src/mnv/layers.py
    - src/mnv/semantic.py
    - tests/test_cli_semantic.py
    - tests/test_store.py
    - tests/test_cli_ingest.py
    - tests/test_layers.py
    - tests/test_meeting_layer.py
    - tests/test_mcp_fetch_payload.py

key-decisions:
  - "35-D09 implemented: store.py calls parse_transcript_bytes(raw, filename=source.name, meeting_id=source.stem); the SHA-256 is still over the same raw bytes"
  - "35-D17 implemented: an existing store drops NOT NULL on the five speaker and time columns in its write transaction; FORMAT_VERSION stays 1"
  - "35-06: build_layers sorts by start only when every kept utterance is timed; otherwise source order"
  - "35-06: MeetingItem.date is Transcript.date when set, else the meeting-id date prefix"

patterns-established:
  - "A rewritten test cites the requirement that forces the change in a comment or docstring"

requirements-completed: [ING-002, SRC-007, SRC-008, SRC-009]  # DuckDB side only; REQUIREMENTS.md tick held because plans 35-07 and 35-08 also declare these IDs

duration: 9min
completed: 2026-12-13
---

# Phase 35 Plan 06: DuckDB store, layers and mnv semantic on the new readers Summary

**`mnv ingest` now reads every `.txt` and `.vtt` through `parse_transcript_bytes`. DuckDB keeps NULL for a missing speaker or time. `mnv semantic` shows these as `Unknown` and `--:--:--`. A store made before this phase is relaxed in place inside the same write transaction, and its format version stays 1.**

## Performance

- **Duration:** about 9 min (17:15 to 17:24 UTC)
- **Tasks:** 3
- **Files modified:** 9 (3 source, 6 test)

## Accomplishments

- `store.py` reads transcripts with `parse_transcript_bytes` (35-D09). A UTF-16 file with a BOM now ingests (SRC-007). A blank-only or title-only file stops with `cannot read <file>: no utterances` (SRC-009, 35-D07).
- New stores declare `meetings.duration_seconds`, `segments.start_seconds`, `segments.last_start_seconds`, `utterances.speaker` and `utterances.start_seconds` without NOT NULL.
- An existing store gets `ALTER TABLE ... ALTER COLUMN ... DROP NOT NULL` for each of those five columns. This runs after the metadata checks and before the first insert, in the same transaction. A failed ingest rolls back the schema change together with the rows. A store that is already relaxed does no schema work.
- `build_layers` keeps the source order when any kept utterance has no time. When all are timed, the old stable time order holds. `duration_seconds` is the largest known start, or None.
- `MeetingItem.date` comes from the reader (header date, then file name, then Drive time). A hand-built transcript without a date keeps the meeting-id fallback.
- `semantic.py` no longer uses `array_to_string`. It builds segment labels by joining `display_speaker(s)` with `, `, and utterance labels with `display_speaker(speaker)`. `SemanticHit.speaker` and `.speakers` stay raw, so MCP returns `null`.
- `src/mnv/cli.py` was not edited. The end-to-end test proves that `_run_semantic` prints `Unknown` and `--:--:--` without a change.

## Note for users: rebuild a store to re-parse unchanged files

The next `mnv ingest` relaxes an existing store, but it skips files whose SHA-256 is unchanged. Those files keep the result of the old reader (for example the string `Unknown` as a speaker, or dropped paragraph lines) until the store is rebuilt. To re-parse every file with the new readers, delete the store (`index/layers.duckdb` by default) and run `mnv ingest` again (35-D17).

## Task Commits

1. **Task 1 (tracer): reader nulls from mnv ingest to mnv semantic**
   - RED `d26d920` (test): ING-002 end-to-end test
   - GREEN `48f0c5d` (feat): parse_transcript_bytes in the store, nullable new schema, null-tolerant layers and semantic labels
2. **Task 2: older stores accept null rows inside the write transaction**
   - RED `0f76f2c` (test): old-DDL store tests and the reader-driven rewrites
   - GREEN `0984fa7` (feat): in-place DROP NOT NULL relax
3. **Task 3: meeting metadata from the reader**
   - RED `7bedf5c` (test): header date, null metadata, order and MCP null tests
   - GREEN `3e03a90` (feat): MeetingItem.date from Transcript.date

Tracer feedback gate (interactive, end-of-phase mode, automated verify): the Task 1 verify command was re-run after GREEN and passed (25 passed). Expansion to Task 2 went ahead.

## TDD Gate Compliance

- **RED Task 1:** `tests/test_cli_semantic.py::test_reader_nulls_flow_from_ingest_to_semantic` exited 1 (junit). `gsd_run check tdd-red-evidence` returned `RED_EVIDENCE_OK`. Semantic assessment: the target ran and failed on its first planned assertion. `mnv ingest` exited 1 with `notes.txt: no nonblank utterances`, because the old `parse_txt` drops paragraph lines. No setup or collection fault.
- **GREEN Task 1:** `48f0c5d`; `tests/test_cli_semantic.py` 25 passed.
- **RED Task 2:** target `tests/test_store.py::test_pre_phase_store_accepts_null_rows_without_a_format_change`, exit 1, `RED_EVIDENCE_OK`. Semantic assessment: the old-DDL store refused the first NULL row (`NOT NULL constraint failed: meetings.duration_seconds`). The rollback test failed for the same reason. The rewritten SRC-009, 35-D09 and 35-D15 cases passed at RED, because Task 1 had switched the reader. They are rewrites of existing tests, not new behaviour.
- **GREEN Task 2:** `0984fa7`; `tests/test_store.py tests/test_cli_ingest.py` 76 passed.
- **RED Task 3:** target `tests/test_meeting_layer.py::test_meeting_date_comes_from_the_reader[header-date-wins]`, exit 1, `RED_EVIDENCE_OK`. Semantic assessment: it failed on the planned SRC-008 assertion (`'2026-11-03' == '2026-11-10'`). The null-metadata, order and MCP-null tests passed at RED because Task 1 built that behaviour. They pin it.
- **GREEN Task 3:** `3e03a90`; the three Task 3 test files 50 passed.
- **REFACTOR:** not needed.

## Rewritten tests and the requirement that forced each change

| Test | Old assertion or input | New assertion or input | Forced by |
|------|------------------------|------------------------|-----------|
| `test_store.py::test_unchanged_ingest_does_not_parse_construct_or_write` | patches `store.parse_txt` | patches `store.parse_transcript_bytes`; same assertions | 35-D09 |
| `test_store.py::test_later_invalid_input_rolls_back_edited_meeting` | `z-invalid.txt: no nonblank utterances` | `cannot read z-invalid.txt: no utterances`; rollback assertion kept | SRC-009 |
| `test_cli_ingest.py::test_bad_input_leaves_no_partial_import[no-utterances-*]` | detail `no nonblank utterances` | detail `cannot read empty.txt: no utterances` | SRC-009 |
| `test_cli_ingest.py::test_bad_input_leaves_no_partial_import[database-*]` | WebVTT cue with 17-digit hours overflows BIGINT | Whisper JSON with start 1e19 s overflows BIGINT; same `cannot write layer store` detail and rollback | 35-D15 (WebVTT hours bounded to 9 digits), SRC-005 (Whisper JSON read from any file) |
| `test_mcp_fetch_payload.py::quoted_transcript_store` (fixture) | 13 cues all `<v Omar>` | speakers alternate Omar and Priya; still 13 utterances, every assertion kept | SRC-007 (consecutive same-speaker cues under 2 s apart merge) |

New tests:
- `test_cli_semantic.py::test_reader_nulls_flow_from_ingest_to_semantic` (ING-002 end to end; NULL rows in DuckDB)
- `test_store.py::test_pre_phase_store_accepts_null_rows_without_a_format_change` (ING-002, 35-D17)
- `test_store.py::test_failed_ingest_leaves_a_pre_phase_store_unchanged` (ING-002 interrupted write, T-35-13; rows and NOT NULL schema both unchanged)
- `test_store.py::test_relaxed_store_does_no_schema_work` (35-D17)
- `test_cli_ingest.py::test_ingest_reads_utf16_with_bom` (SRC-007)
- `test_cli_ingest.py::test_blank_only_file_is_refused_by_name` (SRC-009)
- `test_layers.py::test_any_untimed_utterance_keeps_source_order` (ING-002)
- `test_meeting_layer.py::test_meeting_date_comes_from_the_reader` (SRC-008)
- `test_meeting_layer.py::test_null_speakers_and_times_stay_null_in_meeting_metadata` (ING-002, 35-D04)
- `test_mcp_fetch_payload.py::test_fetch_payload_returns_null_speaker_and_time` (ING-002, 35-D04)

No test function was dropped. Every `def test_` name of the plan base (`47bf0e3`) is still present in the six changed test files.

## Decisions Made

- The relax runs after the store_info checks (embedder, format version, dimension). An incompatible store is refused before any schema work.
- `test_relaxed_store_does_no_schema_work` records every statement and asserts that no `ALTER` runs on a store that already allows NULL.
- A segment's `start_seconds` and `last_start_seconds` are its first and last member's start, as before. In a mixed segment these can be NULL. Nothing is invented.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Test not listed] `test_cli_ingest.py` `database` case needed a new input**
- **Found during:** full suite after Task 1 GREEN
- **Issue:** the new WebVTT reader bounds hours to 9 digits (35-D15). The 17-digit-hour cue became one speakerless, untimed utterance, and the ingest succeeded.
- **Fix:** the case writes Whisper JSON with a start of 1e19 s into `z-invalid.vtt`. It still overflows BIGINT and gives `cannot write layer store`. Every assertion is kept.
- **Files modified:** `tests/test_cli_ingest.py`
- **Commit:** `0f76f2c`

**2. [Rule 1 - Test not listed] `quoted_transcript_store` fixture merged into one utterance**
- **Found during:** full suite after Task 1 GREEN
- **Issue:** the fixture's 13 cues were all `<v Omar>` with out-of-order times. SRC-007 merges consecutive same-speaker cues under 2 s apart, and a negative gap counts. The store held one utterance, so `reordered_transcript_store` failed its own guards.
- **Fix:** speakers alternate between Omar and Priya. The fixture yields 13 utterances again, and every assertion is kept.
- **Files modified:** `tests/test_mcp_fetch_payload.py`
- **Commit:** `7bedf5c`

Between `48f0c5d` and `0f76f2c`, six tests in `test_store.py` and `test_cli_ingest.py` and two in `test_mcp_fetch_payload.py` were red. Task 2 and Task 3 RED commits fixed them, as planned (the 35-05 pattern).

---

**Total deviations:** 2 auto-fixed (2 tests not listed). **Impact:** only test files listed in the plan changed.

## Verification

- `uv run --offline --frozen pytest -q tests/test_cli_semantic.py`: 25 passed.
- `uv run --offline --frozen pytest -q tests/test_store.py tests/test_cli_ingest.py`: 76 passed.
- `uv run --offline --frozen pytest -q tests/test_layers.py tests/test_meeting_layer.py tests/test_mcp_fetch_payload.py`: 50 passed.
- `grep -c 'parse_transcript_bytes' src/mnv/store.py`: 2. `grep -v '^[[:space:]]*#' src/mnv/semantic.py | grep -c 'array_to_string'`: 0. `grep -c 'DROP NOT NULL' src/mnv/store.py`: 1.
- Full gate: `uv run --offline --frozen pytest -q`: 1435 passed, 4 deselected (the retrieval eval in `tests/eval` is included and passes). `uv run --offline --frozen ruff check .`: All checks passed.

## Known Stubs

None.

## Threat Flags

None. The schema relax (T-35-13) runs inside the existing write transaction, and `test_failed_ingest_leaves_a_pre_phase_store_unchanged` proves the rollback. `test_transcript_control_characters` (T-35-14) passes unchanged.

## Next Phase Readiness

- Plan 35-07 turns the old helpers into thin wrappers and adds DOCX. `store.py` no longer imports `parse_txt` or `parse_vtt`.
- The PR needs a screenshot of the changed page (PRC-001), as plan 35-01 noted. This plan changed no page.

## Self-Check: PASSED

- Commits found in HEAD: d26d920, 48f0c5d, 0f76f2c, 0984fa7, 7bedf5c, 3e03a90.
- All nine modified files exist. `tests/test_no_local_paths.py` passes in the full gate.
