# Phase 3: Chunking (ticket #4, ING-003) - Research

**Researched:** 2026-12-06
**Domain:** Pure-Python text grouping (stdlib only), pytest, ruff
**Confidence:** HIGH

<user_constraints>
## User Constraints (from CONTEXT.md)

No CONTEXT.md exists (unattended run, no discuss-phase). The decisions below are comment 3 on ticket #4, quoted verbatim from the person with write access. Treat them as locked.

### Locked Decisions

> 1. Group by word count only. Take consecutive utterances of one meeting and add them to the current chunk while it stays at most 120 words. Never split an utterance. If adding the next utterance would go over 120 words, start a new chunk. An utterance that alone has more than 120 words becomes its own chunk. No time window, and no break on speaker turns.
> 2. Yes, a chunk can hold several speakers. Keep `speakers` as a list per chunk: unique names in order of first appearance. No per-utterance speaker list is needed.
> 3. ING-003 is the requirement of this ticket itself, not a dependency. The input is the utterance list from the readers: ING-001 (`.txt`, ticket #2) and ING-002 (`.vtt`, ticket #3). Each utterance has speaker, start time in seconds and text. Don't wait for #2/#3: chunking works on that utterance shape, so test it with utterances built in the test. Add one test on the weekly sync sample if the `.txt` reader is already on main when you get there.
> 4. Keep only the start time of the chunk's first utterance, in seconds. No end time and no per-utterance times.
>
> Each chunk has: meeting id (file name without extension, e.g. `2026-11-03-weekly-sync`), speakers list, start time, text. Keep it minimal, nothing beyond ING-003.

### Claude's Discretion
How the chunker accepts utterances (type/protocol), word counting, chunk text join, empty input, how the meeting id is passed, test layout, ruff config. (Everything not fixed above.)

### Deferred Ideas (OUT OF SCOPE)
Anything beyond ING-003: no end time, no per-utterance times or speaker lists, no time window, no speaker-turn breaks, no reader code (ING-001/ING-002), no index or search code.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| ING-003 | Chunks keep speaker and time. The system SHALL group consecutive utterances of one meeting into chunks of at most 120 words without splitting an utterance, and each chunk SHALL keep the meeting id (the file name without extension), the list of speakers, the start time of its first utterance and its text. Scenario: chunking the weekly sync transcript gives chunks that all have meeting id `2026-11-03-weekly-sync`, at least one speaker and a start time. | Algorithm, `Chunk` shape, meeting id handling and test map below. Requirement text: `openspec/changes/add-search-core/specs/ingest/spec.md:17-22` (read this session). |
</phase_requirements>

## Project Constraints (from CLAUDE.md)

- Small and deterministic: no API keys, no network calls, no embeddings. Stdlib only here; `dependencies = []` stays empty.
- Every change comes with tests. Never skip or weaken a test. (So: no `pytest.importorskip` / `skipif` for the weekly sync test; see Pitfall 3.)
- Do only what the ticket asks. Extra ideas go into a new ticket.
- PRs and code comments in English.
- Requirement text lives only in `openspec/`. Do not restate or reword it in code, tests or planning files; link to the spec. GSD never edits `openspec/`.
- Commands: `uv sync`, `uv run pytest`, `uv run ruff check .`.
- `/gsd-plan-phase`: list `openspec/changes/add-search-core/proposal.md`, `design.md` (does not exist for this change) and the delta specs in `<canonical_refs>`.
- Implement only through GSD. After the milestone PR merges: `openspec archive <id> --yes` (not this phase).

## Summary

This is a small pure function over a list of utterances. No third-party package is needed. The whole implementation is one new module `src/mnv/chunking.py` (a `Chunk` dataclass, a read-only `Protocol` describing the utterance shape, and `chunk_utterances`) plus one test module `tests/test_chunking.py`. The algorithm is a single left-to-right pass: count words with `len(text.split())`, flush the current group when `current_words + n > 120`, never split an utterance. [VERIFIED: ticket comment 3 rules; spec.md:18]

The `.txt` reader (ING-001) is not on `main` (`git log main` shows only the seed commits `3663c7f`, `dbc50d9`, `440ec75`; `src/mnv/` holds only `__init__.py`). A parallel branch `harness/20261205-175807-2386d4/t2` has `src/mnv/ingest.py` with `@dataclass(frozen=True) class Utterance: speaker: str; start_seconds: int; text: str` and `Transcript(title, utterances)`. It is not merged and may change, so chunking must not import it. To compose without a merge conflict, the chunker defines a structural `typing.Protocol` with the three attributes `speaker`, `start_seconds`, `text`, in its own module. The future reader's `Utterance` satisfies it with no adapter and no shared file is touched. [VERIFIED: `git ls-tree`/`git show` of the t2 branch this session]

**Primary recommendation:** Add `src/mnv/chunking.py` with `Chunk` (frozen dataclass: `meeting_id: str`, `speakers: list[str]`, `start_seconds: int`, `text: str`), a `UtteranceLike` Protocol (`speaker`, `start_seconds`, `text`), and `chunk_utterances(utterances, meeting_id) -> list[Chunk]`. Test with a local dataclass in `tests/test_chunking.py`. Touch no other source file.

## Architectural Responsibility Map

Single-process CLI library; the tier model is not web-shaped. Mapped to pipeline stages.

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Parse `.txt`/`.vtt` into utterances | Ingest readers (ING-001/002, other tickets) | — | Out of scope here |
| Group utterances into chunks | Chunking module (this phase) | — | Pure function over in-memory list; no I/O |
| Meeting id from file name | Caller (future indexer/CLI) | Chunking module helper | The caller knows the path; the chunker only needs a string |
| Index/search | Later phases | — | Out of scope |

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| Python stdlib (`dataclasses`, `typing.Protocol`, `collections.abc.Iterable`, `pathlib`) | >=3.11 (project `requires-python`; local venv 3.12.16) | Chunk type, utterance protocol, path stem | No dependency; matches "small and deterministic" |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| pytest | 9.2.0 installed (`pyproject.toml` dev group `pytest>=8`) | Tests | All tests |
| ruff | 0.17.6 installed (`ruff>=0.6`) | Lint | `uv run ruff check .` |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Protocol in `chunking.py` | Own `Utterance` dataclass in `chunking.py` | Creates a second `Utterance` type that clashes with the reader's; the reader's objects would need an adapter. Rejected. |
| Protocol in `chunking.py` | Import `mnv.ingest.Utterance` | Module does not exist on `main`; blocks this ticket and risks a merge conflict. Rejected. |
| Protocol in `chunking.py` | Put the shared `Utterance` in a new `mnv/models.py` | Conflicts conceptually with t2's `ingest.py` which already defines it. Rejected for now; a later cleanup ticket may unify. |
| Protocol | Accept `(speaker, start, text)` tuples | Loses names; fragile. Rejected. |

**Installation:** none. `uv sync` only. No new packages.

## Package Legitimacy Audit

No external packages are installed or recommended in this phase. `dependencies = []` is unchanged and pytest/ruff are already in the dev group. Audit not applicable. **Packages removed (SLOP):** none. **Packages flagged (SUS):** none.

## Architecture Patterns

### System Architecture Diagram

```
 (future) read_txt / read_vtt          caller (future indexer/CLI)
   -> list of utterances                 -> meeting_id = Path(file).stem
        |  (speaker, start_seconds, text)        |
        v                                        v
   +-----------------------------------------------+
   | chunk_utterances(utterances, meeting_id)      |
   |  for each utterance, in order:                |
   |    n = len(text.split())                      |
   |    group non-empty AND words + n > 120 ?      |
   |       yes -> flush group into a Chunk, reset  |
   |    add utterance to group, words += n         |
   |  after loop: flush last group (if any)        |
   +-----------------------------------------------+
        |
        v
   list[Chunk(meeting_id, speakers, start_seconds, text)]
   (empty input -> [])  --> (future) BM25 index (IDX-001)
```

### Recommended Project Structure
```
src/mnv/
├── __init__.py     # unchanged
└── chunking.py     # NEW: Chunk, UtteranceLike, chunk_utterances (+ optional meeting_id_from_path)
tests/
├── test_package.py # unchanged
└── test_chunking.py  # NEW
```
Do not edit `__init__.py` or `ingest.py` (the t2 branch owns `ingest.py`). A new file in each of `src/mnv/` and `tests/` cannot conflict with t2 (it adds `ingest.py` and `test_ingest_txt.py`) or t6 (no source changes). [VERIFIED: file lists of the t2 and t6 branches, this session]

### Pattern 1: Structural Protocol for the utterance shape
**What:** `UtteranceLike` declares read-only `speaker: str`, `start_seconds: int`, `text: str`. Any object with those attributes (the reader's frozen dataclass, a test dataclass, `SimpleNamespace`) works. No `runtime_checkable`; no isinstance checks.
**When to use:** Always; this is the only input contract.
**Example:**
```python
# Source: stdlib typing.Protocol / dataclasses (docs.python.org); shape assumed from ticket comment 3
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

MAX_WORDS = 120


class UtteranceLike(Protocol):
    @property
    def speaker(self) -> str: ...
    @property
    def start_seconds(self) -> int: ...
    @property
    def text(self) -> str: ...


@dataclass(frozen=True)
class Chunk:
    meeting_id: str
    speakers: list[str]
    start_seconds: int
    text: str


def chunk_utterances(utterances: Iterable[UtteranceLike], meeting_id: str) -> list[Chunk]:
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


def _make_chunk(meeting_id: str, group: list[UtteranceLike]) -> Chunk:
    return Chunk(
        meeting_id=meeting_id,
        speakers=list(dict.fromkeys(u.speaker for u in group)),  # unique, first-appearance order
        start_seconds=group[0].start_seconds,
        text=" ".join(u.text for u in group),
    )
```

### Decisions to apply (prescriptive)

| Topic | Recommendation | Basis |
|-------|---------------|-------|
| Utterance input | `UtteranceLike` Protocol in `chunking.py`; attributes `speaker`, `start_seconds`, `text` | `start_seconds` mirrors the t2 branch's `Utterance` [VERIFIED: `git show` t2 `src/mnv/ingest.py`]; ticket says "speaker, start time in seconds and text" |
| Input container | `Iterable[UtteranceLike]`; `Transcript.utterances` (a list) passes directly | Single pass only, so any iterable works |
| Chunk fields | exactly `meeting_id`, `speakers` (list[str]), `start_seconds` (int), `text` (str) | Ticket comment 3 items 2 and 4 and the closing line |
| Word count | `len(text.split())` (split on any whitespace run) | Ticket: "whitespace split" brief; deterministic, no tokenizer |
| Limit | module constant `MAX_WORDS = 120`; no parameter | "Do only what the ticket asks" |
| Boundary | `words + count > 120` flushes, so exactly 120 words fits and 121 splits | "at most 120 words"; "would go over 120" |
| Oversize utterance | falls out of the same rule: flushes the open group, then forms a group alone; the next utterance flushes it again because `words > 120` and `count >= 1` | Ticket item 1 |
| Chunk text | `" ".join(u.text for u in group)`; a single space, no speaker prefix, no newline, no stripping | Minimal; the reader already strips text. Speaker is kept in `speakers`, so it is not duplicated in the text (BM25 later indexes `text`) |
| Speakers | `list(dict.fromkeys(...))` | Ticket item 2; dict keeps insertion order (Python 3.7+) |
| Start time | `group[0].start_seconds`, passed through unchanged | Ticket item 4 |
| Empty input | returns `[]` (no chunk, no error) | Natural result of the loop; tested |
| Meeting id | `meeting_id: str` argument (the caller computes it). Optionally one tiny public helper `meeting_id_from_path(path: str \| os.PathLike[str]) -> str` returning `Path(path).stem` | Keeps the chunker free of I/O and of the reader. The helper encodes the ING-003 definition "file name without extension"; keep it only if the planner wants that definition tested in this ticket. `Path("a.b.txt").stem == "a.b"`: only the last suffix is dropped, which is the right reading of "without extension" |
| Return type | `list[Chunk]` | Deterministic, easy to assert |

### Anti-Patterns to Avoid
- **Importing `mnv.ingest` or defining a competing `Utterance`:** blocks on or conflicts with ticket #2.
- **Splitting an utterance at the 120-word mark:** forbidden by the spec.
- **Breaking on speaker change or time gap:** the ticket explicitly excludes both.
- **Adding `end_seconds`, per-utterance times or `utterance_count`:** out of scope ("nothing beyond ING-003").
- **Prefixing chunk text with `Speaker:`:** not requested; changes what BM25 later indexes.
- **Skipping/`importorskip` for the weekly-sync test:** CLAUDE.md forbids skipped tests.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Word tokenizing | Regex tokenizer, punctuation stripping | `str.split()` | The ticket defines word count by whitespace; a custom tokenizer changes boundaries and would diverge from later BM25 tokenization decisions |
| Unique-in-order list | Manual seen-set loop | `list(dict.fromkeys(iterable))` | One line, order-preserving |
| File stem | String slicing on `.` | `pathlib.Path(p).stem` | Handles dots in names and directories |
| Value object | Class with `__init__`/`__eq__` | `@dataclass(frozen=True)` | Free equality for assertions |

**Key insight:** there is nothing here that needs a library; the risk is scope creep, not missing tooling.

## Common Pitfalls

### Pitfall 1: Off-by-one at the limit
**What goes wrong:** using `>=` splits a chunk of exactly 120 words, or letting 121 words through.
**How to avoid:** `words + count > MAX_WORDS`. Tests at exactly 120 (one chunk) and 121 (two chunks): e.g. utterances of 60+60 words stay together; 60+61 split.
**Warning signs:** a test with a 120-word total producing two chunks.

### Pitfall 2: Oversize utterance handling
**What goes wrong:** the oversize utterance gets merged with its neighbours, or is dropped/truncated.
**How to avoid:** the single rule `group and words + count > MAX_WORDS` handles it. Tests: oversize in the middle (3 chunks: before / oversize alone / after), oversize first, oversize last, and the oversize text kept whole.
**Edge note:** a zero-word utterance (empty or whitespace-only text) right after an oversize group: `words` is already above 120, so `words + 0 > 120` is true and it flushes into its own chunk. It never joins an oversize group. Zero-word utterances are not otherwise special-cased; the t2 reader skips empty bodies. [ASSUMED: reader behaviour on t2 can still change]

### Pitfall 3: The weekly-sync test cannot be written yet
**What goes wrong:** writing it now forces a dependency on `mnv.ingest`, which is not on `main`; making it skippable violates "never skip a test".
**How to avoid:** at execution time run `git log main --oneline` and check `ls src/mnv`. If `mnv.ingest.read_txt` is on `main`, add the single test below. If not, do not add it, and say so in the summary and PR; the scenario is then covered by the synthetic tests and a follow-up is noted. Do not merge the t2 branch and do not re-implement a `.txt` parser in the test.
**Expected values if the reader exists** (computed this session from `data/2026-11-03-weekly-sync.txt`, 13 utterances, 172 body words): two chunks. Chunk 1 holds utterances 1-8 (115 words), start 5, speakers `["Anna", "Marco", "Priya"]`; chunk 2 holds utterances 9-13 (57 words; flush happens because 115 + 8 > 120), start 181, speakers `["Anna", "Priya", "Marco"]`. The spec scenario only needs: every chunk has `meeting_id == "2026-11-03-weekly-sync"`, at least one speaker, and a start time. Asserting the 2-chunk shape and starts 5 and 181 makes the test stronger. [VERIFIED: computed with a throwaway script over the data file; word counts exclude the `[hh:mm:ss] Speaker:` prefix]

### Pitfall 4: Mutating the caller's data / aliasing
**What goes wrong:** `speakers` shared between chunks.
**How to avoid:** build a fresh list per chunk (the code above does).

### Pitfall 5: Attribute-name drift with the reader
**What goes wrong:** the final reader names the time field differently than `start_seconds`, and the Protocol no longer matches (an `AttributeError` at runtime; there is no type checker in the project).
**How to avoid:** the weekly-sync test (when possible) or the first caller will catch it. Rename in `chunking.py` only; one place. See Open Questions.

## Code Examples

### Test helper and key tests
```python
# tests/test_chunking.py  (sketch; tests build utterances locally, per ticket comment 3)
from dataclasses import dataclass

from mnv.chunking import Chunk, chunk_utterances


@dataclass(frozen=True)
class U:  # local stand-in with the same three attributes as the reader's utterance
    speaker: str
    start_seconds: int
    text: str


def words(n: int, word: str = "w") -> str:
    return " ".join([word] * n)


def test_empty_input_gives_no_chunks():
    assert chunk_utterances([], "m") == []


def test_exactly_120_words_stay_in_one_chunk():
    chunks = chunk_utterances([U("A", 1, words(60)), U("B", 2, words(60))], "m")
    assert len(chunks) == 1


def test_121_words_split_before_the_utterance_that_overflows():
    chunks = chunk_utterances([U("A", 1, words(60)), U("B", 2, words(61))], "m")
    assert [c.start_seconds for c in chunks] == [1, 2]
    assert [c.speakers for c in chunks] == [["A"], ["B"]]
```

### Weekly-sync test (only if `mnv.ingest.read_txt` is on main)
```python
from pathlib import Path

from mnv.chunking import chunk_utterances
from mnv.ingest import read_txt  # exists only once ticket #2 is merged

DATA = Path(__file__).resolve().parent.parent / "data"

def test_weekly_sync_is_chunked():
    path = DATA / "2026-11-03-weekly-sync.txt"
    chunks = chunk_utterances(read_txt(path).utterances, path.stem)
    assert chunks and all(c.meeting_id == "2026-11-03-weekly-sync" for c in chunks)
    assert all(c.speakers for c in chunks)
    assert [c.start_seconds for c in chunks] == [5, 181]
```
(The `read_txt(...).utterances` shape is taken from the unmerged t2 branch; re-check the real API on `main` before writing this test.)

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| `typing.Protocol` needs `typing_extensions` | In stdlib | Python 3.8 | No dependency needed on >=3.11 |

**Deprecated/outdated:** none relevant.

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | The future reader's utterance exposes `speaker`, `start_seconds`, `text` (based on the unmerged t2 branch, not on main) | Summary / Pattern 1 | Protocol attribute mismatch; fix is a rename in `chunking.py` only. Needs no user confirmation unless the final reader differs |
| A2 | Chunk text is joined with a single space and carries no speaker prefix | Decisions table | The ticket does not specify the join. If the user wants line breaks or `Speaker:` prefixes, one line changes |
| A3 | The `meeting_id_from_path` helper is wanted in this ticket | Decisions table | Minor scope creep (3 lines); the planner may drop it and compute `Path.stem` at the caller |
| A4 | Zero-word utterances are not special-cased | Pitfall 2 | Could yield double spaces in chunk text; the reader drops empty bodies so unlikely |

## Open Questions

1. **Final attribute names of the reader's utterance**
   - What we know: t2 branch uses `speaker`, `start_seconds`, `text`; ticket says "speaker, start time in seconds and text".
   - What's unclear: ING-002 (ticket #3, `.vtt`) may name the time field differently.
   - Recommendation: go with `start_seconds`; rename later if needed.

2. **Weekly-sync test presence**
   - What we know: reader not on `main` today.
   - Recommendation: executor re-checks `main` at execution start; add the test only if `mnv.ingest.read_txt` exists there.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python | all | ✓ | 3.12.16 in uv venv (system 3.15.2) | — |
| uv | `uv run` | ✓ | 0.13.8 | — |
| pytest | tests | ✓ | 9.2.0 | — |
| ruff | lint | ✓ | 0.17.6 | — |

No missing dependencies. Baseline run this session: `uv run pytest` gives 1 passed; `uv run ruff check .` gives "All checks passed!".

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 9.2.0 (`pytest>=8` in the dev group) |
| Config file | `pyproject.toml` `[tool.pytest.ini_options] testpaths = ["tests"]` [VERIFIED: pyproject.toml read this session] |
| Quick run command | `uv run pytest tests/test_chunking.py` |
| Full suite command | `uv run pytest` (plus `uv run ruff check .`) |

No `conftest.py` exists and none is needed; no pytest plugins. Tests import `mnv.chunking` directly (package installed editable by `uv sync`, as `tests/test_package.py` does with `import mnv`).

### Ruff
`pyproject.toml` has `[tool.ruff] line-length = 100` and no `select`, so ruff's default rules (pycodestyle E4/E7/E9 and pyflakes F) apply. Keep lines at most 100 chars and no unused imports or variables. No ruff config change is needed. [VERIFIED: pyproject.toml; baseline `ruff check .` passes]

### Phase Requirements to Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| ING-003 | Consecutive utterances grouped while total words at most 120 | unit | `uv run pytest tests/test_chunking.py -k group` | ❌ Wave 0 |
| ING-003 | Exactly 120 words stays one chunk; 121 splits before the overflowing utterance | unit | `uv run pytest tests/test_chunking.py -k boundary` | ❌ Wave 0 |
| ING-003 | An utterance is never split; text of every utterance appears whole, in order | unit | `uv run pytest tests/test_chunking.py -k never_split` | ❌ Wave 0 |
| ING-003 | Oversize utterance (more than 120 words) is its own chunk (first, middle, last positions) | unit | `uv run pytest tests/test_chunking.py -k oversize` | ❌ Wave 0 |
| ING-003 | Meeting id on every chunk equals the id passed in | unit | `uv run pytest tests/test_chunking.py -k meeting_id` | ❌ Wave 0 |
| ING-003 | `speakers`: unique names, order of first appearance, several speakers in one chunk, no break on speaker turn | unit | `uv run pytest tests/test_chunking.py -k speakers` | ❌ Wave 0 |
| ING-003 | `start_seconds` equals the first utterance's start (not later ones, not min/max) | unit | `uv run pytest tests/test_chunking.py -k start` | ❌ Wave 0 |
| ING-003 | Chunk text is the utterance texts joined by a single space | unit | `uv run pytest tests/test_chunking.py -k text` | ❌ Wave 0 |
| ING-003 | Empty input returns `[]` | unit | `uv run pytest tests/test_chunking.py -k empty` | ❌ Wave 0 |
| ING-003 | Whitespace-split counting: extra spaces/tabs/newlines inside text do not inflate the count | unit | `uv run pytest tests/test_chunking.py -k whitespace` | ❌ Wave 0 |
| ING-003 | Large time gap between utterances does not break a chunk | unit | `uv run pytest tests/test_chunking.py -k time_gap` | ❌ Wave 0 |
| ING-003 | Deterministic: same input twice gives equal output; input list not mutated | unit | `uv run pytest tests/test_chunking.py -k deterministic` | ❌ Wave 0 |
| ING-003 | (if `mnv.ingest.read_txt` is on main) weekly sync: meeting id `2026-11-03-weekly-sync`, at least one speaker, start times `[5, 181]` | integration | `uv run pytest tests/test_chunking.py -k weekly_sync` | ❌ conditional, see Pitfall 3 |
| ING-003 | (only if helper kept) `meeting_id_from_path("data/2026-11-03-weekly-sync.txt") == "2026-11-03-weekly-sync"`, dotted names keep inner dots | unit | `uv run pytest tests/test_chunking.py -k path` | ❌ Wave 0 |

Test names are suggestions; the `-k` keywords are the substrings the planner should put in test names so the commands work.

### Sampling Rate
- **Per task commit:** `uv run pytest tests/test_chunking.py`
- **Per wave merge:** `uv run pytest && uv run ruff check .`
- **Phase gate:** full suite and ruff green before `/gsd-verify-work`

### Wave 0 Gaps
- [ ] `tests/test_chunking.py`: covers all ING-003 rows above (written first or together with `src/mnv/chunking.py`)
- [ ] No conftest, no framework install needed

## Security Domain

`security_enforcement` is enabled in `.planning/config.json` (ASVS level 1, block on high) [VERIFIED: config.json read this session]. The phase is a pure in-memory function: no network, no file or process access, no secrets, no user-facing input surface beyond data the reader already parsed.

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | — |
| V3 Session Management | no | — |
| V4 Access Control | no | — |
| V5 Input Validation | minimal | The function only reads `.text`, `.speaker`, `.start_seconds` and calls `str.split`; no parsing, no regex, no eval. `meeting_id_from_path` uses `pathlib` only (no file access) |
| V6 Cryptography | no | — |

### Known Threat Patterns

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Very large transcript (memory/time) | Denial of service | Single linear pass, O(total words); no quadratic behaviour. No mitigation needed beyond avoiding repeated string concatenation in a loop (`join` once per chunk) |
| Path traversal via meeting id | Tampering | Not applicable: the id is only a label stored in the chunk, never used to open files in this phase |

## Sources

### Primary (HIGH confidence)
- `openspec/changes/add-search-core/specs/ingest/spec.md` (ING-001/002/003 text, lines 3-22), `proposal.md`, `tasks.md`: read this session
- `pyproject.toml`, `CLAUDE.md`, `.planning/{REQUIREMENTS,STATE,ROADMAP}.md`, `.planning/config.json`, `data/2026-11-03-weekly-sync.txt`, `src/mnv/__init__.py`, `tests/test_package.py`: read this session
- Branch inspection of `harness/20261205-175807-2386d4/t2` (`src/mnv/ingest.py`, `tests/test_ingest_txt.py`) and `t6` (no source changes) via `git ls-tree`/`git show`: this session
- Baseline `uv run pytest` / `uv run ruff check .` / version probes: this session

### Secondary (MEDIUM confidence)
- Python stdlib behaviour (`str.split`, `dict.fromkeys` ordering, `Path.stem`, `typing.Protocol`): well-established stdlib semantics, not re-fetched from docs this session [ASSUMED-level for the docs links; the behaviour is exercised by the proposed tests]

### Tertiary (LOW confidence)
- None

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH, stdlib only, versions probed
- Architecture: HIGH, ticket fixes the algorithm and shape; the Protocol choice is a recommendation
- Pitfalls: HIGH, derived from the ticket rules and verified sample data

**Research date:** 2026-12-06
**Valid until:** 2026-12-20 (the reader branches may land and change the utterance shape)
