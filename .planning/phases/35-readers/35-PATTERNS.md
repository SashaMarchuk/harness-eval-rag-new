# Phase 35: Readers - Pattern Map

**Mapped:** 2026-12-13
**Files analyzed:** 24 (new + modified, from 35-RESEARCH.md "Recommended Project Structure", "Caller Impact" and "Existing tests that encode superseded behaviour")
**Analogs found:** 23 / 24

Requirement text: `openspec/changes/add-providers-and-readers/specs/sources/spec.md` (SRC-005..SRC-009) and `.../specs/ingest/spec.md` (ING-001, ING-002). Read them; this file only maps code patterns.

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|---|---|---|---|---|
| `src/mnv/ingest.py` (rewrite: 6 readers, `parse_transcript_bytes`, `ParseReport`, `EmptyTranscriptError`) | utility (parser library) | transform (bytes -> Transcript) | `src/mnv/ingest.py` itself (`parse_txt`, `parse_vtt`, `_cue_to_utterance`) | exact (self) |
| `src/mnv/chunking.py` | model/utility | transform | self, lines 17-30 | exact |
| `src/mnv/index.py` | service | batch, file-I/O | self, lines 165-182 | exact |
| `src/mnv/search.py` (`format_time(None)`, Hit Optional, header `Unknown`) | service | request-response | self, lines 86-117 | exact |
| `src/mnv/api.py` (validators accept None, `Unknown`) | controller | request-response | self, lines 40-50, 104-116, 150-157 | exact |
| `src/mnv/web.py` (untimed anchor, `--:--:--`) | component (HTML render) | request-response | self, lines 65-95 | exact |
| `src/mnv/layers.py` (sort with None, participants, date, duration) | service | transform | self, lines 88-100, 128, 165-171 | exact |
| `src/mnv/store.py` (new entry point, nullable columns, ALTER in txn) | service/store | CRUD, file-I/O | self, lines 81-150, 221-250 | exact |
| `src/mnv/semantic.py` (speaker label in Python) | service | request-response | self, lines 23-30 | exact |
| `src/mnv/cli.py` (None label -> `Unknown`) | controller (CLI) | request-response | self, lines 294-295 | exact |
| `pyproject.toml` + `uv.lock` (`python-docx==1.2.0`) | config | - | existing pinned deps | exact |
| `tests/test_console_script.py` (dep list) | test | - | self, lines 20-36 | exact |
| `tests/test_ingest_formats.py` (new) | test | transform | `tests/test_ingest_vtt.py`, `tests/test_ingest_read_transcript.py` | role-match |
| `tests/test_ingest_report.py` (new) | test | transform | `tests/test_ingest_vtt.py` | role-match |
| `tests/test_ingest_speaker_lines.py`, `tests/test_ingest_header.py` (optional split) | test | transform | `tests/test_ingest_txt.py` | role-match |
| `tests/fixtures/formats/*.{txt,vtt,srt,json}` + `*.expected.json` (new) | test fixture | file-I/O | `data/2026-11-03-weekly-sync.txt`, `data/2026-11-17-incident-retro.vtt` | partial (no fixtures dir exists yet) |
| `tests/fixtures/formats/document.docx` (new, binary) | test fixture | file-I/O | none | **no analog** |
| `tests/test_ingest_txt.py`, `tests/test_ingest_vtt.py`, `tests/test_ingest_read_transcript.py` (rewrite) | test | transform | self | exact |
| `tests/test_index.py`, `tests/test_api_meeting.py`, `tests/test_web_meeting.py`, `tests/test_store.py` (rewrite listed cases) | test | integration | self | exact |
| `tests/test_cli_search.py`, `tests/test_api.py`, `tests/test_cli_semantic.py` (extend with `Unknown` / `--:--:--`) | test | integration | self | exact |

## Pattern Assignments

### `src/mnv/ingest.py` (utility, transform)

**Analog:** current `src/mnv/ingest.py` (133 lines). Keep one module; callers import from it.

**Module docstring + imports** (lines 1-10): cite requirement IDs and the spec path, stdlib only (add `docx` lazily or at top, `json`, `datetime`):
```python
"""Read plain-text and WebVTT meeting transcripts (ING-001, ING-002).

The requirement text lives in openspec/specs/ingest/spec.md.
"""

import html
import os
import re
from dataclasses import dataclass
from pathlib import Path
```

**Frozen dataclass model** (lines 13-23) - widen per RESEARCH "Data model": `speaker: str | None`, `start_seconds: int | None`, add `end_seconds`, `Transcript` gains `date`, `header`, `report`:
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

**Regex convention** (lines 26-28, 62-80): module-level compiled patterns, a comment explaining linearity, `[0-9]` not `\d`, `fullmatch` on stripped lines, negated classes to avoid backtracking:
```python
# Applied with fullmatch to a stripped line. One negated class before a literal colon keeps
# matching linear on long lines. [0-9] is used because \d also matches non-ASCII digits.
UTTERANCE_RE = re.compile(r"\[([0-9]{2}):([0-9]{2}):([0-9]{2})\]([^:]*):(.*)")
...
VOICE_RE = re.compile(r"<v(?:\.[^\s<>]*)?[ \t]([^<>]*)>")
TAG_RE = re.compile(r"</?[A-Za-z0-9][^<>]*>")
```

**Caption block walk** (lines 83-97) - reuse for WebVTT and SRT; add the comment-11 cue-id rule from RESEARCH "Caption block walk":
```python
lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
for line in lines + [""]:
    if line.strip(" \t"):
        block.append(line)
        continue
    if block:
        utterance = _cue_to_utterance(block)
        ...
        block = []
```
Do NOT reuse `text.splitlines()` from `parse_txt` (line 32): it splits on `\x0b \x0c \x85 \u2028` etc. (RESEARCH Pitfall 7 / Pattern 6).

**Cue body** (lines 100-119): order = extract voice, strip tags, then decode. Replace `html.unescape` (lines 114, 116) with the complete-reference decoder from RESEARCH "Code Examples" (Pitfall 2: `?a=1&copy=2` must stay literal). Return `None` speaker instead of `UNKNOWN_SPEAKER`.

**Entry point / error style** (lines 126-133): `ValueError` with the offending value in the message. New `EmptyTranscriptError(ValueError)` so `index.py`/`store.py` `except ValueError` keeps working:
```python
raise ValueError(f"unsupported transcript suffix {suffix!r}: expected .txt or .vtt")
```
`read_transcript(path, *, format=None, meeting_id=None, drive_created_time=None)` becomes a thin wrapper: `parse_transcript_bytes(Path(path).read_bytes(), filename=Path(path).name, ...)`.

---

### `src/mnv/chunking.py` (model, transform)
Widen types at lines 17, 20, 29-30 (`speaker -> str | None`, `speakers: list[str | None]`, `start_seconds: int | float | None`). No logic change; chunk start stays the first utterance's start.

### `src/mnv/index.py` (service, batch)
**Analog:** self, lines 165-174. Keep the error mapping, pass `meeting_id`:
```python
try:
    transcript = read_transcript(path)          # -> read_transcript(path, meeting_id=path.stem)
except OSError as exc:
    raise IndexBuildError(f"cannot read {path.name}: {exc}") from exc
except ValueError as exc:
    raise IndexBuildError(f"cannot read {path.name}: invalid transcript data") from exc
```
Add an `except EmptyTranscriptError` before `ValueError` if a clearer "no utterances" message is chosen. Keep `TRANSCRIPT_SUFFIXES = {".txt", ".vtt"}` (line 29; phase 36 widens it). Line 70 already writes JSON `null`.

### `src/mnv/search.py` (service, request-response)
**Analog:** self, lines 95-99. Single display mapping point for time:
```python
def format_time(seconds: int) -> str:
    """Format seconds as hh:mm:ss; hours are not capped."""
    hours, rest = divmod(seconds, 3600)
    minutes, secs = divmod(rest, 60)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}"
```
-> accept `int | None`, return `"--:--:--"` for `None`. Guard `int(row["start_seconds"])` at line 87. Map `None` speaker to `"Unknown"` at line 117 before `strip_control_chars`. Put the `UNKNOWN_SPEAKER = "Unknown"` display constant here (or keep it in `ingest.py`, line 60) and import it everywhere display happens.

### `src/mnv/api.py` (controller, request-response)
**Analog:** self.
- `result_fields` (lines 41-50): `"speaker": hit.speaker or UNKNOWN_SPEAKER`; `start_seconds` stays `null`; `"time": format_time(hit.start_seconds)`.
- Index validator (lines 104-116): `_valid_time(...)` and `all(_valid_text(speaker) ...)` must accept `None`, else `/api/search` and `/` return 503.
- `_format_utterance` (lines 153-157):
```python
if not isinstance(speaker, str) or type(start) is not int or not isinstance(text, str):
    raise SearchError("invalid utterance fields")
return {"speaker": speaker, "start_seconds": start, "time": format_time(start), "text": text}
```
-> allow `speaker is None` and `start is None`; output `"Unknown"` and `format_time(None)`.

### `src/mnv/web.py` (component, request-response) - PRC-001 screenshot required
**Analog:** self, lines 65-95.
```python
def meeting_href(meeting_id: str, seconds: int) -> str:
    return f"/meetings/{quote(meeting_id, safe='')}#{utterance_anchor(seconds)}"
...
for u in meeting["utterances"]:
    seconds = int(u["start_seconds"])
    anchor = ""
    if seconds not in seen:
        seen.add(seconds)
        anchor = f' id="{utterance_anchor(seconds)}"'
    lines.append(f'<li class="utterance"{anchor} data-seconds="{seconds}">' ...)
```
-> `meeting_href` omits the `#t-...` fragment when `seconds is None`; `render_meeting` emits no `id` and no `data-seconds` for untimed utterances. Keep `escape(...)` on every field.

### `src/mnv/layers.py` (service, transform)
**Analog:** self, line 94:
```python
rows = sorted(enumerate(kept, 1), key=lambda row: row[1].start_seconds)
```
-> sort only when every row is timed, else keep source order. Lines 128 and 170 (`dict.fromkeys(u.speaker ...)`): pick one None policy and keep semantic/MCP consistent. Lines 169-171: `date` from `transcript.date` with `_meeting_date(meeting_id)` fallback; duration = max of non-null starts else `None`.

### `src/mnv/store.py` (store, CRUD)
**Analog:** self.
- `_insert_transcript` (lines 135-141) - replace suffix dispatch with the bytes entry point; keep the `StoreError` message style:
```python
parse = parse_txt if source.suffix == ".txt" else parse_vtt
try:
    transcript = parse(raw.decode("utf-8-sig"))
except UnicodeError as exc:
    raise StoreError(f"cannot read {source.name}: invalid UTF-8") from exc
except ValueError as exc:
    raise StoreError(f"cannot read {source.name}: invalid transcript data") from exc
```
-> `transcript = parse_transcript_bytes(raw, filename=source.name, meeting_id=source.stem)`.
- `_create_schema` (lines 81-116): drop `NOT NULL` on `meetings.duration_seconds`, `segments.start_seconds`, `segments.last_start_seconds`, `utterances.speaker`, `utterances.start_seconds`.
- Existing stores: after `conn.begin()` (line 239) on the `else` (not `initialize`) branch, run `ALTER TABLE ... ALTER COLUMN ... DROP NOT NULL`. Keep `FORMAT_VERSION = "1"`.

### `src/mnv/semantic.py`, `src/mnv/cli.py` (display)
- `semantic.py` lines 23-30: `array_to_string(speakers, ', ')` skips NULLs; build the label in Python with `", ".join(s or "Unknown" for s in speakers)`.
- `cli.py` lines 294-295: `field(hit.label)` crashes on `None`; map to `"Unknown"` first.

### `pyproject.toml`, `uv.lock`, `tests/test_console_script.py` (config)
Run `uv add "python-docx==1.2.0"`. Update the exact list in `tests/test_console_script.py` lines 23-34, alphabetically between `psutil>=6` and `pyyaml==6.0.4`:
```python
        "psutil>=6",
        "python-docx==1.2.0",
        "pyyaml==6.0.4",
```

### `tests/test_ingest_formats.py`, `tests/test_ingest_report.py` (new tests)
**Analog:** `tests/test_ingest_vtt.py` lines 1-40 and `tests/test_ingest_read_transcript.py` lines 1-30.
Docstring cites requirement IDs and spec path; data dir resolved from `__file__`; samples built from explicit string pieces; `pytest.raises(..., match=...)`:
```python
"""Tests for ING-002: reading WebVTT transcripts.

The requirement text lives in openspec/specs/ingest/spec.md.
"""
from pathlib import Path
import pytest
from mnv.ingest import Transcript, Utterance, ...

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

# Built from explicit pieces so editors cannot change it.
SAMPLE = (
    "WEBVTT - Demo\n"
    "Kind: captions\n"
    ...
)

def test_unknown_suffix_raises(tmp_path):
    path = tmp_path / "meeting.srt"
    path.write_text("[00:00:04] Priya: Hi.\n", encoding="utf-8")
    with pytest.raises(ValueError, match=r"\.srt"):
        read_transcript(path)
```
New: `FIXTURES = Path(__file__).resolve().parent / "fixtures" / "formats"`; parametrize over fixture names; load `*.expected.json` with `json.loads` and compare `reader`, count, first speaker, first start, title, date, header, and the hand-written `words` list (never compute the oracle with parser code). Port the regression tests named in RESEARCH "Prior art" (cue id, URL query entities, inline clock, standalone URL, SRT comparisons). Use the deterministic `hash` embedder in any store/index test; no network.

### Rewritten existing tests
Follow RESEARCH table "Existing tests that encode superseded behaviour" one row at a time. Rewrite the assertion to the modified requirement and cite the ID in the docstring; never delete. Rename the monkeypatched symbol in `tests/test_store.py::test_unchanged_ingest_does_not_parse_construct_or_write` from `parse_txt` to `parse_transcript_bytes`.

## Shared Patterns

### Display mapping of nulls (ING-002)
**Source:** `src/mnv/search.py:95-99` (`format_time`) + `UNKNOWN_SPEAKER` (`src/mnv/ingest.py:60`)
**Apply to:** search, api, web, semantic, cli. Data layers (index JSON, DuckDB, MCP raw rows) keep `None`; only display maps to `Unknown` / `--:--:--`.

### Error wrapping
**Source:** `src/mnv/index.py:171-174`, `src/mnv/store.py:138-141`
**Apply to:** every caller of the new entry point. Library raises `ValueError` subclasses; callers wrap into `IndexBuildError` / `StoreError` with `f"cannot read {name}: ..."` and `from exc`.

### Requirement citation in docstrings
**Source:** `src/mnv/ingest.py:1-4`, `tests/test_ingest_vtt.py:1-4`
**Apply to:** all new/rewritten modules and tests (SRC-005..009, ING-001/002).

### No local paths in tracked files
**Source:** `tests/test_no_local_paths.py`
**Apply to:** fixtures and plans; use `~/...` only.

## No Analog Found

| File | Role | Data Flow | Reason |
|---|---|---|---|
| `tests/fixtures/formats/document.docx` | binary fixture | file-I/O | No binary fixtures or `tests/fixtures/` dir exist; no `docx` code in repo. Generate once with a throwaway python-docx script (not tracked), per RESEARCH "DOCX fixture". |
| DOCX / Whisper JSON / SRT readers inside `ingest.py` | utility | transform | No existing readers for these formats; use RESEARCH Patterns 3-5. SRT can reuse the VTT block walk above. |

## Metadata

**Analog search scope:** `src/mnv/`, `tests/`, `data/`
**Files scanned:** 14
**Pattern extraction date:** 2026-12-13
