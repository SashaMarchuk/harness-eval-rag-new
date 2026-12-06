# Phase 20: mnv search: --limit N option (ticket 38, SRCH-002) - Research

**Researched:** 2026-12-06
**Domain:** Python stdlib `argparse` option validation in an existing CLI; pytest CLI tests
**Confidence:** HIGH

## Summary

This is a small, stdlib-only change. `src/mnv/search.py` already has `search(index, query, limit=MAX_RESULTS)`. The CLI just never passes `limit`. The work is: add one `--limit` option to the `search` subparser in `src/mnv/cli.py`, validate it at parse time, and pass `args.limit` to `search()`. No new packages. No change to `search.py`, `api.py`, the web page or `openspec/`.

The validation rule matters more than the wiring. Plain `type=int` accepts `"+5"`, `" 5 "`, `"1_0"` (10) and the Arabic digit `"٥"` (5). The API's `k` rejects all of these (Phase 13 decision 13-02: only 1 to 9 ASCII digits, valued 1 to 20; leading signs give 400; `05` is 5). The proposal says `N` uses "the same range as the API's `k`". So use a custom `type=` function with the same ASCII-digit rule. It raises `argparse.ArgumentTypeError`, which gives argparse's standard usage error on stderr and exit code 2. This runs inside `parse_args()`, before the index is loaded or searched.

The sample data cannot prove the default cap of 5. `data/` indexes to only 4 chunks, so `mnv search "the"` prints 4 results. The "limit 1" scenario works on the sample data (4 > 1). The "at most 5 by default" and "values 1 through 20" tests need a synthetic index of 25 chunks. Build it with `build_index` + `save_index`, the pattern `tests/test_api.py` already uses in its `many_client` fixture.

**Primary recommendation:** Add `search_parser.add_argument("--limit", type=_parse_limit, default=MAX_RESULTS, metavar="N", ...)`. `_parse_limit` accepts only `[0-9]{1,9}` with a value from 1 to `MAX_K` (20). Pass `args.limit` to `search()`. Write the tests first, in `tests/test_cli_search.py`, using the sample data for the limit-1 scenario and a synthetic 25-chunk index for the cap and range tests.

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| SRCH-002 | Result limit for mnv search. Full text: `openspec/changes/add-search-limit/specs/search/spec.md` (read it; not restated here) | `search()` already takes `limit` (search.py:53). argparse custom `type=` gives a usage error and exit 2 before the search runs (probe output below). The sample data gives 4 hits for "the", so the limit-1 test works there. A synthetic 25-chunk index covers the default cap and the 1 to 20 range. |
</phase_requirements>

*No CONTEXT.md exists (no discuss-phase run), so there is no `<user_constraints>` block. The constraints that apply come from CLAUDE.md, the ticket scope and the orchestrator's assumptions, listed below.*

## Project Constraints (from CLAUDE.md)

- Keep it small and deterministic: no API keys, no network calls, no embeddings. [VERIFIED: CLAUDE.md]
- Every change comes with tests. Never skip or weaken a test. [VERIFIED: CLAUDE.md]
- Do only what the ticket asks. Put extra ideas in a new ticket. [VERIFIED: CLAUDE.md]
- PRs and code comments in English. [VERIFIED: CLAUDE.md]
- PRC-001 screenshot rule: does **not** apply. `src/mnv/cli.py` and `tests/` are not UI paths. `UI_PATH_GLOBS` in `.github/scripts/check_pr_media.py:15-23` is `"src/mnv/templates/**"`, `"src/mnv/static/**"`, `"src/mnv/web.py"`, `"src/mnv/web/**"`, `"**/*.html"`, `"**/*.css"`, `"**/*.js"`. `tests/test_pr_media_check.py:98-105` confirms that a PR changing `src/mnv/cli.py` passes without media. [VERIFIED: .github/scripts/check_pr_media.py:15-23]
- Requirement text lives only in `openspec/`. GSD never edits `openspec/`. Do not restate SRCH-002 in plans; link to the spec. [VERIFIED: CLAUDE.md]
- Commands: `uv sync`, `uv run pytest`, `uv run ruff check .` [VERIFIED: CLAUDE.md]

**Ticket scope (from orchestrator):** change `src/mnv/cli.py` (search subcommand) and `tests/test_cli_search.py` only. Touch `src/mnv/search.py` only if needed (it is not needed). Out of scope: SRCH-001 output, the API `k`, the search page, and an env var or setting for the default. Orchestrator assumption: "usage error" means argparse's standard usage error, any non-zero exit is fine, and validation happens before the search runs.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Parse and validate `--limit N` | CLI (`src/mnv/cli.py`, argparse) | — | Usage errors belong to the argument parser. Validation must run before the index is loaded. |
| Cap the number of hits | Search core (`src/mnv/search.py`, `search(..., limit)`) | — | Already done by `[:limit]` at search.py:79. No change. |
| Print results / no-match message | CLI (`_run_search`) | — | Unchanged (SRCH-001). It loops over whatever `search()` returns. |
| API `k` range (1 to 20) | API (`src/mnv/api.py`) | — | Not changed. Only its constant `MAX_K` is reused for the range. |

## Verified Code Facts

All read this session with `Read` or `cat -n`.

- `src/mnv/search.py:16` `MAX_RESULTS = 5` [VERIFIED: src/mnv/search.py:16]
- `src/mnv/search.py:53-54`:
  ```python
  def search(index: dict, query: str, limit: int = MAX_RESULTS) -> list[Hit]:
      """Return the best matching chunks, best first, at most ``limit`` (default MAX_RESULTS)."""
  ```
  The cap is `)[:limit]` at line 79. [VERIFIED: src/mnv/search.py:53-79]
- `src/mnv/cli.py:18` `from mnv.search import NO_MATCH_MESSAGE, SearchError, format_hit, load_index, search` [VERIFIED: src/mnv/cli.py:18]
- `src/mnv/cli.py:16` `from mnv.api import create_app`. So `cli.py` already imports `mnv.api`, and importing `MAX_K` from it adds no new module dependency. [VERIFIED: src/mnv/cli.py:16]
- `src/mnv/cli.py:28-29`:
  ```python
      search_parser = subparsers.add_parser("search", help="search the saved index")
      search_parser.add_argument("query", help="words to search for")
  ```
  [VERIFIED: src/mnv/cli.py:28-29]
- `src/mnv/cli.py:63-65`:
  ```python
  def _run_search(args) -> int:
      try:
          hits = search(load_index(DEFAULT_INDEX_DIR), args.query)
  ```
  [VERIFIED: src/mnv/cli.py:63-65]
- How `serve` reports option errors today (`src/mnv/cli.py:41-45`): it validates after parsing and calls `serve_parser.error(...)`:
  ```python
      if args.command == "serve":
          if not args.host:
              serve_parser.error("--host must not be empty")
          if not 0 <= args.port <= 65535:
              serve_parser.error("--port must be between 0 and 65535")
  ```
  Its test (`tests/test_cli_serve.py:45-50`) asserts `with pytest.raises(SystemExit) as exc:` ... `assert exc.value.code == 2` and `assert expected in capsys.readouterr().err`. [VERIFIED: src/mnv/cli.py:41-45, tests/test_cli_serve.py:45-50]
- API constants (`src/mnv/api.py:20-25`):
  ```python
  DEFAULT_K = 5
  MAX_K = 20
  BAD_QUERY = "q is required and must not be empty"
  BAD_K = f"k must be a whole number from 1 to {MAX_K}"
  # Only ASCII digits (\d also matches non-ASCII digits), at most 9, so int() never gets a huge string.
  _K_RE = re.compile(r"[0-9]{1,9}")
  ```
  `parse_k` (api.py:32-38) raises `HTTPException(status_code=400, ...)`, so the CLI cannot call it directly. [VERIFIED: src/mnv/api.py:20-38]
- `src/mnv/index.py:21-22` `INDEX_FILE = "index.json"` and `DEFAULT_INDEX_DIR = Path("index")`. This path is relative to the current directory, so tests must `monkeypatch.chdir(tmp_path)` and save the index to `tmp_path / "index"`. [VERIFIED: src/mnv/index.py:21-22]
- `src/mnv/index.py:46` `def build_index(meetings, titles=None, utterances=None) -> dict` and `src/mnv/index.py:109` `def save_index(index: dict, directory: Path) -> Path`. `src/mnv/chunking.py:27-31` `class Chunk:` with fields `meeting_id: str`, `speakers: list[str]`, `start_seconds: int | float`, `text: str`. [VERIFIED: src/mnv/index.py:46-50,109; src/mnv/chunking.py:26-31]
- Synthetic-index pattern to copy (`tests/test_api.py:279-282`):
  ```python
  def many_client(tmp_path):
      chunks = [Chunk("m", ["Ann"], 10 * i, f"alpha {i}") for i in range(25)]
      save_index(build_index([("m.txt", chunks)], {"m.txt": "Many"}), tmp_path / "index")
  ```
  [VERIFIED: tests/test_api.py:279-282]
- Existing `"the"` test (`tests/test_cli_search.py:94-104`) asserts `len(lines) == 8` (4 results). The first header is `"1. 2026-11-17-incident-retro, Priya, 00:00:04"`. This test must stay unchanged. [VERIFIED: tests/test_cli_search.py:94-104]
- Sample data facts (probe run this session): `mnv index data` prints `meetings: 3`, `chunks: 4`, `saved: index/index.json`. `mnv search "the"` gives **4** hits. `tests/test_console_script.py:34` also pins `"meetings: 3\nchunks: 4\nsaved: index/index.json\n"`. [VERIFIED: probe + tests/test_console_script.py:34]

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| `argparse` (stdlib) | Python 3.12.16 in the venv; project `requires-python = ">=3.11"` | `--limit` option, type conversion, usage error and exit 2 | Already used by `mnv`. No new dependency. [VERIFIED: pyproject.toml:5, `uv run python --version`] |
| `re` (stdlib) | same | ASCII-digit check, same pattern as the API `k` | Mirrors `_K_RE` in api.py:25 [VERIFIED: src/mnv/api.py:25] |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| pytest | `>=8` (dev group) | tests | `uv run pytest` [VERIFIED: pyproject.toml:15-19] |
| ruff | 0.17.6 installed, `>=0.6` declared, `line-length = 100` | lint | `uv run ruff check .` [VERIFIED: `uv run ruff --version`, pyproject.toml:31-32] |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Custom `type=_parse_limit` (recommended) | `type=int` + post-parse `search_parser.error(...)` (the `serve --port` style) | Also exits 2 before the search, and meets the four scenarios. But `int()` accepts `"+5"`, `" 5 "`, `"1_0"` → 10 and `"٥"` → 5 (probe below). That is inconsistent with the API `k` rule the proposal points to. Choose this only if consistency with `serve` matters more than with `k`. |
| Import `MAX_K` from `mnv.api` | Local constant `LIMIT_MAX = 20` in cli.py | Importing keeps "same range as the API's `k`" true by construction, and cli.py already imports `mnv.api`. A local constant duplicates the number. Recommended: import. |
| Local `_LIMIT_RE` in cli.py | Import private `_K_RE` from `mnv.api` | Importing a private name across modules is a code smell. Ruff's default rules would not flag it. Recommended: a local regex with a short comment that it mirrors the API `k` rule. |

**Installation:** none. No new packages.

## Package Legitimacy Audit

No external packages are installed or added in this phase. `pyproject.toml` and `uv.lock` stay unchanged. `tests/test_console_script.py:23` pins `dependencies == ["fastapi>=0.165.2", "uvicorn>=0.55.0"]`, so adding one would break a test anyway.

**Packages removed due to [SLOP] verdict:** none
**Packages flagged as suspicious [SUS]:** none

## Architecture Patterns

### System Architecture Diagram

```
argv ──► argparse (mnv) ──► subparser "search"
                               │
                               ├─ query (positional)
                               └─ --limit N ──► _parse_limit(raw)
                                                  │
                         invalid ◄────────────────┤ (not [0-9]{1,9}, or not 1..20)
                            │                     │ valid → int
                            ▼                     ▼
          stderr: "usage: mnv search ...      args.limit (default MAX_RESULTS = 5)
                   mnv search: error:              │
                   argument --limit: ..."          ▼
          SystemExit(2), stdout empty,     _run_search(args)
          index never read                       │
                                                 ▼
                                   load_index(./index) ──► SearchError → "mnv: error: ..." exit 1
                                                 │
                                                 ▼
                                   search(index, query, args.limit) ──► hits[:limit]
                                                 │
                                                 ▼
                                   format_hit(rank, hit) per hit / "no matches found" → exit 0
```

### Files touched
```
src/mnv/cli.py               # add --limit to the search subparser, _parse_limit, pass args.limit
tests/test_cli_search.py     # new SRCH-002 tests; existing tests unchanged
```

### Pattern 1: Validate in the argparse `type=` callable
**What:** A function that takes the raw string and returns an int, or raises `argparse.ArgumentTypeError`.
**When to use:** Whenever a bad value must give the standard usage error before any work runs.
**Doc facts:** "If the function raises ArgumentTypeError, TypeError, or ValueError, the exception is caught and a nicely formatted error message is displayed." Also: "the type converter is only applied if the default is a string", so `default=MAX_RESULTS` (an int) is used as it is. Invalid arguments make argparse "print a message to sys.stderr and exit with a status code of 2". [CITED: docs.python.org/3/library/argparse.html]

**Example (prototype run in the scratchpad this session against the real `mnv` package; output below):**
```python
# src/mnv/cli.py
import argparse
import re
import sys
from pathlib import Path

import uvicorn

from mnv.api import MAX_K, create_app
from mnv.index import DEFAULT_INDEX_DIR, INDEX_FILE, IndexBuildError, index_folder
from mnv.search import (
    MAX_RESULTS,
    NO_MATCH_MESSAGE,
    SearchError,
    format_hit,
    load_index,
    search,
)

# Same rule as the API's k: 1 to 9 ASCII digits (\d also matches non-ASCII digits).
_LIMIT_RE = re.compile(r"[0-9]{1,9}")


def _parse_limit(raw: str) -> int:
    """--limit N (SRCH-002): a whole number from 1 to MAX_K, else a usage error."""
    if _LIMIT_RE.fullmatch(raw) is None or not 1 <= int(raw) <= MAX_K:
        raise argparse.ArgumentTypeError(f"must be a whole number from 1 to {MAX_K}")
    return int(raw)

# in main():
    search_parser.add_argument("query", help="words to search for")
    search_parser.add_argument(
        "--limit",
        type=_parse_limit,
        default=MAX_RESULTS,
        metavar="N",
        help=f"most results to print, 1 to {MAX_K} (default: {MAX_RESULTS})",
    )

# in _run_search():
        hits = search(load_index(DEFAULT_INDEX_DIR), args.query, args.limit)
```

Also update the `cli.py` module docstring so it names SRCH-002 and its spec path. That path is `openspec/changes/add-search-limit/specs/search/spec.md` until the change is archived.

### Anti-Patterns to Avoid
- **Validating inside `_run_search` after `load_index`:** a bad limit with a missing index would then give `mnv: error: no index ...` (exit 1) instead of a usage error. Validation must happen at parse time.
- **`type=int` alone:** it accepts 0, 21, -1 and `"1_0"`. `search()` with `limit=0` returns `[]`, so `_run_search` would print `no matches found` and exit 0. That is a silent wrong answer, not a usage error.
- **Changing `search()` or `MAX_RESULTS`:** not needed. `tests/test_search.py:120` pins `assert MAX_RESULTS == 5`. [VERIFIED: tests/test_search.py:114-121]
- **Importing `MAX_K` / `MAX_RESULTS` into the tests to build expectations:** tests should hardcode the spec values `5`, `20` and `21`, so a constant change cannot silently pass.
- **Help text with a bare `%`:** argparse %-formats help strings. The f-string above has no `%`, so it is safe.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Usage error + exit code | Manual `print(..., file=sys.stderr)` + `return 2` | `argparse.ArgumentTypeError` from `type=` (or `parser.error`) | Gives the standard `usage: mnv search ...` line, exit 2, and runs before the search. |
| Result capping | Slicing hits in the CLI | `search(index, query, limit)` | Already implemented and tested (`tests/test_search.py:215-236`). |

## Probe Evidence (argparse behaviour, Python 3.12.16)

Scratch script `/private/tmp/claude-501/s/857477308053/scratchpad/probe_argparse.py`, same parser shape as `mnv`. Output pasted verbatim (subset):

```
int ['the', '--limit', '0'] -> 0 'the'
int ['the', '--limit', '21'] -> 21 'the'
int ['the', '--limit', 'abc'] -> exit 2 | mnv search: error: argument --limit: invalid int value: 'abc'
int ['the', '--limit', '2.5'] -> exit 2 | mnv search: error: argument --limit: invalid int value: '2.5'
int ['the', '--limit', '-1'] -> -1 'the'
int ['the', '--limit=-1'] -> -1 'the'
int ['the', '--limit', ' 5 '] -> 5 'the'
int ['the', '--limit', '1_0'] -> 10 'the'
int ['the', '--limit', '+5'] -> 5 'the'
int ['the', '--limit', '٥'] -> 5 'the'
int ['the', '--limit', '05'] -> 5 'the'
int ['the', '--limit', ''] -> exit 2 | mnv search: error: argument --limit: invalid int value: ''
int ['--limit', '3', 'the'] -> 3 'the'
int ['the', '--limit', '3', '--limit', '7'] -> 7 'the'
int ['the', '--lim', '3'] -> 3 'the'
int ['the', '--limit'] -> exit 2 | mnv search: error: argument --limit: expected one argument
custom ['the', '--limit', '0'] -> exit 2 | mnv search: error: argument --limit: must be a whole number from 1 to 20
custom ['the', '--limit', '21'] -> exit 2 | mnv search: error: argument --limit: must be a whole number from 1 to 20
custom ['the', '--limit', 'abc'] -> exit 2 | mnv search: error: argument --limit: must be a whole number from 1 to 20
custom ['the', '--limit', '2.5'] -> exit 2 | mnv search: error: argument --limit: must be a whole number from 1 to 20
custom ['the', '--limit', '-1'] -> exit 2 | mnv search: error: argument --limit: must be a whole number from 1 to 20
custom ['the', '--limit', ' 5 '] -> exit 2 | ...must be a whole number from 1 to 20
custom ['the', '--limit', '1_0'] -> exit 2 | ...must be a whole number from 1 to 20
custom ['the', '--limit', '+5'] -> exit 2 | ...must be a whole number from 1 to 20
custom ['the', '--limit', '٥'] -> exit 2 | ...must be a whole number from 1 to 20
custom ['the', '--limit', '05'] -> 5 'the'
```

Findings [VERIFIED: probe output above]:
- `-1` is taken as the option's value, not as an unknown option, because the parser defines no option that looks like a negative number (this matches the docs). So `--limit -1` reaches the type function and is rejected there.
- The option may come before or after the query. The last one wins if it is given twice. `--lim` works as an abbreviation (argparse `allow_abbrev` default; `serve` behaves the same). None of this needs a test.

End-to-end prototype (`/private/tmp/claude-501/s/857477308053/scratchpad/proto/`: a copy of `cli.py` with the change above, run against the real package):
```
the default: 0 4 hits
limit1: 0 True ''                       # exit 0, same 2 lines as the first default result, empty stderr
limit20: 0 4
0 (('exit', 2), '', 'usage: mnv search [-h] [--limit N] query\nmnv search: error: argument --limit: must be a whole number from 1 to 20\n')
2.5 (('exit', 2), '', 'usage: mnv search [-h] [--limit N] query\nmnv search: error: argument --limit: must be a whole number from 1 to 20\n')
['search', 'alpha'] 0 5                 # synthetic 25-chunk index
['search', 'alpha', '--limit', '7'] 0 7
['search', 'alpha', '--limit', '20'] 0 20
noindex bad: (('exit', 2), '', 'usage: mnv search [-h] [--limit N] query\nmnv search: error: argument --limit: ...')
noindex good: (1, '', 'mnv: error: no index at index/index.json; build it first with: mnv index <folder>\n')
```
The `noindex` rows show that validation runs before the index is read.

## Common Pitfalls

### Pitfall 1: The sample data cannot prove the default cap
**What goes wrong:** A test like "`mnv search "the"` prints at most 5" passes even with no cap, because the sample data has only 4 chunks.
**How to avoid:** Use a synthetic index with 25 matching chunks (copy the `many_client` pattern). Assert exactly 5 results without `--limit`, and exactly N results with `--limit N`.
**Warning signs:** A default-cap test that uses `copy_data()`.

### Pitfall 2: Out-of-range values silently succeed
**What goes wrong:** With `type=int`, `--limit 0` makes `search()` return `[]`. The CLI then prints `no matches found` and exits 0.
**How to avoid:** Reject 0 and 21 in the type function. Test that stdout is empty and the exit code is 2.

### Pitfall 3: "No results printed" is trivially true without an index
**What goes wrong:** A bad-limit test with no index has empty stdout whatever happens.
**How to avoid:** In the bad-value tests, index the sample data first, then check `captured.out == ""`. A separate no-index test can show that the usage error (exit 2) wins over the missing-index error (exit 1).

### Pitfall 4: Changing existing tests
**What goes wrong:** Editing `test_search_prints_best_first_with_citations` or the module docstring's test list to fit the new code.
**How to avoid:** Only add tests. Updating the module docstring to also name SRCH-002 is fine. The planner should require `git diff tests/test_cli_search.py` to show additions only, apart from the docstring.

### Pitfall 5: Comparing the limit-1 output to a hardcoded string only
**What goes wrong:** The spec says the one result "is the first result that `mnv search "the"` prints". A hardcoded expected string tests a copy, not that relation.
**How to avoid:** Run `main(["search", "the"])`, take its first two lines (header + snippet), then run `main(["search", "the", "--limit", "1"])`. Assert the output equals exactly those two lines plus a newline. Optionally also check the known header `"1. 2026-11-17-incident-retro, Priya, 00:00:04"`.

## Code Examples

Test sketch for `tests/test_cli_search.py`. It reuses the existing helpers `copy_data` and `enter_work`. All imported names were verified above.

```python
from mnv.chunking import Chunk
from mnv.index import build_index, save_index


def save_many(root: Path, count: int = 25) -> None:
    chunks = [Chunk("m", ["Ann"], 10 * i, f"alpha {i}") for i in range(count)]
    save_index(build_index([("m.txt", chunks)]), root / "index")


def headers(out: str) -> list[str]:
    return [line for line in out.splitlines() if not line.startswith("   ")]


# SRCH-002 scenario "Only the best match"
def test_search_limit_one_prints_only_the_first_result(tmp_path, monkeypatch, capsys):
    copy_data(tmp_path)
    monkeypatch.chdir(tmp_path)
    assert main(["index", "data"]) == 0
    capsys.readouterr()

    assert main(["search", "the"]) == 0
    first = capsys.readouterr().out.splitlines()[:2]

    assert main(["search", "the", "--limit", "1"]) == 0
    captured = capsys.readouterr()
    assert captured.out == "\n".join(first) + "\n"
    assert first[0] == "1. 2026-11-17-incident-retro, Priya, 00:00:04"
    assert captured.err == ""


# SRCH-002 scenario "No limit given"
def test_search_without_limit_prints_at_most_5(tmp_path, monkeypatch, capsys):
    save_many(tmp_path)
    monkeypatch.chdir(tmp_path)
    assert main(["search", "alpha"]) == 0
    assert len(headers(capsys.readouterr().out)) == 5


# Values 1 through 20 accepted
@pytest.mark.parametrize("n", range(1, 21))
def test_search_limit_prints_at_most_n(tmp_path, monkeypatch, capsys, n):
    save_many(tmp_path)
    monkeypatch.chdir(tmp_path)
    assert main(["search", "alpha", "--limit", str(n)]) == 0
    got = headers(capsys.readouterr().out)
    assert [h.split(".")[0] for h in got] == [str(r) for r in range(1, n + 1)]


# SRCH-002 scenarios "out of range" and "not a whole number"
@pytest.mark.parametrize("value", ["0", "21", "abc", "2.5", "-1", ""])
def test_search_bad_limit_is_a_usage_error(tmp_path, monkeypatch, capsys, value):
    copy_data(tmp_path)
    monkeypatch.chdir(tmp_path)
    assert main(["index", "data"]) == 0
    capsys.readouterr()

    with pytest.raises(SystemExit) as exc:
        main(["search", "the", "--limit", value])
    assert exc.value.code == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "usage: mnv search" in captured.err
    assert "--limit" in captured.err


def test_search_bad_limit_is_checked_before_the_index(tmp_path, monkeypatch, capsys):
    enter_work(tmp_path, monkeypatch)  # no index here
    with pytest.raises(SystemExit) as exc:
        main(["search", "outage", "--limit", "0"])
    assert exc.value.code == 2
    captured = capsys.readouterr()
    assert "usage: mnv search" in captured.err
    assert "mnv: error: no index" not in captured.err
    assert captured.out == ""
```

**Checked this session:** this sketch was appended to a copy of the current `tests/test_cli_search.py` and run against the scratch prototype of `cli.py`. Result: `38 passed in 0.36s` (11 existing + 27 new). The new imports (`Chunk`, `build_index`, `save_index`) must go in the module's top import block. Mid-file imports would fail ruff E402.

Optional (the planner decides): add `"+5"`, `" 5"`, `"1_0"` and `"٥"` to the bad-value list. This pins the API-consistent rule. It only makes sense with the recommended custom type function. With the `type=int` alternative these values pass, so leave them out in that case.

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| CLI always prints at most `MAX_RESULTS` | CLI passes `--limit N` (default `MAX_RESULTS`) | This phase | `search()` already supports it. Only the CLI changes. |

**Python 3.14 note:** argparse widened negative-number matching (scientific notation, underscores, complex) [CITED: docs.python.org/3/library/argparse.html]. This does not affect `--limit`. The parser has no option that looks like a negative number, so any such value still reaches `_parse_limit` and is rejected.

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | "Whole number" in SRCH-002 should follow the API `k` rule (ASCII digits only; reject `+5`, `" 5"`, `1_0`, `٥`; accept `05`). [ASSUMED: inferred from the proposal's "same range as the API's `k`" and Phase 13 decision 13-02] | Primary recommendation | Low. Both rules meet all four spec scenarios. Only the optional extra tests depend on it. |
| A2 | Exit code 2 (argparse standard) is acceptable. The spec says only "not 0". [orchestrator assumption] | Code Examples | Low. Tests could assert `!= 0` instead, but `== 2` matches `test_cli_serve.py`. |
| A3 | The usage-error message text (`must be a whole number from 1 to 20`) is free to choose. The spec fixes no wording. [ASSUMED] | Pattern 1 | Low. Tests should check `usage: mnv search` and `--limit`, not the exact message. |

## Open Questions (RESOLVED)

1. **Reuse `MAX_K` from `mnv.api`, or a local constant?**
   - What we know: `cli.py` already imports `mnv.api`. The proposal ties the range to `k`.
   - Recommendation: import `MAX_K`. Do not refactor `api.parse_k` into a shared helper; that is outside the ticket scope (note it as a possible follow-up ticket only).
   - RESOLVED: import `MAX_K` from `mnv.api` (20-01 Task 1: `from mnv.api import MAX_K, create_app`). No shared parser refactor; it is recorded as a follow-up idea in the SUMMARY (20-01 Task 3).
2. **Spec path in docstrings after archive.**
   - What we know: SRCH-002 lives at `openspec/changes/add-search-limit/specs/search/spec.md` until `openspec archive add-search-limit --yes` runs after the merge. A previous commit (`bebb9dd`) repointed links after an archive.
   - Recommendation: cite the change path now. Repointing after the archive is a later chore, not this phase.
   - RESOLVED: cite the OpenSpec change path `openspec/changes/add-search-limit/specs/search/spec.md` in the cli.py and test docstrings (20-01 Task 1). Repointing after the archive is a follow-up idea in the SUMMARY (20-01 Task 3).

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| uv | install / run | ✓ | (used successfully) | — |
| Python | runtime | ✓ | 3.12.16 (venv; `requires-python >=3.11`) | — |
| pytest | tests | ✓ | via dev group | — |
| ruff | lint | ✓ | 0.17.6 | — |

Baseline this session: `uv run pytest -q` gives `407 passed in 3.66s`. `uv run ruff check .` gives `All checks passed!`. Note: the first `uv run` created `.venv/` in the worktree. It is gitignored (`.gitignore` lists `.venv/`).

**Missing dependencies:** none.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest (`>=8`, dev dependency group) |
| Config file | `pyproject.toml` `[tool.pytest.ini_options] testpaths = ["tests"]` |
| Quick run command | `uv run pytest tests/test_cli_search.py -q` |
| Full suite command | `uv run pytest && uv run ruff check .` |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| SRCH-002 | `--limit 1` on the sample data prints exactly one result, equal to the first result of `mnv search "the"` | integration (in-process `main`) | `uv run pytest tests/test_cli_search.py -k limit_one -q` | ✅ file exists; test is new |
| SRCH-002 | No `--limit` prints at most 5 (exactly 5 on a 25-chunk index) | integration | `uv run pytest tests/test_cli_search.py -k without_limit -q` | ✅ / new test |
| SRCH-002 | Values 1 to 20 accepted, each prints exactly N results ranked 1..N | integration, parametrized | `uv run pytest tests/test_cli_search.py -k limit_prints_at_most_n -q` | ✅ / new test |
| SRCH-002 | `0`, `21`, `abc`, `2.5` (and `-1`, empty) give a usage error on stderr, empty stdout, exit 2 | integration, parametrized | `uv run pytest tests/test_cli_search.py -k bad_limit -q` | ✅ / new test |
| SRCH-002 | Validation happens before the index is read (usage error wins over missing index) | integration | `uv run pytest tests/test_cli_search.py -k before_the_index -q` | ✅ / new test |
| SRCH-001 (regression) | Existing search output unchanged | existing tests | `uv run pytest tests/test_cli_search.py tests/test_console_script.py tests/test_search.py -q` | ✅ unchanged |

### Sampling Rate
- **Per task commit:** `uv run pytest tests/test_cli_search.py -q`
- **Per wave merge:** `uv run pytest && uv run ruff check .`
- **Phase gate:** full suite green (407 existing + new tests), ruff clean, and `git diff --stat` shows only `src/mnv/cli.py` and `tests/test_cli_search.py` among the product and test files.

### Wave 0 Gaps
None. The existing test infrastructure covers all phase requirements. The new tests go in the existing `tests/test_cli_search.py`. Suggested order: write the new tests first (RED: they fail with argparse's `unrecognized arguments: --limit`, exit 2), then implement (GREEN).

## Security Domain

### Applicable ASVS Categories (Level 1)

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | local CLI |
| V3 Session Management | no | — |
| V4 Access Control | no | — |
| V5 Input Validation | yes | Allow-list `[0-9]{1,9}` + range 1..20 in an argparse `type=` callable; reject everything else before any work |
| V6 Cryptography | no | — |

### Known Threat Patterns

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Huge digit string passed to `int()` (CPU / `ValueError` on the 4300-digit limit) | DoS | The `{1,9}` length bound runs before `int()`, the same as the API `k` |
| Non-ASCII digits / signs / underscores slipping past `int()` | Tampering (input confusion) | ASCII-only allow-list regex |
| Error output echoing user input | Information disclosure | Not relevant here. argparse's custom-message path does not echo the value, and output goes to the user's own terminal |

No high-severity findings. `security_block_on: high` is not triggered.

## Sources

### Primary (HIGH confidence)
- Codebase files read this session: `src/mnv/cli.py`, `src/mnv/search.py`, `src/mnv/api.py:1-40,190-215`, `src/mnv/index.py:15-75,105-120`, `src/mnv/chunking.py:24-35`, `tests/test_cli_search.py`, `tests/test_cli_serve.py`, `tests/test_console_script.py:1-60`, `tests/test_search.py:100-125,205-236`, `tests/test_api.py:279-305`, `.github/scripts/check_pr_media.py:15-23`, `pyproject.toml`
- `openspec/changes/add-search-limit/proposal.md`, `openspec/changes/add-search-limit/specs/search/spec.md` (SRCH-002), `openspec/specs/search/spec.md` (SRCH-001)
- `.planning/STATE.md` decisions (Phase 10, 13-02, 19)
- Probe runs this session (argparse behaviour, end-to-end prototype, baseline pytest and ruff)

### Secondary (MEDIUM confidence)
- docs.python.org/3/library/argparse.html: `type` exception handling, string-only default conversion, exit status 2, negative-number handling

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH. Stdlib only, already in use.
- Architecture: HIGH. Prototype run end to end against the real package.
- Pitfalls: HIGH. Each is backed by probe output or a file read.

**Research date:** 2026-12-06
**Valid until:** 2027-01-05 (stable; only the codebase can move)
