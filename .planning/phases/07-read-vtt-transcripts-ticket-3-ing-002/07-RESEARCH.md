# Phase 7: Read .vtt transcripts (ticket 3, ING-002) - Research

**Researched:** 2026-12-06
**Domain:** WebVTT cue parsing in pure Python (stdlib only), added next to the ING-001 `.txt` reader
**Confidence:** HIGH

## Summary

This phase adds `parse_vtt(text)` and `read_vtt(path)` to `src/mnv/ingest.py`. They return the same `Transcript(title=None, utterances=[Utterance(...)])` that the `.txt` reader returns. The input is WebVTT: a `WEBVTT` header, then blank-line-separated blocks. A cue block is an optional identifier line, a timing line `start --> end [settings]`, and one or more payload lines. The speaker comes from the `<v Speaker>` voice tag. A cue without a voice tag gets the speaker `Unknown`. Standard library only (`re`, `html`, `pathlib`); no new dependency.

I wrote a prototype parser in the scratchpad (not in the repo) and ran it against the real sample `data/2026-11-17-incident-retro.vtt`. It gives 6 utterances; the first is `Priya`, start 4. The starts are 4, 13, 24, 33, 46, 58 (the cues at 24.500, 33.500 and 58.500 truncate to 24, 33 and 58). The same prototype handled every WebVTT detail in the brief (see the edge-case table). The prototype also exposed one real risk: my first voice-tag regex hung on `"<v" + "."*20000` (nested quantifier). The fixed regex is in the code example and the adversarial inputs must become tests (the txt phase has the same kind of test).

**Primary recommendation:** Truncate fractional start times to `int` (keep `Utterance.start_seconds: int`, no change to the dataclass). Parse with a blank-line block loop plus three small regexes (timing line, voice tag, any tag), strip tags before `html.unescape`, one Utterance per cue, skip cues whose text is empty. Add `tests/test_ingest_vtt.py`; do not touch the `.txt` code or tests.

<user_constraints>
## User Constraints (from CONTEXT.md)

No CONTEXT.md exists for this phase (unattended run, no discuss-phase). The decisions below were settled at ticket classification and in the orchestrator brief. Record them; do not reopen.

### Locked Decisions
- Same return type as txt: `Transcript(title=None, utterances=[Utterance(...)])`.
- Untagged cue -> speaker `"Unknown"` (kept, not skipped). The ticket's acceptance text says "gives no speaker"; the spec wins: the check means "speaker is `Unknown`".
- Encoding like `read_txt`: `utf-8-sig`; invalid UTF-8 raises `UnicodeDecodeError`.
- For `<v Name>text</v>`: speaker = `Name`, text = text without tag markup.
- Folder reading of `.vtt` belongs to IDX-001 and is out of scope. `.txt` behavior is unchanged.

### Claude's Discretion
- Fractional cue start vs the `int` type of `Utterance.start_seconds` (recommendation below: truncate to `int`).
- All WebVTT parsing details not fixed by the spec (header, identifiers, NOTE/STYLE/REGION, multi-line text, short timestamps, settings, voice classes, inline tags, entities, empty cues).

### Deferred Ideas (OUT OF SCOPE)
- `read_vtt_dir` / reading `.vtt` files from a folder (IDX-001).
- Chunking (ING-003, done in phase 3), index (IDX-001), CLI (SRCH-001).
- Splitting one cue with several voices into several utterances.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| ING-002 | Read WebVTT transcripts (full text in `openspec/changes/add-search-core/specs/ingest/spec.md`) | Block parser + voice-tag regex below; spec scenario and sample counts verified by prototype probe |
</phase_requirements>

### ING-002 requirement text (verbatim, source of truth)

[VERIFIED: openspec/changes/add-search-core/specs/ingest/spec.md:10-15, read this session]

> ### Requirement: ING-002 Read WebVTT transcripts
> The system SHALL read a `.vtt` transcript, taking the start time of each cue and the speaker from the `<v Speaker>` voice tag, and SHALL return the utterances in cue order. A cue without a voice tag SHALL get the speaker `Unknown`.
>
> #### Scenario: A WebVTT transcript is read
> - **WHEN** the file `data/2026-11-17-incident-retro.vtt` is read
> - **THEN** the first utterance has speaker `Priya` and start time 4

Related, not changed by this phase: ING-001 (`.txt`, spec.md:3-8) and ING-003 (chunks, spec.md:17-22). IDX-001 (`openspec/changes/add-search-core/specs/index/spec.md`): "reads every `.txt` and `.vtt` transcript in the folder" — that is where `.vtt` folder reading lands.

## Architectural Responsibility Map

Single-process local Python library; no browser, server or database tier.

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Parse one WebVTT text into utterances | Library (`mnv.ingest`, pure function) | — | No I/O, easy to test with string samples |
| Read one `.vtt` file | Library (`mnv.ingest`) | Filesystem | Thin wrapper: `read_text(encoding="utf-8-sig")` then `parse_vtt` |
| Read a folder of `.vtt` files | IDX-001 (later) | — | Out of scope here |
| Chunking, meeting id | `mnv.chunking` (done) | — | Consumes `UtteranceLike`; unchanged |

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| Python stdlib `re`, `html`, `pathlib` | Python >=3.11 (`uv run python --version` -> 3.12.16) | Timing/tag regexes, entity decoding, file read | No dependency; deterministic [VERIFIED: pyproject.toml `requires-python = ">=3.11"`, `dependencies = []`] |

### Supporting (dev, already installed)
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| pytest | 9.2.0 (`uv run pytest --version`) | Tests | All tests; `tmp_path` for files |
| ruff | 0.17.6 (`uv run ruff --version`) | Lint, line-length 100 | `uv run ruff check .` |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Own small parser | PyPI WebVTT packages (e.g. `webvtt-py`) | Adds a dependency (CLAUDE.md: keep it small, stdlib only) and still would not give voice-tag speakers. Not recommended. [ASSUMED: package behavior from training knowledge; not evaluated, not installed] |
| `html.unescape` | Explicit map of the six WebVTT entities | Map is spec-exact but misses numeric refs (`&#39;`) some exporters emit. `html.unescape` is stdlib and covers both. Accept its legacy quirk (see Pitfall 6). |

**Installation:** none. `uv sync` already installs the dev group. [VERIFIED: pyproject.toml `[dependency-groups]` `dev = ["pytest>=8", "ruff>=0.6"]`]

## Package Legitimacy Audit

No external packages are installed or recommended in this phase. Nothing to audit.

**Packages removed due to [SLOP] verdict:** none
**Packages flagged as suspicious [SUS]:** none

## Architecture Patterns

### System Architecture Diagram

```
 path (.vtt) --read_text(utf-8-sig)--> text          (invalid UTF-8 -> UnicodeDecodeError, not caught)
                                         |
                                         v
 parse_vtt(text): lines = text.splitlines() + [""]   (CRLF / LF / CR all handled)
    group lines into blocks, a block ends at a blank (whitespace-only) line
        |
        |-- block empty ................................... skip
        |-- first line is NOTE / STYLE / REGION (word) .... skip   (comment, CSS, region settings)
        |-- no line matches CUE_TIMING_RE ................. skip   (WEBVTT header block, junk)
        |-- else: first matching line = timing line
                 identifier lines BEFORE it are ignored
                 payload = lines AFTER it, joined with " "
                    |
                    +-- start_seconds = h*3600 + m*60 + s   (fraction .ttt dropped = truncate)
                    +-- speaker = first VOICE_RE match (unescaped, whitespace-collapsed), else "Unknown"
                    +-- text = TAG_RE.sub("", payload) -> html.unescape -> collapse whitespace
                    +-- text empty -> skip cue
                    +-- else Utterance(speaker, start_seconds, text)   (cue order = file order)
                                         |
                                         v
                         Transcript(title=None, utterances=[...])
```

### Recommended Project Structure
```
src/mnv/
├── ingest.py            # EXTEND: add UNKNOWN_SPEAKER, CUE_TIMING_RE, VOICE_RE, TAG_RE, parse_vtt, read_vtt;
│                        #         update the module docstring (ING-001 and ING-002). .txt code untouched.
└── chunking.py          # unchanged
tests/
├── test_ingest_txt.py   # unchanged (must still pass)
└── test_ingest_vtt.py   # NEW
```

Why the same module: the txt research (02-RESEARCH.md) planned `parse_vtt` "next to" `parse_txt` to reuse `Utterance`/`Transcript`; the spec capability is `ingest`.

Existing types, verbatim [VERIFIED: src/mnv/ingest.py:12-22]:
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
Existing reader entry points [VERIFIED: src/mnv/ingest.py:30,50-51]: `def parse_txt(text: str) -> Transcript:` and `def read_txt(path: str | os.PathLike[str]) -> Transcript:` with body `return parse_txt(Path(path).read_text(encoding="utf-8-sig"))`. Mirror these signatures exactly for `parse_vtt` / `read_vtt`.

### Design decision: fractional start time -> truncate to int (RECOMMENDED)

| Option | Result for `00:00:24.500` | Verdict |
|--------|---------------------------|---------|
| Truncate to `int` (`int(h)*3600 + int(m)*60 + int(s)`, ignore `.ttt`) | `24` | **Use this.** |
| Change `start_seconds` to `float` | `24.5` | Rejected: changes a shared type; txt tests assert `type(utterance.start_seconds) is int` [VERIFIED: tests/test_ingest_txt.py:75 `assert type(utterance.start_seconds) is int`]; SRCH-001 wants `hh:mm:ss`, so fractions have no use. |
| Round | `24` or `25` | Rejected: rounding can point after the cue start; adds a rule to test. |

Reasons: (1) The spec scenario is satisfied with whole seconds: the first cue is `00:00:04.000` -> 4. (2) SRCH-001 prints `hh:mm:ss` [VERIFIED: openspec/changes/add-search-core/specs/search/spec.md "start time as `hh:mm:ss`"]. (3) Truncation = floor for non-negative values, so a citation never points past the cue start, and it matches how players show time. (4) Same type for both readers keeps "same result shape" literally true. (5) The chunker already accepts `int | float` [VERIFIED: src/mnv/chunking.py:19-20 `def start_seconds(self) -> int | float: ...`], so either would work downstream; int is simply the smaller change.

Do the arithmetic from the captured groups; never `int(float("24.500"))` on the whole timestamp (hours-less and 100+ hour forms make a manual sum clearer and avoid float noise).

### Pattern 1: Block loop, three small regexes (prototype-verified)

**What:** split on blank lines; classify each block; extract timing, voice, payload.
**When to use:** the only parser in this phase.

```python
# Source: prototype run in this session (scratchpad), WebVTT grammar from
# https://www.w3.org/TR/webvtt1/ . A design starting point, not product code to copy blindly.
import html
import re

UNKNOWN_SPEAKER = "Unknown"

# Applied with fullmatch to a stripped line. Hours optional and 2+ digits; minutes and seconds
# exactly 2; fraction exactly 3. [0-9] not \d (\d also matches non-ASCII digits). Settings after
# the end time are accepted and ignored.
_TS = r"(?:[0-9]{2,}:)?[0-9]{2}:[0-9]{2}\.[0-9]{3}"
CUE_TIMING_RE = re.compile(
    r"(?:([0-9]{2,}):)?([0-9]{2}):([0-9]{2})\.[0-9]{3}[ \t]+-->[ \t]+" + _TS + r"(?:[ \t].*)?"
)
# <v Name> or <v.class1.class2 Name>. ONE whitespace char, then the name (stripped later).
# Do NOT write (?:\.[^\s<>]*)* or [ \t]+ here: both hang or go quadratic (Pitfall 1).
VOICE_RE = re.compile(r"<v(?:\.[^\s<>]*)?[ \t]([^<>]*)>")
# Any tag: <b> </i> <c.x> <00:00:01.000> <lang en> <v Name> </v>. Needs a letter/digit after <
# (or </), so a stray "a < b" is not a tag. [^<>] keeps each attempt short.
TAG_RE = re.compile(r"</?[A-Za-z0-9][^<>]*>")
_SKIPPED_BLOCKS = ("NOTE", "STYLE", "REGION")
```

Block loop: iterate `text.splitlines() + [""]`; a line with `line.strip() == ""` closes the current block. For each block: skip if empty; skip if `lines[0]` equals a `_SKIPPED_BLOCKS` word or starts with the word plus space/tab; find the first line where `CUE_TIMING_RE.fullmatch(line.strip())` matches, else skip the block; the lines after it are the payload. Then:

```python
start_seconds = int(hours or 0) * 3600 + int(minutes) * 60 + int(seconds)
payload = " ".join(line.strip() for line in lines[index + 1:])
voice = VOICE_RE.search(payload)
speaker = " ".join(html.unescape(voice.group(1)).split()) if voice else ""
text = " ".join(html.unescape(TAG_RE.sub("", payload)).split())   # strip tags BEFORE unescape
if not text:
    continue                                                    # empty cue
utterances.append(Utterance(speaker or UNKNOWN_SPEAKER, start_seconds, text))
```

`read_vtt` = `parse_vtt(Path(path).read_text(encoding="utf-8-sig"))`. Always `Transcript(None, utterances)`.

### Edge-case behavior (every row run against the prototype this session)

| WebVTT detail | Behavior | Notes |
|---------------|----------|-------|
| `WEBVTT` header, optional text after it (`WEBVTT - Title`, `Kind:`/`Language:` lines) | Header block has no timing line -> skipped. Header is NOT required. Title stays `None`. | Spec: header = `WEBVTT` then optional space/tab + text [CITED: https://www.w3.org/TR/webvtt1/]. Leniency mirrors ING-001 "skip without failing". |
| Leading BOM | Removed by `utf-8-sig` in `read_vtt` | Same as `read_txt` |
| Cue identifier line (`cue-1`, UUID-like) | Ignored (lines before the timing line) | Identifier cannot contain `-->` [CITED: https://www.w3.org/TR/webvtt1/] |
| `NOTE ...`, `STYLE`, `REGION` blocks | Skipped as whole blocks, even if a line inside looks like a timing line | A `NOTE` block directly before a cue needs the blank line the spec requires |
| Multi-line cue text | Lines stripped and joined with one space | One-line text like txt; chunker joins utterances with a space too |
| `mm:ss.ttt` (no hours) | Accepted: `01:02.500` -> 62 | |
| Hours with 3+ digits | Accepted: `100:00:01.250` -> 360001 | Matches spec "two or more digits" |
| One-digit hour/minute (`1:00:00.000`) | Not a timing line -> block skipped | Same strictness as txt `[0:01:02]` |
| Cue settings (`align:start position:10%`) | Accepted after end time, ignored | |
| Start/end order, minutes > 59 | Not range-checked | Same as txt (`[00:99:99]` -> 6039). Spec is silent. |
| `<v Name>text</v>` | speaker `Name`, text `text` | Closing tag optional (the sample has none) |
| `<v.loud Name>` / `<v.a.b Name>` | speaker `Name` | Classes live between `v` and the first whitespace |
| `<v Ann &amp; Bo>` | speaker `Ann & Bo` | Annotation is entity-decoded |
| `<v>text` (no annotation) or `<v >` (empty name) | speaker `Unknown`, tag stripped | Spec: voice tag requires an annotation |
| Other inline tags `<b> <i> <u> <c.x> <ruby> <lang en>`, timestamp tags `<00:00:03.000>` | Removed, inner text kept | |
| Entities (`&amp; &lt; &gt; &nbsp;`) | `html.unescape` after tag removal: `&lt;ok&gt;` -> `<ok>` (kept as text, not removed as a tag) | Order matters (Pitfall 2) |
| Empty cue (no payload, or only tags like `<v Zed></v>`) | Skipped | Same rule as txt "empty text skipped" (Phase 2 decision) |
| Several voices in one cue | First voice = speaker; all text kept; one Utterance | Documented limitation (A3) |
| CRLF / CR line ends | Same result as LF | `splitlines()`; verified `parse_vtt(S.replace("\n","\r\n")) == parse_vtt(S)` and for `\r` |
| Cues out of time order | Kept in cue order, no sorting | Spec: "in cue order" |

### Anti-Patterns to Avoid
- **Nested/stacked quantifiers in the voice regex** (`(?:\.[^\s<>]*)*`, `[ \t]+` before `[^<>]*`): hangs or goes quadratic on adversarial lines (Pitfall 1).
- **`html.unescape` before tag stripping:** turns `&lt;b&gt;` into `<b>` and then deletes real text.
- **One `[^>]*` for tags** (`<[^>]*>`): a raw `a < b ... >` swallows text up to a later `>`.
- **Requiring the `WEBVTT` header or raising on malformed cues:** inconsistent with ING-001 "skip without failing"; not in the spec.
- **Changing `Utterance.start_seconds` to float, adding `title` from the header, adding `read_vtt_dir`:** scope creep (CLAUDE.md "Do only what the ticket asks").
- **Sorting utterances by start time:** spec says cue order.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Entity decoding (`&amp;`, `&#39;`) | A replace chain | `html.unescape` (stdlib) | Handles named and numeric references |
| Line splitting incl. CRLF/CR | `split("\n")` | `str.splitlines()` | Same call as `parse_txt` |
| Timestamp -> seconds | `datetime`/float parsing | Sum of regex groups | Fixed format; no parse failure modes |
| WebVTT package | A PyPI dependency | The ~40-line parser above | CLAUDE.md: stdlib only, small |
| Test fixtures | Manual temp dirs | pytest `tmp_path` | Isolated, auto-cleaned |

**Key insight:** the risk is not missing libraries; it is regex shape (hangs) and the order of "strip tags, then decode entities".

## Common Pitfalls

### Pitfall 1: Regex hang on the voice tag (found by probing)
**What goes wrong:** `<v(?:\.[^\s<>]*)*[ \t]+([^<>]*)>` did not finish within a 10 s alarm on one cue line `"<v" + "."*20000`. `[ \t]+` directly followed by `[^<>]*` is also quadratic on `"<v" + " "*N` with no `>`.
**Why it happens:** `(?:\.X*)*` where X also matches `.` is nested quantification; `[ \t]+` and `[^<>]*` both match spaces.
**How to avoid:** `<v(?:\.[^\s<>]*)?[ \t]([^<>]*)>` (one optional class group that swallows all dots, exactly one whitespace char, name stripped afterwards). With it, `"<v"+"."*20000`, `"<v"+" "*20000`, `"<v."+"a"*20000+" "*20000`, `"<v " * 10000`, `"<v.a" * 5000`, `"<a " * 20000`, `"<"*20000`, `"&"*20000`, `"-->"*10000` each parse in <= 0.05 s (measured).
**Warning signs:** a test with a long adversarial line takes seconds. Add such tests with `time.perf_counter()` and `elapsed < 1.0`, as `test_long_line_without_colon_is_skipped` does [VERIFIED: tests/test_ingest_txt.py:147-155].

### Pitfall 2: Entity decoding before tag stripping
**What goes wrong:** `&lt;ok&gt;` becomes `<ok>` and a later tag strip deletes it; or the reverse bug if order is swapped back.
**How to avoid:** `TAG_RE.sub` first, `html.unescape` second. Test `"<b>a</b> &lt;ok&gt; &amp; b"` -> `"a <ok> & b"`.

### Pitfall 3: Voice tag content leaks into the text
**What goes wrong:** text becomes `Priya This is the retro...` or keeps `</v>`.
**How to avoid:** `TAG_RE` removes the whole `<v ...>` tag including class and annotation, and `</v>`. Test exact text for `<v Priya>X</v>` and for the unclosed form.

### Pitfall 4: Truncation applied to the wrong thing
**What goes wrong:** `24.500` -> 25 (round) or float leaks into `start_seconds`; the txt test style `type(...) is int` then fails.
**How to avoid:** sum integer groups, ignore the fraction group. Test `00:00:24.999` -> 24 and `type(...) is int`.

### Pitfall 5: Header/NOTE/STYLE treated as cues, or cue text lost
**What goes wrong:** a `NOTE` containing a timing-like line becomes an utterance; or an identifier line is taken as text.
**How to avoid:** skip NOTE/STYLE/REGION blocks by their first line; payload starts after the timing line, so identifiers (before it) never enter the text.

### Pitfall 6: `html.unescape` legacy entities
**What goes wrong:** `html.unescape("&para")` -> `¶` (no semicolon needed for some legacy names). Plain `R&D`, `AT&T`, `Q&A` are unchanged (verified).
**How to avoid:** accept it; WebVTT requires escaped `&` (`&amp;`) so valid files are unaffected. Do not add a custom unescaper. Not worth a test beyond `&amp;`.

### Pitfall 7: Real-data test that breaks when `data/` grows
**What goes wrong:** asserting the number of files in `data/`.
**How to avoid:** the real-file test reads the one named file only, `DATA_DIR / "2026-11-17-incident-retro.vtt"`.

## Code Examples

### Sample for unit tests (every detail in one string)
```python
# Built from explicit pieces so trailing spaces / blank-ish lines survive editors.
SAMPLE = "\n".join([
    "WEBVTT - Demo",
    "Kind: captions",
    "",
    "STYLE",
    "::cue { color: red }",
    "",
    "NOTE this is a comment",
    "00:00:01.000 --> 00:00:02.000",       # inside NOTE: must NOT become a cue
    "",
    "cue-1",
    "01:02.500 --> 01:04.000 align:start position:10%",
    "<v.loud Ann &amp; Bo>Hi <b>there</b>, <c.y>y</c> <00:00:03.000>z &lt;ok&gt;",
    "second line",
    "",
    "00:00:05.000 --> 00:00:06.000",
    "No voice here",
    "",
    "00:00:07.000 --> 00:00:08.000",
    "<v Zed></v>",                          # empty cue: skipped
])
# expected utterances:
#   Utterance("Ann & Bo", 62, "Hi there, y z <ok> second line")
#   Utterance("Unknown", 5, "No voice here")
```
Prototype output for the equivalent input confirmed these values (plus `100:00:01.250` -> 360001 and `<v>nospace` -> `Unknown`).

### Same shape as txt (acceptance check 3)
```python
vtt = "WEBVTT\n\n00:00:04.000 --> 00:00:05.000\n<v Priya>Hi.\n\n00:01:02.500 --> 00:01:03.000\n<v Omar>Note: colon.\n"
txt = "[00:00:04] Priya: Hi.\n[00:01:02] Omar: Note: colon.\n"
assert parse_vtt(vtt) == parse_txt(txt)      # prototype: True (both have title None)
```
A `.txt` without a `#` line has `title is None`, so the two `Transcript` values are equal. Also assert `isinstance(..., Transcript)`, `type(u.start_seconds) is int`, `isinstance(u.speaker, str) and u.speaker` for the real `.vtt`, mirroring [VERIFIED: tests/test_ingest_txt.py:71-76].

### Real sample (spec scenario, acceptance check 1)
[VERIFIED: data/2026-11-17-incident-retro.vtt read this session; `file` says "ASCII text"]
Header `WEBVTT`, then 6 cues, each `<v Name>text` with no closing tag. Prototype result:

| # | speaker | start_seconds | text starts with |
|---|---------|---------------|------------------|
| 0 | Priya | 4 | `This is the retro for the outage on November 15th.` |
| 1 | Omar | 13 | `The database ran out of connections.` |
| 2 | Priya | 24 (from 24.500) | `Why did the alert fire so late?` |
| 3 | Omar | 33 (from 33.500) | `The alert watched CPU, not the connection pool.` |
| 4 | Anna | 46 | `Customers on the status page saw nothing for 20 minutes.` |
| 5 | Priya | 58 (from 58.500) | `Action items: Omar fixes the batch job to reuse a pool, adds the alert.` |

Speakers in order: `Priya, Omar, Priya, Omar, Anna, Priya` (three distinct speakers). The planner should assert full text for at least the first and last utterance and `len == 6`.

## State of the Art

Not applicable: stdlib parsing of a small, stable W3C format (WebVTT, W3C Candidate Recommendation). No deprecations involved.

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | The `WEBVTT` header is not required; a file without it is parsed leniently (cues still read) | Edge-case table | Low. Spec is silent. If strictness is wanted, raise `ValueError`; one test either way |
| A2 | Whitespace-only lines count as blank (block separators), as in `parse_txt` which strips lines | Pattern 1 | Low. Strict WebVTT treats only empty lines as separators; real exporters emit empty lines |
| A3 | A cue with several `<v>` spans gives ONE utterance: first voice is the speaker, all text kept | Edge-case table | Medium for real-world data (misattribution), none for the sample. Splitting per voice is a new ticket |
| A4 | Multi-line payload is joined with a single space | Edge-case table | Low. Spec silent; matches single-line txt text and the chunker's space join |
| A5 | Empty cues (no text after tag stripping) are skipped | Edge-case table | Low. Matches Phase 2 decision for txt |
| A6 | Timestamp fields are not range-checked (`00:99:99.000` accepted) | Edge-case table | Low. Mirrors txt A4 |
| A7 | `html.unescape` is acceptable for entity decoding despite legacy no-semicolon names | Pitfall 6 | Low. Verified output; valid VTT escapes `&` |
| A8 | PyPI WebVTT packages were not evaluated; rejection rests on the stdlib-only rule | Alternatives | Low |

A1-A6 are spec gaps the planner should pin with one test each, so each choice is visible and not accidental.

## Open Questions

1. **Should a missing `WEBVTT` header raise?**
   - What we know: spec silent; ING-001 skips bad lines without failing.
   - Recommendation: lenient (A1). `read_vtt_dir` in IDX-001 only picks `.vtt` names, so a wrong file is not a realistic input here.
2. **Multiple voices in one cue (A3).**
   - Recommendation: keep one utterance; open a new ticket if real data needs splitting.

## Runtime State Inventory

Not a rename/refactor/migration phase. Omitted.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| uv | install/test/lint | yes | 0.13.8 | — |
| Python | runtime | yes | 3.12.16 (via `uv run`) | — |
| pytest | tests | yes | 9.2.0 | — |
| ruff | lint | yes | 0.17.6 | — |

Baseline this session: `uv run pytest -q` -> `42 passed`; `uv run ruff check .` -> `All checks passed!`; `git status` clean. No network needed at run time. **Missing dependencies:** none.

## Validation Architecture

`workflow.nyquist_validation` is `true`. [VERIFIED: .planning/config.json `"nyquist_validation": true`]

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 9.2.0 |
| Config file | `pyproject.toml` -> `[tool.pytest.ini_options]` `testpaths = ["tests"]` |
| Quick run command | `uv run pytest tests/test_ingest_vtt.py -q` |
| Full suite command | `uv run pytest && uv run ruff check .` |
| Lint | `uv run ruff check .` (line-length 100) |

### Phase Requirements -> Test Map (acceptance checks)

Test names are suggestions; the planner may rename them. File for all rows: `tests/test_ingest_vtt.py` (Wave 0).

| Req ID | Behavior (acceptance check) | Test Type | Automated Command | File Exists? |
|--------|-----------------------------|-----------|-------------------|-------------|
| ING-002 | Spec scenario: `read_vtt(data/2026-11-17-incident-retro.vtt)` -> first utterance `Priya`, start 4; 6 utterances; speakers `Priya, Omar, Priya, Omar, Anna, Priya`; fractional starts 24/33/58; `title is None` | integration (real file) | `uv run pytest tests/test_ingest_vtt.py::test_incident_retro_scenario -q` | Wave 0 |
| ING-002 | Check 1: sample with several speakers gives expected speakers and text (`parse_vtt` string sample) | unit | `... ::test_several_speakers_and_text -q` | Wave 0 |
| ING-002 | Check 2: cue without `<v>` -> speaker `Unknown`, text kept | unit | `... ::test_cue_without_voice_tag_is_unknown -q` | Wave 0 |
| ING-002 | Check 3: equivalent `.vtt` and `.txt` give equal `Transcript`; real vtt has `int` start, non-empty `str` speaker/text | unit + real file | `... ::test_same_shape_as_txt -q` | Wave 0 |
| ING-002 | Check 4: `<v Name>text</v>` -> speaker `Name`, text without markup; unclosed form too | unit | `... ::test_voice_tag_speaker_and_text -q` | Wave 0 |
| ING-002 | Existing txt tests still pass | regression | `uv run pytest tests/test_ingest_txt.py -q` | exists |
| ING-002 | Start time: `00:00:04.000`->4, `01:02.500`->62 (no hours), `01:00:00.000`->3600, `00:00:24.999`->24 (truncate) | unit | `... ::test_start_time_truncates_and_short_form -q` | Wave 0 |
| ING-002 | Header with trailing text, identifiers, NOTE/STYLE/REGION blocks (incl. timing-like line inside NOTE) produce no utterances | unit | `... ::test_header_identifier_and_meta_blocks -q` | Wave 0 |
| ING-002 | Multi-line payload joined with a space; cue settings ignored | unit | `... ::test_multiline_text_and_settings -q` | Wave 0 |
| ING-002 | Voice classes `<v.loud Name>`; other tags (`<b>`, `<i>`, `<c.x>`, `<00:00:03.000>`) stripped | unit | `... ::test_classes_and_inline_tags -q` | Wave 0 |
| ING-002 | Entities: `&amp;` in text and in speaker, `&lt;ok&gt;` kept as text, tags stripped before decoding | unit | `... ::test_entities_decoded_after_tag_strip -q` | Wave 0 |
| ING-002 | Empty cues (no payload, `<v Zed></v>`) skipped; `<v>` with no name -> `Unknown` | unit | `... ::test_empty_cue_skipped_and_nameless_voice -q` | Wave 0 |
| ING-002 | Cue order kept (out-of-order times not sorted); CRLF and CR give the same result as LF | unit | `... ::test_cue_order_and_line_endings -q` | Wave 0 |
| ING-002 | Malformed timing lines (`1:00:00.000 --> ...`) skipped without failing | unit | `... ::test_malformed_cue_skipped -q` | Wave 0 |
| ING-002 | Adversarial long lines parse in < 1 s: `"<v"+"."*20000`, `"<v"+" "*20000`, `"<a "*20000`, timing line with 20000 spaces | unit (perf) | `... ::test_adversarial_lines_are_fast -q` | Wave 0 |
| ING-002 | `read_vtt` strips a BOM; invalid UTF-8 raises `UnicodeDecodeError` | unit (`tmp_path`) | `... ::test_bom_is_stripped`, `... ::test_invalid_utf8_raises -q` | Wave 0 |

Each acceptance bullet of the brief maps to at least one row: check 1 (rows 1-2), check 2 (row 3), check 3 (row 4), check 4 (row 5), existing txt tests (regression row).

Negative proof for the planner (so tests are not vacuous): temporarily break the voice regex to the nested form and confirm `test_adversarial_lines_are_fast` fails or hangs; change truncation to `round` and confirm the start-time test fails. Revert afterwards.

### Sampling Rate
- **Per task commit:** `uv run pytest tests/test_ingest_vtt.py tests/test_ingest_txt.py -q`
- **Per wave merge:** `uv run pytest && uv run ruff check .`
- **Phase gate:** full suite green and ruff clean before `/gsd-verify-work`

### Wave 0 Gaps
- [ ] `tests/test_ingest_vtt.py` — covers all ING-002 rows above
- [ ] `src/mnv/ingest.py` — gains `parse_vtt`, `read_vtt` (implementation task)
- No framework install, no `conftest.py`: use `tmp_path` and `DATA_DIR = Path(__file__).resolve().parent.parent / "data"` as `tests/test_ingest_txt.py` does [VERIFIED: tests/test_ingest_txt.py:13].

## Security Domain

`security_enforcement` is `true`, `security_asvs_level` 1. [VERIFIED: .planning/config.json]

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | — (local library, no users) |
| V3 Session Management | no | — |
| V4 Access Control | no | — |
| V5 Input Validation | yes | Anchored `fullmatch` regexes with no nested quantifiers; non-matching blocks skipped; no `eval`/`exec`; adversarial-line perf tests |
| V6 Cryptography | no | — |

### Known Threat Patterns for this stack

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Regex DoS on a crafted cue line (measured: the nested voice regex did not finish within 10 s) | Denial of service | Non-nested pattern in Pitfall 1; perf test with `elapsed < 1.0` |
| Entity expansion | Denial of service | None needed: `html.unescape` is linear and does not expand recursively |
| Malformed bytes | Denial of service | `UnicodeDecodeError` surfaces to the caller, not swallowed |
| Path traversal | Information disclosure | `read_vtt` reads only the one path the caller passes; no directory walk in this phase |

No network, no secrets, no new dependencies.

## Project Constraints (from CLAUDE.md)

[VERIFIED: CLAUDE.md read this session]
- Commands: install `uv sync`; tests `uv run pytest`; lint `uv run ruff check .`.
- "Keep it small and deterministic: no API keys, no network calls, no embeddings."
- "Every change comes with tests. Never skip or weaken a test." Existing txt tests must not be edited to pass.
- "Do only what the ticket asks. Put extra ideas in a new ticket." (no `read_vtt_dir`, no per-voice splitting, no float times)
- PRs and code comments in English.
- Requirement text lives only in `openspec/`; GSD never edits `openspec/`. PLAN.md and code comments reference `ING-002` and the spec path instead of rewording it (this file quotes the spec only for the planner).
- `/gsd-plan-phase`: list in `<canonical_refs>`: `openspec/changes/add-search-core/proposal.md`, the ingest delta spec `openspec/changes/add-search-core/specs/ingest/spec.md`. There is no `design.md` in this change [VERIFIED: `ls openspec/changes/add-search-core` -> `proposal.md`, `specs`, `tasks.md`].
- Do not run `openspec archive` in this phase (after the milestone PR merges).
- Ruff line-length 100 [VERIFIED: pyproject.toml `line-length = 100`].
- No `.claude/skills` or `.agents/skills` directory exists in this repo.

## Sources

### Primary (HIGH confidence)
- `openspec/changes/add-search-core/specs/ingest/spec.md`, `.../index/spec.md`, `.../search/spec.md`, `proposal.md`, `tasks.md` (read this session)
- `src/mnv/ingest.py`, `src/mnv/chunking.py`, `tests/test_ingest_txt.py`, `data/2026-11-17-incident-retro.vtt`, `pyproject.toml`, `.planning/config.json`, `CLAUDE.md` (read this session)
- `.planning/phases/02-read-txt-transcripts-ticket-2-ing-001/02-RESEARCH.md`, `02-REVIEW.md` (patterns reused)
- Prototype parser + probes run this session (scratchpad, `uv run python`): sample counts, edge-case table, regex timing measurements

### Secondary (MEDIUM confidence)
- W3C WebVTT spec, https://www.w3.org/TR/webvtt1/ (first ~100k characters fetched: header, timestamps, cue syntax, NOTE/STYLE/REGION, voice tag, escaping, line terminators). The parsing algorithm section (after that offset) was not read; the lenient block parser does not depend on it. [CITED: https://www.w3.org/TR/webvtt1/]

### Tertiary (LOW confidence)
- none

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH - stdlib only, tooling versions checked this session.
- Architecture: HIGH - small pure-function design; prototype run on the real sample and edge cases.
- Pitfalls: HIGH - the regex hang was reproduced and the fix measured.

**Research date:** 2026-12-06
**Valid until:** 2027-01-05 (stable; invalidated only if the ING-002 spec or the sample `.vtt` changes)
