---
phase: 38-store-format-2-windows-and-segments
plan: 02
subsystem: testing
tags: [mcp, fetch, duckdb, fixtures, segments, lay-006]

requires:
  - phase: 38-store-format-2-windows-and-segments
    provides: "38-01 store format 2 (windows, segments over windows, new columns)"
provides:
  - "tests/fixtures/topics.txt: 24 speakerless paragraphs in three disjoint topics (gardening, ships, music)"
  - "tests/test_topics_fixture.py: LAY-006 Three topics preconditions"
  - "mcp_fetch returns SELECT * EXCLUDE (embedding) rows for meetings, segments and utterances"
  - "quoted_topics_store fixture; D-08 multi-segment fetch checks on topics stores"
affects: [38-08, phase-39, phase-40]

actuals:
  tokens: 6904
  tasks: 2
  commits: 4
plan_head_before: 477bd927e1ec3023aa27c8672ea17ed16c6ed5a8
plan_head_after: c16de69b5b068c7e32be98c4555013339dfdd022

tech-stack:
  added: []
  patterns:
    - "MCP fetch reads SELECT * EXCLUDE (embedding), so new store columns reach clients with no change in mcp_fetch"
    - "Tests that need several segments build a store from tests/fixtures/topics.txt"

key-files:
  created:
    - tests/fixtures/topics.txt
    - tests/test_topics_fixture.py
  modified:
    - src/mnv/mcp_fetch.py
    - tests/test_mcp_fetch_payload.py
    - tests/test_mcp_retrieval.py

key-decisions:
  - "38-02: topics.txt keeps one line per paragraph (49 lines); paragraph k of a topic takes pool sentences from index 3k onward, until the paragraph reaches 110 tokens"
  - "38-02: quoted_topics_store cue starts are 10 + 10 * block + [2, 0, 1, 5, 3, 4, 7, 6][n % 8] seconds, so time order is permuted only inside each topic block of 8"

requirements-completed: [LAY-006]

coverage:
  - id: D1
    description: "tests/fixtures/topics.txt reads as 24 speakerless, untimed utterances of 110 to 119 tokens, in three topics whose vocabularies are disjoint after STOP_WORDS"
    requirement: LAY-006
    verification:
      - kind: unit
        ref: "tests/test_topics_fixture.py#test_topics_fixture_has_three_disjoint_topics"
        status: pass
      - kind: unit
        ref: "tests/test_topics_fixture.py#test_topics_paragraphs_fit_one_window_each"
        status: pass
    human_judgment: false
  - id: D2
    description: "MCP fetch returns every stored column of the item except embedding"
    verification:
      - kind: integration
        ref: "tests/test_mcp_fetch_payload.py#test_fetch_payload_plain_item"
        status: pass
      - kind: integration
        ref: "tests/test_mcp_retrieval.py#test_fetch_plain"
        status: pass
      - kind: integration
        ref: "tests/test_mcp_retrieval.py#test_fetch_parent_chain"
        status: pass
      - kind: integration
        ref: "tests/test_mcp_retrieval.py#test_fetch_meeting_segments"
        status: pass
    human_judgment: false
  - id: D3
    description: "D-08 multi-segment checks run on topics stores with len(segment_ids) > 1 and len(utterance_ids) > 1 kept; the quoted id Omar's ordering#u0042 still round-trips"
    verification:
      - kind: integration
        ref: "tests/test_mcp_retrieval.py#test_fetch_edges_and_order"
        status: pass
      - kind: integration
        ref: "tests/test_mcp_fetch_payload.py#test_fetch_payload_stored_child_order"
        status: pass
      - kind: integration
        ref: "tests/test_mcp_fetch_payload.py#test_fetch_payload_boundary_relations"
        status: pass
    human_judgment: false

duration: 5min
completed: 2026-12-14
status: complete
---

# Phase 38 Plan 02: Topics fixture and format-independent MCP fetch Summary

**The new three-topic fixture `tests/fixtures/topics.txt` gives 3 segments with the `hash` embedder. MCP `fetch` now returns every stored column except `embedding`. The D-08 multi-segment fetch tests run on topics stores, so the whole suite is green on store format 2.**

## Performance

- **Duration:** about 5 min of execution
- **Started:** 2026-12-14T06:04:07Z
- **Completed:** 2026-12-14T06:09Z
- **Tasks:** 2
- **Files:** 5 (2 created, 3 modified)

## Accomplishments
- `tests/fixtures/topics.txt` has the header `# Three topics` and 24 paragraphs: gardening 1-8, ships 9-16, music 17-24.
  - Each paragraph is built from a pool of 8 topic sentences.
  - By `tokenize`, the paragraphs have 110 to 119 tokens.
  - The fixture has no colon, no digits and only ASCII letters, spaces, commas and full stops.
- `tests/test_topics_fixture.py` pins the LAY-006 "Three topics" preconditions. The expectations are written by hand.
- `src/mnv/mcp_fetch.py` reads `SELECT * EXCLUDE (embedding)` for all three layers. The new columns are `metadata`, `duplicate_of`, `window_ids`, `end_seconds` and `source_line`. MCP clients now get them.
- `quoted_topics_store` writes the 24 paragraphs as WebVTT cues of `Omar's ordering#u0042.vtt`. `reordered_transcript_store` now builds on it and keeps every assertion.
- `test_fetch_edges_and_order` ingests the topics text into its own store and uses the meeting id `topics`.

## Observed facts (requested by the plan output)

- **Topics fixture ingested with `hash` (format 2 store):** 24 windows and **3 segments**.
  - `topics#s01` holds `#u0001`-`#u0008` and starts at window `#w0001`.
  - `topics#s02` holds `#u0009`-`#u0016` and starts at window `#w0009`.
  - `topics#s03` holds `#u0017`-`#u0024` and starts at window `#w0017`.

  The cuts are therefore `[0, 8, 16, 24]`. Plan 38-08 pins them in a test.
- **Token counts per paragraph (`len(tokenize(text))`):**
  - gardening: 117, 116, 118, 117, 117, 118, 116, 117
  - ships: 118, 118, 110, 118, 119, 110, 117, 119
  - music: 112, 117, 119, 111, 117, 111, 110, 117
- **Cue time permutation in `quoted_topics_store`:** cue `n` (0-based) starts at `10 + 10 * (n // 8) + [2, 0, 1, 5, 3, 4, 7, 6][n % 8]` seconds and ends 0.5 s later.
  - The times run from 10 s to 37 s, and each topic keeps its own 10-second block.
  - In source order, speakers alternate between `Priya` and `Omar`, so SRC-007 never merges two cues. The reader gives 24 utterances.
  - Observed after the plan with a scratch build of the same store: 24 utterances, **12 windows** and **3 segments of 8 utterances**. The segments start at `#u0002`, `#u0010` and `#u0018`, the earliest cue of each topic block.
  - There are 12 windows, not 24, for this reason:
    - The layer build sorts fully timed records by start time.
    - In time order, some same-speaker cues are neighbours, and they form turns of up to 3 paragraphs.
    - A turn over 200 tokens is one window of its own. That is the long-turn stub that plan 38-04 resolves.
  - No turn crosses a topic block. The last cue of each block and the first cue of the next block have different speakers. So the segments stay aligned with the topics.
  - Both reorder preconditions of the fixture hold. Position order is time order, so it already differs from sorted id order.

## Task Commits

1. **Task 1: Three-topic fixture with its precondition tests**
   - `b9dc32c` (test, RED)
   - `c6a36a4` (feat, GREEN)
2. **Task 2: Fetch every non-embedding column; D-08 multi-segment checks on topics stores**
   - `73af21e` (test, RED)
   - `c16de69` (fix, GREEN)

**Plan metadata:** see the docs commit after this SUMMARY.

## TDD Gate Compliance

- **Task 1:**
  - RED was `b9dc32c`. The JUnit report verdict was `RED_EVIDENCE_OK` (`target_test_failed`).
  - Semantic assessment: both target tests ran and failed with `FileNotFoundError`, because `tests/fixtures/topics.txt` did not exist yet. That is the missing deliverable itself, not a collection or import fault. The fixture is test data, so the "behaviour" under test is its presence and shape.
  - GREEN was `c6a36a4`, and both tests passed.
- **Task 2:**
  - RED was `73af21e`. The JUnit report verdict was `RED_EVIDENCE_OK` (`target_test_failed`, target `test_fetch_edges_and_order`).
  - Semantic assessment: all 8 failures are equality assertions between a fetch payload and the `SELECT * EXCLUDE (embedding)` row. The rows hold columns that fetch did not return. The run had no fixture ERRORs.
    - The 2 ERRORs from the 38-01 run were gone, because the new fixture has 3 segments.
    - `test_fetch_edges_and_order` passed both of its multi-segment preconditions and failed later, inside `_fetch_children`.
  - GREEN was `c16de69`.
- No REFACTOR commit was needed.

## Files Created/Modified
- `tests/fixtures/topics.txt`: the three-topic synthetic meeting (LAY-006, D-08).
- `tests/test_topics_fixture.py`: tests of the fixture preconditions.
- `src/mnv/mcp_fetch.py`: `_LOOKUPS` now use `SELECT * EXCLUDE (embedding)`. `_PARENTS`, `_CHILDREN` and the error texts are unchanged.
- `tests/test_mcp_fetch_payload.py`:
  - new `quoted_topics_store` fixture;
  - `reordered_transcript_store` builds on it;
  - the plain fetch asserts the item has no `embedding` key.
- `tests/test_mcp_retrieval.py`: `test_fetch_edges_and_order` runs on a topics store.

## Decisions Made
- The fixture keeps one line per paragraph, which gives 49 lines against `min_lines: 48`.
- The plan's word list did not cover every shared word. The first sentence pools shared `heavy` and `inside` (gardening and ships) and `keeps` (gardening and music). The gardening sentences were reworded to remove them.
- `quoted_transcript_store` and its other user, `test_fetch_payload_broken_stored_link`, are unchanged, as the plan asks.

## Deviations from Plan

None - plan executed exactly as written.

The plan assumed that this worktree still had store format 1 (plan 38-01 not merged). In fact, plan 38-01 was already on this branch, so every check here ran on format 2. That matches the post-merge gate the plan describes, so no task changed.

## Verification (plan-level)

- `uv run pytest tests/test_topics_fixture.py tests/test_mcp_fetch_payload.py tests/test_mcp_retrieval.py tests/test_mcp_search_payload.py tests/test_mcp_server.py -q`: `79 passed`.
- `uv run pytest -q`: `1727 passed, 4 deselected in 117.97s`. The 4 deselected tests are the `-m model` tests.
  - The 8 failures and errors from 38-01 are fixed.
  - The `test_command_provider` timing flake did not recur.
- `uv run ruff check .`: `All checks passed!`
- `grep -c ':' tests/fixtures/topics.txt`: `0`.
- `grep -c "EXCLUDE (embedding)" src/mnv/mcp_fetch.py`: `3`.
- `grep -c "len(segment_ids) > 1" tests/test_mcp_retrieval.py`: `1`.
- `test_fetch_meeting_segments` was not edited. It passes from the `EXCLUDE` change alone.

## Issues Encountered

- Commit `b9517e6` (the STATE and decisions docs commit) has no `Co-Authored-By` trailer. It came from the `gsd-tools query commit` helper, which adds none. History is not rewritten. Later commits were made with plain `git commit` and carry the trailer.
- The Task 2 commit message `73af21e` says that `reordered_transcript_store` "has 3 segments to reorder". The scratch build above confirms that.

## Requirements Status

`requirements-completed` copies the plan's `[LAY-006]`, as the template asks. `REQUIREMENTS.md` does not tick LAY-006 yet. `requirements.ready-ids` blocked it, because sibling plans of phase 38 also declare it and have no SUMMARY yet. It is ticked when the last declaring plan finishes.

`roadmap.update-plan-progress 38` made no change. `ROADMAP.md` has no plan-count table for phase 38, and the tool counted 2 of 8 summaries.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- Plan 38-08 can pin the window-level cuts `[0, 8, 16, 24]` on `tests/fixtures/topics.txt`.
- Any future store column reaches MCP `fetch` with no change in `mcp_fetch.py`.

## Self-Check: PASSED

- FOUND: `tests/fixtures/topics.txt`, `tests/test_topics_fixture.py`
- FOUND commits: `b9dc32c`, `c6a36a4`, `73af21e`, `c16de69`
