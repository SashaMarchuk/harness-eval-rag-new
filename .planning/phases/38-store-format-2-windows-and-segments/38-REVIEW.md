---
phase: 38-store-format-2-windows-and-segments
reviewed: 2026-12-14T08:08:19Z
depth: standard
files_reviewed: 29
files_reviewed_list:
  - README.md
  - src/mnv/cli.py
  - src/mnv/config.py
  - src/mnv/ingest.py
  - src/mnv/layers.py
  - src/mnv/mcp_fetch.py
  - src/mnv/mcp_query.py
  - src/mnv/store.py
  - src/mnv/terms.py
  - src/mnv/windows.py
  - tests/fixtures/topics.txt
  - tests/fixtures/ukrainian-meeting.txt
  - tests/test_cli_ingest.py
  - tests/test_cli_semantic.py
  - tests/test_config.py
  - tests/test_config_docs.py
  - tests/test_eval.py
  - tests/test_ingest_source_line.py
  - tests/test_layers.py
  - tests/test_layers_model.py
  - tests/test_mcp_fetch_payload.py
  - tests/test_mcp_query.py
  - tests/test_mcp_retrieval.py
  - tests/test_meeting_layer.py
  - tests/test_segments.py
  - tests/test_store.py
  - tests/test_terms.py
  - tests/test_topics_fixture.py
  - tests/test_windows.py
findings:
  critical: 0
  warning: 4
  info: 6
  total: 10
  necessity: 1
status: issues_found
---

# Phase 38: Code Review Report

**Reviewed:** 2026-12-14T08:08:19Z
**Depth:** standard
**Files Reviewed:** 29
**Status:** issues_found

## Summary

Scope: group 1 of `add-collections-and-hybrid-search`. That is store format 2, turn windows, segments over windows, the `terms` build, the new fixtures and the eval check. Each finding was checked against the delta specs (STO-001, STO-002, LAY-001, LAY-003 to LAY-006, SEM-002) and decisions D-01 to D-18 in `38-CONTEXT.md`.

The parts below hold up:

- **Transactions and rollback:** `mnv ingest` writes in one transaction. An existing store is opened, checked and rolled back on any `StoreError`. A new store is staged in a private folder and published by hard link.
- **Refusals:** the format 1 refusal and the embedder and prefix checks all run before any model load or provider call.
- **Re-ingest:** the deletes go through `term_docs` and never match by id prefix.
- **Gap scores and boundaries:** `_gap_scores` and the `_boundaries` index math match LAY-006. The left and right means, the threshold, the 3-window minimum and the long-segment split range were each checked by hand.
- **Long turns:** the 500-token split gives 167/166/167 (`(2*i*T + n) // (2n)` rounds half up).
- **Fuzzing:** 3,000 random turn mixes (CJK, cut words, mixed speakers, budgets 50 to 200) found no coverage loss and no lost words.

The full suite passes: `uv run pytest` gives 1826 passed. `uv run ruff check .` is clean.

Four problems remain:

1. Under the default settings, the window budget can be broken by a run of tokenless utterances from one speaker (WR-01).
2. Window utterance ranges can be inverted when the time order differs from the source order (WR-02).
3. Under D-11, segments with empty text become top `mnv semantic` hits (WR-03).
4. The MCP `describe_schema` now fails on a format 1 store with a raw DuckDB catalog error (WR-04).

The necessity rubric (`necessity-review.md`) was read and applied.

## Narrative Findings (AI reviewer)

## Warnings

### WR-01: LAY-004 budget broken by a speaker's run of tokenless utterances

**File:** `src/mnv/windows.py:207-222`
**Issue:** `_split_turn` sets `positive` from `word.cost > 0`. A word that costs 0 text tokens can still add a `Name: ` prefix to the running count, for example the first word of an utterance whose text is `...` or `—`. Such words are left out of `positive` in two places:
- the loop bound `while n <= len(positive)` (line 213), which ends the search too early;
- the last-resort `render(pieces(positive or [len(words) - 1]))` (line 222), which then puts the whole turn in one piece.

D-18 (the speaker name alone fills the budget) is not involved here, because `room > 0`. This was reproduced with the default settings:

```python
build_windows([Record(i, "Anna", "...") for i in range(250)], max_tokens=200, overlap_max_tokens=60)
# -> one window of 250 tokens (limit 200)
build_windows([Record(0, "Anna", "ok")] + [Record(i, "Anna", "...") for i in range(1, 100)],
              max_tokens=50, overlap_max_tokens=10)
# -> one window of 101 tokens (limit 50)
```

Many `...`, `—` or `?` back-channel lines from one speaker are realistic in diarized transcripts. LAY-004 says every window has at most `layers.window_max_tokens` tokens. Only D-18 allows an exception.

**Fix:** Count positions where the running count goes up, not positions with a text cost:

```python
positive = [j for j, step in enumerate(steps) if step > 0]
```

With this change, the reproductions give windows of at most 125 and 34 tokens, with full coverage. The 3,000-case fuzz still finds no violations. Speakerless turns behave the same, because there `steps == cost`. Add a regression test for both cases to `tests/test_windows.py`.

### WR-02: Window `first_utterance`/`last_utterance` can be an inverted range

**File:** `src/mnv/layers.py:171-177, 240-241`
**Issue:** When every utterance has a time, records are sorted by start. Utterance ids still number the source order (`rows = list(enumerate(kept, 1))`, then the sort). Windows are built over the sorted records. So when the times are not in source order, a window's first and last utterance ids are not an ascending position range. Reproduced:

```
Utterance("Ana", 30, ...), Utterance("Mo", 5, ...), Utterance("Bo", 10, ...)
-> m#w0001 first_utterance=m#u0002 last_utterance=m#u0001
-> segment utterance_ids = [m#u0002, m#u0003, m#u0001]
```

LAY-005 "Stable ids" calls these columns "utterance ranges". A later consumer may read `position BETWEEN first AND last` (for example `mnv show` citations in phase 40, or EVAL-003 gold positions). It would then return nothing, or the wrong utterances. `tests/test_layers.py::test_short_transcript_layers` already builds such a window (`[00:00:02] Ana`, `[00:00:01] Mo`). It passes only because `assert_records` compares list indexes, not positions.

**Fix:** This needs a decision, because both rules are written down. LAY-001 says "position among kept utterances", and `describe_schema` says "in transcript order". Either number the ids after the sort, so that ids and positions follow record order, or state in LAY-005 that `first_utterance`/`last_utterance` are endpoints in time order, not a position range. Raise it to the requirement owner. Until then, add a test that pins the chosen behaviour.

### WR-03: D-11 segments with empty text become top `mnv semantic` hits with no text

**File:** `src/mnv/layers.py:257-276` (consumer: `src/mnv/semantic.py:26-27`)
**Issue:** Under D-11, a segment made only of pieces of a long turn gets `text = ""`. Its embedding is the mean of its window vectors, so it ranks normally. Reproduced on a 3,200-word speakerless file:

```
$ mnv ingest long.txt --store idx       # 16 windows, 3 segments
$ mnv semantic "w3100 w3101 w3102" --store idx --limit 5
1	segment	long#s03	0.063	--:--:--	Unknown	        <- best hit, empty text
...
4	segment	long#s02	0.026	--:--:--	Unknown	        <- empty text
```

The proposal says `mnv semantic` keeps its layers. In practice the best match for a query inside a long monologue prints no text.

**Fix:** The code follows D-11 to the letter, so a code-only patch would contradict the spec. Raise an OpenSpec change. One option is to define an ownerless segment's text as the joined text of its windows. Another is to have `semantic.py` leave out segments whose `utterance_ids` is empty. Until the change lands, record this as a known limitation in the phase SUMMARY.

### WR-04: MCP `describe_schema` on a format 1 store gives a raw catalog error

**File:** `src/mnv/mcp_query.py:118-130`
**Issue:** `schema_catalogue` now runs `DESCRIBE windows`, `DESCRIBE terms` and `DESCRIBE term_docs` on every store. D-16 keeps readers open to format 1 stores, and the MCP server is the main reader of an existing `index/` store. On a format 1 store the tool now returns the DuckDB text as is:

```
CatalogException Catalog Error: Table with name windows does not exist!
Did you mean "pg_indexes"?
```

This message has more than one line, it misleads, and it does not say to rebuild the store, as STO-001 does for `mnv ingest`. Also, `descriptions[name]` raises a `KeyError` for any column without a description. `mcp_server.describe_schema` catches only `(duckdb.Error, StoreError)`, so the `KeyError` would escape as an unhandled tool error.

**Fix:** Check `store_info.format_version` first and raise one clear line:

```python
version = dict(conn.execute("SELECT key, value FROM store_info").fetchall()).get("format_version")
if version != FORMAT_VERSION:
    raise StoreError(f"unsupported layer store format {version}: rebuild it with mnv ingest")
```

Also use `descriptions.get(name, "")`, or raise `StoreError`, for unknown columns. Add a test with the `FORMAT_1_DDL` fixture from `tests/test_store.py`.

## Info

### IN-01: Duration comment and D-13 disagree when every utterance is timed

**File:** `src/mnv/layers.py:286-287`
**Issue:** D-13 says "the last utterance (in reader order) that has a time". The code takes the last timed utterance in record order. Record order is time-sorted when every utterance has a time. So for starts `[30, 5, 10]` the code gives 30 (the largest start), and D-13 read literally gives 10. Only the mixed case `[30, None, 5]` is tested.
**Fix:** Decide which reading is meant. Then align the comment or the code, and add an all-timed, out-of-order test.

### IN-02: `line` is used for an int and for loop strings in `_read_captions`

**File:** `src/mnv/ingest.py:512, 534, 537`
**Issue:** `line = block[at][0] ...` (an int line number) shares its name with the comprehension variable in `payload = [line for _, line in block[...]]`. Python 3 gives a comprehension its own scope, so `_Cue(..., line)` still gets the int. But the name is easy to break in a later edit.
**Fix:** Rename the int to `start_line`.

### IN-03: Phantom requirement — `test_relaxed_store_does_no_schema_work` guards removed code

**File:** `tests/test_store.py:491-517`
**Category:** necessity
**Issue:** The test checks that ingest issues no `ALTER`. The only `ALTER` source, `_relax_null_columns`, was removed in this phase (`src/mnv/store.py`, diff of `_write_store`), and format 1 stores are now refused (D-06). So the guarded state can no longer occur. The test name still says "relaxed store". Its spy also wraps only `execute`, not `executemany`.
**Fix:** Remove it, or rename it so it states what it still checks (the changed-file replace path), and give it a real assertion.

### IN-04: Stale comment about accepted ingest suffixes

**File:** `tests/test_cli_ingest.py:955-956`
**Issue:** The comment says "`mnv ingest` takes only .txt and .vtt names". `_find_sources` now accepts `DEFAULT_SUFFIXES` (`.txt .vtt .srt .json .docx`), and `test_ingest_accepted_types_from_folder` ingests `whisper.json` directly.
**Fix:** Update the comment, or ingest `whisper.json` under its real name.

### IN-05: Layer settings are not stored, so a store can mix window budgets without notice

**File:** `src/mnv/store.py:415`
**Issue:** By D-16, a changed `layers.*` value does not re-ingest unchanged files. New or changed files then get the new budget. The store records no settings, so nothing can detect a store with mixed window sizes. The later EVAL change rebuilds with `window_max_tokens: 100`, which works only from an empty store.
**Fix:** No change needed for this phase. Consider a README note that a changed `layers.*` value needs a rebuild, or a future `store_info` key.

### IN-06: The 1,200-word D-11 case does not assert that an ownerless segment exists

**File:** `tests/test_segments.py:112-122`
**Issue:** For `words=1200` the build gives 2 segments, and the second has `utterance_ids == []` (verified). The test checks empty segments only inside a loop over whatever it finds. It requires `empty` only for 3,200 words. If a change stopped producing the ownerless segment, the 1,200-word case would still pass.
**Fix:** Pin the expected layout for both sizes, for example `[len(r[0]) for r in segment_rows] == [3, 3]` and `assert empty` for 1,200.

---

_Reviewed: 2026-12-14T08:08:19Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
