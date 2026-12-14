---
phase: 38-store-format-2-windows-and-segments
reviewed: 2026-12-14T08:35:01Z
depth: standard
files_reviewed: 4
files_reviewed_list:
  - src/mnv/windows.py
  - src/mnv/mcp_query.py
  - tests/test_windows.py
  - tests/test_mcp_query.py
findings:
  critical: 0
  warning: 4
  info: 7
  total: 11
  necessity: 1
status: issues_found
---

# Phase 38: Code Review Report

**Reviewed:** 2026-12-14T08:35:01Z
**Depth:** standard
**Files Reviewed:** 4
**Status:** issues_found

## Summary

This is iteration 2 of the `--auto` fix loop. It checks two fix commits: 0c4967a (WR-01, long-turn split) and 3174eee (WR-04, MCP `describe_schema`). It also re-checks the iteration-1 findings that are still open.

**WR-01 is resolved.** `_split_turn` now cuts at every word where the running count goes up. Checks:
- The two review reproductions now stay within the budget.
- A new fuzz ran 12,000 random cases. The mixes held tokenless lines (`...`, `—`, `?`), CJK, 40-character words and names of 1 to 30 tokens, at budgets 3 to 200. It found no budget overrun outside the D-18 allowance, no lost utterance and no change of order.
- The change also repairs a D-18 overrun that iteration 1 missed. With a 50-token name and a budget of 50, the old code built a 151-token window. The new code builds pieces of 51, 50, 50 and 51 tokens. No test pins that path (WR-06).

**WR-04 is resolved as written, but the fix contradicts D-16 (WR-05).** The raw multi-line catalog error is gone, and an unknown column no longer raises a `KeyError`. But the fix makes the MCP `describe_schema` tool refuse format 1 stores. D-16 in `38-CONTEXT.md` says that MCP readers are not changed to refuse format 1 stores. Before phase 38, `describe_schema` worked on a format 1 store. The iteration-1 fix advice was wrong on this point.

**Carried findings.** WR-02 and WR-03 still apply, and each waits on an OpenSpec decision (see `38-REVIEW-FIX.md`). IN-01 to IN-06 still apply. Their files have not changed since the iteration-1 review commit ac737bb: `git diff --stat ac737bb` lists only the 4 files above. So the cited lines are unchanged.

**Gates.**
- `uv run ruff check .` is clean.
- `uv run pytest` was run twice. The first run gave 1 failed and 1831 passed. The failing test was `tests/test_command_provider.py::test_unrelated_orphan_session_does_not_consume_slot`. It passes on its own, and the second full run gave 1832 passed, 5 deselected. That test uses subprocess sleeps and 2 to 6 second timeouts. Neither fix commit touches it, so it is a timing flake under load, outside this scope.

The necessity rubric (`necessity-review.md`) was read and applied. The new undescribed-column guard in `schema_catalogue` is not a necessity finding: the store file is a trust boundary.

## Narrative Findings (AI reviewer)

## Warnings

### WR-02: Window `first_utterance`/`last_utterance` can be an inverted range

**File:** `src/mnv/layers.py:171-177, 240-241`
**Status:** carried from iteration 1, unchanged. It waits on an OpenSpec decision (see `38-REVIEW-FIX.md`).
**Issue:** When every utterance has a time, records are sorted by start. Utterance ids still number the source order (`rows = list(enumerate(kept, 1))`, then the sort). Windows are built over the sorted records. So when the times are not in source order, a window's first and last utterance ids are not an ascending position range. The fixer reproduced it with starts `[30, 5, 10, 20]`: `m#w0002` has first `m#u0004` and last `m#u0001`. LAY-005 "Stable ids" calls these columns "utterance ranges". A consumer that reads `position BETWEEN first AND last` gets nothing or the wrong utterances. `tests/test_layers.py::test_short_transcript_layers` already builds such a window and passes only because it compares list indexes.
**Fix:** This needs a requirement decision. Either number the ids after the time sort (this changes LAY-001's "position among kept utterances"), or state in LAY-005 that the two columns are endpoints in time order, not a position range. Raise an OpenSpec change. When it is decided, add a test that pins the chosen behaviour.

### WR-03: D-11 segments with empty text become top `mnv semantic` hits with no text

**File:** `src/mnv/layers.py:257-276` (consumer: `src/mnv/semantic.py:26-27`)
**Status:** carried from iteration 1, unchanged. It waits on an OpenSpec decision (see `38-REVIEW-FIX.md`).
**Issue:** Under D-11, a segment made only of pieces of a long turn gets `text = ""`. Its embedding is the mean of its window vectors, so it ranks normally. On a 3,200-word speakerless file, `mnv semantic "w3100 w3101 w3102"` printed `long#s03` as the best hit, with no text.
**Fix:** A code-only fix contradicts LAY-006 and D-11 on the build side, or SEM-001 on the display side. Raise an OpenSpec change. One option is that an ownerless segment's text is the joined text of its windows. Another is that `mnv semantic` skips segments with empty `utterance_ids`. Until then, record this as a known limitation in the phase SUMMARY.

### WR-05: The WR-04 fix makes MCP `describe_schema` refuse format 1 stores, against D-16

**File:** `src/mnv/mcp_query.py:120-128`; `tests/test_mcp_query.py:119-161, 428-440`
**Issue:** `schema_catalogue` now raises `unsupported layer store format 1: delete the store and rebuild it with mnv ingest` on any store whose `format_version` is not `2`. D-16 (`38-CONTEXT.md` line 47) says: "Readers (`mnv semantic`, `mnv eval`, MCP) are not changed to refuse format 1 stores; STO-001's refusal is for `mnv ingest`." The fix adds exactly such a refusal to the MCP server.

The fix report justifies it as closing "no path that worked". That holds only against the code inside this phase. Before phase 38 (parent of 8b37f0f), `_COLUMN_DESCRIPTIONS` held only `meetings`, `segments`, `utterances` and `store_info`. So `describe_schema` worked on a format 1 store. Commit 9699641 (38-01) broke it by adding `DESCRIBE windows/terms/term_docs`. The WR-04 fix turns that regression into a deliberate refusal. Now `test_schema_on_format_1_store_is_one_rebuild_line` and `test_catalogue_refuses_format_1_store_with_one_line` pin the refusal as wanted behaviour.

A user who upgrades and points the MCP server at an existing `index/` store loses `describe_schema`. That is the tool an agent calls first to learn the schema, and D-16 meant to keep it working. `run_query` still works.

A code-only fix meets both D-12 and D-16. Every format 1 column (`FORMAT_1_DDL`, `tests/test_store.py:387-422`) already has a description in `_COLUMN_DESCRIPTIONS`. So describing only the tables that exist gives a correct catalogue for format 1 and the full one for format 2.

Also, `_make_format_1` (`tests/test_mcp_query.py:119-123`) does not build a real format 1 store. It drops three tables but keeps format 2-only columns, such as `meetings.metadata`, `meetings.duplicate_of`, `utterances.window_ids`, `utterances.end_seconds`, `utterances.source_line` and `segments.window_ids`.

**Fix:** Drop the version refusal. Describe the tables the store has, in catalogue order:

```python
present = {
    name for (name,) in conn.execute(
        "SELECT table_name FROM duckdb_tables() WHERE schema_name = 'main'"
    ).fetchall()
}
for table, descriptions in _COLUMN_DESCRIPTIONS.items():
    if table not in present:
        continue  # a format 1 store has no windows or keyword tables (D-16)
    ...
```

Keep the undescribed-column `StoreError`. It is still useful. Replace the two refusal tests with tests on a true format 1 store, built from `FORMAT_1_DDL` or an equal copy inside `test_mcp_query.py`. The tests should check that `describe_schema` lists exactly `meetings`, `segments`, `utterances` and `store_info`. A future change could make the catalogue refuse format 1 on purpose. It then needs a written change to D-16 first.

### WR-06: D-18 behaviour changed by the WR-01 fix has no test

**File:** `src/mnv/windows.py:209, 224`; `tests/test_windows.py:255-276`
**Issue:** The one-line change to `positive` also changes the D-18 path (`room <= 0`, the speaker name alone fills the budget). The final line `render(pieces(positive or ...))` now cuts after each tokenless first word too. On the old code, a 50-token name over `hi`, `...`, `...`, `ok` at budget 50 gave windows of 51 and 151 tokens. The 151-token window broke D-18, which allows at most the prefix plus one token. The new code gives 51, 50, 50 and 51. Both cases in the new `test_tokenless_utterances_keep_the_budget` have `room > 0`. So that test never reaches the D-18 path, and `test_prefix_over_budget_keeps_one_token` has no tokenless utterances. The fix report says this was "checked once by hand". AGENTS.md says that every change comes with tests. A later edit to the D-18 branch could bring the 151-token window back with every test green.
**Fix:** Add a D-18 case to `tests/test_windows.py`:

```python
def test_prefix_over_budget_with_tokenless_utterances():
    """D-18 and WR-01: each tokenless utterance is its own piece, never merged."""
    name = " ".join(f"n{i}" for i in range(50))
    records = [Record(0, name, "hi"), Record(1, name, "..."), Record(2, name, "..."), Record(3, name, "ok")]
    windows = build_windows(records, max_tokens=50, overlap_max_tokens=10)
    assert [window.records for window in windows] == [(0,), (1,), (2,), (3,)]
    assert all(token_count(window.text) <= 51 for window in windows)
```

## Info

### IN-01: Duration comment and D-13 disagree when every utterance is timed

**File:** `src/mnv/layers.py:286-287`
**Issue:** Carried from iteration 1. D-13 says "the last utterance (in reader order) that has a time". The code takes the last timed utterance in record order, and record order is time-sorted when every utterance has a time. For starts `[30, 5, 10]`, the code gives 30, while D-13 read literally gives 10. Only the mixed case is tested.
**Fix:** Decide which reading is meant. Align the comment or the code, and add an all-timed, out-of-order test.

### IN-02: `line` is used for an int and for loop strings in `_read_captions`

**File:** `src/mnv/ingest.py:512, 534, 537`
**Issue:** Carried from iteration 1. The int line number shares its name with the comprehension variable in `payload = [line for _, line in block[...]]`. It works because a comprehension has its own scope, but a later edit can easily break it.
**Fix:** Rename the int to `start_line`.

### IN-03: Phantom requirement — `test_relaxed_store_does_no_schema_work` guards removed code

**File:** `tests/test_store.py:491-517`
**Category:** necessity
**Issue:** Carried from iteration 1. The test checks that ingest issues no `ALTER`. The only `ALTER` source, `_relax_null_columns`, was removed in this phase, and format 1 stores are now refused by `mnv ingest` (D-06). So the guarded state cannot occur. The name still says "relaxed store", and the spy wraps only `execute`, not `executemany`.
**Fix:** Remove the test. Or rename it to say what it still checks (the changed-file replace path) and give it a real assertion.

### IN-04: Stale comment about accepted ingest suffixes

**File:** `tests/test_cli_ingest.py:955-956`
**Issue:** Carried from iteration 1. The comment says "`mnv ingest` takes only .txt and .vtt names". `_find_sources` now accepts `.txt .vtt .srt .json .docx`.
**Fix:** Update the comment, or ingest `whisper.json` under its real name.

### IN-05: Layer settings are not stored, so a store can mix window budgets without notice

**File:** `src/mnv/store.py:415`
**Issue:** Carried from iteration 1. Under D-16, a changed `layers.*` value does not re-ingest unchanged files. The store records no settings, so a store with mixed window sizes cannot be detected.
**Fix:** No change is needed in this phase. Consider a README note that a changed `layers.*` value needs a rebuild, or a future `store_info` key.

### IN-06: The 1,200-word D-11 case does not assert that an ownerless segment exists

**File:** `tests/test_segments.py:112-122`
**Issue:** Carried from iteration 1. For `words=1200`, the second segment has `utterance_ids == []`, but the test requires `empty` only for 3,200 words. If the ownerless segment stopped being produced, the 1,200-word case would still pass.
**Fix:** Pin the layout for both sizes, for example `assert empty` for 1,200 as well.

### IN-07: `_split_turn` comments still describe the D-18 path as it was before WR-01

**File:** `src/mnv/windows.py:145-146, 176, 223`
**Issue:** Since the WR-01 fix, a cut point is any word whose step is above 0, including a tokenless first word that only adds the prefix. Three comments still describe the old rule:
- The docstring (lines 145-146) says "each piece holds the prefix and one token". A tokenless utterance now gives a piece of the prefix and 0 tokens.
- Line 223 says "one piece per word, each word costing one token here". A cut word can now cost 0 tokens.
- Line 176 says "Zero-cost words". It now means words with a zero step.
**Fix:** Change the line 223 comment to "one piece per word where the running count goes up; each piece holds the prefix and at most one token". Change the docstring and line 176 in the same way.

---

_Reviewed: 2026-12-14T08:35:01Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
