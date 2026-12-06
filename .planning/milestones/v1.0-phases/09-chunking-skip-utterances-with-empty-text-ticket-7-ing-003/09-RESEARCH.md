# Phase 9: Chunking: skip utterances with empty text (ticket 7, ING-003) - Research

**Researched:** 2026-12-06
**Domain:** Pure-Python text chunking (stdlib only), pytest unit and scenario tests
**Confidence:** HIGH

## Summary

This is a small change to one function. `chunk_utterances` in `src/mnv/chunking.py` currently appends every utterance to the open group. An utterance with empty or whitespace-only text has 0 words, so it never triggers the 120-word split, but it still joins the group. Two bad effects follow. It adds its speaker to the chunk's speaker list. If it is first in the group, its start time becomes the chunk's start time. The fix is one early `continue` for utterances whose text has no non-whitespace content, placed before the group logic. Nothing else in `_make_chunk` or the grouping rule changes.

The ING-003 scenario test is also needed. The `.txt` reader (`src/mnv/ingest.py`) is now on this branch, so the test that phase 3 could not write (its "A7") can be written now. I ran the real reader and chunker read-only on `data/2026-11-03-weekly-sync.txt`. The result is 13 utterances, 172 body words and two chunks, with starts `[5, 181]`. Both chunks have meeting id `2026-11-03-weekly-sync` and at least one speaker. This matches the numbers in the phase 3 plan.

The real reader already drops lines with an empty or whitespace-only body (`src/mnv/ingest.py:42-44`). So the scenario test cannot exercise the skip. The skip (AC1) needs synthetic unit tests that build utterances directly, the same way `tests/test_chunking.py` already does with its local `U` dataclass.

**Primary recommendation:** Add `if not utterance.text.strip(): continue` as the first statement in the `for` loop of `chunk_utterances`. Add synthetic skip tests and `test_weekly_sync_is_chunked` to `tests/test_chunking.py`. Touch no other source file, no dependency and nothing under `openspec/`.

## Project Constraints (from CLAUDE.md)

- Keep it small and deterministic: no API keys, no network calls, no embeddings. [VERIFIED: CLAUDE.md "Rules"]
- Every change comes with tests. Never skip or weaken a test. [VERIFIED: CLAUDE.md "Rules"]
- Do only what the ticket asks. Extra ideas go in a new ticket. [VERIFIED: CLAUDE.md "Rules"]
- PRs and code comments in English. [VERIFIED: CLAUDE.md "Rules"]
- Requirement text lives only in `openspec/`; GSD never edits it; never restate or reword requirements elsewhere. Plans list `openspec/changes/<id>/proposal.md`, `design.md` and the delta specs in `<canonical_refs>`. [VERIFIED: CLAUDE.md "Requirements (OpenSpec + GSD)"]
- Commands: `uv sync`, `uv run pytest`, `uv run ruff check .`. [VERIFIED: CLAUDE.md "Commands"]
- Project skills: `.claude/skills/` and `.agents/skills/` do not exist. [VERIFIED: `ls` this session]

Canonical refs for the plan:
- `openspec/changes/add-search-core/proposal.md` (listed in the 03 plan; I did not read it)
- `openspec/changes/add-search-core/specs/ingest/spec.md` (ING-003 at lines 17-22)
- `design.md` does not exist for change `add-search-core` (per the phase 3 plan; `ls` shows only `proposal.md`, `specs`, `tasks.md`)
- `openspec/changes/add-web-ui` is a different change and is out of scope.

## ING-003 as it stands (unchanged by this phase)

Verbatim from `openspec/changes/add-search-core/specs/ingest/spec.md:17-22` [VERIFIED: file read this session]:

> The system SHALL group consecutive utterances of one meeting into chunks of at most 120 words without splitting an utterance, and each chunk SHALL keep the meeting id (the file name without extension), the list of speakers, the start time of its first utterance and its text.
>
> #### Scenario: A meeting is chunked
> - **WHEN** the weekly sync transcript is chunked
> - **THEN** every chunk has the meeting id `2026-11-03-weekly-sync`, at least one speaker and a start time

The spec has no sentence about empty utterances. The orchestrator-accepted assumption is that the spec text is not edited. The skip is a behaviour of the chunker that the ticket adds. Do not restate the requirement in plan or test text; point to the spec.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Skip empty or whitespace-only utterances | Chunking module (`mnv.chunking`) | — | The ticket places the skip in chunking. The chunker takes any `UtteranceLike`, so it cannot rely on the reader to filter. |
| Drop empty-body lines when reading | Reader (`mnv.ingest`) | — | Already done at `ingest.py:42-44`. Not changed. |
| Scenario test on the sample file | Test layer (`tests/test_chunking.py`) | Reader and chunker together | The scenario needs the real reader feeding the chunker. |

No browser, API or database tier is involved.

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| Python stdlib (`str.strip`, `str.split`) | `requires-python >=3.11` | Whitespace test | Already used in this module for word counting. No new dependency. |
| pytest | `>=8` (dev group) | Tests | Existing framework. [VERIFIED: pyproject.toml `dev = ["pytest>=8", "ruff>=0.6"]`] |
| ruff | `>=0.6`, `line-length = 100` | Lint | Existing. [VERIFIED: pyproject.toml `[tool.ruff] line-length = 100`] |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| `if not utterance.text.strip(): continue` | `if count == 0: continue`, reusing the `count` already computed from `split()` | Equivalent for whitespace-only text. Either is fine. The `strip()` form states the intent more directly. Use one; do not do both. |
| Filter in the chunker | Filter in the reader | The reader already filters. The ticket says "when chunking". A reader-only filter would leave the chunker unprotected for other readers (the VTT reader is a later ticket). |

**Installation:** none. No new packages, so no Package Legitimacy Audit is needed. `pyproject.toml` and `uv.lock` must stay unchanged.

## Package Legitimacy Audit

Not applicable. This phase installs no external packages.

## Architecture Patterns

### Data flow

```
data/2026-11-03-weekly-sync.txt
   -> read_txt(path)            (ingest.py: drops non-matching lines, empty speaker or body)
   -> Transcript.utterances     (Utterance(speaker, start_seconds:int, text))
   -> chunk_utterances(utts, Path(file).stem)
        for each utterance:
          [NEW] text.strip() empty? -> skip (no group, no word count, no speaker, no start time)
          else apply existing 120-word rule
   -> list[Chunk(meeting_id, speakers, start_seconds, text)]
```

### Current code to change [VERIFIED: src/mnv/chunking.py:42-54]

```python
    chunks: list[Chunk] = []
    group: list[UtteranceLike] = []
    words = 0
    for utterance in utterances:
        count = len(utterance.text.split())
        if group and words + count > MAX_WORDS:
            chunks.append(_make_chunk(meeting_id, group))
            group, words = [], 0
        group.append(utterance)
        words += count
    if group:
        chunks.append(_make_chunk(meeting_id, group))
    return chunks
```

### Pattern 1: Skip before any grouping logic
**What:** Put the check as the first statement in the loop body, before `count` is used and before the split check.
**Why first:** If the skip came after the split check, a 0-word utterance never triggers a split anyway, but placing it first makes it obvious that a skipped utterance cannot influence grouping at all.
**Example:**
```python
    for utterance in utterances:
        if not utterance.text.strip():
            continue  # Empty or whitespace-only text: no chunk, no speaker, no start time.
        count = len(utterance.text.split())
        ...
```
The docstring of `chunk_utterances` should get one sentence saying such utterances are skipped. Keep it plain English and do not restate ING-003.

### Behaviours the tests must pin down
- Skipped utterance first in a would-be chunk: the chunk's `start_seconds` is the first non-empty utterance's start, not the skipped one's.
- Skipped utterance in the middle: its speaker (use a name that appears nowhere else) is absent from `speakers`, and its text adds no extra space to `text` (no double space from joining an empty string).
- Skipped utterance last: no trailing space and no extra chunk.
- All utterances empty: result is `[]`.
- A skipped utterance does not change where the 120-word boundary falls (60 words, skipped, 60 words is still one chunk; 60, skipped, 61 is two).
- Whitespace kinds: `""`, `"   "`, `"\t\n"`. Python's `str.strip()` and `str.split()` treat the same characters as whitespace (including the no-break space U+00A0 and the ideographic space U+3000). A zero-width space (U+200B) is NOT whitespace to either: a string made of the letter a followed by U+200B does not split apart. [VERIFIED: ran in `uv run python` this session; stripping a string of U+00A0, a space, U+3000 and a tab returned the empty string]. Treating text made only of U+200B as non-empty is consistent with the accepted assumption ("empty or whitespace-only") and with the existing word counter. Do not add special handling.

### Anti-Patterns to Avoid
- **Silent filtering that still counts the utterance in `words`:** a skip that happens after `words += count` is harmless for 0 words but is the wrong shape. Use `continue` first.
- **Raising or warning on empty text:** the accepted assumption is silent drop. No `logging`, no exception.
- **Editing the reader or `Utterance`:** out of scope (AC3).
- **Asserting skip behaviour through the real reader:** it cannot work, because the reader drops these lines before the chunker sees them. A test that reads text through `parse_txt` and expects the chunker to skip would pass without the fix, so it proves nothing.
- **Weakening or removing an existing test:** forbidden by CLAUDE.md. The 42 existing tests must stay as they are.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Whitespace-only detection | A regex or a character list | `str.strip()` (or the existing `split()` count) | Matches the existing word counting exactly, so the skip rule and the 120-word rule agree on what whitespace is. |
| Fake utterances in tests | A mock library | The existing local `U` frozen dataclass in `tests/test_chunking.py:9-14` | Already the project pattern (ticket #4 decision 3). |
| Reading the sample file in the test | A copy of the file's text in the test | `read_txt(DATA_DIR / ...)` from `mnv.ingest` | The ticket requires the real reader on the real file. |

## Common Pitfalls

### Pitfall 1: A scenario test that cannot fail on the skip
**What goes wrong:** The author feeds the weekly sync file through the real reader and calls that the AC1 proof. The sample has no empty lines, and the reader would drop them anyway.
**How to avoid:** Keep two separate test groups. AC1 uses synthetic `U` objects. AC2 uses the real reader and file. State this in the test docstring or a short comment.
**Warning sign:** The AC1 test still passes after the `continue` line is removed.

### Pitfall 2: Unit tests that pass without the fix
**What goes wrong:** Whitespace-only text has 0 words. A test that only checks `len(chunks)` for a single empty utterance fails without the fix (one chunk with empty text appears), but a test that only checks word counts or `text` can pass by accident.
**How to avoid:** Assert on `speakers` and `start_seconds` as well as chunk count. Use a unique ghost speaker name (for example `"Ghost"`) and a start time that differs from its neighbours. Do a mutation check at execution time: remove the `continue`, confirm the new tests fail, restore it.

### Pitfall 3: Hard-coding the expected `[5, 181]` from observation
**What goes wrong:** Copying observed output into the assertion hides a real bug.
**How to avoid:** The phase 3 plan computed `[5, 181]` independently from the data (13 utterances, 172 words; chunk 1 holds utterances 1-8 with 115 words; adding utterance 9 with 8 words gives 123 over 120, so chunk 2 starts at 181). I reproduced those numbers this session, so the assertion is grounded. Per-utterance word counts: `[16, 17, 7, 19, 12, 10, 15, 19, 8, 13, 12, 10, 14]`. Cumulative 16, 33, 40, 59, 71, 81, 96, 115 then 115 + 8 = 123 > 120. [VERIFIED: ran the real reader and chunker read-only this session]
**Decision for the planner:** The ticket's AC2 only asks for meeting id, at least one speaker and a start time. Asserting `[5, 181]` goes beyond the acceptance criteria but was already planned in phase 3 (A7) and does not change any behaviour. Including it is low risk and gives the scenario test real teeth; leaving it out is also acceptable. Recommend including it, because "at least one speaker and a start time" alone would pass for a chunker that returned one chunk per utterance.

### Pitfall 4: Scope creep
**What goes wrong:** Adding a CLI, a warning log, a changed `Chunk` shape, a `meeting_id` helper or README edits.
**How to avoid:** CLAUDE.md "do only what the ticket asks". New ideas go in a new ticket. Files touched should be exactly `src/mnv/chunking.py` and `tests/test_chunking.py`.

### Pitfall 5: Module-relative data path
**What goes wrong:** `tests/test_chunking.py:45` already uses `Path("data/2026-11-03-weekly-sync.txt").stem` (relative, but only for `.stem`, no file I/O). A scenario test that opens that relative path would break when pytest runs from another directory.
**How to avoid:** Use `Path(__file__).resolve().parent.parent / "data" / "2026-11-03-weekly-sync.txt"`, the same pattern as `DATA_DIR` in `tests/test_ingest_txt.py:13`.

## Code Examples

### Skip tests (synthetic) — shape only
```python
# Source: derived from the existing test style in tests/test_chunking.py (U dataclass, words helper)
def test_empty_or_whitespace_utterance_is_skipped_first():
    chunks = chunk_utterances([U("Ghost", 0, ""), U("A", 10, "hello")], "m")

    assert chunks == [Chunk("m", ["A"], 10, "hello")]


@pytest.mark.parametrize("blank", ["", " ", "   ", "\t\n"])
def test_blank_utterance_in_the_middle_adds_nothing(blank):
    chunks = chunk_utterances([U("A", 1, "one"), U("Ghost", 2, blank), U("B", 3, "two")], "m")

    assert chunks == [Chunk("m", ["A", "B"], 1, "one two")]
```
Further cases to include: last position (no trailing space, no extra chunk), all blank gives `[]`, and boundary neutrality (`60 words, blank, 60 words` is one chunk; `60 words, blank, 61 words` is two chunks starting at the first and third utterance times).

### Scenario test (AC2)
```python
# Source: reader API from src/mnv/ingest.py:50-51 (read_txt returns Transcript with .utterances)
from mnv.ingest import read_txt

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def test_weekly_sync_is_chunked():
    path = DATA_DIR / "2026-11-03-weekly-sync.txt"

    chunks = chunk_utterances(read_txt(path).utterances, path.stem)

    assert chunks
    for chunk in chunks:
        assert chunk.meeting_id == "2026-11-03-weekly-sync"
        assert len(chunk.speakers) >= 1
        assert type(chunk.start_seconds) is int
    assert [c.start_seconds for c in chunks] == [5, 181]
```
`read_txt` is `def read_txt(path: str | os.PathLike[str]) -> Transcript` [VERIFIED: src/mnv/ingest.py:50]. `Utterance` has fields `speaker: str`, `start_seconds: int`, `text: str` [VERIFIED: src/mnv/ingest.py:12-16], which match the chunker's `UtteranceLike` protocol [VERIFIED: src/mnv/chunking.py:13-23]. No chunker changes are needed to accept real `Utterance` objects. The test module's imports (`Path`, `pytest`, `Chunk`, `chunk_utterances`) already exist; only `from mnv.ingest import read_txt` and the data path constant are new. Keep import order ruff-clean (`ruff check .` has no isort config beyond defaults; run it).

## State of the Art

Not applicable. This is a project-internal behaviour change, not a library question.

## Runtime State Inventory

Not a rename or migration phase. Omitted.

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | `openspec/changes/add-search-core/proposal.md` exists and is the right canonical ref (listed by the phase 3 plan; `ls` shows it, I did not open it) | Project Constraints | None for the code; the planner should list it in `<canonical_refs>` as CLAUDE.md requires |
| A2 | Treating text made only of U+200B as non-empty is acceptable | Pitfalls / Behaviours | Very low; the ticket says "empty or only spaces" and the orchestrator accepted "empty or whitespace-only" |

All other claims were verified by reading files or running commands this session.

## Open Questions

1. **Include the `[5, 181]` assertion in the scenario test?**
   - What we know: it is correct today and was planned in phase 3.
   - What's unclear: AC2 does not require it.
   - Recommendation: include it (see Pitfall 3).

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| uv | all commands | yes | present (`uv run pytest` ran) | — |
| Python >=3.11 | project | yes | via uv | — |
| pytest, ruff | tests, lint | yes | via `uv sync` dev group | — |

No missing dependencies. No network needed.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest `>=8` |
| Config file | `pyproject.toml` (`[tool.pytest.ini_options] testpaths = ["tests"]`) |
| Quick run command | `uv run pytest tests/test_chunking.py -q` |
| Full suite command | `uv run pytest` |
| Lint command | `uv run ruff check .` |
| Baseline | 42 tests pass, ruff clean (run this session, before any change) |

### Acceptance Criteria to Test Map
| AC | Behaviour | Test Type | Automated Command | File Exists? |
|----|-----------|-----------|-------------------|--------------|
| AC1 | Empty or whitespace-only utterance yields no chunk and adds no speaker, start time or text to a neighbour | unit (synthetic `U`) | `uv run pytest tests/test_chunking.py -q -k "blank or empty or skipped"` | file yes, tests Wave 0 (new) |
| AC1 | All-blank input gives `[]`; boundary at 120 words not shifted by a blank | unit | same command | new |
| AC2 | Weekly sync chunked with the real reader: meeting id, at least one speaker, start time on every chunk (and starts `[5, 181]`) | scenario | `uv run pytest tests/test_chunking.py -q -k weekly_sync` | new |
| AC3 | No other ING-003 behaviour changes; existing suite passes | regression | `uv run pytest` and `uv run ruff check .` (42 existing tests unchanged and green, plus the new ones) | yes |

Name the new tests so the `-k` filters above match, or give the planner's exact filters in the plan. Mutation check for AC1 at execution time: temporarily remove the skip line, confirm the new AC1 tests fail, restore it, confirm they pass. Record the result in the SUMMARY.

### Sampling Rate
- **Per task commit:** `uv run pytest tests/test_chunking.py -q`
- **Per wave merge and phase gate:** `uv run pytest` and `uv run ruff check .`, both exit 0
- **Diff check for AC3:** `git diff --stat` shows only `src/mnv/chunking.py` and `tests/test_chunking.py` (plus `.planning/` files); `git diff -- openspec pyproject.toml uv.lock` is empty; no existing test line is removed or edited.

### Wave 0 Gaps
- [ ] New skip tests in `tests/test_chunking.py` (AC1)
- [ ] `test_weekly_sync_is_chunked` in `tests/test_chunking.py` (AC2)

No new framework, config or fixtures are needed. The sample data file already exists.

## Security Domain

`security_enforcement` is enabled (`.planning/config.json`, ASVS level 1).

### Applicable ASVS Categories
| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | — |
| V3 Session Management | no | — |
| V4 Access Control | no | — |
| V5 Input Validation | yes, minimal | Chunker treats utterance text as data; the skip is a pure string check with no regex, so no ReDoS surface is added |
| V6 Cryptography | no | — |

### Known Threat Patterns
| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Pathological input text | Denial of service | `str.strip()` is linear; no regex added |
| Transcript text taken as instructions | Tampering | Transcript and ticket text are data only; no code path executes or interprets it |

No network, secrets or file writes are added. The only I/O in the tests is reading the checked-in sample file.

## Sources

### Primary (HIGH confidence, files read or commands run this session)
- `src/mnv/chunking.py` (lines 1-64), `src/mnv/ingest.py` (lines 1-56)
- `tests/test_chunking.py`, `tests/test_ingest_txt.py`
- `openspec/changes/add-search-core/specs/ingest/spec.md` (lines 17-22 for ING-003)
- `data/2026-11-03-weekly-sync.txt`
- `.planning/phases/03-chunking-ticket-4-ing-003/03-01-SUMMARY.md` and `03-01-PLAN.md` (A7 section)
- `pyproject.toml`, `CLAUDE.md`, `.planning/config.json`, `.planning/STATE.md`, `.planning/REQUIREMENTS.md`, `.planning/ROADMAP.md` (phase 9 entry)
- `uv run pytest` (42 passed) and `uv run ruff check .` (all checks passed) before any change
- Read-only run of `read_txt` plus `chunk_utterances` on the sample file (2 chunks, starts 5 and 181)

### Secondary / Tertiary
- None. No web research was needed.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH, no new dependencies
- Architecture: HIGH, one-line change in a 20-line function, verified by reading and running
- Pitfalls: HIGH, derived from the code and the existing tests

**Research date:** 2026-12-06
**Valid until:** 30 days (stable, project-internal)
