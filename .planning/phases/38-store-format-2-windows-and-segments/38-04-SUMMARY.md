---
phase: 38-store-format-2-windows-and-segments
plan: 04
subsystem: layers
tags: [windows, lay-004, lay-005, long-turn-split, cjk, d-18]

requires:
  - phase: 38-store-format-2-windows-and-segments
    provides: "38-01 mnv.windows (token_count, build_windows, window_header) and build_meeting_layers; 38-02 tests/fixtures/topics.txt"
provides:
  - "LAY-004 long-turn split inside build_windows (_split_turn): balanced pieces, Name: prefix on every piece of a speaker turn, in-word cut of words over 16 tokens, D-18 prefix plus one token"
  - "tests/test_windows.py: every LAY-004 and LAY-005 scenario, the D-05 and D-18 cases and the 16-token cut threshold"
affects: [38-05, 38-06, 38-07, 38-08, phase-39, phase-40]

actuals:
  tokens: 4979
  tasks: 2
  commits: 3
plan_head_before: 88fbc0028a4d58bd3f8bf77654d4b9033458d87a
plan_head_after: bd7851941bfa0675637f8d272c67dda0db85a088

tech-stack:
  added: []
  patterns:
    - "Long-turn pieces are built from words that keep their record and a glued flag, so piece texts are slices of the stored text and every piece cites the utterances it touches"
    - "Piece fit is checked first on prefix sums, then on token_count of the rendered piece text"

key-files:
  created:
    - tests/test_windows.py
  modified:
    - src/mnv/windows.py
    - .planning/WINDOWS.md

key-decisions:
  - "38-04: a word of more than 16 tokens (or more than the room left after the Name: prefix) is cut into one-token parts sliced from the original text; this keeps the n + 1 recompute to a few steps (T-38-09)"
  - "38-04: zero-cost words (punctuation only) after the word that reaches a piece target stay in that piece, so a piece never starts with a dangling dash"
  - "38-04: n starts at max(ceil(T / B), ceil(text tokens / (B - prefix))); no smaller n can fit, so the result equals stepping from ceil(T / B)"
  - "38-04 (D-18): when the Name: prefix alone has window_max_tokens tokens or more, each piece is the full prefix plus one token of text; it is the only window allowed over budget"

patterns-established:
  - "tests/test_windows.py builds turns from one-token words (`words(n, start)` gives w001 w002 ...), so token costs are exact and expected texts are written by hand"

requirements-completed: [LAY-004, LAY-005]

coverage:
  - id: D1
    description: "Token count, overlap rule, 40-turn budget and order, one short utterance: whole-turn windows of plan 38-01 pinned"
    requirement: LAY-004
    verification:
      - kind: unit
        ref: "tests/test_windows.py#test_token_count_counts_tokens_and_cjk_characters"
        status: pass
      - kind: unit
        ref: "tests/test_windows.py#test_overlap_rule"
        status: pass
      - kind: unit
        ref: "tests/test_windows.py#test_forty_turns_respect_budget"
        status: pass
      - kind: unit
        ref: "tests/test_windows.py#test_one_short_utterance_is_one_window"
        status: pass
    human_judgment: false
  - id: D2
    description: "A turn over the budget is split: 167/166/167, 200 vs 201 tokens, speaker pieces within budget, CJK run cut inside the word, 16-token cut threshold"
    requirement: LAY-004
    verification:
      - kind: unit
        ref: "tests/test_windows.py#test_long_turn_split_167_166_167"
        status: pass
      - kind: unit
        ref: "tests/test_windows.py#test_turn_at_budget_edge"
        status: pass
      - kind: unit
        ref: "tests/test_windows.py#test_long_speaker_turn_pieces_within_budget"
        status: pass
      - kind: unit
        ref: "tests/test_windows.py#test_long_cjk_run_is_cut_inside_the_word"
        status: pass
      - kind: unit
        ref: "tests/test_windows.py#test_split_cuts_only_words_over_16_tokens"
        status: pass
    human_judgment: false
  - id: D3
    description: "D-18: a speaker name that alone reaches the budget gives pieces of the full prefix plus one token, with no text lost"
    requirement: LAY-004
    verification:
      - kind: unit
        ref: "tests/test_windows.py#test_prefix_over_budget_keeps_one_token"
        status: pass
    human_judgment: false
  - id: D4
    description: "Unpunctuated Ukrainian fixture within budget with every word in a window; a full 200-token Ukrainian window with header is embedded uncut (cut_count == 0)"
    requirement: LAY-004
    verification:
      - kind: unit
        ref: "tests/test_windows.py#test_unpunctuated_ukrainian_fixture"
        status: pass
      - kind: integration
        ref: "tests/test_windows.py#test_full_ukrainian_window_is_not_cut"
        status: pass
    human_judgment: false
  - id: D5
    description: "Window text prefixes, header format, stored unfolded header and stable window ids across two fresh stores"
    requirement: LAY-005
    verification:
      - kind: unit
        ref: "tests/test_windows.py#test_window_text_prefixes_known_speakers"
        status: pass
      - kind: unit
        ref: "tests/test_windows.py#test_window_header_format"
        status: pass
      - kind: integration
        ref: "tests/test_windows.py#test_window_header_is_stored_and_text_has_none"
        status: pass
      - kind: integration
        ref: "tests/test_windows.py#test_window_ids_stable_across_two_stores"
        status: pass
    human_judgment: false

duration: 13min
completed: 2026-12-14
status: complete
---

# Phase 38 Plan 04: LAY-004 long-turn split and LAY-005 window scenarios Summary

**A turn longer than `layers.window_max_tokens` is now split into balanced piece windows (167/166/167 for 500 tokens). Every piece of a speaker turn starts with `Name: ` and stays within the budget. The one exception is D-18 (decision 18 of the phase context, a speaker name that alone reaches the budget). Every LAY-004 and LAY-005 scenario now has a passing test in `tests/test_windows.py`.**

## Performance

- **Duration:** 13 min
- **Started:** 2026-12-14T06:29:22Z
- **Completed:** 2026-12-14T06:42:25Z
- **Tasks:** 2
- **Files modified:** 3 (`src/mnv/windows.py`, `tests/test_windows.py` created, `.planning/WINDOWS.md`)

## Accomplishments

- `build_windows` no longer emits an over-budget window. A long turn goes to `_split_turn`:
  - With T the turn's tokens, n starts at `ceil(T / B)`.
  - Piece i ends after the word where the running count first reaches `(2*i*T + n) // (2*n)`, which is `round(i*T/n)` rounded half up.
  - n grows by one until every piece fits.
- Pieces keep provenance. Each word carries its record, so a piece cites every utterance it touches. A piece that starts inside an utterance repeats `Anna: `. Piece texts keep every word exactly as stored: nothing is lowercased, folded or dropped. Inside a split turn, a run of spaces or tabs between words becomes one space; windows of whole turns keep the text unchanged.
- A word of more than 16 tokens, such as a long CJK run with no spaces, is cut into one-token parts between CJK characters or tokens. Parts of one word join with no space inside a piece.
- D-18: when `Name: ` alone has `window_max_tokens` tokens or more, each piece is the full prefix plus exactly one token. The text is never cut and the name is never shortened. These are the only windows allowed over the budget.
- WINDOWS ledger entry 7 ("a turn over window_max_tokens is one window over budget") is marked fixed.

## Performance of the split (T-38-09, ad hoc timing, not committed)

| Input | Windows | Time |
|-------|---------|------|
| 1,000,000-character CJK run, no spaces | 5,000 | 2.9 s |
| 200,000 ordinary words, `Anna` speaker | 1,006 | 1.8 s |
| Adversarial: 199-character CJK words alternating with `ab-cd`, 10k / 20k / 40k words | 5,040 / 10,080 / 20,160 | 3.1 / 6.4 / 13.6 s |
| 300 random speaker turns with CJK words of 1 to 40 characters | 6,706 | 3.3 s, largest window 200 tokens |

Time doubles when the input doubles, so the split is linear in practice. No window was over budget.

## Task Commits

1. **Task 1: Pin token count, overlap, budget, window text and header** - `1c6dd5f` (test)
2. **Task 2: Long-turn split, Ukrainian text, uncut full window, stable ids** - `300e545` (test, RED), `bd78519` (feat, GREEN)

**Plan metadata:** the docs commit after this SUMMARY.

## TDD Gate Compliance

- **Task 2 (full cycle):**
  - RED is `300e545`. The run was `uv run pytest tests/test_windows.py -q --junitxml=...`: 7 failed and 22 passed.
  - The classifier gave `RED_EVIDENCE_OK` (`target_test_failed`) for the target `test_long_turn_split_167_166_167`.
  - Semantic assessment: the target ran and failed on its first assertion, `assert [500] == [167, 166, 167]`. `build_windows` still emitted the 500-token turn as one window. That is the missing LAY-004 split, not a collection, import or fixture fault.
  - The other six failures were the 201-token edge, the speaker pieces, both CJK cases and both D-18 cases. Each failed for the same reason.
  - The Ukrainian, uncut-window and stable-ids tests passed at RED. They pin behaviour that already held, because the fixture has 8 turns of at most 42 tokens.
  - GREEN is `bd78519`: 31 passed. GREEN also added `test_split_cuts_only_words_over_16_tokens`.
- **Task 1 (pins existing code, no valid RED):** the 18 tests pin code from plan 38-01, so they passed on the first run. 38-01 handled its test-only tasks the same way.
  - Mutation check: changing the overlap rule `costs[last] <= overlap_max_tokens` to `<` made `test_overlap_rule[last-turn-at-limit]` fail. The code was then restored.
  - A second mutation dropped the "two or more turns" condition, and nothing failed. That is expected. A one-turn window closes only when its turn plus the next turn exceed the budget, so the overlap fit fails anyway. The rule cannot be observed at any budget.
- **16-token threshold mutation:** setting the threshold to 200 made `short-words-then-200-character-run` and `17-token-words-are-cut` fail. The code was then restored.

## Files Created/Modified

- `src/mnv/windows.py`: `_Word`, `_token_parts` and `_split_turn` added; `build_windows` sends a long turn to `_split_turn`; the old "one window of its own" comment is removed.
- `tests/test_windows.py` (312 lines): 16 test functions, 31 cases.
- `.planning/WINDOWS.md`: entry 7 is marked fixed.

## Decisions Made

- **Cut threshold of 16 tokens:** see Deviation 1.
- **Zero-cost words stay with the previous piece.** Punctuation-only words that follow the word reaching a target stay in that piece. Piece token counts are the same either way. This only avoids a piece that starts with a lone dash and repeats a prefix for it. It does not affect the spec scenario.
- **Start of the n search:** n starts at `max(ceil(T/B), ceil(text tokens / (B - prefix)))`. Every piece of a speaker turn carries at least one prefix, so no smaller n can fit. The result is the same as stepping n up from `ceil(T/B)`; it only saves steps.
- **D-18:** applied as the context decision states. Test: `test_prefix_over_budget_keeps_one_token`, for names of 50 and 60 tokens with `max_tokens=50`.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 2 - Missing critical: T-38-09 mitigation] Words of more than 16 tokens are cut, not only words over the room**
- **Found during:** Task 2 (design, before GREEN)
- **Issue:** Under assumption A2, only a word costing more than the room in an empty piece (`B - prefix`) is cut. A piece then ends up to `room - 1` tokens past its target. With large uncut words, such as 199-character CJK words beside short words, n has to grow to about T/2. Each step costs O(n), so that input runs in quadratic time. T-38-09 is marked `mitigate` and claims a linear split. The literal rule also leaves "a b c" followed by a 200-character run as an unbalanced split.
- **Fix:** a word is cut into one-token parts when it costs more than `min(room, 16)`. The parts are slices of the original word and join with no space inside a piece. Ordinary words (1 to 3 tokens) are never cut. The 167/166/167 scenario and every planned hand value are unchanged.
- **Files modified:** `src/mnv/windows.py`, `tests/test_windows.py` (`test_split_cuts_only_words_over_16_tokens`, and the `short-words-then-200-character-run` case of the CJK test)
- **Verification:** the threshold mutation fails both tests; the timing table above.
- **Committed in:** `bd78519`

**2. [Rule 2 - Strength] Additional test cases beyond the plan's list**
- **Found during:** Tasks 1 and 2
- **Issue:** some planned tests could pass without checking their point.
- **Fix:** added these cases:
  - `test_overlap_rule[last-turn-at-limit]` (60 tokens). This is the only case that catches `<=` changed to `<`.
  - An assertion in `test_forty_turns_respect_budget` that at least one overlap happened, so the "share at most one turn" check is not vacuous.
  - A CJK case with short words before a 200-character run.
  - The 16/17-token threshold test.
- **Committed in:** `1c6dd5f`, `300e545`, `bd78519`

---

**Total deviations:** 2 auto-fixed (both Rule 2). **Impact on plan:** one design choice within assumption A2, made to meet the T-38-09 mitigation, plus extra test strength. No scope added.

## Issues Encountered

None. The full suite was green after GREEN with no other test touched, because no existing test held an over-budget turn.

## Verification

- `uv run pytest tests/test_windows.py -q`: `31 passed`
- `uv run pytest -q`: `1772 passed, 4 deselected in 120.27s`
- `uv run ruff check .`: `All checks passed!`

## Known Stubs

None. This plan closes the 38-01 stub (WINDOWS ledger entry 7).

## Follow-ups for the requirement owner

- **What conflicts:** LAY-004 sets the window budget, `layers.window_max_tokens`. LAY-005 puts `Name: ` before each utterance of a known speaker. Both cannot hold when a speaker name alone has `window_max_tokens` tokens or more.
- **When it happens:** only unbounded WebVTT voice tags or Whisper speaker labels can produce such a name. SRC-006's 40-character limit covers names on speaker lines.
- **What the code does (D-18):** each piece window holds the full prefix plus one token of text, and it may exceed the budget. The text is never cut and the name is never shortened, so no text is lost (SRC-007). `tests/test_windows.py::test_prefix_over_budget_keeps_one_token` pins this.
- **Suggested follow-up:** the requirement owner decides whether LAY-004 or LAY-005 needs an OpenSpec note. `openspec/` was not edited, because GSD never edits it. No ticket was created.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Ad hoc smoke test, not committed: one speakerless paragraph of 3,200 words, and one of 1,200 words, ingested through `store.ingest` with hash.
  - Results: 16 windows and 4 segments; 6 windows and 2 segments.
  - Every window is at most 200 tokens, and every window id is in exactly one segment.
  - Segments made only of pieces have `utterance_ids = []` and `text = ""`, as D-11 says.
  - Plan 38-08 owns the committed test for this case (RESEARCH Pitfall 10).

- Every window builder caller now gets budget-respecting windows. The only exception is the D-18 case.
- Long turns can now produce many piece windows. That makes the D-11 case reachable in real ingests: a segment made only of pieces owns no utterance. `build_meeting_layers` already handles it (38-01).
- Ready for 38-05.

## Self-Check: PASSED

- FOUND: `tests/test_windows.py`, `src/mnv/windows.py`
- FOUND commits: `1c6dd5f`, `300e545`, `bd78519`
- `grep -c '^## Follow-ups for the requirement owner$'` on this file prints 1
