---
phase: 38-store-format-2-windows-and-segments
plan: 01
subsystem: database
tags: [duckdb, layers, windows, segments, bm25-terms, mcp]

requires:
  - phase: 35-readers
    provides: Transcript.header, Utterance.end_seconds, parse_transcript_bytes
provides:
  - "mnv.windows: LayerSettings defaults, token_count, Record, Window, build_windows, unit_text, window_header"
  - "mnv.terms: fold, keyword_tokens, term_rows (SEM-002 build)"
  - "mnv.layers.MeetingLayers and build_meeting_layers(meeting_id, transcript, embedder, settings)"
  - "_boundaries(scores, max_windows)"
  - "store format 2: windows, terms, term_docs tables, five store_info keys, format refusal, meeting-keyed deletes"
  - "describe_schema lists all seven tables with column descriptions"
affects: [38-02, 38-03, 38-04, 38-05, 38-06, 38-07, 38-08, phase-39, phase-40]

actuals:
  tokens: 17168
  tasks: 4
  commits: 5
plan_head_before: a2191d3742eb0aa53ace561afda9a42cfd2b2e60
plan_head_after: 96996412fd8d32569e2a8c1cda9c7e6c76cc96d2

tech-stack:
  added: []
  patterns:
    - "Layer build returns a MeetingLayers NamedTuple; callers use attributes"
    - "terms rows are deleted through the term_docs meeting-id subselect, never by id prefix"
    - "Store format check runs first inside the open transaction; refusal closes without commit"

key-files:
  created:
    - src/mnv/windows.py
    - src/mnv/terms.py
  modified:
    - src/mnv/layers.py
    - src/mnv/store.py
    - src/mnv/mcp_query.py
    - tests/test_cli_ingest.py
    - tests/test_layers.py
    - tests/test_meeting_layer.py
    - tests/test_layers_model.py
    - tests/test_store.py
    - tests/test_mcp_query.py
    - tests/test_cli_semantic.py

key-decisions:
  - "38-01: the LayerSettings default of build_meeting_layers is the module constant DEFAULT_SETTINGS, because ruff B008 forbids a call in an argument default"
  - "38-01: format refusal text is 'unsupported layer store format <found>: delete <path> and rebuild it with mnv ingest'; <found> is 'unknown' when the key is missing"
  - "38-01: the terms insert has no empty-list guard, because every window header yields tokens ('no date' or the ISO date)"

patterns-established:
  - "assert_records in tests/test_layers.py checks every LAY-001, LAY-005 and LAY-006 invariant of one meeting; reuse it for new layer tests"
  - "_meeting_rows in tests/test_store.py collects one meeting's rows in all seven tables, finding terms through term_docs"

requirements-completed: [STO-001, STO-002, LAY-001, LAY-002, LAY-003, LAY-004, LAY-005, LAY-006, SEM-002]

coverage:
  - id: D1
    description: "mnv ingest data writes a format 2 store: three exact output lines, five store_info keys, 3 meetings, 28 utterances, 3 windows, 3 segments, 37 term_docs rows"
    requirement: STO-001
    verification:
      - kind: integration
        ref: "tests/test_cli_ingest.py#test_ingest_sample_writes_format_2_store"
        status: pass
      - kind: integration
        ref: "tests/test_store.py#test_reopened_store_has_exact_schema_and_layer_records"
        status: pass
    human_judgment: false
  - id: D2
    description: "A format 1 store is refused with one delete-and-rebuild line, before any model load, with its bytes unchanged"
    requirement: STO-001
    verification:
      - kind: integration
        ref: "tests/test_store.py#test_old_store_refusal_leaves_bytes_unchanged"
        status: pass
      - kind: integration
        ref: "tests/test_store.py#test_old_store_is_refused_before_any_model_load"
        status: pass
      - kind: integration
        ref: "tests/test_cli_ingest.py#test_existing_store_rejects_incompatible_metadata"
        status: pass
    human_judgment: false
  - id: D3
    description: "Re-ingest is idempotent and replaces only a changed meeting in every table; meeting a#b is spared when a is re-ingested"
    requirement: STO-002
    verification:
      - kind: integration
        ref: "tests/test_cli_ingest.py#test_ingest_sample_twice_preserves_all_rows"
        status: pass
      - kind: integration
        ref: "tests/test_store.py#test_reingest_replaces_only_the_edited_meeting"
        status: pass
      - kind: integration
        ref: "tests/test_store.py#test_reingest_spares_meeting_whose_id_extends_another"
        status: pass
      - kind: integration
        ref: "tests/test_store.py#test_later_invalid_input_rolls_back_edited_meeting"
        status: pass
    human_judgment: false
  - id: D4
    description: "Turn windows with overlap, window header and text, segments over windows with the unit-mean embedding and the segment_max_windows limit"
    requirement: LAY-006
    verification:
      - kind: unit
        ref: "tests/test_layers.py#test_sample_records"
        status: pass
      - kind: unit
        ref: "tests/test_layers.py#test_long_meeting"
        status: pass
      - kind: unit
        ref: "tests/test_layers.py#test_long_segment_split"
        status: pass
      - kind: unit
        ref: "tests/test_layers.py#test_overlap_turn_is_cited_by_both_windows"
        status: pass
      - kind: unit
        ref: "tests/test_layers_model.py#test_sample_meeting_model_segments (-m model)"
        status: pass
    human_judgment: false
  - id: D5
    description: "Meeting layer facts on format 2: weekly sync title, date, participants, duration 260 and summary; WebVTT title; D-13 duration"
    requirement: LAY-003
    verification:
      - kind: unit
        ref: "tests/test_meeting_layer.py#test_weekly_meeting"
        status: pass
      - kind: unit
        ref: "tests/test_meeting_layer.py#test_webvtt_meeting"
        status: pass
      - kind: unit
        ref: "tests/test_meeting_layer.py#test_duration_is_last_timed_start_in_record_order"
        status: pass
    human_judgment: false
  - id: D6
    description: "describe_schema lists all seven tables with live counts and a one-line description per column; mnv semantic works on format 2"
    verification:
      - kind: integration
        ref: "tests/test_mcp_query.py#test_catalogue_describes_every_store_table"
        status: pass
      - kind: integration
        ref: "tests/test_mcp_query.py#test_schema_lists_the_layers"
        status: pass
      - kind: integration
        ref: "tests/test_cli_semantic.py#test_global_scores_before_rounding"
        status: pass
    human_judgment: false

duration: 18min
completed: 2026-12-14
status: complete
---

# Phase 38 Plan 01: Store format 2, windows and segments Summary

**`mnv ingest` now writes a DuckDB store in format 2. Each meeting gets 200-token turn windows with headers, topic segments built over those windows (the segment vector is the unit mean of its window vectors), and SEM-002 keyword rows in the `terms` and `term_docs` tables. Format 1 stores are refused, and the MCP catalogue describes every table.**

## Performance

- **Duration:** 18 min
- **Started:** 2026-12-14T05:37:02Z
- **Completed:** 2026-12-14T05:55:32Z
- **Tasks:** 4
- **Files modified:** 12 (2 created)

## Accomplishments
- New pure modules. `mnv.windows` holds the `LayerSettings` defaults, the token count with the CJK rule, turns, greedy windows with overlap, and the window header. `mnv.terms` holds the accent fold, keyword tokens and term rows.
- `build_meeting_layers` returns `MeetingLayers` and makes exactly three embed calls per meeting, in the order utterances, windows, meeting. Segments come from `_boundaries(scores, max_windows)` over the window vectors. The duration follows D-13 (start of the last timed utterance in record order).
- Store format 2 has these parts:
  - the STO-001 tables plus `term_docs`, and five `store_info` keys;
  - a format refusal before any embedder check or model load;
  - meeting-keyed deletes, with terms deleted through `term_docs`;
  - the output line `<id>: <u> utterances, <w> windows, <s> segments`.
- The MCP `describe_schema` lists meetings, segments, windows, utterances, terms, term_docs and store_info, with every column described.

## Sample store facts (requested by the plan output)

- Window token totals (`token_count(window.text)`, header excluded):
  - weekly sync: **187**
  - product review: **112**
  - incident retro: **102**

  Each meeting is therefore one window and one segment.
- Exact `terms` row count of the `data/` sample store with the hash embedder: **999**. The per-meeting counts are weekly sync 452, product review 286 and incident retro 261.
- `term_docs` rows: **37** (28 utterances, 3 windows, 3 segments, 3 meetings).

## Task Commits

1. **Task 1: Tracer, `mnv ingest data` writes format 2** - `c05a70b` (feat)
2. **Task 2: Layer tests on format 2** - `fc49cea` (test)
3. **Task 3: Store tests on format 2** - `8327765` (test)
4. **Task 4: MCP catalogue and semantic counts** - `65935a7` (test, RED), `9699641` (feat, GREEN)

**Plan metadata:** see the docs commit after this SUMMARY.

## TDD Gate Compliance

- **Task 4 (full cycle):**
  - RED was `65935a7`. `tests/test_mcp_query.py::test_catalogue_describes_every_store_table` failed. The classifier verdict on the JUnit report was `RED_EVIDENCE_OK` (`target_test_failed`).
  - Semantic assessment: the target ran and failed because `schema_catalogue` raised `KeyError` for a format 2 column that had no description. That is exactly the missing behaviour, not a collection or fixture fault.
  - GREEN was `9699641`.
- **Tasks 2 and 3 (test-only, no separate RED):** the plan puts the implementation in the Task 1 tracer, so these tests were written after the code. RED was the state at `c05a70b`:
  - `tests/test_layers.py` and `tests/test_layers_model.py` failed at collection (`ImportError: build_layers`).
  - `tests/test_meeting_layer.py` failed 20 tests (3-tuple unpacks).
  - `tests/test_store.py` failed 6 tests.

  The new tests passed on their first run. As a substitute for RED, `test_reingest_spares_meeting_whose_id_extends_another` was mutation-checked: an `item_id LIKE meeting_id || '#%'` delete made it fail, and `store.py` was then restored.
- Task 1 is a `type="tracer"` task, so it has no RED/GREEN pair. Its new test `test_ingest_sample_writes_format_2_store` did not exist at HEAD.

## Files Created/Modified
- `src/mnv/windows.py` - LAY-004/LAY-005 windows and the LayerSettings defaults (D-01 home)
- `src/mnv/terms.py` - SEM-002 fold, keyword tokens, term rows
- `src/mnv/layers.py` - WindowItem, MeetingLayers, segments over windows, D-13 duration; `build_layers` removed
- `src/mnv/store.py` - format 2 schema, check order, meeting-keyed deletes, output line; relax helper removed
- `src/mnv/mcp_query.py` - column descriptions for all seven tables
- `tests/test_cli_ingest.py`, `tests/test_store.py`, `tests/test_layers.py`, `tests/test_meeting_layer.py`, `tests/test_layers_model.py`, `tests/test_mcp_query.py`, `tests/test_cli_semantic.py` - format 2 assertions

## Decisions Made
- `DEFAULT_SETTINGS = LayerSettings()` is the default of `build_meeting_layers`, because ruff B008 forbids `LayerSettings()` in the signature. The behaviour is the same as the planned signature.
- The refusal line names the found value (`unknown` when the key is missing) and the store path.
- `test_relaxed_store_does_no_schema_work` was kept and renamed in its docstring only: a changed file in a format 2 store replaces rows with no `ALTER`. It still holds after the relax helper is gone, so dropping it would have weakened the suite.
- In `test_layers.py`, the long-meeting tests use speakerless 120-token turns (one window each, no similarity dip). They check that `segment_max_windows` drives the split. A `LayerSettings(segment_max_windows=6)` case shows that the setting is wired through.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 2 - Missing Critical] `snapshot()` and `_stored_rows()` use `ORDER BY ALL`**
- **Found during:** Task 1 and Task 3
- **Issue:** `ORDER BY 1` sorts `terms` and `term_docs` by `item_type` only. Their row order would then not be fixed, and the idempotency and rollback comparisons could flake.
- **Fix:** both helpers order by every column.
- **Files modified:** `tests/test_cli_ingest.py`, `tests/test_store.py`
- **Committed in:** `c05a70b`, `8327765`

**2. [Rule 2 - Strength] Additional layer assertions**
- **Found during:** Task 2
- **Issue:** with one segment per sample meeting, `assert_records` would never see a multi-window or multi-segment meeting (Pitfall 1).
- **Fix:** `test_long_meeting` builds 7 to 19 windows and 1 to 3 segments through `build_meeting_layers`. `test_overlap_turn_is_cited_by_both_windows` covers an utterance that two windows cite. `test_weekly_meeting` asserts exactly 3 embed calls.
- **Files modified:** `tests/test_layers.py`, `tests/test_meeting_layer.py`
- **Committed in:** `fc49cea`

---

**Total deviations:** 2 auto-fixed (2 missing critical/strength). **Impact on plan:** tests only; no scope added.

## Issues Encountered
- Plan-level `uv run pytest -q` result: `6 failed, 1717 passed, 4 deselected, 2 errors`. Every failure is in a file that plan 38-02 owns:
  - FAILED `tests/test_mcp_fetch_payload.py::test_fetch_payload_plain_item`, `::test_fetch_payload_parent_chain`
  - ERROR `tests/test_mcp_fetch_payload.py::test_fetch_payload_stored_child_order`, `::test_fetch_payload_boundary_relations`
  - FAILED `tests/test_mcp_retrieval.py::test_fetch_plain`, `::test_fetch_parent_chain`, `::test_fetch_meeting_segments`, `::test_fetch_edges_and_order`

  Causes, read from `CI=1 uv run pytest -vv` output:
  - The four fetch failures (`test_fetch_payload_plain_item`, `test_fetch_payload_parent_chain`, `test_fetch_plain`, `test_fetch_parent_chain`) have the same cause. The expected item comes from `SELECT * EXCLUDE (embedding)` and holds the new columns `window_ids`, `end_seconds` and `source_line`. `mcp_fetch` still returns the format 1 column list, so those keys are missing (RESEARCH Pitfall 9).
  - The two fixture ERRORs fail the `reordered_transcript_store` precondition `assert ["Omar's ordering#u0042#s01"] != ["Omar's ordering#u0042#s01"]`. Its 13-cue fixture is now one window and so one segment, but the fixture needs stored segment ids that differ from the rebuilt ones.
  - `test_fetch_meeting_segments` fails `assert (1 > 1)` (D-08: the weekly sync now has one segment). `test_fetch_edges_and_order` fails on the same missing fetch columns.

  Plan 38-02 fixes both groups in the same wave.
- One earlier full run also failed `tests/test_command_provider.py::test_timed_out_invocation_preserves_other_active_slot`. It passed 5 of 5 times alone, and the final full run did not reproduce it. It imports no store code, so it is logged in `deferred-items.md` as a timing flake.
- `uv run ruff check .` passes, and `uv run pytest -m model -q` (all 4 model tests) passes with cached weights. `tests/test_no_local_paths.py` passes on the final HEAD.

## Requirements Status

`requirements-completed` copies the plan's nine IDs, as the template asks. In `REQUIREMENTS.md`, though, only **LAY-003** (meeting layer) is ticked. `requirements.ready-ids` blocked the other eight (STO-001, STO-002, LAY-001, LAY-002, LAY-004, LAY-005, LAY-006, SEM-002), because sibling plans 38-02 to 38-08 also declare them and have no SUMMARY yet. They are ticked when the last declaring plan finishes.

## Known Stubs

| File | Line | Stub | Resolved by |
|------|------|------|-------------|
| `src/mnv/layers.py` | `source_line=None` in `build_meeting_layers` | `utterances.source_line` is always NULL; the readers do not carry the line yet (D-02) | plan 38-05 (after 38-03 adds `Utterance.source_line`) |
| `src/mnv/windows.py` | `build_windows` long-turn branch | A turn over `window_max_tokens` becomes one window of its own, so it can exceed the budget | plan 38-04 (LAY-004 long-turn split) |
| `src/mnv/store.py` | `_write_store` existing-store checks | No `query_prefix`/`document_prefix` mismatch check for openai stores (STO-002 "A different prefix") | plan 38-07 |


## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- Plans 38-02 to 38-08 can build on `MeetingLayers`, `LayerSettings`, `build_windows` and the format 2 schema.
- Two pieces are left to later plans:
  - Plan 38-07 owns the STO-002 prefix-mismatch check and the accepted file types.
  - Plan 38-04 owns the long-turn split. Until then, a turn over the budget is one window of its own.

## Self-Check: PASSED

- FOUND: `src/mnv/windows.py`, `src/mnv/terms.py`
- FOUND commits: `c05a70b`, `fc49cea`, `8327765`, `65935a7`, `9699641`

---
*Phase: 38-store-format-2-windows-and-segments*
*Completed: 2026-12-14*
