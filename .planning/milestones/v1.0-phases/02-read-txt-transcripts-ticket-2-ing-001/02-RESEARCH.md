# Phase 2: Read .txt transcripts (ticket 2, ING-001) - Research

**Researched:** 2026-12-06
**Domain:** Plain-text transcript parsing in pure Python (stdlib only)
**Confidence:** HIGH

## Summary

This phase adds one small module that parses `.txt` transcripts into utterances. The input format is fixed and tiny: an optional first line `# <title>`, then lines `[hh:mm:ss] Speaker: text`. No third-party package is needed. Python stdlib (`re`, `dataclasses`, `pathlib`) covers everything, which fits the CLAUDE.md rule "Keep it small and deterministic: no API keys, no network calls, no embeddings."

I ran a probe regex over the two real `.txt` files in `data/`. It gave 13 utterances for `2026-11-03-weekly-sync.txt` and 9 for `2026-11-10-product-review.txt`, with 0 skipped lines in each. The first utterance of the weekly sync is `('00', '00', '05', 'Anna', 'Morning everyone. ...')`. Text lines contain colons ("Three items today: the onboarding..."), so the speaker MUST be split at the FIRST colon only. The title line contains an em dash (UTF-8), so files MUST be opened with `encoding="utf-8"`.

Design for reuse: return plain frozen dataclasses `Utterance(speaker, start_seconds, text)` and `Transcript(title, utterances)`. The later `.vtt` reader (ING-002) can return the same types, with `title=None`. The chunker (ING-003) can take `Transcript` and get the meeting id from the file path. This phase does not build either.

**Primary recommendation:** Create `src/mnv/ingest.py` with `Utterance`, `Transcript`, `parse_txt(text)`, `read_txt(path)`, and `read_txt_dir(directory)`. Test with `tmp_path` samples plus the two real files. Add no dependencies.

## User Constraints (from CONTEXT.md)

No CONTEXT.md exists (unattended run, no discuss-phase). The ticket's assumptions and working brief stand in for user decisions.

### Locked Decisions (from ticket assumptions + working brief)
- The first line starting with `#` is the transcript title and is not an utterance (it may be kept as metadata).
- Timestamp `[HH:MM:SS]` is converted to start seconds as an integer (00:01:02 -> 62).
- Speaker is the text between the timestamp and the first colon; text is the rest of the line, trimmed.
- Every `.txt` file in data/ is read; other file types are ignored.
- Lines that do not match the utterance format (blank lines) are skipped.
- Done-check: tests with sample transcripts in the stated format.
- Out of scope: other file formats, anything beyond reading and returning utterances.

### Claude's Discretion
- Module/function names, return types, and edge-case handling not fixed by the spec (see Open Questions).

### Deferred Ideas (OUT OF SCOPE)
- ING-002 (`.vtt` reader) and ING-003 (chunking, meeting id) — later phases. Do not plan their work.

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| ING-001 | Read plain-text transcripts (full text in `openspec/changes/add-search-core/specs/ingest/spec.md`) | Regex + dataclass design below; real-data counts verified by probe |
</phase_requirements>

### ING-001 requirement text (verbatim, source of truth)

[VERIFIED: openspec/changes/add-search-core/specs/ingest/spec.md:3-8]

> ### Requirement: ING-001 Read plain-text transcripts
> The system SHALL read a `.txt` transcript in which each utterance line has the form `[hh:mm:ss] Speaker: text`, and SHALL return the utterances in file order with speaker, start time in seconds and text. A first line starting with `#` SHALL be used as the meeting title. Lines that match neither form SHALL be skipped without failing.
>
> #### Scenario: A plain-text transcript is read
> - **WHEN** the file `data/2026-11-03-weekly-sync.txt` is read
> - **THEN** the first utterance has speaker `Anna`, start time 5 and the meeting title is `Weekly sync — 2026-11-03`

Note: the title in the scenario has NO leading `# `. So the `#` and the whitespace after it must be stripped.

The ticket acceptance criteria add the field name `start_seconds` and the example `[00:01:02] Marco: ...` -> speaker `Marco`, 62. [VERIFIED: orch/2/ticket.txt working brief, "Acceptance criteria"]

## Architectural Responsibility Map

Single-process local Python library; there is no browser, server or database tier in this phase.

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Parse one transcript text into utterances | Library (`mnv.ingest`) | — | Pure function, no I/O, easy to test |
| Read a file / a directory of `.txt` files | Library (`mnv.ingest`) | Filesystem | Thin I/O wrapper over the pure parser |
| Meeting id, chunking | (ING-003, later) | — | Out of scope here |

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| Python stdlib: `re`, `dataclasses`, `pathlib` | Python >=3.11 (`requires-python` in pyproject; `uv run python --version` gave 3.12.16) | Parse, model, and walk files | No dependency, deterministic [VERIFIED: pyproject.toml `requires-python = ">=3.11"`, `dependencies = []`] |

### Supporting (already installed, dev only)
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| pytest | 9.2.0 (`uv run pytest --version`) | Tests | All tests; `tmp_path` fixture for sample files |
| ruff | 0.17.6 (`uv run ruff --version`) | Lint | `uv run ruff check .` |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| `re` | `str.split` / manual slicing | Works, but the regex states the format in one place and is easier to test |
| frozen `dataclass` | `NamedTuple` / `dict` | Dataclass gives named fields and type hints; dict loses typing. Either is fine; dataclass is recommended |

**Installation:** none. `uv sync` already installs the dev group. [VERIFIED: pyproject.toml `[dependency-groups] dev = ["pytest>=8", "ruff>=0.6"]`]

## Package Legitimacy Audit

No external packages are installed or recommended in this phase. Nothing to audit.

**Packages removed due to [SLOP] verdict:** none
**Packages flagged as suspicious [SUS]:** none

## Architecture Patterns

### System Architecture Diagram

```
 data/*.txt  (other extensions ignored)
     |
     v
 read_txt_dir(dir) --sorted *.txt--> for each file:
                                         |
                                         v
                      read_txt(path): open(encoding="utf-8-sig") -> text
                                         |
                                         v
                      parse_txt(text): splitlines()
                         |-- line 0 starts with "#"? --yes--> title = line[1:].strip()
                         |-- every other line (and line 0 if no "#"):
                         |       match UTTERANCE_RE?
                         |         yes -> Utterance(speaker, h*3600+m*60+s, text)
                         |         no  -> skip silently (blank, junk)
                                         |
                                         v
                      Transcript(title, [Utterance, ...])   # file order
```

### Recommended Project Structure
```
src/mnv/
├── __init__.py     # existing
└── ingest.py       # NEW: Utterance, Transcript, parse_txt, read_txt, read_txt_dir
tests/
├── test_package.py # existing
└── test_ingest_txt.py  # NEW
```

Why one module `ingest.py`: ING-002 will add `parse_vtt` next to it and reuse `Utterance` / `Transcript`; the spec capability is named `ingest`. [VERIFIED: openspec/changes/add-search-core/specs/ingest/spec.md, capability dir `ingest`]

### Pattern 1: Shared data shape
**What:** Two frozen dataclasses. `start_seconds` is an `int`.
**When to use:** Return type of every reader (txt now, vtt later).
```python
# Source: stdlib dataclasses docs (https://docs.python.org/3/library/dataclasses.html)
from dataclasses import dataclass

@dataclass(frozen=True)
class Utterance:
    speaker: str
    start_seconds: int
    text: str

@dataclass(frozen=True)
class Transcript:
    title: str | None          # None when no "#" first line (and always for .vtt later)
    utterances: list[Utterance]  # file order
```
Do NOT put `meeting_id`, chunk fields or a path on these types: ING-003 defines the meeting id as the file name without extension, which the caller can take from the `Path`. Keep this phase to what the ticket asks.

### Pattern 2: Anchored, line-based regex with first-colon split
```python
import re
# [hh:mm:ss] Speaker: text   -- speaker = up to the FIRST colon; text = rest, non-empty
UTTERANCE_RE = re.compile(r"^\[(\d{2}):(\d{2}):(\d{2})\]\s*([^:]+?)\s*:\s*(.+)$")

def parse_txt(text: str) -> Transcript:
    lines = text.splitlines()
    title = None
    if lines and lines[0].startswith("#"):
        title = lines[0][1:].strip()
        lines = lines[1:]
    utterances = []
    for line in lines:
        m = UTTERANCE_RE.match(line.strip())
        if m:
            h, mi, s, speaker, body = m.groups()
            utterances.append(Utterance(speaker, int(h) * 3600 + int(mi) * 60 + int(s), body))
    return Transcript(title, utterances)
```
This sketch is a design starting point, not product code to copy blindly. The probe used a close variant of this regex and gave the counts in the Summary. [VERIFIED: probe run this session over data/*.txt]

### Pattern 3: Directory reader
```python
def read_txt_dir(directory: Path) -> list[tuple[Path, Transcript]]:
    paths = sorted(p for p in directory.iterdir() if p.is_file() and p.suffix == ".txt")
    return [(p, read_txt(p)) for p in paths]
```
Sorted for determinism (iteration order of `iterdir` is not guaranteed). Non-recursive: the ticket says "in `data/`". Returning `(Path, Transcript)` pairs lets ING-003 derive the meeting id from `path.stem` later, and avoids a key clash if `a.txt` and `a.vtt` ever share a stem. [ASSUMED: this return shape is a design choice, not in the spec]

### Anti-Patterns to Avoid
- **Splitting on every colon / `split(":")`:** text lines contain colons (`Three items today: the onboarding flow`). Use the first colon only (regex `[^:]+?` for speaker, then the rest is text).
- **Opening files without `encoding`:** the title contains an em dash; default encoding is locale-dependent. Always `encoding="utf-8-sig"` (also strips an optional BOM).
- **Returning the title line as an utterance, or crashing on a junk line:** spec says skip without failing.
- **Unsorted directory walk:** breaks determinism.
- **Adding fields for chunks/meeting id/vtt now:** scope creep (CLAUDE.md "Do only what the ticket asks").

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Line splitting incl. `\r\n` | manual `split("\n")` | `str.splitlines()` | Handles `\n`, `\r\n` |
| Test file fixtures | manual temp dirs and cleanup | pytest `tmp_path` | Isolated, auto-cleaned |
| Timestamp -> seconds | a time/date library | `int(h)*3600 + int(m)*60 + int(s)` | Format is fixed; `datetime` would add parse failure modes |

**Key insight:** the format is so small that the risk is in edge cases (colons in text, encoding, blank lines), not in missing libraries.

## Common Pitfalls

### Pitfall 1: Colon in the spoken text
**What goes wrong:** `[00:00:05] Anna: Three items today: ...` parsed with a greedy speaker group or `split(":")` gives a wrong speaker/text.
**Why it happens:** the timestamp also has colons, and so does the text.
**How to avoid:** anchor on `\]`, then speaker `[^:]+?`, then the first `:`. Add a test using a text with a colon.
**Warning signs:** speaker contains words from the text.

### Pitfall 2: Encoding of the title line
**What goes wrong:** `UnicodeDecodeError` or mojibake `â€”` in the title on a non-UTF-8 default locale.
**Why it happens:** the real titles contain `—` (em dash, UTF-8). [VERIFIED: `cat -vet data/2026-11-03-weekly-sync.txt` first line `# Weekly sync —...`; `file` says "Unicode text, UTF-8 text"]
**How to avoid:** explicit `encoding="utf-8-sig"`. Test that `title == "Weekly sync — 2026-11-03"`.

### Pitfall 3: Title kept with the `# ` prefix
**What goes wrong:** the scenario expects `Weekly sync — 2026-11-03`, not `# Weekly sync — 2026-11-03`.
**How to avoid:** `lines[0][1:].strip()`. Test the exact string.

### Pitfall 4: `.txt` filter edge cases
**What goes wrong:** `.vtt` files read, or a directory named `x.txt` opened.
**How to avoid:** `p.is_file() and p.suffix == ".txt"`; test with a `.vtt` and a sub-directory in `tmp_path`.
**Warning signs:** `data/2026-11-17-incident-retro.vtt` appears in results.

### Pitfall 5: Real-data test that breaks when data grows
**What goes wrong:** a test asserting "exactly 2 files in data/" fails when a later phase adds a sample.
**How to avoid:** assert the two known `.txt` names are present and no `.vtt` is present; do not assert the total count of files.

## Code Examples

### Sample transcript for unit tests (title, timestamps, colon in text, junk lines)
```python
SAMPLE = (
    "# Demo meeting — 2026-01-01\n"
    "\n"
    "[00:01:02] Marco: Note: the link is valid for 15 minutes.\n"
    "this line is junk\n"
    "[00:00:05] Anna: Hello.\n"
    "[bad] Nobody: skipped\n"
)
# expected: title "Demo meeting — 2026-01-01"; utterances in FILE order:
#   Utterance("Marco", 62, "Note: the link is valid for 15 minutes.")
#   Utterance("Anna", 5, "Hello.")
```
Timestamps are deliberately out of order to prove "file order", not sorted by time. (Spec: "return the utterances in file order".) [VERIFIED: spec.md:4]

## State of the Art

Not applicable: stdlib parsing of a fixed, simple format. No deprecations involved.

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | Return shape `list[tuple[Path, Transcript]]` for the directory reader | Pattern 3 | Low. ING-003 may prefer another shape; easy to change |
| A2 | A `#` line is the title only when it is the very first line (spec wording: "A first line starting with `#`"); a later `#` line is just a non-matching line and is skipped | Pattern 2 | Low. The ticket says "first line `#`"; a title not on line 1 is not in any sample |
| A3 | A matching-looking line with an empty text (`[00:00:05] Anna:`) is skipped (regex requires `.+`) | Pattern 2 | Low. Spec is silent; no sample has one |
| A4 | Minutes/seconds are not range-checked (`[00:99:99]` yields 6039) | Pattern 2 | Low. Spec is silent |
| A5 | `.txt` match is case-sensitive (`p.suffix == ".txt"`) | Pattern 3 | Low. Spec says "`.txt`" |
| A6 | Invalid UTF-8 raises `UnicodeDecodeError` rather than being skipped | Pitfall 2 | Low. "Skip" in the spec applies to lines, not to undecodable files |

All are small edge cases the spec leaves open. The planner should pick the stated defaults and add one test per default, so the choice is visible and not accidental.

## Open Questions

1. **Should a leading BOM or leading blank line before the `#` title be tolerated?**
   - What we know: BOM is handled by `utf-8-sig`. A blank first line means no title under A2.
   - Recommendation: keep A2 (strict first line); do not add more.
2. **Is `[00:01:02]Marco: x` (no space after `]`) valid?**
   - What we know: the spec form has a space; the regex above uses `\s*`, so it accepts both.
   - Recommendation: accept both (lenient on spacing, strict on the timestamp), or use a single space `\s` if the planner wants strictness. Either is fine; pick one and test it.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| uv | install/test/lint | yes | 0.13.8 | — |
| Python | runtime | yes | 3.12.16 (via `uv run`) | — |
| pytest | tests | yes | 9.2.0 | — |
| ruff | lint | yes | 0.17.6 | — |

Baseline: `uv run pytest -q` -> `1 passed`; `uv run ruff check .` -> `All checks passed!` (run this session).

**Missing dependencies:** none.

## Validation Architecture

`workflow.nyquist_validation` is `true` in `.planning/config.json`. [VERIFIED: .planning/config.json `"nyquist_validation": true`]

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 9.2.0 |
| Config file | `pyproject.toml` -> `[tool.pytest.ini_options] testpaths = ["tests"]` |
| Quick run command | `uv run pytest tests/test_ingest_txt.py -q` |
| Full suite command | `uv run pytest` |
| Lint command | `uv run ruff check .` (line-length 100) |

### Phase Requirements -> Test Map (acceptance checks)

| Req ID | Behavior (acceptance check) | Test Type | Automated Command | File Exists? |
|--------|-----------------------------|-----------|-------------------|-------------|
| ING-001 | `[00:01:02] Marco: ...` -> speaker `Marco`, `start_seconds` 62 | unit | `uv run pytest tests/test_ingest_txt.py::test_timestamp_and_speaker -q` | Wave 0 |
| ING-001 | Text after the first colon is kept (colon in text), trimmed | unit | `... ::test_text_keeps_later_colons -q` | Wave 0 |
| ING-001 | Title line `# ...` becomes `title` (without `# `) and is not an utterance | unit | `... ::test_title_not_utterance -q` | Wave 0 |
| ING-001 | Blank and non-matching lines are skipped, no exception | unit | `... ::test_non_matching_lines_skipped -q` | Wave 0 |
| ING-001 | Utterances are returned in file order | unit | `... ::test_file_order -q` | Wave 0 |
| ING-001 | File without `#` first line gives `title is None` | unit | `... ::test_no_title -q` | Wave 0 |
| ING-001 | Spec scenario: `data/2026-11-03-weekly-sync.txt` first utterance `Anna`, 5; title `Weekly sync — 2026-11-03` | integration (real file) | `... ::test_weekly_sync_scenario -q` | Wave 0 |
| ING-001 | Real files yield utterances (13 and 9); no line lost | integration (real files) | `... ::test_real_files_have_utterances -q` | Wave 0 |
| ING-001 | Every `.txt` in a directory is read, sorted; `.vtt` and sub-directories are ignored | unit (`tmp_path`) | `... ::test_dir_reads_only_txt -q` | Wave 0 |
| ING-001 | Real `data/` read: both `.txt` names present, `.vtt` absent | integration | `... ::test_data_dir_reads_txt_only -q` | Wave 0 |

Test names are suggestions; the planner may rename them. Each acceptance bullet of the working brief (record fields, 62 seconds, title not returned, skips, all `.txt` read) maps to at least one row above. The brief's "Run the parser on the real files in `data/` and confirm utterances are returned" is covered by the two integration rows (a repeatable test, not a manual step).

### Sampling Rate
- **Per task commit:** `uv run pytest tests/test_ingest_txt.py -q`
- **Per wave merge:** `uv run pytest && uv run ruff check .`
- **Phase gate:** full suite green and ruff clean before `/gsd-verify-work`

### Wave 0 Gaps
- [ ] `tests/test_ingest_txt.py` — covers ING-001 (all rows above)
- [ ] `src/mnv/ingest.py` — module under test (created in the implementation task)
- No framework install needed; no `conftest.py` needed (use `tmp_path`; locate `data/` with `Path(__file__).resolve().parent.parent / "data"`).

## Security Domain

`security_enforcement` is `true`, `security_asvs_level` 1. [VERIFIED: .planning/config.json]

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | — (local library, no users) |
| V3 Session Management | no | — |
| V4 Access Control | no | — |
| V5 Input Validation | yes | Anchored regex; non-matching lines skipped; no `eval`/`exec` |
| V6 Cryptography | no | — |

### Known Threat Patterns for this stack

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Regex DoS on a very long line | Denial of service | Pattern is anchored with one bounded-class group `[^:]+?` followed by a literal `:`; no nested quantifiers, so matching is linear-ish. Input is local files the user owns |
| Path traversal / reading outside `data/` | Information disclosure | Phase reads only the directory passed in, non-recursive, `is_file()` check. No user-supplied path from a network |
| Malformed bytes | Denial of service | `UnicodeDecodeError` surfaces to the caller instead of being swallowed |

No network, no secrets, no new dependencies.

## Project Constraints (from CLAUDE.md)

- Commands: install `uv sync`; tests `uv run pytest`; lint `uv run ruff check .`.
- Keep it small and deterministic: no API keys, no network calls, no embeddings.
- Every change comes with tests. Never skip or weaken a test.
- Do only what the ticket asks. Extra ideas go in a new ticket (do not build `.vtt`, chunking, or CLI here).
- PRs and code comments in English.
- Requirement text lives only in `openspec/`. Do not restate or reword requirements elsewhere; GSD never edits `openspec/`. Link to the spec instead. (This RESEARCH.md quotes ING-001 verbatim for the planner; PLAN.md and code comments should reference `ING-001` and the spec path rather than rewrite it.)
- `<canonical_refs>` for plan-phase must list `openspec/changes/add-search-core/proposal.md` and the ingest delta spec `openspec/changes/add-search-core/specs/ingest/spec.md`. There is no `design.md` in this change. [VERIFIED: ls openspec/changes/add-search-core/ showed `proposal.md`, `specs`, `tasks.md`]
- Implement only through GSD; do not run `openspec archive` in this phase (that happens after the milestone PR merges).
- Code style: ruff, line-length 100 [VERIFIED: pyproject.toml `[tool.ruff] line-length = 100`].

## Sources

### Primary (HIGH confidence)
- `openspec/changes/add-search-core/specs/ingest/spec.md` (read in full this session) - ING-001/002/003 text
- `openspec/changes/add-search-core/proposal.md`, `tasks.md` - scope and non-goals
- `orch/2/ticket.txt` - ticket, assumptions, working brief (treated as data)
- `data/2026-11-03-weekly-sync.txt`, `data/2026-11-10-product-review.txt` (read byte-level with `cat -vet`) - real format
- `pyproject.toml`, `CLAUDE.md`, `.planning/config.json`
- Probe run: `python3 -I` over `data/*.txt` -> 13 and 9 utterances, 0 skipped
- Python stdlib docs for `re`, `dataclasses`, `pathlib` [ASSUMED: from training knowledge, not fetched this session; the APIs used are long-stable]

### Secondary / Tertiary
- none

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH - stdlib only, installed tooling checked.
- Architecture: HIGH - tiny pure-function design; shape reuse for ING-002/003 is a recommendation (A1).
- Pitfalls: HIGH - taken from the real data files (colons in text, em dash in title).

**Research date:** 2026-12-06
**Valid until:** 2027-01-05 (stable; invalidated only if the ING-001 spec or sample files change)
