---
phase: 38-store-format-2-windows-and-segments
plan: 06
subsystem: database
tags: [duckdb, bm25-terms, unicode-fold, cyrillic, sem-002]

requires:
  - phase: 38-01
    provides: "mnv.terms fold, keyword_tokens, term_rows; store tables terms and term_docs; open_store_reader(guarded=True)"
provides:
  - "tests/fixtures/ukrainian-meeting.txt: synthetic Ukrainian meeting (16 utterances, 2 windows, 1 segment)"
  - "tests/test_terms.py: SEM-002 build checks on fold, keyword tokens, terms and term_docs, and the locked offline read"
affects: [phase-40]

actuals:
  tokens: 2231
  tasks: 2
  commits: 5
plan_head_before: 00e13007b59fe7ce06ebfa2639b9147e51670d74
plan_head_after: eb9b01f92ec943995010869d76049b2070153c39

tech-stack:
  added: []
  patterns:
    - "A locked DuckDB connection cannot call duckdb_extensions(); check loaded extensions there through duckdb_functions().extension_name"
    - "Store tests open and close their own connection per query, so a guarded and an unguarded connection never overlap"

key-files:
  created:
    - tests/test_terms.py
    - tests/fixtures/ukrainian-meeting.txt
  modified: []

key-decisions:
  - "38-06: duckdb_extensions() fails on a locked connection (it lists the user's extension folder), so the locked test checks that every duckdb_functions() provider is a statically linked extension and that fts is not one"
  - "38-06: src/mnv/terms.py is unchanged; every SEM-002 case already held, and mutation checks show the tests catch a broken fold"

patterns-established:
  - "tests/fixtures/ukrainian-meeting.txt is the Cyrillic fixture for phase 40 keyword ranking: the phrase window is ukrainian-meeting#w0001"

requirements-completed: [SEM-002]

coverage:
  - id: D1
    description: "keyword_tokens folds case and accents: Йосип and йосип give иосип, РЕЛІЗ gives реліз, NFC and NFD café give cafe, the fi ligature gives file, п'ятницю gives п and ятницю"
    requirement: SEM-002
    verification:
      - kind: unit
        ref: "tests/test_terms.py#test_fold_and_keyword_tokens"
        status: pass
      - kind: unit
        ref: "tests/test_terms.py#test_fold_keeps_case_and_drops_combining_marks"
        status: pass
    human_judgment: false
  - id: D2
    description: "term_rows sorts by term with tf counts; text without tokens gives no rows and length 0"
    requirement: SEM-002
    verification:
      - kind: unit
        ref: "tests/test_terms.py#test_term_rows_counts_and_sorts"
        status: pass
      - kind: unit
        ref: "tests/test_terms.py#test_term_rows_of_text_without_tokens"
        status: pass
    human_judgment: false
  - id: D3
    description: "On the Ukrainian store, only window ukrainian-meeting#w0001 holds every term of п'ятницю and of РЕЛІЗ, and its text has the release phrase"
    requirement: SEM-002
    verification:
      - kind: integration
        ref: "tests/test_terms.py#test_ukrainian_meeting_keyword_windows"
        status: pass
    human_judgment: false
  - id: D4
    description: "Every window whose text contains Йосип has the term иосип"
    requirement: SEM-002
    verification:
      - kind: integration
        ref: "tests/test_terms.py#test_accent_fold_finds_the_yosyp_window"
        status: pass
    human_judgment: false
  - id: D5
    description: "term_docs has one row per item of every type, length = sum of tf, and the '...' utterance has length 0 and no terms rows"
    requirement: SEM-002
    verification:
      - kind: integration
        ref: "tests/test_terms.py#test_term_docs_one_row_per_item"
        status: pass
    human_judgment: false
  - id: D6
    description: "terms read on a guarded read-only connection with enable_external_access false; only statically linked extensions provide functions and fts is not loaded"
    requirement: SEM-002
    verification:
      - kind: integration
        ref: "tests/test_terms.py#test_terms_read_on_locked_connection_loads_no_extension"
        status: pass
    human_judgment: false

duration: 5min
completed: 2026-12-14
status: complete
---

# Phase 38 Plan 06: SEM-002 terms on a synthetic Ukrainian meeting Summary

**The terms table finds `п'ятницю` and `РЕЛІЗ` only in window `ukrainian-meeting#w0001` of a synthetic Ukrainian meeting. It folds `Йосип` to `иосип`, keeps one `term_docs` row per item, and is read on a locked connection that loads no extension.**

## Performance

- **Duration:** 5 min of measured execution, from 2026-12-14T07:03:19Z to 2026-12-14T07:08:35Z. The time spent reading files before execution is not counted.
- **Tasks:** 2 of 2
- **Files created:** 2 (`tests/test_terms.py`, `tests/fixtures/ukrainian-meeting.txt`). No source file changed.

## Accomplishments

- The fold used at index time (and by phase 40 at query time) is now pinned. The tests cover Cyrillic case, the `Й` breve, NFC and NFD accents, the `ﬁ` ligature and the apostrophe split.
- New fixture `tests/fixtures/ukrainian-meeting.txt`. It has the title `# Планування спринту` and 16 speaker lines by Олена, Йосип and Марко.
  - **Window count: 2.** `ukrainian-meeting#w0001` covers u0001 to u0011 (195 tokens). `ukrainian-meeting#w0002` covers u0011 to u0016 (78 tokens).
  - **The release phrase window is `ukrainian-meeting#w0001`.** The phrase is in u0007, a turn by Марко that costs 80 tokens. That is over the 60-token overlap limit, so the turn is never repeated in the next window.
  - `реліз` and `п'ятницю` appear once in the file. The text is NFC, and the apostrophe is ASCII U+0027.
  - `ukrainian-meeting#u0006` is `...`, the item with no keyword token.
- D-10 checks for SEM-002 now run on the `terms` and `windows` rows: Cyrillic keywords, accent fold, and the offline locked read. No ranking code was added; BM25 is phase 40.

## Task Commits

1. **Task 1: Fold, keyword tokens and term rows**: `0a51b98` (test)
2. **Task 2: Synthetic Ukrainian meeting, terms find the right window, offline and locked**: `a9a5304` (test), plus `eb9b01f` (test). `eb9b01f` came after review: the locked test now also asserts that the set of function providers is not empty, so the check cannot pass on an empty set.

**Plan metadata:** `d140ddd` (SUMMARY), `8ac8fb4` (STATE, REQUIREMENTS and ledger). `commits: 5` counts every commit from `plan_head_before` to `eb9b01f`, docs commits included. `actuals.tokens` is the character count of the two created files divided by 4 (`wc -m`).

## TDD Gate Compliance

- **Both tasks pin existing code, so there is no valid RED.** `src/mnv/terms.py` and the `terms`/`term_docs` build came from plan 38-01. Every test passed on its first run. The plan expects this: "`src/mnv/terms.py` changes only if a test exposes a defect". A missing test file (exit 4) is not RED evidence, so no RED record was sent to the classifier. Plan 38-04 handled its test-only task the same way.
- No `feat` or `fix` commit exists, because no defect was found.
- Mutation checks show the tests are not empty. Each mutation was reverted, and `git diff` was clean before each commit:
  - Removing the combining-mark filter from `fold` broke 3 tests: `capital-yosyp`, `lower-yosyp` and `test_fold_keeps_case_and_drops_combining_marks`.
  - Using NFD instead of NFKD in `fold` broke `fi-ligature`.
  - Adding 1 to the `term_docs` length in `layers.py` broke `test_term_docs_one_row_per_item`.
  - Adding `реліз` to the last utterance of the fixture broke `test_ukrainian_meeting_keyword_windows[upper-reliz]`.
  - On a plain connection, `LOAD fts` adds `fts` to the `duckdb_functions()` providers. So the extension check in the locked test would see a loaded `fts`.

## Files Created/Modified

- `tests/test_terms.py` (190 lines): has 15 tests.
  - The 7 fold cases use explicit `é`, `́` and `ﬁ` escapes.
  - Two tests cover `term_rows`.
  - A module fixture builds the `hash` store. A `_rows` helper opens and closes one connection per query.
  - The 4 SEM-002 store checks.
- `tests/fixtures/ukrainian-meeting.txt` (17 lines): the synthetic Ukrainian meeting. It is not under `tests/fixtures/formats/`.

## Decisions Made

- **The locked-connection extension check uses `duckdb_functions()`.** See deviation 1.
- **One extra small test was added:** `test_fold_keeps_case_and_drops_combining_marks`. It pins the `fold` contract, which drops accents and leaves case to `tokenize`. The plan's key link names `fold` as used by the tests.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] The plan's extension query cannot run on a locked connection**
- **Found during:** Task 2 (`test_terms_read_on_locked_connection_loads_no_extension`)
- **Issue:** On `open_store_reader(store, guarded=True)`, the plan's query `SELECT extension_name FROM duckdb_extensions() WHERE loaded AND install_mode <> 'STATICALLY_LINKED'` raises an error:
  - `PermissionException: Cannot access directory "~/.duckdb/extensions/v2.0.1/osx_arm64/repositories" - file system operations are disabled by configuration`
  - `duckdb_extensions()` lists the user's extension folder, and `enable_external_access` false forbids that.
  - It fails with an empty HOME too.
  - The planner had checked the query only on a plain connection.
- **Fix:** the test takes the set of statically linked extensions from a plain in-memory connection. That is `core_functions`, `icu`, `json` and `parquet` on DuckDB 2.0.1. On the locked connection, after the terms read, it asserts two things:
  - every non-null `duckdb_functions().extension_name` is in that set;
  - `fts` is not among them.
  - This is a general check of what is loaded, not only a check for `fts`. On a plain connection, `LOAD fts` makes `fts` appear as a provider.
  - The test also asserts that `current_setting('enable_external_access')` is false.
- **Files modified:** `tests/test_terms.py`
- **Verification:** the test passes, and the full suite is green.
- **Committed in:** `a9a5304`

**2. [Rule 1 - Bug] The Write tool turned the escape sequences into literal characters**
- **Found during:** Task 2
- **Issue:** `"café"`, `"café"` and `"ﬁle"` were written to disk as literal characters. The bytes were right, but the NFC and NFD cases looked the same in the source. The plan asks for an explicit escape.
- **Fix:** the source was rewritten with literal backslash escapes. `ascii()` of the lines confirms the code points.
- **Files modified:** `tests/test_terms.py`
- **Committed in:** `a9a5304`. Commit `0a51b98` has the same code points written as literal characters.

---

**Total deviations:** 2 auto-fixed (1 blocking, 1 bug). **Impact on plan:** the locked check is as strict as the plan intended, and it is the only form that can run on a locked connection. No scope creep, and no source change.

## Issues Encountered

None beyond the deviations above.

## Verification

- `uv run pytest tests/test_terms.py -q -k "fold or term_rows"`: 10 passed.
- `uv run pytest tests/test_terms.py -q`: **15 passed**.
- `uv run pytest -q`: **1811 passed, 4 deselected**. Before this plan, 1796 passed. The suite was run again at `8ac8fb4`, with every file tracked, and gave the same result. After `eb9b01f`, `tests/test_terms.py` and `tests/test_no_local_paths.py` were run: 17 passed.
- `uv run ruff check .`: **All checks passed!**
- `grep -c "перенесли реліз на п'ятницю" tests/fixtures/ukrainian-meeting.txt` prints 1.
- `grep -cE '\b(INSTALL|LOAD)\b' src/mnv/store.py` prints 0.
- `pyproject.toml` and `uv.lock` are unchanged. No package was installed (T-38-SC).

## Known Stubs

None.

## Threat Flags

None. No new network, file or auth surface: the plan adds only test code and a fixture.

## User Setup Required

None. No external service configuration is required.

## Next Phase Readiness

- Phase 40 can rank on `tests/fixtures/ukrainian-meeting.txt`. "That window first" means `ukrainian-meeting#w0001`.
- Phase 40 must check loaded extensions through `duckdb_functions()`, not `duckdb_extensions()`, on a locked connection.
- Plans 38-07 and 38-08 are next. Ledger entry 8 (the missing openai prefix check) stays open for 38-07.

## Self-Check: PASSED

- Both created files exist.
- Commits `0a51b98` and `a9a5304` are ancestors of HEAD.
