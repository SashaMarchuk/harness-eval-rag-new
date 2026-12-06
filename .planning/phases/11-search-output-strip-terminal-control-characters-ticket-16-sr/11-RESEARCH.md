# Phase 11: Search output: strip terminal control characters (ticket 16, SRCH-001) - Research

**Researched:** 2026-12-06
**Domain:** Terminal output hygiene for a standard-library Python CLI (`mnv search`)
**Confidence:** HIGH for the technique and test (prototyped and run this session). The plan depends on code that is NOT on this branch yet (see "Critical dependency").

## Summary

Ticket 16 is a ~10-line change plus one test. `format_hit(rank, hit)` in `src/mnv/search.py` is the only place that turns transcript-derived fields (meeting id, speaker, snippet) into printed text, and `_run_search` in `src/mnv/cli.py` only does `print(format_hit(rank, hit))`. Sanitise there, with one module-level helper and one compiled regex `[\x00-\x1f\x7f-\x9f]`. Stored index data, `Hit` objects, `search()` ranking and tokenisation stay untouched.

The code does not exist on this branch. `src/mnv/search.py` and the `search` subcommand were built by ticket 6 (Phase 10) on branch `harness/20261205-234912-2136b5/t6`. That branch is finalised and contains `main`, but it is not merged. `main` (da5f13b) has no `src/mnv/search.py` [VERIFIED: `git cat-file -e main:src/mnv/search.py` returned "path does not exist", rc=128]. As of this research, the working tree at HEAD e1c9283 has no `search.py` either. The plan must start with a read-only gate task (same pattern as Phase 3 A7 and Phase 8 D-01) that reports BLOCKED if `format_hit` is not on this branch. The gate will fail today unless the harness integrates ticket 6 before execution.

**Primary recommendation:** Gate on `src/mnv/search.py` having `def format_hit`; add `strip_control_chars()` (replace each Cc character with one space) and call it on meeting id, speaker and snippet inside `format_hit`; add exactly one end-to-end test in `tests/test_cli_search.py` that indexes a `tmp_path` transcript with ESC/DEL/BEL/C1 in the text, speaker and file name, then asserts the exact `mnv search` output and that no Cc character remains.

<user_constraints>
## User Constraints (no CONTEXT.md for this phase; no discuss step ran)

CONTEXT.md does not exist. The constraints below come from the orchestrator brief and ticket 16, plus CLAUDE.md.

### Locked Decisions (ticket 16 + harness-accepted assumptions)
- `mnv search` must print no C0/C1 control characters in the snippet, speaker and meeting id.
- C0 (U+0000-U+001F including tab, newline, CR), DEL (U+007F) and C1 (U+0080-U+009F) are all handled; only U+0020 space is kept.
- The printable rest of an escape sequence (for example `[31m`) may still show.
- Sanitising applies ONLY to the printed output of `mnv search`. Not to stored or indexed data, not to matching.
- The spec file is not rewritten (`openspec/` is never edited by GSD).
- One new test, using the existing pytest layout. Nothing else changes in SRCH-001. Existing search suite still passes.

### Claude's Discretion
- Remove versus replace (the implementer picks one and applies it consistently). Recommendation below: replace with one space.
- Exact helper name and placement.

### Deferred Ideas (OUT OF SCOPE)
- Other terminal-active characters outside C0/C1 (U+2028/2029, bidi overrides U+202A-U+202E and U+2066-U+2069, zero-width characters). Not in the ticket; put in a new ticket if wanted.
- Sanitising `mnv index` stderr messages that name transcript files (see Pitfall 5). Not `mnv search`; separate ticket.
- Index schema validation (ticket 6 review IN-01), stored-data normalisation at ingest time.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| SRCH-001 | Command-line search with citations (full text: `openspec/changes/add-search-core/specs/search/spec.md`) | Spec text read this session: `mnv search "<query>"` prints best chunks, each with citation (meeting id, speaker, `hh:mm:ss`) and a short snippet; no match prints a clear message, exit 0; scenario cites `2026-11-17-incident-retro` first. Ticket 16 adds only output hygiene to the printed fields. |
</phase_requirements>

## Project Constraints (from CLAUDE.md)

- Keep it small and deterministic: no API keys, no network calls, no embeddings. Standard library only; `pyproject.toml` and `uv.lock` unchanged.
- Every change comes with tests. Never skip or weaken a test.
- Do only what the ticket asks. Extra ideas go in a new ticket.
- PRs and code comments in English.
- Requirement text lives only in `openspec/`. Do not restate or reword it in plans. List `openspec/changes/add-search-core/proposal.md`, `specs/search/spec.md` (there is no `design.md`) in `<canonical_refs>`. GSD never edits `openspec/`.
- Commands: `uv sync`, `uv run pytest`, `uv run ruff check .` (line length 100 per `pyproject.toml`).
- Implement only through GSD. After the milestone's PR is merged: `openspec archive <id> --yes` (not this phase's job).

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Neutralise control characters in printed fields | CLI presentation layer: `format_hit` in `src/mnv/search.py` | `_run_search` in `src/mnv/cli.py` (only prints) | It is an output concern. Keeping it in the one formatter leaves stored data, ranking and matching unchanged. |
| Store transcript text, speaker, meeting id | Index (`src/mnv/index.py`, `ingest.py`) | none | Must stay raw so matching and byte-identical rebuilds do not change. |
| BM25 matching and ranking | `search()` in `src/mnv/search.py` | none | Unchanged. |

## Critical dependency: `mnv search` is not on this branch

| Item | Finding |
|------|---------|
| Branch with the code | `harness/20261205-234912-2136b5/t6`, tip `01a45aa` "finalize(t6): every step of flow gsd-codex-review passed". Contains `main`; merge-base with this branch HEAD is `da5f13b` [VERIFIED: `git merge-base HEAD <t6>`]. |
| In main? | No [VERIFIED: `git merge-base --is-ancestor <t6> main` returned not-ancestor; `git ls-tree main src/mnv/` lists `__init__.py chunking.py cli.py index.py ingest.py` only]. |
| On this branch? | No: `ls src/mnv` shows `__init__.py chunking.py cli.py index.py ingest.py`; `tests/` has no `test_search.py` / `test_cli_search.py`. 124 tests pass here today. |
| Read-only access used | `git show "harness/20261205-234912-2136b5/t6:<path>"` (quote the ref with `${B}:` in zsh; `$B:src` is parsed as a history modifier and fails). |

**Plan recommendation (same shape as Phase 8 D-01 and Phase 3 A7):**

Task 1 is a read-only gate, writes nothing, commits nothing:
1. `test -f src/mnv/search.py && grep -q "^def format_hit" src/mnv/search.py && grep -q "format_hit" src/mnv/cli.py && test -f tests/test_cli_search.py`.
2. If any check fails: stop and report **BLOCKED**. Record in the report the short SHA of `main`, whether `git cat-file -e main:src/mnv/search.py` succeeds (read-only), and that ticket 6 (`harness/20261205-234912-2136b5/t6`) must be integrated first. No later task runs. No test is written, no code stand-in for `search.py`, no skip/xfail.
3. Prohibitions (copy the Phase 8 D-01 wording): no merge, rebase, cherry-pick or `git checkout <ref> -- <file>` from the t6 branch; no copying file content from another ref (`git show ... > file`); no stand-in `search.py`; no conditional/skipped test. Branch integration is the harness's job.
4. If the gate passes (harness merged ticket 6 first), re-read `src/mnv/search.py`, `src/mnv/cli.py` and `tests/test_cli_search.py` on the branch before editing. Do not trust the quotes below if the files differ (for example the helper `enter_work` may have been renamed).

Expected baseline after integration: ticket 6 reports 157 tests on its own branch [CITED: `10-REVIEW-FIX.md` on t6]; do not hard-code a count in acceptance criteria. Use "all previous tests still pass, plus exactly one new test".

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| Python `re` (stdlib) | Python >=3.11 per `pyproject.toml` (local run 3.12.16) | One compiled character class for C0+DEL+C1 | Already used in `ingest.py` and `index.py`; deterministic; no dependency |
| Python `unicodedata` (stdlib) | same | Test-side oracle: `unicodedata.category(ch) == "Cc"` | Independent of the regex under test |
| pytest >=8, ruff >=0.6 | dev group in `pyproject.toml` | Tests and lint | Existing |

No new package is installed, so no Package Legitimacy Audit is needed: **none** (standard library only; `pyproject.toml` and `uv.lock` must not change).

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| `re.sub(r"[\x00-\x1f\x7f-\x9f]", " ", s)` | `str.translate` with a 65-entry table | Equivalent. Regex states the ranges in the code; translate needs the table built from ranges. Prefer regex. |
| Explicit ranges | `ch.isprintable()` (the ticket 6 research sketch `_printable`) | Wrong set: see Pitfall 1. Do not use. |
| Replace with space | Remove | Remove glues words when the control char was a separator (`Ann<TAB>Bo` becomes `AnnBo`). See "Remove vs replace". |

## Architecture Patterns

### Data flow (where the dirty bytes travel)

```
transcript file (.txt/.vtt, file name)
   | read_transcript (ingest.py)          raw ESC etc. can survive in speaker, text; file name stem = meeting id
   v
chunk_utterances -> build_index -> index/index.json     STORED RAW (unchanged by this phase)
   |
   | load_index
   v
search(index, query)   tokenize(query) vs stored postings   MATCHING (unchanged)
   | Hit(meeting_id, speaker, start_seconds, snippet=make_snippet(text), score)   raw values, unchanged
   v
format_hit(rank, hit)  <-- NEW: strip_control_chars on meeting_id, speaker, snippet
   v
print(...) in _run_search (cli.py)  -> terminal
```

### Recommended change (files touched)
```
src/mnv/search.py        + import re (sorted: json, math, re, textwrap)
                         + CONTROL_RE constant, + strip_control_chars(), format_hit uses it
tests/test_cli_search.py + import unicodedata, + ONE test function
```
`src/mnv/cli.py`, `index.py`, `ingest.py`, `chunking.py`, `pyproject.toml`, `uv.lock`, `openspec/` stay untouched.

### Where to sanitise: `format_hit` (decision)

Verbatim current code on the t6 branch [VERIFIED: `git show "harness/20261205-234912-2136b5/t6:src/mnv/search.py"` lines 99-107]:

```python
def make_snippet(text: str) -> str:
    """The start of the chunk text, whitespace collapsed, cut at a word boundary."""
    return textwrap.shorten(text, width=SNIPPET_CHARS, placeholder="...")


def format_hit(rank: int, hit: Hit) -> str:
    """The citation header, then the snippet on the next line."""
    header = f"{rank}. {hit.meeting_id}, {hit.speaker}, {format_time(hit.start_seconds)}"
    return f"{header}\n   {hit.snippet}"
```

and the only print site [VERIFIED: t6 `src/mnv/cli.py` lines 52-55]: `print(NO_MATCH_MESSAGE)` and `print(format_hit(rank, hit))`. The no-match message is a constant. Error messages (`SearchError`) name only `index/index.json`, never transcript text. The query is never echoed.

Why `format_hit` and not the alternatives:

| Option | Verdict | Reason |
|--------|---------|--------|
| In `format_hit` (all three printed fields) | **Chosen** | Single choke point that produces printed text; `Hit` and `search()` stay raw, so every existing `search()`/`Hit` test is unaffected; one place covers all three fields the same way. Replace is 1:1 in length, so the snippet width bound (`len(line) <= 3 + SNIPPET_CHARS`, asserted by `test_search_prints_best_first_with_citations`) still holds. |
| In `search()` when building `Hit` (or in `make_snippet`) | Rejected | Changes `Hit.speaker` / `Hit.meeting_id` / `Hit.snippet` values that `test_hit_cites_first_speaker_and_chunk_start` and library callers see; sanitising is a display concern. |
| In `_run_search` (cli.py) | Rejected | The CLI would have to reach into `Hit` fields; `format_hit` already owns the line layout. |
| At ingest/index time | Rejected | Violates "stored data and matching stay unchanged" (and would change `index.json` bytes). |

Minimal code shape (prototyped and run in a scratch copy under the session scratchpad, not in the repo):

```python
import re   # keep imports sorted for ruff: json, math, re, textwrap

# C0 (U+0000-U+001F), DEL (U+007F) and C1 (U+0080-U+009F): exactly Unicode category Cc.
CONTROL_RE = re.compile(r"[\x00-\x1f\x7f-\x9f]")


def strip_control_chars(text: str) -> str:
    """Replace each C0, DEL or C1 control character with one space."""
    return CONTROL_RE.sub(" ", text)


def format_hit(rank: int, hit: Hit) -> str:
    """The citation header, then the snippet on the next line."""
    meeting_id, speaker, snippet = (
        strip_control_chars(value) for value in (hit.meeting_id, hit.speaker, hit.snippet)
    )
    header = f"{rank}. {meeting_id}, {speaker}, {format_time(hit.start_seconds)}"
    return f"{header}\n   {snippet}"
```

Use a raw string for the pattern (`r"..."`) so `re` interprets `\x00`, `\x1f`, `\x7f`, `\x9f` itself; the set is then visible in the source and no literal control byte sits in the file.

### Remove vs replace: recommend REPLACE with one space

| Aspect | Replace with U+0020 (recommended) | Remove |
|--------|-----------------------------------|--------|
| Tab in a speaker (`Ann<TAB>Bo`, legal in `.txt`: the speaker is `[^:]*` then only `.strip()`ed) | `Ann Bo` | `AnnBo` (two names glued) |
| Newline or other separator in a file name (legal on POSIX; becomes the meeting id) | stays one line, words stay apart | stays one line, words glued |
| Line injection / forged citation line | impossible either way (no `\n` or `\r` survive) | same |
| Length | 1:1, so the 160-character snippet cut and the `3 + SNIPPET_CHARS` line bound hold | shorter, also fine |
| Cosmetic cost | may leave a double or trailing space (`Ann [31m ,`) | none |
| "keep normal spaces" | U+0020 untouched and used as the substitute | U+0020 untouched |

The cosmetic cost is accepted. Do not add `.split()`/`" ".join()` collapsing or `.strip()` to hide it: `str.split()` also splits on NBSP and other Unicode whitespace, which would change printable text beyond the ticket. If the planner prefers "remove", it is a one-token change (`" "` becomes `""`) and the test's expected string changes; apply the same rule to all three fields either way.

Interaction with `textwrap.shorten` (verified by running it): `make_snippet` runs first, in `search()`. `shorten` collapses `\t \n \r \x0b \x0c` and also `\x1c-\x1f`, `\x85` into single spaces, because it uses `str.split()` [VERIFIED: ran `textwrap.shorten` on a string with those characters; output had them all as single spaces]. So the controls that actually reach `format_hit` in a snippet are the non-whitespace ones: U+0000-U+0008, U+000E-U+001B, U+007F, U+0080-U+0084, U+0086-U+009F. ESC (U+001B) is among them. Speaker and meeting id are not shortened at all, so every Cc character can reach them from a `.txt` speaker or a file name.

### Anti-Patterns to Avoid
- **Sanitising `Hit` or the index:** changes stored bytes or `Hit` values; out of scope.
- **`str.isprintable()` as the test:** drops NBSP and soft hyphen too (Pitfall 1).
- **Collapsing/stripping whitespace in the helper:** changes printable text; not asked.
- **A second test file or a per-character parametrised matrix:** the ticket asks for one test.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Cc detection in the test | A second hard-coded range list | `unicodedata.category(ch) == "Cc"` | Independent oracle; if the regex ranges were wrong the test would catch it. |
| Full ANSI/OSC parser to strip whole escape sequences | A state machine | Nothing: ticket says the printable remainder (`[31m`) may stay | Once ESC/BEL/C1 are gone, the rest is inert text. A parser is scope creep. |
| Unicode whitespace normalisation | `" ".join(s.split())` | Not needed | See anti-patterns. |

## Common Pitfalls

### Pitfall 1: `isprintable()` is not the Cc set
**What goes wrong:** `ch.isprintable()` is False for all 65 Cc characters, but also for U+00A0 (NBSP) and U+00AD (soft hyphen), and for line/paragraph separators, format and private-use characters. Replacing "non-printable" would rewrite legitimate text.
**Evidence:** Ran in this session on Python 3.12.16: `{c for c in all code points if unicodedata.category(c) == "Cc"}` equals `{U+0000-U+001F} | {U+007F-U+009F}` (65 characters, `True`). Among U+0000-U+00FF the `not isprintable()` list was those 65 plus `0xa0` and `0xad` [VERIFIED: ran probe script]. So: use the explicit class `[\x00-\x1f\x7f-\x9f]`, which is the Cc set exactly.
**How to avoid:** Explicit class; the test uses `unicodedata.category` as oracle.

### Pitfall 2: ESC directly before a word glues into a search token
**What goes wrong:** `TOKEN_RE = [^\W_]+` makes `31moutage` one token when text is `\x1b[31moutage`, so `mnv search outage` prints "no matches found" and the test passes or fails for the wrong reason.
**How to avoid:** In the test transcript put a space after the escape (`\x1b[31m outage`) and search for that word. Ran: with `\x1b[31moutage` the query `outage` found nothing [VERIFIED: ran in scratch copy].

### Pitfall 3: `splitlines()` hides control characters in the assertion
**What goes wrong:** `str.splitlines()` splits on `\x0b \x0c \x1c-\x1e \x85` and others, so asserting over `out.splitlines()` can silently drop exactly the characters under test.
**How to avoid:** Assert the exact whole `captured.out` string, and for the oracle iterate over `captured.out.replace("\n", "")` (the only legitimate control character in the output is the `\n` that `print` adds).

### Pitfall 4: Which inputs can actually carry controls (so the test uses real inputs)
- `.txt` reader: lines come from `text.splitlines()`; speaker is group 4 of `UTTERANCE_RE = re.compile(r"\[([0-9]{2}):([0-9]{2}):([0-9]{2})\]([^:]*):(.*)")` then `.strip()` [VERIFIED: src/mnv/ingest.py:28, 42-43]. ESC, BEL, DEL, TAB and C1 such as U+009B survive in speaker and text. `\x0b \x0c \x1c-\x1e \x85` split lines, and `strip()` removes edge whitespace, so those cannot sit inside a `.txt` speaker. `\x1f` is whitespace to `strip()` at the edges only.
- `.vtt` reader: speaker is `" ".join(html.unescape(voice.group(1)).split())` with `VOICE_RE = re.compile(r"<v(?:\.[^\s<>]*)?[ \t]([^<>]*)>")` [VERIFIED: src/mnv/ingest.py:76, 114]. A literal ESC in `<v Ann^[[31m>` survives (ran: printed `Ann [31m` after the fix). Whitespace controls collapse. `html.unescape("&#27;")` returns an empty string, and `&#127;` and `&#7;` are also dropped, so entities cannot smuggle ESC in; `&#9;` stays a tab and `&#x9b;` becomes the printable `›` (ran) [VERIFIED: ran `html.unescape`].
- Nothing in ingest or index rejects control characters. The index stores them raw: `json.dumps(..., ensure_ascii=False)` escapes U+0000-U+001F as `\uXXXX` in the JSON but writes DEL and C1 raw, and `json.loads` restores them all [VERIFIED: src/mnv/index.py:85 for the setting; round trip observed in the end-to-end run].
- Meeting id is `Path(file_name).stem` [VERIFIED: src/mnv/index.py:54] and `collect_transcripts` accepts any `.txt`/`.vtt` file name [VERIFIED: src/mnv/index.py:42]. A file named `retro<ESC>[31m.txt` was created, indexed and searched on macOS in this session. POSIX allows every byte but `/` and NUL in a name; Windows does not allow control characters, but the project CI runs on one Linux job (Phase 1 decision).

### Pitfall 5: Other places that print transcript-derived names (do not touch, do record)
`mnv index` error messages print file names (`two transcripts have the meeting id ...`, `cannot read <name>`) to stderr. That is `mnv index`, not `mnv search`; ticket 16 says "nothing else changes". Mention it in the SUMMARY as a possible new ticket; do not fix it here.

### Pitfall 6: Import order and test count
The repo's ruff run flags unsorted imports (`import re` must go between `math` and `textwrap`). `import unicodedata` goes after `import shutil` in the test file. Run `uv run ruff check .` before committing. Do not hard-code the total test count.

### Pitfall 7: Never write into the repo root `index/`
`DEFAULT_INDEX_DIR = Path("index")` is relative to the cwd. The test must `monkeypatch.chdir` into a `tmp_path` folder (the existing `enter_work` helper does this). Phase 8 and Phase 10 gates check `test ! -e index` at the repo root after the suite; keep that.

## Code Examples

### The one new test (prototyped; passes with the fix, fails without it)

Run in a scratch copy of the t6 files under the session scratchpad, not in the repo. With the fix: 35 tests passed in the scratch copy (the new test, `test_cli_search.py` and `test_search.py` included); the 2 failures were console-script tests that need the installed `mnv` entry point and the real `pyproject.toml`, which the scratch copy lacks, so they are unrelated. Without the fix: in `test_cli_search.py` only the new test fails (1 failed, 8 passed), showing the raw `\x1b` in the output. Place at the end of `tests/test_cli_search.py` (uses its existing `enter_work` helper and `main` import):

```python
def test_search_output_has_no_control_characters(tmp_path, monkeypatch, capsys):
    work = enter_work(tmp_path, monkeypatch)
    data = work / "data"
    data.mkdir()
    # The meeting id is the file name, and a control character is legal in a POSIX file name.
    (data / "retro\x1b[31m.txt").write_text(
        "[00:00:04] Ann\x1b[31m\x7f: the \x1b[31m outage\x1b[0m bell\x07 \x9b31m ended\n",
        encoding="utf-8",
    )
    assert main(["index", "data"]) == 0
    capsys.readouterr()

    assert main(["search", "outage"]) == 0
    captured = capsys.readouterr()

    assert captured.out == (
        "1. retro [31m, Ann [31m , 00:00:04\n"
        "   the  [31m outage [0m bell   31m ended\n"
    )
    assert not [ch for ch in captured.out.replace("\n", "") if unicodedata.category(ch) == "Cc"]
    assert captured.err == ""
```

What it proves, one assertion each: (a) exact output pins "replace with one space" and shows normal spaces are kept (`the`, `outage`, `bell`, `ended` stay separated; the two spaces after `the` are `space + replaced ESC`); (b) the Cc oracle finds nothing in meeting id, speaker or snippet; (c) stderr is empty. The input covers ESC (C0), BEL (C0), DEL, and U+009B (C1 CSI) in text; ESC and DEL in speaker; ESC in meeting id. A TAB in the speaker (`Ann\tBo`) is also legal and was verified separately to print `Ann Bo`; add it to the test input only if the planner wants tab coverage, and update the expected string to match (a tab-bearing speaker would read `Ann [31m Bo ` before the DEL).

Note on the `.vtt` path: ESC in a `<v ...>` speaker also survives ingest. The ticket asks for one test; the shared `format_hit` code path makes a `.vtt` test redundant. If the planner wants it anyway, it must be a parameter of this same test, not a second test function.

### Regression guard (existing tests that must not change)

Existing t6 tests that pin the printed layout, all unaffected because normal text has no Cc characters [VERIFIED: read t6 `tests/test_cli_search.py` and `tests/test_search.py`]:
- `test_search_outage_cites_incident_retro_first`: exact `SCENARIO_OUTPUT` for `database connections outage`, first line `1. 2026-11-17-incident-retro, Priya, 00:00:04`.
- `test_search_prints_best_first_with_citations`: each snippet line starts with three spaces and has `len <= 3 + SNIPPET_CHARS`.
- `test_format_hit_prints_citation_then_snippet`: `format_hit(2, Hit("m", "Ann", 181, "hello there", 1.0)) == "2. m, Ann, 00:03:01\n   hello there"`.
- `test_console_script_searches_sample_data` in `tests/test_console_script.py`.
Do not edit them; do not weaken them.

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Ticket 6 research sketched `_printable` using `str.isprintable()` and recommended applying it before `shorten` [CITED: t6 `10-RESEARCH.md` "Optional output hygiene"]. Review finding IN-02 was "skipped" and recorded as a follow-up [CITED: t6 `10-REVIEW-FIX.md`]. | Explicit Cc ranges in `format_hit`, as in this ticket. | This phase | Fixes IN-02 only; IN-01 (index shape validation) stays out of scope. |

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | Replace-with-space is preferred over remove (the ticket allows either). | Remove vs replace | Low. One-token change plus the expected test string. |
| A2 | The t6 branch's `search.py` / `cli.py` / `test_cli_search.py` (read at tip `01a45aa`) are what will be on this branch after integration. | Critical dependency | Medium. If integration brings a different version, the executor must re-read the files; the gate task says so. |
| A3 | The harness may integrate ticket 6 before this phase executes; if it does not, the gate reports BLOCKED. | Critical dependency | Medium. Nothing in this phase can be built without that file. |
| A4 | A control character in a file name is accepted by the CI file system (one Linux job). | Pitfall 4 | Low. Linux ext4/tmpfs and macOS APFS accept them (macOS verified). If `write_text` ever fails with `OSError`, fall back to putting ESC only in text and speaker and drop the file-name part; do not skip the test. |

## Open Questions

1. **Will ticket 6 be integrated before execution?**
   - What we know: t6 is finalised, not in `main`; this branch lacks `search.py`.
   - What's unclear: whether the harness merges it into this branch first.
   - Recommendation: plan Task 1 as the gate; BLOCKED is the correct outcome otherwise.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python | all | yes | 3.12.16 via `uv` (project needs >=3.11) | none needed |
| uv | `uv run pytest`, `uv run ruff check .` | yes | resolved this session (`uv run` worked, created `.venv`, which is git-ignored) | none |
| pytest, ruff | tests, lint | yes | dev group, installed by `uv run` | none |
| `src/mnv/search.py` (ticket 6 code) | everything in this phase | **no, not on this branch** | on `harness/20261205-234912-2136b5/t6` only | none: the gate reports BLOCKED |

**Missing dependencies with no fallback:** `src/mnv/search.py` and the `search` subcommand until ticket 6 is integrated.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest >=8 |
| Config file | `pyproject.toml` (`[tool.pytest.ini_options] testpaths = ["tests"]`) |
| Quick run command | `uv run pytest tests/test_cli_search.py tests/test_search.py -q` |
| Full suite command | `uv run pytest && uv run ruff check . && test ! -e index` |

### Phase Requirements to Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| SRCH-001 (ticket 16) | A transcript with ESC `[31m` (also BEL, DEL, C1 U+009B) in text, speaker and file name produces `mnv search` output with no Cc character in snippet, speaker or meeting id; spaces preserved; exact output pinned | integration (in-process `main`) | `uv run pytest tests/test_cli_search.py -k control_characters -q` | Wave 0: test is new; `tests/test_cli_search.py` comes with ticket 6 (gate) |
| SRCH-001 (unchanged behaviour) | Scenario: `database connections outage` cites `2026-11-17-incident-retro` first; layout; no-match message; error paths | regression | `uv run pytest tests/test_cli_search.py tests/test_search.py tests/test_console_script.py -q` | exists after ticket 6 is integrated |
| IDX-001 (stored data unchanged) | Index tests still pass (`index.json` bytes untouched) | regression | `uv run pytest tests/test_cli_index.py tests/test_index.py -q` | yes |
| Hygiene | repo root has no `index/` after the suite; lint clean | gate | `test ! -e index && uv run ruff check .` | n/a |

Negative proof for the executor (do it once, record in SUMMARY): with the new test in place and the `format_hit` change temporarily absent, the new test fails showing the raw `\x1b` in the output; with the change it passes. Order of tasks to get this naturally: test first (red), then the helper (green).

### Sampling Rate
- **Per task commit:** `uv run pytest tests/test_cli_search.py tests/test_search.py -q && uv run ruff check .`
- **Per wave merge:** `uv run pytest && uv run ruff check .`
- **Phase gate:** full suite green, `test ! -e index`, `git diff --stat -- pyproject.toml uv.lock openspec/ src/mnv/index.py src/mnv/ingest.py src/mnv/chunking.py src/mnv/cli.py` prints nothing.

### Wave 0 Gaps
- [ ] Gate: ticket 6 code present (`src/mnv/search.py` with `format_hit`, `tests/test_cli_search.py`); otherwise BLOCKED.
- [ ] No new test infrastructure; the single new test lives in the existing `tests/test_cli_search.py`.

## Security Domain

`security_enforcement` is enabled in `.planning/config.json` (`security_asvs_level: 1`, `security_block_on: high`).

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | Local CLI, no accounts |
| V3 Session Management | no | No sessions |
| V4 Access Control | no | Reads one local file the user owns |
| V5 Validation, Sanitization and Encoding (output encoding for the terminal context) | **yes** | Replace Cc characters in every transcript-derived printed field (`strip_control_chars` in `format_hit`) |
| V6 Cryptography | no | None used |

### Known Threat Patterns

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Terminal escape injection: transcript text, speaker or file name carries ESC/CSI/OSC sequences (C0 `\x1b`, BEL terminator, C1 `\x9b` CSI / `\x9d` OSC) that a terminal executes: retitle the window, rewrite or hide earlier output, forge a citation line with a newline, in some terminals trigger clipboard writes | Tampering / Spoofing | Remove the control characters from printed fields. Without ESC, BEL and the C1 introducers, the leftover `[31m` or `]0;...` is inert text. Newlines and CR in speaker or id can no longer forge extra citation lines. |
| Hidden or misleading text via other Unicode (bidi overrides, zero-width) | Spoofing | Out of scope for this ticket (C0/C1 only); deferred. |
| `mnv index` error output echoing file names with controls | Tampering | Out of scope; possible new ticket (Pitfall 5). |

Data stays raw on disk by design; the fix is output encoding at the sink, which is the standard control for this threat.

## Sources

### Primary (HIGH confidence, read or run this session)
- `openspec/changes/add-search-core/specs/search/spec.md` (SRCH-001 text, scenario)
- `.planning/REQUIREMENTS.md`, `.planning/STATE.md`, `.planning/ROADMAP.md` (Phase 11 entry), `.planning/config.json`, `CLAUDE.md`
- `src/mnv/ingest.py`, `src/mnv/index.py`, `src/mnv/chunking.py`, `src/mnv/cli.py` on this branch
- t6 branch, read-only via `git show`: `src/mnv/search.py`, `src/mnv/cli.py`, `tests/test_cli_search.py`, `tests/test_search.py`, `tests/test_console_script.py`, `.planning/phases/10-.../10-REVIEW.md`, `10-REVIEW-DISPOSITION.md`, `10-REVIEW-FIX.md`, `10-RESEARCH.md`, `10-VALIDATION.md`
- Gate precedents: `.planning/phases/03-chunking-ticket-4-ing-003/03-01-PLAN.md` (A7), `.planning/phases/08-.../08-01-PLAN.md` (D-01)
- Scratch probes and a scratch copy of the t6 code plus the proposed change and test, run with Python 3.12.16 (Cc equals C0+DEL+C1; `isprintable` differs; `textwrap.shorten` whitespace behaviour; `html.unescape` of control entities; end-to-end output; new test red then green)

### Secondary / Tertiary
- None. No web sources were needed; the claims are about the standard library and in-repo code and were checked by running them.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH, standard library only.
- Architecture (sanitise in `format_hit`): HIGH, the only print path was read in full.
- Test design: HIGH, executed in a scratch copy (red without fix, green with fix).
- Dependency/gate: HIGH on the facts; the outcome depends on harness integration order (A3).
- Pitfalls: HIGH, each was reproduced.

**Research date:** 2026-12-06
**Valid until:** stable until ticket 6 changes before merge (re-read `src/mnv/search.py` at execution time).
