# Phase 7: Read .vtt transcripts (ING-002) - Pattern Map

**Mapped:** 2026-12-06
**Files analyzed:** 2 (1 modified, 1 new)
**Analogs found:** 2 / 2

All analog paths are git-tracked (checked with `git ls-files`).
Requirement text: `openspec/changes/add-search-core/specs/ingest/spec.md` (ING-002). Do not restate it.

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|-------------------|------|-----------|----------------|---------------|
| `src/mnv/ingest.py` (add `parse_vtt`, `read_vtt`, regex constants, `UNKNOWN_SPEAKER`; update docstring) | utility (parser) | transform + file-I/O | same file: `parse_txt` / `read_txt` (lines 30-51) | exact |
| `tests/test_ingest_vtt.py` (new) | test | transform + file-I/O | `tests/test_ingest_txt.py` | exact |

## Pattern Assignments

### `src/mnv/ingest.py` (parser, transform + file-I/O)

**Analog:** `src/mnv/ingest.py` itself (`parse_txt`, `read_txt`). Leave all `.txt` code untouched. Do not add `read_vtt_dir` (IDX-001).

**Imports pattern** (lines 6-9). Add `import html`, keep alphabetical order (ruff isort):
```python
import os
import re
from dataclasses import dataclass
from pathlib import Path
```

**Shared types to reuse, do not change** (lines 12-22):
```python
@dataclass(frozen=True)
class Utterance:
    speaker: str
    start_seconds: int
    text: str


@dataclass(frozen=True)
class Transcript:
    title: str | None
    utterances: list[Utterance]
```

**Regex constant style** (lines 25-27): comment above explains fullmatch, linear matching and `[0-9]` over `\d`. Copy this style for `CUE_TIMING_RE`, `VOICE_RE`, `TAG_RE`:
```python
# Applied with fullmatch to a stripped line. One negated class before a literal colon keeps
# matching linear on long lines. [0-9] is used because \d also matches non-ASCII digits.
UTTERANCE_RE = re.compile(r"\[([0-9]{2}):([0-9]{2}):([0-9]{2})\]([^:]*):(.*)")
```
Use the exact regexes from `07-RESEARCH.md` Pattern 1 (non-nested voice regex, Pitfall 1).

**Core parse pattern** (lines 30-47): `splitlines()`, strip, skip non-matching without raising, int sum of groups, skip empty, return `Transcript(...)`:
```python
def parse_txt(text: str) -> Transcript:
    lines = text.splitlines()
    ...
    utterances = []
    for line in lines:
        match = UTTERANCE_RE.fullmatch(line.strip())
        if match is None:
            continue
        hours, minutes, seconds, speaker, body = match.groups()
        speaker, body = speaker.strip(), body.strip()
        if not speaker or not body:
            continue
        start_seconds = int(hours) * 3600 + int(minutes) * 60 + int(seconds)
        utterances.append(Utterance(speaker, start_seconds, body))
    return Transcript(title, utterances)
```
For VTT: same skeleton, but a block loop over `text.splitlines() + [""]`, and `return Transcript(None, utterances)`. Hours group is optional: `int(hours or 0)`. Ignore the fraction group (truncate).

**File read pattern** (lines 50-51): mirror the signature and encoding exactly:
```python
def read_txt(path: str | os.PathLike[str]) -> Transcript:
    return parse_txt(Path(path).read_text(encoding="utf-8-sig"))
```
`read_vtt` is the same with `parse_vtt`. Invalid UTF-8 must raise `UnicodeDecodeError` (not caught).

**Error handling:** none. Malformed blocks are skipped with `continue`, never raised.

---

### `tests/test_ingest_vtt.py` (test, transform + file-I/O)

**Analog:** `tests/test_ingest_txt.py`

**Header, imports, DATA_DIR** (lines 1-13):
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
Adapt: docstring says ING-002; import `parse_vtt, read_vtt` (plus `parse_txt` for the same-shape test).

**Explicit-pieces sample** (lines 15-30): build `SAMPLE = "\n".join([...])` so trailing spaces survive editors. Use the sample from `07-RESEARCH.md` "Sample for unit tests".

**Real-file scenario test** (lines 33-46): read from `DATA_DIR / "<file>"`, assert first utterance equals `Utterance(...)` and the count. Target: `data/2026-11-17-incident-retro.vtt` (6 utterances; first `Priya`, 4; starts 4, 13, 24, 33, 46, 58). Name the single file only (Pitfall 7).

**Shape/type assertions** (lines 71-76):
```python
assert isinstance(transcript, Transcript)
assert isinstance(utterance.speaker, str) and utterance.speaker
assert type(utterance.start_seconds) is int
assert isinstance(utterance.text, str) and utterance.text
```

**Exact-equality unit tests** (lines 58, 96-101): `assert parse_txt("...").utterances == [Utterance(...)]`.

**Perf test for adversarial lines** (lines 147-155):
```python
started = time.perf_counter()
utterances = parse_txt(line).utterances
elapsed = time.perf_counter() - started

assert utterances == []
assert elapsed < 1.0
```
Apply to `"<v"+"."*20000`, `"<v"+" "*20000`, `"<a "*20000`, and a timing line with 20000 spaces (inside a valid cue).

**BOM and invalid UTF-8** (lines 192-206):
```python
path.write_text("# Title\n[00:00:01] Anna: Hi.\n", encoding="utf-8-sig")
...
(tmp_path / "bad.txt").write_bytes(b"# Title\n[00:00:01] Anna: \xff\n")
with pytest.raises(UnicodeDecodeError):
    read_txt(tmp_path / "bad.txt")
```
Use `.vtt` names and `read_vtt`. Skip the `*_dir` tests (no `read_vtt_dir`).

**Not-range-checked / lenient tests** (lines 138-144): one test per spec gap A1-A6 in RESEARCH, same one-line style.

**Cross-format test:** `assert parse_vtt(vtt) == parse_txt(txt)` (RESEARCH "Same shape as txt"). Keep lines within ruff line-length 100; split long strings with `"\n".join([...])`.

Test names: use the suggestions in the `07-RESEARCH.md` Validation table (`test_incident_retro_scenario`, `test_cue_without_voice_tag_is_unknown`, and so on).

## Shared Patterns

### Skip, do not fail
**Source:** `src/mnv/ingest.py` lines 37-44. **Apply to:** `parse_vtt`. Non-matching or empty content is skipped with `continue`.

### Encoding
**Source:** `src/mnv/ingest.py` line 51. **Apply to:** `read_vtt`. `read_text(encoding="utf-8-sig")`.

### Linear regex + timing test
**Source:** `src/mnv/ingest.py` lines 25-27 and `tests/test_ingest_txt.py` lines 147-155. **Apply to:** all three new regexes and the adversarial test.

### Project rules (CLAUDE.md)
Stdlib only, no network. Every change has tests. Do not edit `.txt` code or tests. Do not edit `openspec/`. Comments in English. Lint: `uv run ruff check .`. Tests: `uv run pytest`.

## No Analog Found

None for the two files. WebVTT block parsing (blank-line block loop, `html.unescape`) has no precedent in the repo. Use `07-RESEARCH.md` Pattern 1 for that logic and the `parse_txt` skeleton for structure.

## Metadata

**Analog search scope:** `src/mnv/`, `tests/`, `data/`
**Files scanned:** 4 (`ingest.py`, `test_ingest_txt.py`, `07-RESEARCH.md`, sample `.vtt` head)
**Pattern extraction date:** 2026-12-06
