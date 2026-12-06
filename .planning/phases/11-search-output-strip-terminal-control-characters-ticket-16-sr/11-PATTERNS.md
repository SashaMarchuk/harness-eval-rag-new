# Phase 11: Search output: strip terminal control characters (ticket 16, SRCH-001) - Pattern Map

**Mapped:** 2026-12-06
**Files analyzed:** 2 (both modified; neither exists on this branch yet)
**Analogs found:** 2 / 2 (the files themselves, as they exist on the ticket 6 branch)

## Source of analogs (read this first)

`src/mnv/search.py` and `tests/test_cli_search.py` come from ticket 6 and are NOT on this branch. Read them only with:

```
git show "harness/20261205-234912-2136b5/t6:src/mnv/search.py"
git show "harness/20261205-234912-2136b5/t6:tests/test_cli_search.py"
```

Quote the ref in zsh. Line numbers below refer to those t6 files (tip `01a45aa`). Both are tracked source on t6 (no gitignored mirror paths). The plan's Task 1 gate must confirm both files exist on this branch. If they differ after integration, re-read them and trust the real files over these excerpts.

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|-------------------|------|-----------|----------------|---------------|
| `src/mnv/search.py` (modify: add `import re`, `CONTROL_RE`, `strip_control_chars`, edit `format_hit`) | utility / presentation formatter | transform (request-response output) | itself on t6: module constants (lines 15-17), `format_time` (92-96), `make_snippet` (99-101), `format_hit` (104-107) | exact (same file) |
| `tests/test_cli_search.py` (modify: add `import unicodedata`, one test) | test | request-response (in-process `main([...])` + capsys) | itself on t6: `enter_work` (27-31), `test_search_missing_index_is_a_clear_error` (47-58), `test_search_outage_cites_incident_retro_first` (34-44) | exact (same file) |

## Pattern Assignments

### `src/mnv/search.py` (utility, transform)

**Analog:** t6 `src/mnv/search.py`

**Imports pattern** (lines 6-13). Stdlib block is alphabetical, then `from` imports, then a blank line, then first-party. Add `import re` between `math` and `textwrap` (ruff isort):
```python
import json
import math
import textwrap
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

from mnv.index import DEFAULT_INDEX_DIR, INDEX_FILE, tokenize
```

**Module constant style** (lines 15-17). Upper-case constants sit right after imports, before the first class. Put `CONTROL_RE` here, with a one-line comment above it:
```python
MAX_RESULTS = 5
SNIPPET_CHARS = 160
NO_MATCH_MESSAGE = "no matches found"
```
New constant (from RESEARCH, raw string so no literal control byte is in the source):
```python
# C0 (U+0000-U+001F), DEL (U+007F) and C1 (U+0080-U+009F): exactly Unicode category Cc.
CONTROL_RE = re.compile(r"[\x00-\x1f\x7f-\x9f]")
```

**Helper placement and docstring style** (lines 92-101). Small pure functions with one-line docstrings sit just above `format_hit`. Put `strip_control_chars` after `make_snippet`, before `format_hit`:
```python
def format_time(seconds: int) -> str:
    """Format seconds as hh:mm:ss; hours are not capped."""
    ...

def make_snippet(text: str) -> str:
    """The start of the chunk text, whitespace collapsed, cut at a word boundary."""
    return textwrap.shorten(text, width=SNIPPET_CHARS, placeholder="...")
```
New helper:
```python
def strip_control_chars(text: str) -> str:
    """Replace each C0, DEL or C1 control character with one space."""
    return CONTROL_RE.sub(" ", text)
```

**Core pattern to modify: `format_hit`** (lines 104-107, current):
```python
def format_hit(rank: int, hit: Hit) -> str:
    """The citation header, then the snippet on the next line."""
    header = f"{rank}. {hit.meeting_id}, {hit.speaker}, {format_time(hit.start_seconds)}"
    return f"{header}\n   {hit.snippet}"
```
Target shape (sanitise only here; `Hit`, `search()`, `make_snippet`, index stay raw):
```python
def format_hit(rank: int, hit: Hit) -> str:
    """The citation header, then the snippet on the next line."""
    meeting_id, speaker, snippet = (
        strip_control_chars(value) for value in (hit.meeting_id, hit.speaker, hit.snippet)
    )
    header = f"{rank}. {meeting_id}, {speaker}, {format_time(hit.start_seconds)}"
    return f"{header}\n   {snippet}"
```
Keep lines at or under 100 characters (ruff line length in `pyproject.toml`). Do not use `.split()`, `.strip()` or `isprintable()`.

**Error handling:** none needed. `SearchError` (lines 20-21) is not involved; the helper is total on `str`.

**Do not touch:** `search()` (lines 50-89) builds `Hit` from raw index rows; keep it raw so `test_hit_cites_first_speaker_and_chunk_start` and other `Hit` tests are unaffected. `src/mnv/cli.py` only does `print(format_hit(rank, hit))` and stays unchanged.

---

### `tests/test_cli_search.py` (test, request-response)

**Analog:** t6 `tests/test_cli_search.py`

**Imports pattern** (lines 6-12). Add `import unicodedata` after `import shutil`:
```python
import shutil
from pathlib import Path

import pytest

from mnv.cli import main
from mnv.search import SNIPPET_CHARS
```

**Work-dir helper to reuse** (lines 27-31). Always chdir into a tmp folder so the repo root never gets an `index/`:
```python
def enter_work(tmp_path: Path, monkeypatch) -> Path:
    work = tmp_path / "work"
    work.mkdir()
    monkeypatch.chdir(work)
    return work
```

**In-process CLI + capsys pattern** (lines 34-44, 47-58). Call `main([...])`, assert the return code, drain capsys after `index`, then assert exact `out` and `err`:
```python
    assert main(["index", "data"]) == 0
    capsys.readouterr()

    assert main(["search", "database connections outage"]) == 0
    captured = capsys.readouterr()
    assert captured.out == SCENARIO_OUTPUT
    assert captured.err == ""
```
Signature convention: `def test_...(tmp_path, monkeypatch, capsys)`; plain functions, no classes; test names start `test_search_`.

**Core pattern: the one new test** (append at end of file; from RESEARCH, prototyped red without fix, green with fix):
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
Notes for the planner:
- Put a space after `\x1b[31m` before `outage` in the text. Without it the token becomes `31moutage` and the query finds nothing (Pitfall 2).
- Assert the whole `captured.out` string, never `splitlines()` (Pitfall 3).
- The expected string in the RESEARCH quote contains the literal `\x1b`-free output; the executor must run the test and confirm each space count against real output before pinning it.
- Exactly one new test function. Do not edit or weaken the existing tests (`SCENARIO_OUTPUT` tests, the `len <= 3 + SNIPPET_CHARS` check).

## Shared Patterns

### Output-only sanitising
**Source:** t6 `src/mnv/search.py` lines 104-107 (`format_hit`)
**Apply to:** the single code change. All three transcript-derived printed fields (meeting id, speaker, snippet) go through the same helper with the same replacement rule. The header constants (`rank`, `format_time`) are not sanitised.

### Test isolation
**Source:** t6 `tests/test_cli_search.py` lines 27-31 (`enter_work`)
**Apply to:** the new test. Never write into the repo-root `index/` (the phase gate runs `test ! -e index`).

### Lint and style
**Source:** `pyproject.toml` (ruff, line length 100), CLAUDE.md
**Apply to:** both files. Sorted imports, English comments, `uv run ruff check .` clean, stdlib only, no change to `pyproject.toml` or `uv.lock`.

## No Analog Found

None. Both files are modified in place and the analogs are the files themselves on the t6 branch. The only open point is that neither file exists on this branch until ticket 6 is integrated (see "Source of analogs"); the plan needs a read-only BLOCKED gate, as in Phase 8 D-01 and Phase 3 A7.

## Metadata

**Analog search scope:** t6 branch `src/mnv/search.py` and `tests/test_cli_search.py` via `git show`; 11-RESEARCH.md for `cli.py`, `ingest.py`, `index.py` facts.
**Files scanned:** 3 (t6 search.py, t6 test_cli_search.py, 11-RESEARCH.md)
**Pattern extraction date:** 2026-12-06
