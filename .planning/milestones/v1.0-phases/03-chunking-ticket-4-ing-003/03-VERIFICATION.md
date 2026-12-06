---
phase: 03-chunking-ticket-4-ing-003
verified: 2026-12-05T19:02:48Z
status: passed
score: 6/6 must-haves verified
covered_files:
  - ".planning/phases/03-chunking-ticket-4-ing-003/03-01-PLAN.md"
  - ".planning/phases/03-chunking-ticket-4-ing-003/03-01-SUMMARY.md"
  - "src/mnv/chunking.py"
  - "tests/test_chunking.py"
covered_digest: "v4:sha256:b74c17b2de2e66143b4f1ee3dfcd616dc25408631e7cefd8783030deb8f7d5f5"
behavior_unverified: 0
overrides_applied: 0
---

# Phase 3: Chunking (ticket #4, ING-003) Verification Report

**Phase goal:** Group the utterances of one meeting into chunks. Each chunk keeps the meeting id, the speakers and the start time (ticket #4).
**Requirement:** ING-003 (chunking requirement), in `openspec/changes/add-search-core/specs/ingest/spec.md` lines 17-22.
**Verified:** 2026-12-05T19:02:48Z
**Status:** passed
**Re-verification:** No. This is the first verification.

## Gates

| Command | Result | Exit |
| ------- | ------ | ---- |
| `uv run pytest` | `18 passed in 0.01s` (17 in `tests/test_chunking.py`, 1 in `tests/test_package.py`) | 0 |
| `uv run ruff check .` | `All checks passed!` | 0 |

`tests/test_chunking.py` has no skip, xfail or TODO markers. A grep for `skip|TODO|FIXME|XXX|TBD|HACK|PLACEHOLDER` in both phase files found nothing.

## Owner acceptance checks

### Check 1: group by word count only, at most 120 words, never split

**Met.**

- The rule is one line: `src/mnv/chunking.py:47`. It reads `if group and words + count > MAX_WORDS:`. A new chunk starts only when the next utterance would push the total over 120.
- `MAX_WORDS = 120` is set at `src/mnv/chunking.py:10`.
- Words are counted with `len(utterance.text.split())` at `src/mnv/chunking.py:46`.
- The loop appends whole utterances only (`src/mnv/chunking.py:50`). No code slices text.
- The `group and` guard puts an utterance over 120 words into its own chunk. It never splits it.
- The loop has no time check and no speaker check (`src/mnv/chunking.py:45-53`).

Tests (all pass):

- `test_group_consecutive_utterances_while_at_most_120_words` (`tests/test_chunking.py:58`): four 40-word utterances give 2 chunks. The first has exactly 120 words.
- `test_boundary_exactly_120_words_stays_one_chunk` (`tests/test_chunking.py:67`): 60 + 60 words stay in one chunk.
- `test_boundary_121_words_starts_new_chunk` (`tests/test_chunking.py:74`): 60 + 61 words give two chunks.
- `test_boundary_word_count_splits_on_any_whitespace` (`tests/test_chunking.py:82`): tabs, newlines and double spaces count correctly.
- `test_never_split_each_utterance_text_whole_in_one_chunk` (`tests/test_chunking.py:90`): every utterance sits in exactly one chunk. The joined chunk text equals the joined input text.
- `test_oversize_utterance_is_own_chunk[first|middle|last]` (`tests/test_chunking.py:106-119`): a 125-word utterance is its own chunk in every position.
- `test_time_gap_does_not_break_chunk` (`tests/test_chunking.py:122`): a 7200-second gap does not start a new chunk.
- `test_speaker_turn_does_not_break_chunk` (`tests/test_chunking.py:128`): speakers A, B, A, B stay in one chunk.

### Check 2: several speakers per chunk, unique, in order of first appearance

**Met.**

- `speakers=list(dict.fromkeys(u.speaker for u in group))` at `src/mnv/chunking.py:61`. This keeps unique names in first-appearance order. It builds a new list for each chunk.
- `test_speakers_unique_in_order_of_first_appearance` (`tests/test_chunking.py:137`): input B, A, B, C, A gives `["B", "A", "C"]`.
- `test_speakers_computed_per_chunk` (`tests/test_chunking.py:146`): the result is `[["A", "B"], ["B", "C"]]`. The two lists are different objects.
- `test_tracer_end_to_end_chunks_carry_all_fields` (`tests/test_chunking.py:21`): Anna, Marco, Anna gives `["Anna", "Marco"]`.

### Check 3: input is utterances with speaker, start time in seconds and text

**Met.**

- The input type is `UtteranceLike` at `src/mnv/chunking.py:13-23`. It declares `speaker`, `start_seconds` and `text`.
- The tests build utterances in the test with a local dataclass `U` (`tests/test_chunking.py:9-14`).
- The weekly-sync sample test is not required. The `.txt` reader (`src/mnv/ingest.py`, from ING-001, the plain-text reader requirement) is not on main. `git ls-tree -r main` and `git ls-tree -r origin/main` list only `src/mnv/__init__.py` under `src/`. Both point at commit `3663c7f`.
- The branch has no merge commits since the phase started (`git log --merges 95403fd..HEAD` is empty). No cross-branch write happened.

### Check 4: keep only the first utterance's start time, in seconds, fractions allowed

**Met.**

- `start_seconds=group[0].start_seconds` at `src/mnv/chunking.py:62`. It takes the first utterance's start, not the smallest one.
- The type is `int | float` at `src/mnv/chunking.py:20` (input) and `src/mnv/chunking.py:30` (chunk). This came from the fix for WR-01 (review finding on fractional start times), commit `f655713`.
- `Chunk` has no end time and no per-utterance times (`src/mnv/chunking.py:26-31`).
- `test_start_seconds_is_first_utterance_start` (`tests/test_chunking.py:160`): starts 30.5, 10 and 50 give chunk starts `[30.5, 50]`. A smaller later start does not replace 30.5.
- `test_chunk_fields_are_exactly_the_four_ticket_fields` (`tests/test_chunking.py:40`) shows there is no end-time field.

### Check 5: each chunk has meeting id, speakers, start time, text and nothing else

**Met.**

- `Chunk` is a frozen dataclass with exactly `meeting_id`, `speakers`, `start_seconds` and `text` (`src/mnv/chunking.py:26-31`).
- `chunk_utterances(utterances, meeting_id)` puts the given id on every chunk (`src/mnv/chunking.py:34`, `src/mnv/chunking.py:59`).
- The caller derives the id with `Path(file).stem`. The docstring says so (`src/mnv/chunking.py:38-40`).
- `test_chunk_fields_are_exactly_the_four_ticket_fields` (`tests/test_chunking.py:40`) checks the exact field list and order.
- `test_meeting_id_is_kept_on_every_chunk` (`tests/test_chunking.py:44`) builds the id from `Path("data/2026-11-03-weekly-sync.txt").stem`. Both chunks carry `2026-11-03-weekly-sync`.
- `test_tracer_end_to_end_chunks_carry_all_fields` (`tests/test_chunking.py:21`) compares the whole `Chunk` value.
- Limit: no product code derives the id from a file name yet. Only the test does, with `Path(...).stem` at `tests/test_chunking.py:45`. The chunker keeps the id it is given (`src/mnv/chunking.py:59`). The future caller (reader or index) must derive it. This is disclosure, not a gap.

## ING-003 requirement and scenario

### Requirement text (spec lines 17-18)

**Met.** Checks 1, 4 and 5 cover every clause:

- consecutive utterances of one meeting
- at most 120 words
- no split utterance
- meeting id from the file name without extension
- list of speakers
- start time of the first utterance
- text, joined at `src/mnv/chunking.py:63`

### Scenario "A meeting is chunked" (spec lines 20-22)

**Met, with a stated limit on the evidence.**

- **The evidence is a scratch run, not a committed test.** I ran `chunk_utterances` on the real file `data/2026-11-03-weekly-sync.txt`. A stand-in line parser for the ING-001 format `[hh:mm:ss] Speaker: text` read the file, not the product reader. The script is in "Scenario spot-check script" below. It changes no product code.
- Output: 13 utterances became 2 chunks.
  - `2026-11-03-weekly-sync ['Anna', 'Marco', 'Priya'] 5 115`
  - `2026-11-03-weekly-sync ['Anna', 'Priya', 'Marco'] 181 57`
- Every chunk has the meeting id `2026-11-03-weekly-sync`, at least one speaker and a start time. Each chunk has at most 120 words.
- The starts `[5, 181]` match the values the summary expected from research.
- Owner check 3 waives the committed sample test because the reader is not on main.
- By construction, every chunk comes from a non-empty group. So `speakers` always has at least one name and `start_seconds` is always set (`src/mnv/chunking.py:47-53`, `61-62`).

#### Scenario spot-check script

Run from the repository root:
`uv run python -I weekly_sync_spot.py data/2026-11-03-weekly-sync.txt`

```python
# Scratch spot-check (not product code): parse the sample per ING-001 line format and chunk it.
import re, sys
from dataclasses import dataclass
from pathlib import Path
from mnv.chunking import chunk_utterances

@dataclass(frozen=True)
class U:
    speaker: str
    start_seconds: int
    text: str

path = Path(sys.argv[1])
pat = re.compile(r"^\[(\d\d):(\d\d):(\d\d)\] ([^:]+): (.*)$")
us = []
for line in path.read_text(encoding="utf-8").splitlines():
    m = pat.match(line)
    if m:
        h, mi, s, sp, t = m.groups()
        us.append(U(sp, int(h) * 3600 + int(mi) * 60 + int(s), t))
chunks = chunk_utterances(us, path.stem)
for c in chunks:
    print(c.meeting_id, c.speakers, c.start_seconds, len(c.text.split()))
assert chunks and all(c.meeting_id == "2026-11-03-weekly-sync" and len(c.speakers) >= 1 and c.start_seconds is not None for c in chunks)
assert all(len(c.text.split()) <= 120 for c in chunks)
print("utterances", len(us), "chunks", len(chunks), "OK")
```

Output:

```text
2026-11-03-weekly-sync ['Anna', 'Marco', 'Priya'] 5 115
2026-11-03-weekly-sync ['Anna', 'Priya', 'Marco'] 181 57
utterances 13 chunks 2 OK
```

**Follow-up note (not a gap):** add `test_weekly_sync_is_chunked` once ING-001's reader is on main. The roadmap has no later phase for it yet, so this is not recorded as deferred.

## Plan must-haves (03-01-PLAN.md)

| # | Truth | Status | Evidence |
| - | ----- | ------ | -------- |
| A1 | Group while at most 120 words; exactly 120 stays; the overflowing utterance starts a new chunk | VERIFIED | Check 1 |
| A2 | No split; an utterance over 120 words is its own chunk, in any position | VERIFIED | Check 1 |
| A3 | A time gap or a speaker change does not break a chunk | VERIFIED | Check 1 |
| A4 | Unique speakers per chunk, first-appearance order | VERIFIED | Check 2 |
| A5 | Start of the first utterance, not the minimum; no end time | VERIFIED | Check 4 |
| A6 | Exactly four fields in order; the given meeting id is on every chunk | VERIFIED | Check 5 |
| A7 | Sample test only if the reader exists; otherwise the summary records its absence; no merge | VERIFIED | Reader absent on branch and main (`3663c7f`); summary section "A7: weekly-sync test not added"; no merge commits |
| Gate | pytest and ruff exit 0; no skip markers | VERIFIED | Gates table |

The roadmap entry for phase 3 has no separate success criteria. The goal sentence is covered by checks 1, 2, 4 and 5.

**Score:** 6/6 truths verified (5 owner checks + the ING-003 scenario). 0 present but behavior-unverified. The plan's A1-A7 and the gate truth are also all verified.

## Required artifacts

| Artifact | Status | Details |
| -------- | ------ | ------- |
| `src/mnv/chunking.py` | VERIFIED | 64 lines. Exports `Chunk`, `UtteranceLike`, `MAX_WORDS`, `chunk_utterances`. Contains `MAX_WORDS = 120`. `verify.artifacts` passed. |
| `tests/test_chunking.py` | VERIFIED | 165 lines, 17 tests. Contains the tracer test. `verify.artifacts` passed. |

## Key link verification

| From | To | Via | Status |
| ---- | -- | --- | ------ |
| `tests/test_chunking.py` | `src/mnv/chunking.py` | `from mnv.chunking import Chunk, chunk_utterances` (`tests/test_chunking.py:6`) | WIRED (`verify.key-links`: "Pattern found in source") |

No production module calls `chunk_utterances` yet. This is expected. The readers (ING-001 and ING-002, the WebVTT reader requirement) and the index (IDX-001, the BM25 index requirement) are not built. This phase delivers the chunker as a library function. Info only.

## Data-flow trace

Not applicable. The phase renders no data. Chunk values come directly from the input utterances (`src/mnv/chunking.py:59-63`). Nothing is hardcoded.

## Behavioral spot-checks

| Behavior | Command | Result | Status |
| -------- | ------- | ------ | ------ |
| Full test suite | `uv run pytest` | `18 passed in 0.01s`, exit 0 | PASS |
| Lint | `uv run ruff check .` | `All checks passed!`, exit 0 | PASS |
| Real sample file chunked (ING-003 scenario) | Script in "Scenario spot-check script" above, on `data/2026-11-03-weekly-sync.txt` | 2 chunks, starts 5 and 181, 115 and 57 words, all with the meeting id | PASS |
| Phase commits exist | `verify.commits 3c861d2 c669295 f655713` | all valid | PASS |

## Probe execution

Not applicable. The phase declares no probes, and the repository has no `scripts/*/tests/probe-*.sh`.

## Requirements coverage

| Requirement | Source plan | Status | Evidence |
| ----------- | ----------- | ------ | -------- |
| ING-003 (chunking requirement) | 03-01-PLAN.md | SATISFIED | Owner checks 1-5 and the scenario above |

No orphaned requirements. ROADMAP.md lists only ING-003 for phase 3, and the plan claims the same ID. REQUIREMENTS.md has no phase mapping.

## Scope and rules

- The phase changed only `src/mnv/chunking.py` and `tests/test_chunking.py` (`git diff --stat 95403fd..HEAD -- src tests pyproject.toml uv.lock openspec`).
- There are no new dependencies. `openspec/` is untouched.
- The module uses only the standard library. It has no I/O, network or embeddings (`src/mnv/chunking.py:6-8`). This follows CLAUDE.md.
- Code review: `03-REVIEW.md` is clean after the WR-01 fix (`03-REVIEW-FIX.md`, commit `f655713`).

## Anti-patterns found

None.

## Human verification required

None.

## Gaps summary

No gaps. All five owner checks and the ING-003 requirement and scenario are met in code and tests. The only open item is a follow-up: add a committed weekly-sync test when the `.txt` reader reaches main.

---

_Verified: 2026-12-05T19:02:48Z_
_Verifier: Claude (gsd-verifier)_
