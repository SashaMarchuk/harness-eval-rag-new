---
phase: 38-store-format-2-windows-and-segments
fixed_at: 2026-12-14T08:41:39Z
review_path: .planning/phases/38-store-format-2-windows-and-segments/38-REVIEW.md
iteration: 2
findings_in_scope: 7
fixed: 5
skipped: 2
status: partial
---

# Phase 38: Code Review Fix Report

**Fixed at:** 2026-12-14T08:41:39Z
**Source review:** .planning/phases/38-store-format-2-windows-and-segments/38-REVIEW.md
**Iteration:** 2 (this report covers iterations 1 and 2)

**Summary:**
- Findings in scope: 7. Scope is `critical_warning` plus IN-07: WR-01 to WR-06 and IN-07.
- Fixed: 5 (WR-01 and WR-04 in iteration 1; WR-05, WR-06 and IN-07 in iteration 2).
- Skipped: 2 (WR-02 and WR-03; each needs a requirement-owner decision).
- Out of scope: IN-01 to IN-06 (info). They are not counted as skipped.

## Verification

- Iteration 1 ran its gates twice: first in an isolated review-fix worktree, then in the main checkout after the fast-forward. Result: 1832 passed, 5 deselected; ruff clean.
- Iteration 2 ran in the main checkout (branch `harness/20261214-021519-9eace4/t98`), with no extra worktree. The results can be reproduced from the current tree.
- `uv run pytest`: 1833 passed, 5 deselected. That is the iteration 1 result of 1832, plus 1 new test for WR-06. WR-05 replaced 3 tests with 3 new ones, so its net count is 0.
- `uv run ruff check .`: all checks passed.
- The new WR-05 tests failed on the code before the fix, with the refusal line. They pass after the fix.
- The new WR-06 test passes on the current code. With `src/mnv/windows.py` taken from before WR-01 (`0c4967a^`), it fails: utterances 1, 2 and 3 share one window. The file was then restored from HEAD.

## Fixed Issues

### WR-01: LAY-004 budget broken by a speaker's run of tokenless utterances

**Files modified:** `src/mnv/windows.py`, `tests/test_windows.py`
**Commit:** 0c4967a (iteration 1)
**Status:** fixed: requires human verification (logic change in the long-turn split)
**Applied fix:** `_split_turn` now takes its cut points (`positive`) from the words where the running count goes up (`steps > 0`). Before, it took them from the words that have a text cost. So a tokenless first word such as `...` is also a place to cut, because it adds the `Name: ` prefix. For a speakerless turn, `steps == cost`, so nothing changes there.

The new test is `test_tokenless_utterances_keep_the_budget`, with the review's two reproductions. It checks the budget, that every utterance is in a window in order, and that no text is lost:
- 250 × `Anna: ...` at budget 200 now gives windows of 125 and 125 tokens (before: one window of 250).
- `ok` + 99 × `...` at budget 50 now gives windows of 34, 33 and 34 tokens (before: one window of 101).

The change also affects the D-18 path. That path was tested only by hand in iteration 1. WR-06 adds its test in iteration 2.

### WR-04: MCP `describe_schema` on a format 1 store gives a raw catalog error

**Files modified:** `src/mnv/mcp_query.py`, `tests/test_mcp_query.py`
**Commit:** 3174eee (iteration 1), partly reversed by 7769e3d (WR-05)
**Applied fix:** Iteration 1 did two things:
- It made `schema_catalogue` refuse any store whose `format_version` is not `2`, with one rebuild line.
- It made a column with no description raise `StoreError("undescribed column <table>.<column> in store")`, not an uncaught `KeyError`. Test: `test_catalogue_refuses_an_undescribed_column`.

The refusal was wrong. It goes against D-16 in `38-CONTEXT.md`, and iteration 1's claim that D-16 still held was false (see WR-05). WR-05 removed the refusal. The undescribed-column `StoreError` and its test stay from 3174eee. The raw catalog error is still gone: the catalogue no longer runs `DESCRIBE` on a table the store does not have.

### WR-05: The WR-04 fix makes MCP `describe_schema` refuse format 1 stores, against D-16

**Files modified:** `src/mnv/mcp_query.py`, `tests/test_mcp_query.py`
**Commit:** 7769e3d
**Status:** fixed: requires human verification (it changes what a reader does on a format 1 store)
**Applied fix:** `schema_catalogue` no longer reads `format_version`. It lists the tables of the store database from `duckdb_tables()` and describes only the ones it has, in catalogue order. A format 1 store gets `meetings`, `segments`, `utterances` and `store_info`. A format 2 store gets every table, as D-12 requires. Every format 1 column already had a description. The undescribed-column `StoreError` stays. The unused `FORMAT_VERSION` import was removed.

`_make_format_1` in `tests/test_mcp_query.py` now builds a real format 1 store:
- It creates a new database from a copy of the format 1 DDL. That DDL is the same as `FORMAT_1_DDL` in `tests/test_store.py`; test modules here do not import each other.
- It fills the tables with only the format 1 columns of the ingested rows, through a read-only `ATTACH`.
- It writes only the three format 1 `store_info` keys: `format_version` = `1`, `embedder` and `dimension`.

**Tests changed.** Three tests pinned the refusal that D-16 forbids. They were replaced by tests of the D-16 behaviour. The orchestrator allowed two such changes; the third has the same reason:
- `test_catalogue_refuses_format_1_store_with_one_line` became `test_catalogue_describes_a_format_1_store`. It checks the exact four tables, the exact format 1 column names and types against `DESCRIBE`, one-line descriptions, row counts (3, 3, 28, 3) and the embedder.
- `test_schema_on_format_1_store_is_one_rebuild_line` became `test_schema_on_format_1_store_lists_its_tables`. It runs through the MCP client. It checks the same catalogue, and that `run_query` still reads the store.
- `test_catalogue_names_a_missing_format_version` became `test_catalogue_does_not_read_the_format_version`. It checks that a format 2 store without that key still gets its full catalogue. This test also pinned the refusal, so it could not stay as it was.

A later change that makes the catalogue refuse format 1 on purpose needs a written change to D-16 first.

### WR-06: D-18 behaviour changed by the WR-01 fix has no test

**Files modified:** `tests/test_windows.py`
**Commit:** 657b3d5
**Applied fix:** Added `test_prefix_over_budget_with_tokenless_utterances`, from the review's suggestion. It is a little stronger:
- A 50-token name over `hi`, `...`, `...`, `ok` at budget 50 gives four windows, one per utterance.
- The windows have exactly 51, 50, 50 and 51 tokens.
- Each window text is `<name>: <text>`, so no text is lost.

On the code before WR-01, utterances 1 to 3 shared one window of 151 tokens, and this test fails there.

### IN-07: `_split_turn` comments still describe the D-18 path as it was before WR-01

**Files modified:** `src/mnv/windows.py`
**Commit:** 96aaccb
**Applied fix:** Comments only.
- The docstring now says "zero-step words". For D-18 it says "one piece per word where the running count goes up; each piece holds the prefix and at most one token".
- The comment in `pieces()` now says "Zero-step words (the running count does not go up)".
- The D-18 comment before the last `return` uses the review's wording.

A comment change cannot have its own test. The behaviour these comments describe is pinned by the WR-06 test and `test_tokenless_utterances_keep_the_budget`.

## Skipped Issues

### WR-02: Window `first_utterance`/`last_utterance` can be an inverted range

**File:** `src/mnv/layers.py:171-177, 240-241`
**Reason:** Carried from iteration 1, unchanged. This needs a decision from the requirement owner. Neither code-only fix meets all the written rules.

What the current code does, with starts `[30, 5, 10, 20]` (Ana, Mo, Bo, Ana) and `window_max_tokens=12`:
- `m#w0001`: first `m#u0002`, last `m#u0003`, start 5
- `m#w0002`: first `m#u0004`, last `m#u0001`, start 20. This range is inverted.

The two possible fixes break different rules:
- **Min/max id over each window.** `m#w0002` would get the range `u0001..u0004`. That range includes `u0002` and `u0003`, which belong to `m#w0001`, so `position BETWEEN first AND last` is still wrong. Also, `first_utterance` would be `u0001` (start 30) while `start_seconds` stays 20. LAY-005 (`openspec/changes/add-collections-and-hybrid-search/specs/layers/spec.md` line 80) requires "its first and last utterance ids, the start time of its first utterance". Those must be the same utterance, so this fix breaks LAY-005.
- **Number the ids after the time sort.** This changes what the ids mean. LAY-001 (same file, line 4) says the id is "the 1-based position among kept utterances". The `position` column description in `src/mnv/mcp_query.py` says "in transcript order". The change would give new ids to every utterance of a time-sorted transcript whose file order differs from its time order.

The sort by start time is not written in the active change. It came into the code in phase 35 (commit 48f0c5d). The only written rule that ids follow time order is in the old LAY-002 ("utterance ids are in time order", `openspec/specs/layers/spec.md` line 27), and the delta spec removes LAY-002 (line 137). LAY-005 "Stable ids" (line 90) speaks of "utterance ranges" but does not define their order.

**Next step:** raise an OpenSpec change. It should say whether utterance ids follow source order or time order, and what `first_utterance` and `last_utterance` mean for windows. No test pins the current behaviour, because that behaviour is not decided.
**Original issue:** When every utterance has a time, records are sorted by start, but the ids number the source order. So a window's first and last ids can form an inverted range.

### WR-03: D-11 segments with empty text become top `mnv semantic` hits with no text

**File:** `src/mnv/layers.py:257-276` (consumer: `src/mnv/semantic.py:26-27`)
**Reason:** Carried from iteration 1, unchanged. Every code-only fix goes against the spec or a phase decision:
- **The build side.** LAY-006 (`openspec/changes/add-collections-and-hybrid-search/specs/layers/spec.md` line 98) defines segment text as "its utterance texts joined with one space". D-11 in `38-CONTEXT.md` sets `text = ""` for a segment that owns no utterance. It says: "Changing the text rule would need an OpenSpec change, not a plan choice."
- **The display side.** In `mnv semantic`, leaving out such segments, or showing other text for them, breaks SEM-001 (`openspec/changes/add-collections-and-hybrid-search/specs/semantic-search/spec.md` lines 4 and 9). SEM-001 says to "score each item of the chosen layers by the dot product with the query vector, and print the best `N` items", with "the first 160 characters of the text".

**Next step:** raise an OpenSpec change. One option is that an ownerless segment's text is the joined text of its windows. Another is that `mnv semantic` skips segments with empty `utterance_ids`. Until then, record this in the phase SUMMARY as a known limitation.
**Original issue:** Under D-11, a segment made only of long-turn pieces has empty text. It still ranks normally, so `mnv semantic` can print a top hit with no text.

## Out of Scope

These are info findings. The scope for this run is `critical_warning` plus IN-07, so they were not attempted. They stay open in `38-REVIEW.md`:
- **IN-01:** The duration comment and D-13 disagree when every utterance has a time (`src/mnv/layers.py:286-287`).
- **IN-02:** `line` is used both for an int and for loop strings in `_read_captions` (`src/mnv/ingest.py:512, 534, 537`).
- **IN-03 (necessity):** `test_relaxed_store_does_no_schema_work` guards code that was removed (`tests/test_store.py:491-517`).
- **IN-04:** A stale comment about the file suffixes ingest accepts (`tests/test_cli_ingest.py:955-956`).
- **IN-05:** Layer settings are not stored, so one store can mix window budgets without notice (`src/mnv/store.py:415`).
- **IN-06:** The 1,200-word D-11 case does not check that an ownerless segment exists (`tests/test_segments.py:112-122`).

---

_Fixed: 2026-12-14T08:41:39Z_
_Fixer: Claude (gsd-code-fixer)_
_Iteration: 2_

## Final dispositions (orchestrator, after iteration 2)

The orchestrator read the diffs of 7769e3d, 657b3d5 and 96aaccb and ran the gates again. It did not run a third full re-review. Every finding of 38-REVIEW.md now has one outcome:

| Finding | Outcome | Reason or commit |
|---|---|---|
| WR-01 | fixed | 0c4967a; D-18 path pinned by 657b3d5 |
| WR-02 | declined | Both fixes break a written requirement: LAY-005 (first_utterance matches start_seconds) or LAY-001 (ids in file order). Needs an OpenSpec change; follow-up ticket. |
| WR-03 | declined | The empty text follows LAY-006 and D-11; filtering in `mnv semantic` would break SEM-001. Needs an OpenSpec change; follow-up ticket. |
| WR-04 | fixed | 3174eee (undescribed-column StoreError); the format refusal was reversed by 7769e3d |
| WR-05 | fixed | 7769e3d |
| WR-06 | fixed | 657b3d5 |
| IN-01 | declined | Same open question as WR-02 (utterances out of time order); goes with that OpenSpec change. |
| IN-02 | declined | Naming only in `_read_captions`; no behaviour change, and the file is outside this phase's requirement scope beyond source lines. |
| IN-03 | declined | Removing or loosening the test conflicts with AGENTS.md "Never skip or weaken a test"; the test still passes and guards that no schema work returns. |
| IN-04 | fixed | 172cc60 |
| IN-05 | declined | The review says no change is needed in this phase; storing layer settings is new scope for a later ticket. |
| IN-06 | fixed | 172cc60 |
| IN-07 | fixed | 96aaccb |

Gates after 172cc60: `uv run pytest` and `uv run ruff check .` (results in the step result).
