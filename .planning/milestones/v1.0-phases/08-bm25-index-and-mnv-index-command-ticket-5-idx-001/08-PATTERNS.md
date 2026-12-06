# Phase 8: BM25 index and mnv index command - Pattern Map

**Mapped:** 2026-12-06
**Files analyzed:** 5 (4 new, 1 modified)
**Analogs found:** 5 / 5 (role-match; the repo is tiny, no CLI or writer exists yet)

Requirement text: `openspec/changes/add-search-core/specs/index/spec.md` (IDX-001). Not restated here.

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|-------------------|------|-----------|----------------|---------------|
| `src/mnv/index.py` | service/library | batch + file-I/O (transform, then write) | `src/mnv/ingest.py` (listing, readers) + `src/mnv/chunking.py` (pure transform) | role-match |
| `src/mnv/cli.py` | CLI entry | request-response | none in repo; RESEARCH.md skeleton | no analog (use research) |
| `tests/test_index.py` | test | transform / file-I/O | `tests/test_chunking.py` (hand-built fixtures), `tests/test_ingest_txt.py` (tmp files, `DATA_DIR`) | role-match |
| `tests/test_cli_index.py` | test | request-response | `tests/test_ingest_txt.py`; `tests/test_ci_workflow.py` (reads repo config files) | partial |
| `pyproject.toml` (human-gated) | config | n/a | itself, lines 1-22 | exact |

## Pattern Assignments

### `src/mnv/index.py` (library, batch + file-I/O)

**Analog:** `src/mnv/ingest.py`, `src/mnv/chunking.py`

**Module docstring + requirement pointer** (`ingest.py` 1-4, `chunking.py` 1-4):
```python
"""Read plain-text meeting transcripts (ING-001).

The requirement text lives in openspec/changes/add-search-core/specs/ingest/spec.md.
"""
```
Use: `"""Build and save a BM25 index (IDX-001).` + `The requirement text lives in openspec/changes/add-search-core/specs/index/spec.md."""`

**Imports** (`ingest.py` 6-9; `chunking.py` 6-8): stdlib only, absolute `mnv.` imports for siblings, no `__future__`:
```python
import os
import re
from dataclasses import dataclass
from pathlib import Path
```
Add `from mnv.chunking import Chunk, chunk_utterances` and `from mnv.ingest import read_txt` (plus the `.vtt` reader, see below).

**Commented regex constant** (`ingest.py` 25-27): explain the character-class choice in a comment. Do the same for `TOKEN_RE = re.compile(r"[^\W_]+")` (note why it differs from the `[0-9]` timestamp rule).

**Folder listing, copy rules exactly** (`ingest.py` 54-56): top level only, case-sensitive suffix, `is_file()`, sorted:
```python
def read_txt_dir(directory: str | os.PathLike[str]) -> list[tuple[Path, Transcript]]:
    paths = sorted(p for p in Path(directory).iterdir() if p.suffix == ".txt" and p.is_file())
    return [(path, read_txt(path)) for path in paths]
```
New `collect_transcripts` widens the suffix test to `{".txt", ".vtt"}` and sorts by `p.name` (RESEARCH Pattern 2).

**Chunk call** (`chunking.py` 34-41): `chunk_utterances(transcript.utterances, path.stem)`. `Chunk` is a frozen dataclass with fields `meeting_id, speakers, start_seconds, text` (27-31).

**Frozen dataclass / typing style** (`ingest.py` 12-22, `chunking.py` 26-31): `@dataclass(frozen=True)`, `X | None` unions, `str | os.PathLike[str]` path params. Python 3.11-compatible only.

**Reader read style** (`ingest.py` 50-51): `Path(path).read_text(encoding="utf-8-sig")`. Invalid UTF-8 raises `UnicodeDecodeError`; wrap `(OSError, UnicodeDecodeError)` into `IndexBuildError` (RESEARCH Pitfall 6).

**Pure builder / save / serialize:** no repo analog. Use RESEARCH.md "Pattern 1" skeleton (`build_index`, `serialize`, `save_index` with `write_bytes` to `index.json.tmp` then `os.replace`). Config: `json.dumps(sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)`.

**`.vtt` reader (UNMERGED, read-only reference):** not on this branch. `git show harness/20261205-204632-bb49e2/t3:src/mnv/ingest.py` (t3 head `f052212`) currently has `parse_vtt(text: str) -> Transcript` (line 83) and `read_vtt(path: str | os.PathLike[str]) -> Transcript` (lines 120-121, `parse_vtt(Path(path).read_text(encoding="utf-8-sig"))`), and no `read_vtt_dir`. This matches RESEARCH assumption A1, but it is unmerged and may change. D-01: the plan's Task 0 gate must check the reader exists on THIS branch and read the real name from `src/mnv/ingest.py`; if absent report `blocked`; no stub, no own reader. Expected wiring once present: `READERS = {".txt": read_txt, ".vtt": read_vtt}`.

---

### `src/mnv/cli.py` (CLI, request-response)

**Analog:** none in the repo (no argparse or entry point exists; `src/mnv/__init__.py` is a one-line docstring package). Use the RESEARCH.md "CLI skeleton" (`main(argv: list[str] | None = None) -> int`, argparse required subparser `index`, catches only `IndexBuildError`, prints `mnv: error: ...` to stderr, returns 1; prints `meetings: N`, `chunks: M`, `saved: ...`). Keep the same docstring and import style as `ingest.py`.

---

### `tests/test_index.py` (test, transform / file-I/O)

**Analog:** `tests/test_chunking.py`, `tests/test_ingest_txt.py`

**Header and imports** (`test_ingest_txt.py` 1-12):
```python
"""Tests for ING-001: reading plain-text transcripts.

The requirement text lives in openspec/changes/add-search-core/specs/ingest/spec.md.
"""

import time
from pathlib import Path

import pytest

from mnv.ingest import Transcript, Utterance, parse_txt, read_txt, read_txt_dir

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
```
Same shape: docstring naming IDX-001 and spec path, `DATA_DIR` constant, `from mnv.index import ...`.

**Hand-built fixtures, no reader** (`test_chunking.py` 1-20): build `Chunk(...)` objects directly, plain `def test_*` functions, behaviour asserts on full equality, helper functions like `words(n)`. Use the RESEARCH "Hand-computable fixture" (A, B, expected lengths 3/4/5, `total_length` 12).

**Multi-line sample built from joined pieces** (`test_ingest_txt.py` 14-30): use `"\n".join([...])` for sample transcripts written to `tmp_path`.

Use `tmp_path`, `monkeypatch`, `hashlib.sha256(path.read_bytes())`. No skips, no xfail (CLAUDE.md). Test map is in RESEARCH "Phase Requirements to Test Map".

---

### `tests/test_cli_index.py` (test, request-response)

**Analog:** `tests/test_ingest_txt.py` for structure; `tests/test_ci_workflow.py` (134 lines) for tests that read repo config files (use it as the model for the `tomllib` check of `pyproject.toml`). Every test does `monkeypatch.chdir(tmp_path)` and uses absolute `DATA_DIR` (Pitfall 8). `capsys` for printed counts. One subprocess test uses `Path(sys.executable).parent / "mnv"` with `cwd=tmp_path` and `PYTHONHASHSEED` 1 vs 2. Sample-data test: `mnv index data` gives 3 meetings; the chunk count must be recomputed with the real reader (RESEARCH A6), then hard-coded; blocked until ING-002 lands.

---

### `pyproject.toml` (config, human-gated, own task)

**Analog:** the file itself. Current sections: `[project]` (1-6), `[dependency-groups]` (8-9), `[build-system]` hatchling (11-13), `[tool.hatch.build.targets.wheel] packages = ["src/mnv"]` (15-16), `[tool.pytest.ini_options]` (18-19), `[tool.ruff] line-length = 100` (21-22). Add only, after `[project]`:
```toml
[project.scripts]
mnv = "mnv.cli:main"
```
No dependency change; no `uv.lock` edit (RESEARCH Pitfall 7).

## Shared Patterns

### Module docstring with requirement pointer
**Source:** `src/mnv/ingest.py` 1-4, `src/mnv/chunking.py` 1-4. **Apply to:** `index.py`, `cli.py`, both test files.

### Frozen dataclasses, modern typing, stdlib only
**Source:** `src/mnv/ingest.py` 12-22. **Apply to:** all new source. Line length 100 (`pyproject.toml` 22); run `uv run ruff check .`.

### Sorted, top-level, case-sensitive file listing
**Source:** `src/mnv/ingest.py` 55. **Apply to:** `collect_transcripts`.

### Error handling
No existing exception types in the repo. New `IndexBuildError(Exception)` in `index.py`; CLI catches only it (RESEARCH Pitfall 6). Do not catch bare `Exception`.

### Tests
**Source:** `tests/test_chunking.py`, `tests/test_ingest_txt.py`. Plain pytest functions, `DATA_DIR`, no skips.

## No Analog Found

| File | Role | Data Flow | Reason |
|------|------|-----------|--------|
| `src/mnv/cli.py` | CLI | request-response | No argparse, console script, or `__main__` exists. Use RESEARCH skeleton. |
| write path in `src/mnv/index.py` (`serialize`, `save_index`) | file writer | file-I/O | Repo has only readers. Use RESEARCH Pattern 1. |
| `.vtt` reader | reader | file-I/O | Unmerged (t3 branch only). Gate per D-01. |

## Metadata

**Analog search scope:** `src/mnv/`, `tests/`, `pyproject.toml`, `data/` (all tracked via `git ls-files`; no mirror paths used)
**Files scanned:** 8 tracked source/test files plus t3 `ingest.py` via `git show`
**Pattern extraction date:** 2026-12-06
