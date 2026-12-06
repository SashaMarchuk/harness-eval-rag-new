# Phase 10: Command-line search with citations (ticket 6, SRCH-001) - Research

**Researched:** 2026-12-06
**Domain:** Standard-library BM25 query over a saved JSON index; argparse subcommand; terminal output
**Confidence:** HIGH (all inputs are in-repo; numbers were computed on the real sample data this session)

## Summary

SRCH-001 is a small, standard-library-only phase. It needs three pieces: a loader for `index/index.json`, a BM25 scorer that reuses `mnv.index.tokenize` and the statistics IDX-001 already saved, and a `search` subparser in `src/mnv/cli.py`. No dependency is added, so `pyproject.toml` and `uv.lock` do not change (the `mnv` console script already exists).

Phase 8 deliberately saved only integers (`length`, `num_chunks`, `total_length`, `[chunk_index, tf]` postings) and left the `idf` variant and `avgdl` to this phase. The one real design decision is the idf variant. The classic Okapi idf `ln((N-df+0.5)/(df+0.5))` is wrong for this corpus: on the 4-chunk sample it is 0 for a term in 2 of 4 chunks (so `billing` would match two chunks yet score 0, and look like "no match") and negative for a term in 3 or 4 chunks. Use the non-negative Lucene form `ln(1 + (N-df+0.5)/(df+0.5))`. With it, every chunk that holds at least one query token scores above 0, so "no match" is exactly "no query token occurs in the postings".

The acceptance check holds. After `mnv index data`, only one of the four chunks contains any of `database`, `connections`, `outage` (the incident retro chunk), so `mnv search "database connections outage"` returns exactly one result: `2026-11-17-incident-retro`, score 3.5646. The hand-computable test values are in "Code Examples".

**Primary recommendation:** Add `src/mnv/search.py` (`load_index`, `search`, `format_time`, `format_hit`, `SearchError`) and a `search` subparser in `cli.py`; Lucene-style idf, query terms deduplicated, sort by `(-score, chunk_index)`, 5 results, 160-character snippet, speaker = `speakers[0]`, errors as `mnv: error: ...` on stderr with exit 1, no-match message on stdout with exit 0. Test with `tmp_path` + `monkeypatch.chdir`.

## Project Constraints (from CLAUDE.md)

- Keep it small and deterministic: no API keys, no network calls, no embeddings.
- Every change comes with tests. Never skip or weaken a test.
- Do only what the ticket asks. Extra ideas go in a new ticket (so: no `--index`, `--top`, `--json` flags; no recursive search; no stop-word list; no snippet highlighting).
- PRs and code comments in English.
- Commands: `uv sync`, `uv run pytest`, `uv run ruff check .` (line length 100).
- Requirement text lives only in `openspec/`; GSD never edits `openspec/`. Plans and summaries must not restate or reword SRCH-001; cite the spec path.
- Canonical refs for the plan (`<canonical_refs>`): `openspec/changes/add-search-core/proposal.md`, `openspec/changes/add-search-core/specs/search/spec.md`, `openspec/changes/add-search-core/specs/index/spec.md`, `openspec/changes/add-search-core/specs/ingest/spec.md`. There is no `design.md` in this change [VERIFIED: `ls openspec/changes/add-search-core` shows `proposal.md specs tasks.md`].
- After the milestone PR merges: `openspec archive add-search-core --yes` (not part of this phase's plans).

No `10-CONTEXT.md` exists for this phase. The constraints below come from the ticket owner's answers (ticket #6, comment 3) and the classify result.

## Ticket Constraints (no CONTEXT.md; copied from the orchestrator brief)

- Return matching passages, not a composed answer. No LLM, no embeddings.
- Per result: meeting id (file name without extension), speaker, start time as `hh:mm:ss`, short snippet of the chunk text.
- Nothing matches: print a clear message and exit 0.
- Acceptance check: after `mnv index data`, `mnv search "database connections outage"` cites `2026-11-17-incident-retro` first.
- Minimal: no extra flags beyond what the spec needs. Scope stays SRCH-001 only.

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| SRCH-001 | Command-line search with citations. Full text: `openspec/changes/add-search-core/specs/search/spec.md` | Index loader, BM25 scorer with Lucene-style idf, deterministic ranking, citation format, no-match and error behaviour, CLI wiring and the test map below |
</phase_requirements>

SRCH-001 spec text, quoted verbatim so the checks are traceable [VERIFIED: openspec/changes/add-search-core/specs/search/spec.md, read this session]:
"The system SHALL provide a command `mnv search "<query>"` that loads the saved index and prints the best matching chunks, each with a citation of meeting id, speaker and start time as `hh:mm:ss`, and a short snippet. When nothing matches, it SHALL print a clear message and exit with code 0." Scenario: "**WHEN** the user runs `mnv search "database connections outage"` after indexing the sample data **THEN** the first result cites the meeting `2026-11-17-incident-retro`".

## Architectural Responsibility Map

Local CLI and library project: no browser, server or CDN tier. Tiers are the project's own layers.

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Parse `mnv search "<query>"`, print output, map errors to exit codes | CLI (`mnv.cli`) | — | `cli.py` already owns argparse, `mnv: error:` printing and exit codes |
| Load and validate `index/index.json` | Library (`mnv.search`) | — | Pure function of a path; unit-testable without argparse |
| Tokenize the query | Library (`mnv.index.tokenize`) | — | Must be the same function that built the index, or terms never match |
| BM25 scoring, ranking, tie-break | Library (`mnv.search`) | — | Pure function of the index dict and the query string; no I/O |
| Snippet and `hh:mm:ss` formatting | Library (`mnv.search`) | CLI (prints) | Pure string functions; CLI only prints them |
| Index file format and statistics | Library (`mnv.index`, Phase 8) | — | Read-only here: do not change what Phase 8 saves |

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| Python standard library (`json`, `math`, `textwrap`, `dataclasses`, `pathlib`, `argparse`) | Python >=3.11 (`requires-python`); 3.12.16 on this machine | Everything in this phase | CLAUDE.md: small, no new dependencies; `dependencies = []` is asserted by `tests/test_console_script.py::test_entry_point_declared` |

### Supporting (dev group, already installed)
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| pytest | >=8 (9.2.0 ran the baseline) | Tests | All new tests |
| ruff | >=0.6 (0.17.6 here) | Lint | `uv run ruff check .` |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Hand-written scorer (about 15 lines) | `rank_bm25` or similar | Adds a dependency and a human-gated `pyproject.toml`/`uv.lock` change; rejected in Phase 8 research too |
| Lucene idf `ln(1 + ...)` | Classic Okapi idf | Classic goes to 0 at df = N/2 and negative above; breaks "score > 0 means match" on a 4-chunk corpus (see Pitfall 1) |

**Installation:** none. `uv sync` is already enough.

## Package Legitimacy Audit

No external packages are installed or recommended in this phase. Nothing to audit. **Packages removed due to [SLOP] verdict:** none. **Packages flagged [SUS]:** none.

## Architecture Patterns

### System Architecture Diagram

```
 argv: ["search", "<query>"]
        |
        v
 mnv.cli.main  -- argparse: subparser "search" (one positional: query)
        |
        v
 mnv.search.load_index(index/index.json)
        |-- file missing / unreadable / bad JSON / wrong version or tokenizer
        |       --> SearchError --> "mnv: error: ..." on stderr, exit 1
        v
 index dict (postings, chunks, num_chunks, total_length, params)
        |
        v
 mnv.search.search(index, query)
        |  tokens = unique(mnv.index.tokenize(query))
        |  for each token in postings: idf(df), add BM25 term score to each chunk in the posting
        |  keep chunks with score > 0, sort by (-score, chunk_index), cut to MAX_RESULTS
        v
 list[Hit]  (meeting_id, speaker = speakers[0], start_seconds, snippet, score)
        |
        |-- empty --> stdout "no matches found", exit 0
        v
 stdout: "1. <meeting_id>, <speaker>, <hh:mm:ss>" + indented snippet, per hit; exit 0
```

### Recommended Project Structure
```
src/mnv/
├── index.py     # unchanged (Phase 8): tokenize, K1/B/TOKENIZER/FORMAT_VERSION/INDEX_FILE/DEFAULT_INDEX_DIR
├── search.py    # NEW: SearchError, load_index, search, Hit, format_time, format_hit, MAX_RESULTS, SNIPPET_CHARS
└── cli.py       # CHANGED: add "search" subparser, dispatch on args.command
tests/
├── test_search.py          # NEW: unit tests on hand-built indexes (build_index) and load_index errors
├── test_cli_search.py      # NEW: main(["search", ...]) on copied sample data in tmp_path
└── test_console_script.py  # ADD one test: console script `mnv index data` then `mnv search ...`
```

In-repo values the new code depends on, read this session [VERIFIED: src/mnv/index.py:17-22]:
```
K1 = 1.5
B = 0.75
TOKENIZER = "lower-unicode-alnum-v1"
FORMAT_VERSION = 1
INDEX_FILE = "index.json"
DEFAULT_INDEX_DIR = Path("index")
```
Saved index shape [VERIFIED: src/mnv/index.py:61-80]: top-level keys `"version"`, `"params"` (`{"k1": K1, "b": B, "tokenizer": TOKENIZER}`), `"num_meetings"`, `"num_chunks"`, `"total_length"`, `"meetings"`, `"chunks"`, `"postings"`. Each `chunks[i]` has keys `"length"`, `"meeting_id"`, `"speakers"`, `"start_seconds"`, `"text"`. `postings[term]` is a list of `[chunk_index, tf]` pairs, ordered by chunk index. `df(term) = len(postings[term])`; `avgdl = total_length / num_chunks` (derived by this phase, per Phase 8 research: "idf and avgdl are derived by the searcher (SRCH-001)").

Existing CLI error convention [VERIFIED: src/mnv/cli.py:24-26]: `except IndexBuildError as exc:` then `print(f"mnv: error: {exc}", file=sys.stderr)` then `return 1`. Usage errors (no subcommand) exit 2 via argparse (`subparsers = parser.add_subparsers(dest="command", required=True)`, cli.py:17), asserted by `test_missing_subcommand_is_a_usage_error` and `test_console_script_usage_error_exits_2`.

### Pattern 1: BM25 scoring from the saved statistics
**What:** Okapi BM25 with the saved `k1`, `b`, Lucene-style idf, over unique query terms.
**When to use:** `search(index, query)`; the only scorer.
**Formula (per query term t, per chunk d in postings[t]):**
`idf(t) = ln(1 + (N - df + 0.5) / (df + 0.5))`
`score(d) += idf(t) * tf * (k1 + 1) / (tf + k1 * (1 - b + b * dl / avgdl))`
with `N = num_chunks`, `df = len(postings[t])`, `tf` from the posting, `dl = chunks[d]["length"]`, `avgdl = total_length / num_chunks`.
**Example:**
```python
# Source: Okapi BM25; idf form as in Lucene BM25Similarity.idf, see Sources. Constants from mnv.index.
def _score(index: dict, terms: list[str]) -> dict[int, float]:
    params = index["params"]
    k1, b = params["k1"], params["b"]
    n = index["num_chunks"]
    avgdl = index["total_length"] / n
    scores: dict[int, float] = {}
    for term in terms:                      # terms are already unique, in query order
        posting = index["postings"].get(term)
        if not posting:
            continue
        df = len(posting)
        idf = math.log(1 + (n - df + 0.5) / (df + 0.5))
        for chunk_index, tf in posting:
            dl = index["chunks"][chunk_index]["length"]
            scores[chunk_index] = scores.get(chunk_index, 0.0) + (
                idf * tf * (k1 + 1) / (tf + k1 * (1 - b + b * dl / avgdl))
            )
    return scores
```
Use the saved `params` k1 and b (not the module constants) so the index stays self-describing; `load_index` already refuses a different tokenizer name.

### Pattern 2: Deterministic ranking
`ranked = sorted(scores.items(), key=lambda item: (-item[1], item[0]))[:MAX_RESULTS]`. Score descending, then chunk index ascending. Chunk index order is file-name order, then time order within a meeting (Phase 8 sorts transcripts by file name, `src/mnv/index.py:41-43`), so ties go to the earlier meeting and earlier time. Keep only `score > 0` (with the Lucene idf this is every chunk that appears in a posting; the filter is a guard).

### Pattern 3: Citation output
One block per hit, no score printed (score is a float and not required by the spec; leaving it out keeps output stable and minimal):
```
1. 2026-11-17-incident-retro, Priya, 00:00:04
   This is the retro for the outage on November 15th. The API was down for 47 minutes. The database ran out of ...
2. ...
```
- Header: `f"{rank}. {meeting_id}, {speaker}, {format_time(start_seconds)}"`.
- Snippet on the next line, indented 3 spaces.
- Speaker is `speakers[0]`: the chunk's start time is the first utterance's start time (ING-003), so `speakers[0]` is the person speaking at the cited moment. This is a plan-level choice; the spec says "speaker" in the singular. See Assumptions A3.
- No-match: `print("no matches found")` to stdout, return 0.

### Pattern 4: CLI wiring without breaking `mnv index`
Today `main` parses and then unconditionally runs `index_folder`. Change it to build both subparsers, then dispatch on `args.command`. Keep the `index` branch byte-for-byte equivalent (same prints, same `return 1` on `IndexBuildError`).
```python
# Source: existing src/mnv/cli.py structure, extended
def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="mnv", description="Local search over meeting transcripts")
    subparsers = parser.add_subparsers(dest="command", required=True)
    index_parser = subparsers.add_parser("index", help="build and save a BM25 index")
    index_parser.add_argument("folder", type=Path)
    search_parser = subparsers.add_parser("search", help="search the saved index")
    search_parser.add_argument("query")
    args = parser.parse_args(argv)
    if args.command == "index":
        return _run_index(args)
    return _run_search(args)

def _run_search(args) -> int:
    try:
        hits = search(load_index(DEFAULT_INDEX_DIR), args.query)
    except SearchError as exc:
        print(f"mnv: error: {exc}", file=sys.stderr)
        return 1
    if not hits:
        print(NO_MATCH_MESSAGE)
        return 0
    for rank, hit in enumerate(hits, start=1):
        print(format_hit(rank, hit))
    return 0
```
Update the `cli.py` module docstring to name SRCH-001 as well as IDX-001 and point at the search spec path (project convention: module docstring names the requirement ID and spec path).

### Anti-Patterns to Avoid
- **Classic idf:** gives 0 or negative scores; see Pitfall 1.
- **Re-implementing the tokenizer:** import `tokenize` from `mnv.index`. A second regex will drift.
- **Counting repeated query terms twice:** deduplicate with `dict.fromkeys(tokenize(query))` (keeps query order, deterministic).
- **Importing `index_folder` machinery or the readers in `search.py`:** search reads only the saved JSON.
- **Adding flags** (`--index`, `--top`, `--json`): out of scope per the ticket.
- **Writing into the repo-root `index/` from tests:** see Pitfall 4.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Snippet truncation at a word boundary | Custom slicing and `rsplit` logic | `textwrap.shorten(text, width=SNIPPET_CHARS, placeholder="...")` | Collapses all whitespace (newlines, tabs) and cuts at a word boundary; total length is at most `width` including the placeholder [VERIFIED: ran `python3 -I`: 100 repeated words with width 160 gave length 157 ending in `word...`; `'short  text\n here'` gave `'short text here'`] |
| Tokenizing the query | A new regex | `mnv.index.tokenize` | Same tokenizer as the index (`TOKEN_RE = re.compile(r"[^\W_]+")`, lowercase) |
| CLI parsing and usage errors | Manual `sys.argv` | `argparse` (already used) | Exit code 2 and usage text come for free and are already tested |
| JSON parsing | Custom reader | `json.loads` | Index is plain JSON |

**Key insight:** the whole phase is about 80 lines. Resist any retrieval feature beyond what the spec says.

## Common Pitfalls

### Pitfall 1: Classic idf makes real matches look like "no match"
**What goes wrong:** With `ln((N-df+0.5)/(df+0.5))` and N = 4, a term in 2 chunks has idf `ln(1) = 0`, and a term in 3 or 4 chunks is negative. `mnv search "billing"` matches two chunks yet every score is 0, so "score > 0" prints "no matches found".
**Why it happens:** The corpus is tiny, so common terms are in at least half the chunks. Verified by computation on the real index (`billing`: df 2, classic scores `[0, 0, 0, 0]`; Lucene scores `[0.9182, 0.8352, 0, 0]`; `the`: df 4, classic scores all about -4.6 to -4.9).
**How to avoid:** Use the Lucene form `ln(1 + ...)`, which is always positive for 1 <= df <= N. Add a test that `billing` returns two hits.
**Warning signs:** A query of common words returns "no matches" or a negative-score ordering.

### Pitfall 2: "No match" decided on the wrong thing
**What goes wrong:** Treating "empty result" and "empty query" differently, or crashing on `""`.
**How to avoid:** Define no match as "no chunk has score > 0". `tokenize("")`, `tokenize("   ")` and `tokenize("!!!")` all return `[]` [VERIFIED: tests/test_index.py `assert tokenize("  ... ") == []`], so an empty or punctuation-only query yields no scored chunk, hence the same message and exit 0. A query of only unknown words (`zzzz`) takes the same path. No special-casing needed.

### Pitfall 3: argparse and queries that start with `-`
**What goes wrong:** `mnv search "-outage"` makes argparse treat the query as an option and exit 2. `mnv search database connections` (unquoted) exits 2 because the subparser has one positional.
**How to avoid:** Keep one positional `query`, as in the spec's `mnv search "<query>"`. Do not add `nargs="+"` (extra behaviour). Users can write `mnv search -- "-outage"`. Document the edge in a test or the SUMMARY; do not work around it.

### Pitfall 4: Tests that touch repo-root `index/`
**What goes wrong:** The Phase 8 cross-cutting constraint is that `test ! -e index` succeeds at the repository root after the suite. `main(["search", ...])` reads `index/index.json` relative to the current directory. Building or reading it without `chdir` would use or create the repo-root `index/`, and a developer's real index would change test results.
**How to avoid:** Every test that runs `main(["index"...])` or `main(["search"...])` first copies `data/` into `tmp_path` and calls `monkeypatch.chdir(tmp_path)` (the helpers `copy_data` and `enter_work` in `tests/test_cli_index.py` show the pattern; copy the 3-line helper, do not import across test modules). Subprocess tests pass `cwd=tmp_path`. The phase gate runs `uv run pytest && uv run ruff check . && test ! -e index`.

### Pitfall 5: Non-ASCII output and stdout encoding
**What goes wrong:** Chunk text can hold non-ASCII (the tokenizer supports Cyrillic; titles in `data/` hold an em dash, but titles are not in chunks, and the sample chunk text is ASCII [VERIFIED: `grep -P '[^\x00-\x7F]' data/*` matched only the two `.txt` title lines]). Printing non-ASCII to a non-UTF-8 stdout raises `UnicodeEncodeError`.
**How to avoid:** Use `"..."` (ASCII) as the snippet placeholder, not the single-character ellipsis. Do not reconfigure stdout (scope). In subprocess tests, keep to the ASCII sample data.

### Pitfall 6: `textwrap.shorten` on one huge word
**What goes wrong:** If the first whitespace-separated word is longer than `width`, `shorten` returns just the placeholder [VERIFIED: `textwrap.shorten('x'*200+' y', 160, placeholder='...')` returned `'...'`].
**How to avoid:** Accept it. Chunk text is made of utterance words; this does not occur in the sample data, and a custom truncation would be extra code. Note it in the SUMMARY only if a test touches it.

### Pitfall 7: Corrupt but parseable index
**What goes wrong:** A hand-edited or truncated `index.json` can be valid JSON with a missing key, a posting pointing past `chunks`, or `num_chunks` 0 (division by zero), giving `KeyError`/`IndexError`/`ZeroDivisionError` tracebacks.
**How to avoid:** `load_index` checks it is a dict, `version == FORMAT_VERSION`, `params.tokenizer == TOKENIZER`, and that the keys `search` uses exist. Wrap the scoring body in `except (KeyError, IndexError, TypeError, ValueError, ZeroDivisionError)` and raise `SearchError("the index is damaged; rebuild it with: mnv index <folder>")`. One test for a wrong version, one for a missing key.

## Code Examples

### Loader and error messages
```python
# Source: this research; error convention from src/mnv/cli.py:24-26
def load_index(directory: Path = DEFAULT_INDEX_DIR) -> dict:
    path = directory / INDEX_FILE
    try:
        index = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise SearchError(f"no index at {path.as_posix()}; run: mnv index <folder>") from None
    except (OSError, ValueError) as exc:        # includes JSONDecodeError, UnicodeDecodeError
        raise SearchError(f"cannot read the index {path.as_posix()}: {exc}") from exc
    params = index.get("params") if isinstance(index, dict) else None
    if (
        not isinstance(params, dict)
        or index.get("version") != FORMAT_VERSION
        or params.get("tokenizer") != TOKENIZER
    ):
        raise SearchError(
            f"{path.as_posix()} is not a version {FORMAT_VERSION} index; rebuild it with: mnv index <folder>"
        )
    return index
```
Messages name only the path, never chunk text.

### Time and snippet formatting
```python
def format_time(seconds: int) -> str:
    seconds = int(seconds)                      # readers give int; Chunk is typed int | float
    hours, rest = divmod(seconds, 3600)
    minutes, secs = divmod(rest, 60)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}"   # hours above 99 print with 3+ digits, no cap
```
Checked values: `format_time(4) == "00:00:04"`, `format_time(181) == "00:03:01"`, `format_time(3599) == "00:59:59"`, `format_time(3600) == "01:00:00"`, `format_time(360005) == "100:00:05"` [VERIFIED: computed with the same divmod arithmetic in `python3 -I`]. ING-001 caps hours at two digits and ING-002 allows two or more, so >99 is possible only for `.vtt`; no cap and no error.

```python
def make_snippet(text: str) -> str:
    return textwrap.shorten(text, width=SNIPPET_CHARS, placeholder="...")
```
The snippet is the start of the chunk (not centred on the match): the citation time is the chunk start, so the snippet shows what is said at the cited time.

### Optional output hygiene (ASVS V5)
Transcript text, speaker tags and file names are untrusted and go to a terminal. A control character such as ESC in a `.vtt` file could emit terminal escape sequences. One small helper applied to meeting id, speaker and snippet fixes it:
```python
def _printable(text: str) -> str:
    return "".join(ch if ch.isprintable() else " " for ch in text)
```
Apply `_printable` before `shorten` (so whitespace collapses afterwards). One test: a hand-built chunk whose text and speaker contain `\x1b[31m` prints no `\x1b`. Recommended, small; the planner may drop it if judged out of scope (see A6).

### Hand-computable expected values (use `pytest.approx(..., rel=1e-9)`)

All numbers computed this session with the formula above.

**Real sample data** (`mnv index data` then search; `N = 4`, `total_length = 373`, `avgdl = 93.25`). Saved chunks in order [VERIFIED: ran `mnv index data` in a scratch dir and listed `chunks`]:

| chunk | meeting_id | start_seconds | speakers | length |
|-------|-----------|---------------|----------|--------|
| 0 | 2026-11-03-weekly-sync | 5 | Anna, Marco, Priya | 116 |
| 1 | 2026-11-03-weekly-sync | 181 | Anna, Priya, Marco | 58 |
| 2 | 2026-11-10-product-review | 3 | Lena, Tom, Anna | 103 |
| 3 | 2026-11-17-incident-retro | 4 | Priya, Omar, Anna | 96 |

Postings used: `database [[3,1]]`, `connections [[3,1]]`, `outage [[3,1]]`, `billing [[0,2],[1,1]]`, `page [[2,1],[3,3]]`, `status [[3,3]]`.

| Query | Result (Lucene idf) | Expected scores |
|-------|--------------------|-----------------|
| `database connections outage` | 1 hit: chunk 3, `2026-11-17-incident-retro`, Priya, `00:00:04` | 3.564613224 (each term: df 1, tf 1, dl 96: `ln(1+3.5/1.5)` = 1.2040 times 0.98690 = 1.188204408; three terms) |
| `outage` | same chunk | 1.188204408 |
| `database connection` | 1 hit: chunk 3. `connection` (singular, tf 2 in chunk 3) and `connections` (plural) are different tokens: no stemming | 2.892014921 (`database` 1.188204408 plus `connection` 1.703810513) |
| `connections` | 1 hit: chunk 3 | 1.188204408 |
| `billing` | 2 hits: chunk 0 then chunk 1 | chunk 0: 0.9182 (tf 2); chunk 1: 0.835224999 (tf 1, dl 58) |
| `status page` | chunk 3 first, chunk 2 second | chunk 3: 3.1387; chunk 2: 0.662 |
| `the` | all 4 chunks (df 4, idf `ln(1+0.5/4.5)` = 0.10536), all above 0 | chunk 3 first (0.2336), then chunk 2 (0.2267), 0 (0.22), 1 (0.2076) |
| `""`, `"!!!"`, `"zzzz"` | no match | `no matches found`, exit 0 |

Rounded values in this table are 4 decimals from the scratch script; the planner should have the test assert order and use `pytest.approx` with an independently written formula in the test (not a copy of the production function), or the 9-digit values above for the single-term cases.

**Tiny hand-built index** (same fixtures as `tests/test_index.py`: `A = [Chunk("a", ["Ann"], 0, "Database database outage"), Chunk("a", ["Ann", "Bo"], 30, "The outage, the fix!")]`, `B = [Chunk("b", ["Cy"], 5, "Fix-it: DB_pool 80%")]`; `build_index([("a.txt", A), ("b.vtt", B)])` gives `N = 3`, lengths `[3, 4, 5]`, `total_length = 12`, `avgdl = 4.0`):
- `outage` (df 2, idf `ln(1.6)` = 0.470003629): chunk 0 (tf 1, dl 3) = 0.529581554; chunk 1 (tf 1, dl 4 = avgdl) = 0.470003629. Order: chunk 0, chunk 1 (shorter chunk wins at equal tf).
- `database` (df 1, idf `ln(8/3)` = 0.980829253): chunk 0 (tf 2, dl 3) = 1.523618257.
- `database outage`: chunk 0 = 1.523618257 + 0.529581554 = 2.053199811, then chunk 1 = 0.470003629.
- Tie case: two chunks with equal length and tf for the query term (for example `Chunk("m", ["Ann"], 0, "alpha beta")` and `Chunk("m", ["Bo"], 10, "alpha gamma")`) have bit-identical scores, so the result order must be chunk 0 then chunk 1. Reverse the chunk order in a second index and assert the order flips with the chunk index (proves the tie-break is the index, not the dict order).

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Classic Okapi idf `ln((N-df+0.5)/(df+0.5))`, can be negative | `ln(1 + (N-df+0.5)/(df+0.5))` (Lucene `BM25Similarity.idf`) | Lucene 5.x and later per the Javadocs | Non-negative; needed here because the corpus has 4 chunks |

**Deprecated/outdated:** nothing relevant. Lucene defaults to k1 = 1.2; this project fixed k1 = 1.5, b = 0.75 in Phase 8 (D-08), so use the saved values.

## Runtime State Inventory

Not a rename/refactor/migration phase: omitted. The phase adds a reader of the Phase 8 file format; it changes no saved data.

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | `MAX_RESULTS = 5`. The spec says "the best matching chunks" and the ticket forbids flags, so the count is a fixed plan-level constant | Pattern 2 | Low. A reviewer may prefer a different count; one constant to change |
| A2 | `SNIPPET_CHARS = 160` (start of the chunk, word boundary, `...` when cut) | Code Examples | Low. Spec only says "short snippet" |
| A3 | Cited speaker is `speakers[0]` (speaker at the start time), not the joined speaker list. The classify result says printing the list also satisfies the spec | Pattern 3 | Low. If the owner wants all speakers, change the header to `", ".join(speakers)`; tests assert the first speaker only, so they survive |
| A4 | Repeated query terms count once (`dict.fromkeys`) | Pattern 1 | Low. Different but equally valid ranking for queries with repeated words; the acceptance check is unaffected |
| A5 | Lucene-style idf is the right variant. It is a derived choice (Phase 8 left it open; ticket and spec are silent), supported by computation in Pitfall 1 | Pattern 1 | Low-medium. A different variant changes scores, not the acceptance ordering; the "billing" test guards the key property (positive scores) |
| A6 | Control-character sanitising of printed fields is in scope as part of printing untrusted text (not a new feature) | Code Examples | Low. If judged scope creep, drop `_printable` and its test |
| A7 | Output layout (`N. meeting, speaker, hh:mm:ss` plus indented snippet) and the message text `no matches found`. Spec fixes the content, not the layout | Pattern 3 | Low. Tests pin the layout chosen in the plan |
| A8 | The WebSearch result for the Lucene idf formula came from Javadoc listing pages and the tool summary says it did not read source; claim tagged CITED, not VERIFIED | Sources | Low. The formula is standard and the property needed (positive for df <= N) is proven by algebra and by the computation above |

## Open Questions

None blocking. The classify result states that nothing stays open; items A1-A7 are plan-level choices the planner should fix in the plan and test.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python | Everything | yes | 3.12.16 via `uv run python` (project needs >=3.11) | — |
| uv | `uv run pytest`, `uv run ruff` | yes | present (baseline suite ran through it) | — |
| pytest | Tests | yes | 9.2.0 (from the cache file names; baseline `124 passed in 0.26s`) | — |
| ruff | Lint | yes | 0.17.6 | — |
| Console script `mnv` | Subprocess test | yes (already declared in `pyproject.toml`; used by `tests/test_console_script.py`) | — | `python -c "from mnv.cli import main..."` as in `test_builds_are_hashseed_independent` |

No network, services or new tools needed. Missing dependencies: none.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest >=8 (dev group) |
| Config file | `pyproject.toml` `[tool.pytest.ini_options]`, `testpaths = ["tests"]` |
| Quick run command | `uv run pytest tests/test_search.py tests/test_cli_search.py -q` |
| Full suite command | `uv run pytest && uv run ruff check . && test ! -e index` |

Baseline before this phase: `uv run pytest -q` gives 124 passed [VERIFIED: ran this session].

### Phase Requirements to Test Map

SRCH-001 is one requirement; each behaviour below is a named test. Names are suggestions for the planner.

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| SRCH-001 | Scenario: after `mnv index data`, `search "database connections outage"` first result cites `2026-11-17-incident-retro` (exit 0; header `1. 2026-11-17-incident-retro, Priya, 00:00:04`) | integration (CLI, tmp_path) | `uv run pytest tests/test_cli_search.py -k outage -q` | ❌ Wave 0 |
| SRCH-001 | Each result shows meeting id, speaker, `hh:mm:ss`, snippet; best first (`billing` gives weekly-sync chunk 0 then chunk 1, `00:00:05` then `00:03:01`) | integration | `uv run pytest tests/test_cli_search.py -k "citation or order" -q` | ❌ Wave 0 |
| SRCH-001 | BM25 scores match hand computation (tiny index and the real-data single-term values), Lucene idf positive for df = N/2 and df = N | unit | `uv run pytest tests/test_search.py -k "score or idf" -q` | ❌ Wave 0 |
| SRCH-001 | Tie-break is chunk index ascending, independent of list order | unit | `uv run pytest tests/test_search.py -k tie -q` | ❌ Wave 0 |
| SRCH-001 | Result count capped at `MAX_RESULTS` (hand-built index with more than 5 matching chunks) | unit | `uv run pytest tests/test_search.py -k limit -q` | ❌ Wave 0 |
| SRCH-001 | No match: unknown word, empty string, punctuation-only query print the message on stdout, exit 0, nothing on stderr | integration | `uv run pytest tests/test_cli_search.py -k no_match -q` | ❌ Wave 0 |
| SRCH-001 | `format_time`: 4, 181, 3599, 3600, 360005 | unit | `uv run pytest tests/test_search.py -k format_time -q` | ❌ Wave 0 |
| SRCH-001 | Snippet at most `SNIPPET_CHARS`, ends with `...` only when cut, whitespace collapsed | unit | `uv run pytest tests/test_search.py -k snippet -q` | ❌ Wave 0 |
| SRCH-001 | Query uses `mnv.index.tokenize`: `"Database, OUTAGE!"` equals `"database outage"` in results | unit | `uv run pytest tests/test_search.py -k tokenizer -q` | ❌ Wave 0 |
| SRCH-001 (discretion) | Missing index: stderr starts `mnv: error:`, mentions `mnv index`, exit 1, stdout empty, no `index/` created | integration | `uv run pytest tests/test_cli_search.py -k missing_index -q` | ❌ Wave 0 |
| SRCH-001 (discretion) | Invalid JSON, wrong `version`, wrong tokenizer, damaged index: exit 1 with `mnv: error:`, no `Traceback`, no chunk text in the message | unit + integration | `uv run pytest tests/test_search.py tests/test_cli_search.py -k "invalid or version or damaged" -q` | ❌ Wave 0 |
| SRCH-001 (discretion) | Same input gives identical output on repeated runs and across `PYTHONHASHSEED` values (subprocess, as `test_builds_are_hashseed_independent`) | subprocess | `uv run pytest tests/test_cli_search.py -k hashseed -q` | ❌ Wave 0 |
| SRCH-001 | `mnv index` tests still pass; no subcommand still exits 2 | regression | `uv run pytest tests/test_cli_index.py tests/test_console_script.py -q` | ✅ exists |
| SRCH-001 | Console script end to end: `mnv index data`, then `mnv search "database connections outage"` | e2e subprocess | `uv run pytest tests/test_console_script.py -k search -q` | ❌ Wave 0 |
| SRCH-001 (V5) | Control characters in text, speaker and meeting id are not printed raw (only if `_printable` is kept) | unit | `uv run pytest tests/test_search.py -k printable -q` | ❌ Wave 0 |

Never skip or weaken an existing test. Do not edit `tests/test_cli_index.py`; add new files.

### Sampling Rate
- **Per task commit:** `uv run pytest tests/test_search.py tests/test_cli_search.py -q && uv run ruff check .`
- **Per wave merge:** `uv run pytest && uv run ruff check .`
- **Phase gate:** `uv run pytest && uv run ruff check . && test ! -e index` green before `/gsd-verify-work`; and by hand in a scratch directory: `mnv index data` then `mnv search "database connections outage"` shows the retro first.

### Wave 0 Gaps
- [ ] `tests/test_search.py`: unit tests on `build_index` output (hand-built chunks), `load_index` errors, formatting
- [ ] `tests/test_cli_search.py`: `main(["search", ...])` on copied sample data with `monkeypatch.chdir(tmp_path)`; local `copy_data` and `enter_work` helpers
- [ ] `tests/test_console_script.py`: one added test (the file exists; add, do not weaken)
- [ ] Framework install: none needed

## Security Domain

`security_enforcement` is enabled and ASVS level 1 in `.planning/config.json` (`"security_enforcement": true`, `"security_asvs_level": 1`).

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | Local CLI, no accounts |
| V3 Session Management | no | No sessions |
| V4 Access Control | no | Reads one local file the user owns |
| V5 Input Validation | yes | Query goes through `tokenize` only (never `eval`, regex built from input, or shell); index JSON validated for version, tokenizer and shape before use; printed fields stripped of control characters |
| V6 Cryptography | no | None used |
| V12 File handling | yes | Fixed path `index/index.json` (no user-supplied path, since no flag exists); read-only; errors name the path, not file contents |

### Known Threat Patterns for a local Python CLI reading JSON and printing text

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Terminal escape injection via transcript text, speaker tag or file name | Tampering | `_printable` before printing; test with `\x1b` |
| Malformed or hostile `index.json` (huge or inconsistent) causing traceback or crash | Denial of service | Validate version/tokenizer; catch `KeyError/IndexError/TypeError/ValueError/ZeroDivisionError` and exit 1 with a clean message |
| Information leak in error messages | Information disclosure | Messages contain the path and a fixed phrase, never chunk text (same rule as Phase 8 errors) |
| Path traversal | Tampering | Not applicable: no path argument |

## Sources

### Primary (HIGH confidence, read or run this session)
- `openspec/changes/add-search-core/specs/search/spec.md`, `index/spec.md`, `ingest/spec.md`, `proposal.md`, `tasks.md`
- `src/mnv/index.py`, `src/mnv/cli.py`, `src/mnv/chunking.py`, `src/mnv/ingest.py`, `pyproject.toml`
- `tests/test_cli_index.py`, `tests/test_index.py`, `tests/test_console_script.py`, `tests/test_package.py`
- `.planning/phases/08-.../08-CONTEXT.md` (D-07, D-08), `08-RESEARCH.md` (persisted integers; idf and avgdl derived by SRCH-001; Lucene-style idf noted as the SRCH-001 decision), `08-VALIDATION.md`
- Scratch computation: `mnv index data` in a scratch directory, then a scratch scoring script over the saved `index.json` (not committed; no product code changed)

### Secondary (MEDIUM confidence)
- [CITED: lucene.apache.org/core/9_10_0/core/org/apache/lucene/search/similarities/BM25Similarity.html] Lucene `BM25Similarity.idf` is `log(1 + (docCount - docFreq + 0.5)/(docFreq + 0.5))` (also the 10.4 and 4.x-5.x Javadocs, there with `numDocs`)
  - https://lucene.apache.org/core/9_10_0/core/org/apache/lucene/search/similarities/BM25Similarity.html
  - https://lucene.apache.org/core/10_4_0/core/org/apache/lucene/search/similarities/BM25Similarity.html

### Tertiary (LOW confidence)
- None. The classic-idf behaviour (0 at df = N/2, negative above) is algebra, confirmed by computation on the real index.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH, standard library only; versions read from the environment
- Architecture: HIGH, extends two existing modules; index format read from source
- Pitfalls: HIGH, each one reproduced or derived from code read this session

**Research date:** 2026-12-06
**Valid until:** stable; revisit only if Phase 8's saved format (`FORMAT_VERSION`) changes
