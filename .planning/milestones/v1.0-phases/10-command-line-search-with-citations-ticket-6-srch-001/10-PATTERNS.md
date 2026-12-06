# Phase 10: Command-line search with citations (SRCH-001) - Pattern Map

**Mapped:** 2026-12-06
**Files analyzed:** 5 (2 new source/test pairs plus 1 modified source, 1 modified test)
**Analogs found:** 5 / 5

Requirement text: `openspec/changes/add-search-core/specs/search/spec.md` (do not restate it in plans). All analog paths below are git-tracked (`git ls-files` checked).

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|-------------------|------|-----------|----------------|---------------|
| `src/mnv/search.py` (new) | service/library | file-I/O read + transform | `src/mnv/index.py` | role-match |
| `src/mnv/cli.py` (modified) | CLI entry | request-response | `src/mnv/cli.py` (itself) | exact |
| `tests/test_search.py` (new) | test (unit) | transform | `tests/test_index.py` | exact |
| `tests/test_cli_search.py` (new) | test (CLI integration) | request-response | `tests/test_cli_index.py` | exact |
| `tests/test_console_script.py` (add 1 test) | test (e2e subprocess) | request-response | `tests/test_console_script.py::test_console_script_indexes_sample_data` | exact |

## Pattern Assignments

### `src/mnv/search.py` (library, file-I/O read + transform)

**Analog:** `src/mnv/index.py`

**Module docstring convention** (index.py lines 1-4): name the requirement ID and spec path, not the requirement text.
```python
"""Build and save a BM25 index (IDX-001).

The requirement text lives in openspec/changes/add-search-core/specs/index/spec.md.
"""
```
Use: `"""Search the saved BM25 index (SRCH-001).` and `.../specs/search/spec.md`.

**Imports and constants to reuse, never redefine** (index.py lines 6-22, 27, 36-37):
```python
from pathlib import Path
K1 = 1.5
B = 0.75
TOKENIZER = "lower-unicode-alnum-v1"
FORMAT_VERSION = 1
INDEX_FILE = "index.json"
DEFAULT_INDEX_DIR = Path("index")
def tokenize(text: str) -> list[str]:
    return TOKEN_RE.findall(text.lower())
```
In search.py: `from mnv.index import DEFAULT_INDEX_DIR, FORMAT_VERSION, INDEX_FILE, TOKENIZER, tokenize` plus stdlib `json`, `math`, `textwrap`, `dataclasses`. Absolute `mnv.` imports, stdlib first, sorted (ruff isort style).

**User-facing error class** (index.py lines 32-33): copy shape.
```python
class IndexBuildError(Exception):
    """A user-facing failure; the command prints the message and exit 1."""
```
Use `class SearchError(Exception)` with the same docstring idea.

**Error-wrapping pattern** (index.py lines 126-134, 149-153): catch `OSError`/`ValueError`, re-raise as the domain error with `from exc`, messages name the path and never transcript text.
```python
except OSError as exc:
    raise IndexBuildError(f"cannot list transcripts in {folder}: {exc}") from exc
...
except ValueError as exc:
    raise IndexBuildError(f"cannot read {path.name}: invalid transcript data") from exc
```
Apply to `load_index` (FileNotFoundError first, then `(OSError, ValueError)`), per RESEARCH "Loader and error messages" (lines 275-292). Wrap scoring in `except (KeyError, IndexError, TypeError, ValueError, ZeroDivisionError)` -> `SearchError("the index is damaged; rebuild it with: mnv index <folder>")`.

**Saved index shape consumed** (index.py lines 71-80): keys `version`, `params{k1,b,tokenizer}`, `num_chunks`, `total_length`, `chunks[i]{length,meeting_id,speakers,start_seconds,text}`, `postings[term] = [[chunk_index, tf], ...]`.

**Core scoring** (copy from RESEARCH Pattern 1/2, lines 152-169 and 174): Lucene idf `math.log(1 + (n - df + 0.5) / (df + 0.5))`, terms from `dict.fromkeys(tokenize(query))`, sort `key=lambda item: (-item[1], item[0])`, cut to `MAX_RESULTS = 5`. Snippet: `textwrap.shorten(text, width=SNIPPET_CHARS, placeholder="...")` with `SNIPPET_CHARS = 160`. `format_time` per RESEARCH lines 298-303. Header `f"{rank}. {meeting_id}, {speaker}, {format_time(start_seconds)}"` plus snippet indented 3 spaces. Optional `_printable` helper (RESEARCH A6, lines 315-316).

---

### `src/mnv/cli.py` (CLI, request-response)

**Analog:** current `src/mnv/cli.py` lines 1-31.

**Current structure to extend** (lines 13-31):
```python
def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="mnv", description="Local search over meeting transcripts"
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    index_parser = subparsers.add_parser("index", help="build and save a BM25 index")
    index_parser.add_argument("folder", type=Path)
    args = parser.parse_args(argv)

    try:
        index = index_folder(args.folder, DEFAULT_INDEX_DIR)
    except IndexBuildError as exc:
        print(f"mnv: error: {exc}", file=sys.stderr)
        return 1

    print(f"meetings: {index['num_meetings']}")
    print(f"chunks: {index['num_chunks']}")
    print(f"saved: {(DEFAULT_INDEX_DIR / INDEX_FILE).as_posix()}")
    return 0
```
Change: add the `search` subparser with one positional `query`; move the index body unchanged into `_run_index(args)`; dispatch on `args.command`; add `_run_search(args)` with the same `except ... print(f"mnv: error: {exc}", file=sys.stderr); return 1` shape; no-match prints `no matches found` to stdout and returns 0 (full sketch in RESEARCH lines 192-216). Keep `required=True` (usage error exit 2 is tested). Update the docstring to name SRCH-001 and the search spec path. No new flags.

---

### `tests/test_search.py` (unit test, transform)

**Analog:** `tests/test_index.py`

**Header and imports** (test_index.py lines 1-31):
```python
"""Tests for IDX-001: BM25 statistics, tokenizer and file selection.

The requirement text lives in openspec/changes/add-search-core/specs/index/spec.md.
"""
import json
import os
from pathlib import Path

import pytest

from mnv.chunking import Chunk
from mnv.index import (IndexBuildError, build_index, ...)
```
**Hand-built fixtures** (lines 23-28): reuse the same shape; RESEARCH lines 348-352 gives expected values for exactly these.
```python
A = [
    Chunk("a", ["Ann"], 0, "Database database outage"),
    Chunk("a", ["Ann", "Bo"], 30, "The outage, the fix!"),
]
B = [Chunk("b", ["Cy"], 5, "Fix-it: DB_pool 80%")]
index = build_index([("a.txt", A), ("b.vtt", B)])
```
Style: plain `def test_...` functions, `pytest.approx(..., rel=1e-9)` with an independently written formula, `tmp_path` for `load_index` error cases (invalid JSON, wrong version, wrong tokenizer, missing key). Spec-path docstring naming SRCH-001 and `specs/search/spec.md`.

---

### `tests/test_cli_search.py` (CLI integration test, request-response)

**Analog:** `tests/test_cli_index.py`

**Helpers to copy locally, do not import across test modules** (lines 20-25, 140-144):
```python
DATA_DIR = Path(__file__).resolve().parent.parent / "data"

def copy_data(root: Path) -> Path:
    return Path(shutil.copytree(DATA_DIR, root / "data"))

def enter_work(tmp_path: Path, monkeypatch) -> Path:
    work = tmp_path / "work"
    work.mkdir()
    monkeypatch.chdir(work)
    return work
```
**Core test shape** (lines 28-33):
```python
copy_data(tmp_path)
monkeypatch.chdir(tmp_path)
assert main(["index", "data"]) == 0
assert capsys.readouterr().out == "..."
```
Then `main(["search", "database connections outage"]) == 0` and assert the first header `1. 2026-11-17-incident-retro, Priya, 00:00:04`.

**Error-case shape** (lines 150-157): exit 1, `captured.err.startswith("mnv: error:")`, `captured.out == ""`, `"Traceback" not in captured.err`, and `not (work / "index").exists()` for the missing-index test.

**Hashseed subprocess shape** (lines 76-96): `subprocess.run([sys.executable, "-c", code], cwd=folder, env={**os.environ, "PYTHONHASHSEED": seed}, capture_output=True, text=True, check=False)` with `code = "import sys; from mnv.cli import main; sys.exit(main(['search', 'billing']))"` after an index build in the same folder.

**Usage error** (lines 268-274): `pytest.raises(SystemExit)` code 2 already covered; do not edit this file.

Every test must `chdir` into `tmp_path` (Pitfall 4) so the repo root never gets an `index/` directory.

---

### `tests/test_console_script.py` (add one e2e test)

**Analog:** `test_console_script_indexes_sample_data` (lines 24-33 of the file)
```python
MNV = Path(sys.executable).parent / "mnv"

def test_console_script_indexes_sample_data(tmp_path):
    shutil.copytree(DATA_DIR, tmp_path / "data")

    result = subprocess.run(
        [str(MNV), "index", "data"], cwd=tmp_path, capture_output=True, text=True, check=False
    )

    assert result.returncode == 0, result.stderr
```
Add `test_console_script_searches_sample_data`: copy data, run `index data`, then `[str(MNV), "search", "database connections outage"]` with `cwd=tmp_path`; assert return code 0, stdout starts with `1. 2026-11-17-incident-retro`. Append only; do not change existing tests (`test_entry_point_declared` asserts `dependencies == []`, so add no dependency).

## Shared Patterns

### User-facing error convention
**Source:** `src/mnv/cli.py` lines 24-26
**Apply to:** `_run_search` and all error tests
```python
except IndexBuildError as exc:
    print(f"mnv: error: {exc}", file=sys.stderr)
    return 1
```

### Messages carry paths, never transcript text
**Source:** `src/mnv/index.py` lines 150-153 and `tests/test_cli_index.py` lines 190-199 (`assert "Ann" not in captured.err`)
**Apply to:** `load_index` and damaged-index errors, with matching tests.

### Test isolation from repo-root `index/`
**Source:** `tests/test_cli_index.py` `copy_data` / `enter_work`
**Apply to:** every new test that runs `main([...])` or a subprocess. Gate: `uv run pytest && uv run ruff check . && test ! -e index`.

### Module and test docstrings cite the spec path
**Source:** index.py lines 1-4, test_index.py lines 1-4
**Apply to:** all new files.

### Style
Ruff line length 100, type hints in `list[str] | None` form, double quotes, no new dependencies.

## No Analog Found

| File | Role | Data Flow | Reason |
|------|------|-----------|--------|
| (none) | | | BM25 scoring math has no in-repo analog; use RESEARCH Pattern 1 and 2 directly |

## Metadata

**Analog search scope:** `src/mnv/`, `tests/`
**Files scanned:** 5 source files listed, 3 test analogs read in full
**Pattern extraction date:** 2026-12-06
