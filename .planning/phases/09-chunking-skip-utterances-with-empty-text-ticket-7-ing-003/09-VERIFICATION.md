---
phase: 09-chunking-skip-utterances-with-empty-text-ticket-7-ing-003
verified: 2026-12-05T22:21:01Z
status: passed
score: 11/11 must-haves verified
covered_files:
  - ".planning/phases/09-chunking-skip-utterances-with-empty-text-ticket-7-ing-003/09-01-PLAN.md"
  - ".planning/phases/09-chunking-skip-utterances-with-empty-text-ticket-7-ing-003/09-01-SUMMARY.md"
  - "src/mnv/chunking.py"
  - "tests/test_chunking.py"
covered_digest: "v4:sha256:0ae2e221c3b3a594793d4b1dfd1e30b9c6318a565d7fa8e1ed86260b0e1351e2"
behavior_unverified: 0
overrides_applied: 0
---

# Phase 9: Chunking: skip utterances with empty text (ticket 7, ING-003) Verification Report

**Phase Goal:** Chunking skips utterances whose text is empty or only whitespace, and the ING-003 scenario test runs on data/2026-11-03-weekly-sync.txt with the real .txt reader (ticket 7). Requirement text: openspec/changes/add-search-core/specs/ingest/spec.md (ING-003, "Chunks keep speaker and time").
**Verified:** 2026-12-05T22:21:01Z (HEAD ed5ba83, merge-base with main ce8940a)
**Status:** passed
**Re-verification:** No — initial verification

## Goal Achievement

### Ticket 7 acceptance criteria

| # | Criterion | Verdict | Evidence |
|---|-----------|---------|----------|
| AC1 | An empty or whitespace-only utterance yields no chunk (silent skip); non-empty neighbours chunk as before | ✓ VERIFIED | `src/mnv/chunking.py:49-50` `if not utterance.text.strip(): continue` is the first statement of the loop, before word count and grouping. No log, raise or print; module imports remain only `collections.abc`, `dataclasses`, `typing` (lines 6-8). Tests (`tests/test_chunking.py:169-217`): `test_blank_utterance_first_is_skipped`, `test_blank_utterance_in_the_middle_adds_nothing[empty,space,spaces,tab_newline,unicode_spaces]`, `test_blank_utterance_last_adds_nothing`, `test_all_blank_utterances_give_no_chunks`, `test_blank_utterance_does_not_shift_120_word_boundary[exactly_120,121]`. `uv run pytest tests/test_chunking.py -k blank` -> `13 passed`. "As before": differential check, new `chunk_utterances(raw)` equals the merge-base `chunk_utterances(raw minus blanks)` on 3000 random inputs (790 had no blanks, so identical to old behaviour). |
| AC2 | ING-003 scenario test on data/2026-11-03-weekly-sync.txt with the real .txt reader | ✓ VERIFIED | `tests/test_chunking.py:231-241` `test_weekly_sync_is_chunked` calls `read_txt` from `mnv.ingest` (import at line 7) on `DATA_DIR / "2026-11-03-weekly-sync.txt"` (module-relative, line 227), meeting id `path.stem`. Asserts non-empty result, every chunk has `meeting_id == "2026-11-03-weekly-sync"`, `len(speakers) >= 1`, int `start_seconds`, and starts `[5, 181]`. `uv run pytest tests/test_chunking.py::test_weekly_sync_is_chunked -v` -> `PASSED`. Data file is tracked (`git ls-files data/`). |
| AC3 | No other ING-003 behaviour change; openspec/ unchanged | ✓ VERIFIED | `git diff $(git merge-base HEAD main) -- openspec/` -> 0 bytes. Files changed outside `.planning/` vs merge-base: only `src/mnv/chunking.py` (+5 lines: 2 code, 3 docstring) and `tests/test_chunking.py` (+76 lines, 0 removed lines, so the 17 pre-existing tests are untouched). Differential check above shows the only behaviour difference is the dropping of blank utterances. |
| AC4 | Full suite and lint green | ✓ VERIFIED | `uv run pytest` -> `56 passed in 0.03s`. `uv run ruff check .` -> `All checks passed!` (exit 0). |
| Extra | New tests actually exercise the skip | ✓ VERIFIED | Mutation in a scratch copy (worktree untouched): removing lines 49-50 makes 10 tests fail: `test_blank_utterance_first_is_skipped`, all 5 `test_blank_utterance_in_the_middle_adds_nothing[...]`, `test_blank_utterance_last_adds_nothing`, `test_all_blank_utterances_give_no_chunks`, both `test_blank_utterance_does_not_shift_120_word_boundary[...]` (`10 failed, 21 passed`). The 3 `test_non_blank_utterance_is_chunked_unchanged` cases stay green under that mutation by design: they guard the opposite direction (see prohibition). |

### Observable Truths (roadmap goal + PLAN must_haves)

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | Roadmap goal: chunking skips empty/whitespace-only utterances and the ING-003 scenario test runs with the real .txt reader | ✓ VERIFIED | AC1 + AC2 above |
| 2 | Plan AC1: skip in every position, 13 `-k blank` tests pass | ✓ VERIFIED | `13 passed, 18 deselected`; mutation proves 10 of them depend on the skip |
| 3 | Plan AC2: weekly sync chunked with real `read_txt`, starts `[5, 181]` | ✓ VERIFIED | test passes; data file has 13 utterances, line 1 is the `#` title |
| 4 | Plan AC3: 17 old tests unchanged, 56 passed, ruff clean | ✓ VERIFIED | 0 removed lines in test diff; `56 passed`; `All checks passed!` |
| 5 | Silent drop, exactly 3 import lines in chunking.py | ✓ VERIFIED | `grep -n "^import\|^from" src/mnv/chunking.py` -> lines 6, 7, 8 only; no logging/raise/print added |
| 6 | Spec not edited; only the two product files changed outside `.planning/` | ✓ VERIFIED | openspec diff empty; `git diff --name-only` outside `.planning/` lists only the two files |
| 7 | Edge adjacency: blank does not move the 120-word boundary | ✓ VERIFIED | `test_blank_utterance_does_not_shift_120_word_boundary[exactly_120,121]` pass, fail under mutation |
| 8 | Edge empty: `[]` for empty input and for all-blank input; single non-blank -> one chunk | ✓ VERIFIED | `test_empty_input_gives_no_chunks`, `test_all_blank_utterances_give_no_chunks`, `test_non_blank_utterance_is_chunked_unchanged` pass |
| 9 | Edge encoding: Python str whitespace (incl. U+00A0, U+3000) skipped; padded non-blank text kept byte for byte | ✓ VERIFIED | `[unicode_spaces]` and `[padded]` cases pass; `str.strip()` and `str.split()` share the same whitespace definition |
| 10 | Edge ordering: remaining utterances keep input order; speakers in first-appearance order | ✓ VERIFIED | `test_blank_utterance_in_the_middle_adds_nothing` expects `["A","B"]` / `"one two"`; random check: joined chunk text == joined non-blank texts in order |
| 11 | Edge concurrency (`verification: backstop`): pure function, no module mutable state, no I/O, no input mutation | ✓ VERIFIED (directly observed) | Non-inferable truth; confirmed by observed behavior, not presence. Script run 1 (2000 random inputs incl. blanks): input list equal to a deepcopy snapshot after the call, two calls give equal results, every module global is the same object before and after. Script run 2: `sys.addaudithook` recording `open`/`socket`/`subprocess`/`os.*`/`import` events during 500 calls -> `none`. |

**Score:** 11/11 truths verified (0 present, behavior-unverified)

### Prohibitions

| Prohibition | Tier | Status | Enforcement evidence |
|-------------|------|--------|----------------------|
| MUST NOT drop or alter an utterance with at least one non-whitespace character | test | ✓ VERIFIED (wired enforcement) | `test_non_blank_utterance_is_chunked_unchanged[short,punctuation,padded]` at `tests/test_chunking.py:220-224`, passing. Mutation A (skip if stripped length < 3) fails all 3 cases; mutation B (strip text in `_make_chunk`) fails `[padded]`. Not flagged: enforcement exists and is shown to fail on violation. |

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `src/mnv/chunking.py` | skip of blank utterances, `contains: "if not utterance.text.strip():"` | ✓ VERIFIED | `verify.artifacts` -> passed; line 49. Exports `Chunk`, `UtteranceLike`, `MAX_WORDS`, `chunk_utterances` |
| `tests/test_chunking.py` | blank tests + `def test_weekly_sync_is_chunked` | ✓ VERIFIED | `verify.artifacts` -> passed (2/2, exit 0) |

### Key Link Verification

| From | To | Via | Status |
|------|----|-----|--------|
| tests/test_chunking.py | src/mnv/chunking.py | `from mnv.chunking import Chunk, chunk_utterances` (line 6) | ✓ WIRED |
| tests/test_chunking.py | src/mnv/ingest.py | `from mnv.ingest import read_txt` (line 7) | ✓ WIRED |
| tests/test_chunking.py | data/2026-11-03-weekly-sync.txt | `DATA_DIR = Path(__file__).resolve().parent.parent / "data"` (line 227) | ✓ WIRED |

`verify.key-links` -> 3/3 verified, exit 0.

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
|----------|---------------|--------|--------------------|--------|
| test_weekly_sync_is_chunked | `read_txt(path).utterances` | real file `data/2026-11-03-weekly-sync.txt` via `parse_txt` | yes, 13 utterances -> 2 chunks | ✓ FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Full suite | `uv run pytest` | `56 passed in 0.03s` | ✓ PASS |
| Lint | `uv run ruff check .` | `All checks passed!` | ✓ PASS |
| Blank tests | `uv run pytest tests/test_chunking.py -k blank -q` | `13 passed, 18 deselected` | ✓ PASS |
| Scenario test | `uv run pytest tests/test_chunking.py::test_weekly_sync_is_chunked -v` | `PASSED` | ✓ PASS |
| Skip removed (scratch copy) | delete lines 49-50, run `tests/test_chunking.py` | `10 failed, 21 passed` | ✓ PASS (tests bite) |
| Differential vs merge-base | new(raw) vs `git show ce8940a:src/mnv/chunking.py`(raw minus blanks), 3000 random inputs | all equal | ✓ PASS |
| openspec untouched | `git diff $(git merge-base HEAD main) -- openspec/ \| wc -c` | `0` | ✓ PASS |

### Probe Execution

No `scripts/*/tests/probe-*.sh` exists and the phase declares none. Step 7c: not applicable.

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|-------------|-------------|--------|----------|
| ING-003 | 09-01-PLAN.md | Chunks keep speaker and time (openspec/changes/add-search-core/specs/ingest/spec.md) | ✓ SATISFIED | Spec scenario "A meeting is chunked" is now an executable test that passes (AC2); 120-word / no-split / meeting id / speakers / start time behaviour unchanged (17 old tests unchanged and green, differential check). No orphaned requirements mapped to Phase 9. |

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| — | — | No TBD/FIXME/XXX/TODO/HACK/placeholder in either changed file | — | none |

### Informational notes (not gaps)

- `test_weekly_sync_is_chunked` does not exercise the skip. It passes with the skip removed, because the .txt reader already drops lines with an empty body (`src/mnv/ingest.py:43-44`). AC2 only asks for the scenario test, so this is fine. The skip evidence is the 10 synthetic-utterance tests listed above.
- `chunk_utterances` has no production caller yet (`grep -rn chunk_utterances src/` finds only its definition). This predates phase 9; the index work (IDX-001) will call it.

### Human Verification Required

None. No human-check blocks in the plan; the one non-inferable truth was confirmed by directly observed behavior.

### Gaps Summary

No gaps. All four ticket 7 acceptance criteria, all plan truths, the test-tier prohibition, artifacts and key links are verified with command output. The new tests were shown to fail when the skip is removed, and openspec/ is unchanged against the merge-base with main.

---

_Verified: 2026-12-05T22:21:01Z_
_Verifier: Claude (gsd-verifier)_
