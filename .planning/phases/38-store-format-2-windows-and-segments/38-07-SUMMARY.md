---
phase: 38-store-format-2-windows-and-segments
plan: 07
subsystem: database
tags: [duckdb, openai, prefixes, sto-001, sto-002, src-002, d-04, d-06]

requires:
  - phase: 38-store-format-2-windows-and-segments
    provides: "38-01 store format 2 with query_prefix and document_prefix in store_info and the format check first; 38-05 store.ingest(layers=...) and the check order format, embedder, openai_store_dimension"
provides:
  - "_write_store refuses an openai store whose document_prefix or query_prefix differs from the embed role, before the unchanged check and before any provider request (STO-002, D-04)"
  - "mnv ingest reads every SRC-002 accepted type (.txt, .vtt, .srt, .json, .docx; exact case; no leading dot) in file-name order (STO-001)"
  - "New error lines: 'store uses <key> '<stored>', but configuration sets <key> '<configured>'. delete the store to rebuild', 'no transcripts of an accepted type (.txt, .vtt, .srt, .json, .docx) in <path>', 'not an accepted transcript type: <path>'"
affects: [38-08, phase-39, phase-40]

actuals:
  tokens: 3745
  tasks: 2
  commits: 5
plan_head_before: f0c0ee8ffd9ed5b864ac7b910ec79c37a3cbd2c7
plan_head_after: f7507e774a857fe44595041c0b135ca856838518

tech-stack:
  added: []
  patterns:
    - "Every openai identity check (format, model, dimension, prefixes) runs when the existing store is opened, before the per-source loop, so an unchanged source is refused too"
    - "mnv ingest takes its accepted types from config.DEFAULT_SUFFIXES through mnv.sources.accepted; mnv index keeps its own TRANSCRIPT_SUFFIXES"

key-files:
  created: []
  modified:
    - src/mnv/store.py
    - tests/test_store.py
    - tests/test_cli_ingest.py
    - .planning/WINDOWS.md

key-decisions:
  - "38-07 (D-04): the prefix check compares store_info values with role.options.get(key, ''), document_prefix first, and prints both values with repr, so a prefix that holds a newline still gives one error line"
  - "38-07: the prefix check stays in _write_store, not in openai_store_dimension, because semantic.py and mcp_query_safety.py also call that helper; the query-side prefix refusal is not part of this plan"
  - "38-07: mnv ingest on a folder skips subfolders and files that are not regular files, as collect_transcripts did; only the suffix rule changed"

patterns-established:
  - "A refused-ingest test asserts zero provider requests, the same rows (snapshot or _stored_rows) and the same file sha256"

requirements-completed: [STO-001, STO-002]

coverage:
  - id: D1
    description: "An openai store built with document_prefix 'passage: ' and query_prefix 'query: ' refuses an ingest whose configuration sets another prefix, for an unchanged and a changed source: one error line naming the key and both values, zero provider requests (not even the probe), same rows and same file bytes"
    requirement: STO-002
    verification:
      - kind: integration
        ref: "tests/test_store.py#test_openai_store_rejects_changed_prefix_before_provider_call (4 cases)"
        status: pass
      - kind: integration
        ref: "tests/test_cli_ingest.py#test_ingest_refuses_changed_prefix_with_one_line (unchanged, changed)"
        status: pass
    human_judgment: false
  - id: D2
    description: "A format 1 store whose embedder is an openai identity gets the delete-and-rebuild line and sends no provider request (D-06)"
    requirement: STO-001
    verification:
      - kind: integration
        ref: "tests/test_store.py#test_format_1_openai_store_sends_no_request"
        status: pass
    human_judgment: false
  - id: D3
    description: "mnv ingest <folder> reads .srt, .json and .docx files in file-name order and ignores README.md, .hidden.txt, notes.TXT and a nested file"
    requirement: STO-001
    verification:
      - kind: integration
        ref: "tests/test_cli_ingest.py#test_ingest_accepted_types_from_folder"
        status: pass
    human_judgment: false
  - id: D4
    description: "mnv ingest .hidden.txt, mnv ingest README.md and an empty folder each exit 1 with one stderr line, and the store is unchanged or not created"
    requirement: STO-001
    verification:
      - kind: integration
        ref: "tests/test_cli_ingest.py#test_ingest_refuses_leading_dot_and_unaccepted_file"
        status: pass
      - kind: integration
        ref: "tests/test_cli_ingest.py#test_bad_input_leaves_no_partial_import (16 cases)"
        status: pass
    human_judgment: false
  - id: D5
    description: "mnv index keeps its .txt and .vtt list (IDX-001)"
    verification:
      - kind: unit
        ref: "tests/test_index.py#test_only_top_level_lowercase_suffixes"
        status: pass
    human_judgment: false

duration: 8min
completed: 2026-12-14
status: complete
---

# Phase 38 Plan 07: OpenAI prefix check and accepted ingest types Summary

**An openai store now refuses an ingest whose `document_prefix` or `query_prefix` differs from the store. The refusal comes before any provider request, also for unchanged files. `mnv ingest` now reads every accepted transcript type (`.txt`, `.vtt`, `.srt`, `.json`, `.docx`) and skips hidden and other files.**

## Performance

- **Duration:** about 8 min
- **Started:** 2026-12-14T07:16:54Z
- **Completed:** 2026-12-14T07:24:54Z
- **Tasks:** 2
- **Files modified:** 3 code and test files, plus `.planning/WINDOWS.md`

## Accomplishments

- `_write_store` compares the stored `document_prefix` and `query_prefix` with the embed role (D-04). It runs right after the model and dimension check. That is before the per-source unchanged check, and before `OpenAIEmbedder` is built, so no meeting text and no dimension probe leave the machine (T-38-16, T-38-17).
- The error line is `store uses document_prefix 'passage: ', but configuration sets document_prefix 'doc: '. delete the store to rebuild`.
- A format 1 store with an openai identity still gets the delete-and-rebuild line first, with zero requests (D-06).
- `mnv ingest` uses `mnv.sources.accepted(name, DEFAULT_SUFFIXES)`. Before this plan, a folder ingest read `.hidden.txt` as a meeting (T-38-18). Now it skips that file, `README.md` and `notes.TXT`, and reads `.srt`, `.json` and `.docx` files.
- `mnv index` is unchanged: `index.TRANSCRIPT_SUFFIXES` and `collect_transcripts` are as before.
- This closes entry 8 of `.planning/WINDOWS.md` (no openai prefix mismatch check). The ledger now has no open entry.

## Task Commits

1. **Task 1: Refuse a changed openai prefix before any provider call** - `d9690aa` (test, RED), `1ced054` (feat, GREEN), `e2fb075` (docs, ledger entry 8 fixed)
2. **Task 2: `mnv ingest` reads every SRC-002 accepted type** - `5986fe9` (test, RED), `f7507e7` (feat, GREEN)

**Plan metadata:** the docs commit after this SUMMARY.

## TDD Gate Compliance

- **Task 1:**
  - RED is `d9690aa`. The run was `uv run pytest tests/test_store.py tests/test_cli_ingest.py -q -k "changed_prefix or format_1_openai" --junitxml=...`: 6 failed and 1 passed.
  - The classifier gave `RED_EVIDENCE_OK` (`target_test_failed`) for the target `test_openai_store_rejects_changed_prefix_before_provider_call[document-unchanged]`.
  - Semantic assessment: the target failed with `DID NOT RAISE StoreError`, because the old code accepted the unchanged source. The CLI `unchanged` case failed with `assert 0 == 1` for the same reason. The `changed` cases failed inside the scripted transport with `unexpected provider request`: the old code sent the dimension probe. That is the leak this plan closes.
  - `test_format_1_openai_store_sends_no_request` passed at RED. The format check from plan 38-01 already runs before any embedder is built. The test pins that order for an openai store.
  - GREEN is `1ced054`: all 7 cases pass. A mutation check that dropped `query_prefix` from the loop failed both `query` cases.
- **Task 2:**
  - RED is `5986fe9`. The run was `uv run pytest tests/test_cli_ingest.py -q -k "accepted_types or leading_dot or (bad_input and empty)" --junitxml=...`: 5 failed.
  - The classifier gave `RED_EVIDENCE_OK` for the target `test_ingest_accepted_types_from_folder`.
  - Semantic assessment: the old code printed only `.hidden: 9 utterances, ...` and skipped the `.srt`, `.json` and `.docx` files. `.hidden.txt` named directly was ingested (exit 0). `README.md` gave the old line `expected a .txt or .vtt transcript`. The empty folder gave `no .txt or .vtt transcripts`.
  - GREEN is `f7507e7`: the 3 new cases pass, and all 16 cases of `test_bad_input_leaves_no_partial_import` pass.

## Files Created/Modified

- `src/mnv/store.py`:
  - the prefix loop in `_write_store`;
  - `_find_sources` uses `accepted` and `DEFAULT_SUFFIXES`, with the two new messages;
  - the unused `mnv.index` import is gone.
- `tests/test_store.py`:
  - `test_openai_store_rejects_changed_prefix_before_provider_call`, parametrized by key and by unchanged or changed source;
  - `test_format_1_openai_store_sends_no_request`;
  - `_format_1_store` takes an optional `embedder` name.
- `tests/test_cli_ingest.py`:
  - `test_ingest_refuses_changed_prefix_with_one_line`, run in process with `main` and a scripted transport;
  - `test_ingest_accepted_types_from_folder`;
  - `test_ingest_refuses_leading_dot_and_unaccepted_file`;
  - the `empty` case detail is now `no transcripts of an accepted type`.
- `.planning/WINDOWS.md`: entry 8 is `fixed`.

## Decisions Made

- The prefix check stays in `_write_store`. `openai_store_dimension` is also called by `semantic.py` and `mcp_query_safety.py`, and this plan covers ingest only.
- Both prefix values are printed with `repr`, as the plan's message shape says. A prefix that holds a newline or a tab therefore cannot split the error line.
- The folder walk keeps `is_file()`, so a subfolder named like a transcript is skipped, as before.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 2 - Strength] More test cases than the plan listed**
- **Found during:** Tasks 1 and 2
- **Issue:** some checks could pass without testing their point.
- **Fix:**
  - The store-level prefix test also asserts the file sha256 through `_file_state`. It compares the exact error text, not only the key name.
  - The folder test adds a nested `inner.txt` to check "top-level only". It also checks the stored `meeting_id` and `source_file` pairs.
  - The direct-file refusal test asserts the exact new line. A check of the exit code alone would pass at HEAD for `README.md`.
- **Files modified:** `tests/test_store.py`, `tests/test_cli_ingest.py`
- **Committed in:** `d9690aa`, `5986fe9`

**2. [Rule 3 - Bookkeeping] Ledger entry 8 closed in its own commit**
- **Found during:** Task 1
- **Issue:** the orchestrator asked this plan to close entry 8 of `.planning/WINDOWS.md`. The plan's file list does not name the ledger.
- **Fix:** `gsd-tools windows fixed 8` was run after GREEN, and the ledger was committed alone.
- **Committed in:** `e2fb075`

---

**Total deviations:** 2 (both tests or bookkeeping). **Impact on plan:** production code is as planned; no scope added.

## Verification (plan-level)

- `uv run pytest tests/test_store.py tests/test_cli_ingest.py -q -k "changed_prefix or format_1_openai"`: `7 passed`.
- `uv run pytest tests/test_cli_ingest.py -q -k "accepted_types or leading_dot"`: `3 passed`.
- `uv run pytest tests/test_cli_ingest.py tests/test_store.py tests/test_cli_index.py tests/test_index.py -q`: `129 passed`.
- Ticket check 5, embedder half: `test_backend_conflict_is_reported_before_model_construction` and `test_ingest_with_conflicting_backend_names_both_identities` pass.
- `grep -c "changed_prefix" tests/test_cli_ingest.py`: `1`.
- `grep -c "DEFAULT_SUFFIXES" src/mnv/store.py`: `4`.
- `grep -c '"\.txt", "\.vtt"' src/mnv/index.py`: `1`. `src/mnv/index.py` is not changed.
- `uv run pytest -q`: `1821 passed, 4 deselected in 121.94s`. Before this plan the count was 1811; the 10 new cases make 1821. The 4 deselected tests are the `-m model` tests.
- `uv run ruff check .`: `All checks passed!`
- No test calls a network model. Every openai test uses the scripted `openai_transport` behind a patched `httpx.Client`.

## Issues Encountered

None.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Plan 38-08 is the last plan of phase 38.
- The query side of STO-002 is outside this plan. STO-002 says a query on an openai store must also refuse a changed prefix. `semantic.py` and `mcp_query_safety.py` check only the model and dimension today. 38-CONTEXT puts the scenario "Query on an openai store" in phase 40 (`mnv find`), so phase 40 must also refuse a changed prefix.
- `requirements.ready-ids` reported STO-001 and STO-002 as ready, because no unfinished plan of phase 38 declares them. That check looks only at sibling plans, not at the spec.
  - STO-001 is ticked in `REQUIREMENTS.md`. All its scenarios are about `mnv ingest`, and they are built.
  - STO-002 stays unticked, as ING-002 did in phase 35. Its ingest part is done. Its `mnv build` part belongs to phase 39, and its query refusal on an openai store belongs to phase 40.
  - `requirements-completed` above copies the plan's list as the template asks, as 38-02 did for LAY-006.

---
*Phase: 38-store-format-2-windows-and-segments*
*Completed: 2026-12-14*

## Self-Check: PASSED

- `src/mnv/store.py`, `tests/test_store.py`, `tests/test_cli_ingest.py` and `.planning/WINDOWS.md` exist.
- Commits `d9690aa`, `1ced054`, `e2fb075`, `5986fe9` and `f7507e7` are ancestors of HEAD.
