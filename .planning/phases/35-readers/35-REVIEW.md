---
phase: 35-readers
reviewed: 2026-12-13T18:30:07Z
depth: standard
files_reviewed: 18
files_reviewed_list:
  - src/mnv/ingest.py
  - src/mnv/docx_text.py
  - src/mnv/web.py
  - src/mnv/api.py
  - src/mnv/search.py
  - src/mnv/index.py
  - src/mnv/chunking.py
  - src/mnv/layers.py
  - src/mnv/semantic.py
  - src/mnv/store.py
  - pyproject.toml
  - tests/fixtures/formats/teams.vtt
  - tests/fixtures/formats/teams.expected.json
  - tests/fixtures/formats/numbered.srt
  - tests/test_ingest_formats.py
  - tests/test_ingest_speaker_lines.py
  - tests/test_ingest_captions.py
  - tests/test_ingest_vtt.py
findings:
  critical: 0
  warning: 5
  info: 5
  total: 10
  necessity: 0
status: issues_found
---

# Phase 35: Code Review Report

**Reviewed:** 2026-12-13T18:30:07Z
**Depth:** standard
**Files Reviewed:** 18
**Status:** issues_found

## Summary

Scope: the transcript readers in `src/mnv/ingest.py` and `src/mnv/docx_text.py`, and the null speaker and time display path through `index.py`, `search.py`, `api.py`, `web.py`, `layers.py`, `semantic.py` and `store.py`. The full test suite passes (1478 passed). Every Warning was reproduced by calling `parse_transcript_bytes`, `docx_lines`, `index_folder` or `store.ingest` directly.

The main risks are lost or misattributed text in edge cases that the tests do not cover:
- caption cues with no blank line between them;
- prose lines that contain `-->`;
- whitespace-only files.

`docx_text.py` also breaks its own "raises ValueError" contract on malformed packages.

No XSS was found in `web.py`. The page escapes every value (title, speaker, time, text, snippet and the echoed query). `data-seconds` holds a validated non-negative int. `meeting_href` quotes the id with `safe=''` and the result is escaped again in the attribute. `Unknown` and `--:--:--` are produced only in display code (`search.display_speaker` and `format_time`), and the data keeps null, as ING-002 requires.

Reachability: `mnv index` and `mnv ingest` collect only `.txt` and `.vtt` files (`src/mnv/index.py:29`). The reader is then chosen by content. So the WebVTT, SRT, Whisper JSON, speaker-lines and paragraphs readers can all be reached today through a `.txt` or `.vtt` file. Only the DOCX reader cannot, because it is chosen by the `.docx` name. The brief puts the source commands (ticket #77) out of scope.

Removed assertions in the pre-existing tests were checked. Each one was replaced by an assertion of the new ING-002 null semantics. No test was skipped or weakened. OpenAI provider code in `store.py` and `semantic.py` belongs to other phases and was reviewed only on the null-display paths. The listed test files were sampled for pinned behaviour, not read line by line.

## Narrative Findings (AI reviewer)

## Warnings

### WR-01: A second cue without a blank line before it is merged into the previous cue, so the speaker and time are wrong

**File:** `src/mnv/ingest.py:450-474`
**Issue:** `_read_captions` uses only the first timing line in a block (`at = next(...)`) and takes every later line of the block as payload (`block[at + 1 :]`). When two cues are not separated by a blank line, the second cue's timing line, its SRT number and its `Name:` prefix all become text of the first cue. Results:
- the second speaker's words are attributed to the first speaker;
- the second cue's start and end times are lost;
- the timing syntax is indexed as words.

Reproduced:
- `WEBVTT\n\n00:01.000 --> 00:02.000\nAnna: Hello\n00:03.000 --> 00:04.000\nBob: World` gives one utterance, `Utterance('Anna', 1, 'Hello 00:03.000 --> 00:04.000 Bob: World', 2.0)`.
- The SRT equivalent gives `'Hello 2 00:00:03,000 --> 00:00:04,000 World'`.

The SRT case is reachable today: a `.txt` file whose first lines are `1` and an SRT timing line is read with the SRT reader. The WebVTT parsing algorithm ends cue text at any line that contains `-->`, so the WebVTT input above is two cues. The code is also inconsistent with itself: `add_stray` drops `-->` lines as syntax, but the payload path keeps a valid timing line as words.
**Fix:** Split each block at every line that fullmatches `dialect.timing`, not only at the first one. For SRT, treat a digits-only line directly before a later timing line as that cue's number. Sketch:
```python
timing_rows = [k for k, (_, line) in enumerate(block) if dialect.timing.fullmatch(line)]
for i, at in enumerate(timing_rows):
    end = timing_rows[i + 1] if i + 1 < len(timing_rows) else len(block)
    if (i + 1 < len(timing_rows) and not dialect.webvtt
            and dialect.identifier.fullmatch(block[end - 1][1])):
        end -= 1  # the SRT number of the next cue
    payload = [line for _, line in block[at + 1 : end]]
    ...
```
Add a test for both dialects.

### WR-02: A prose line that contains `-->` is silently dropped and not reported (SRC-007, SRC-009)

**File:** `src/mnv/ingest.py:427-433`
**Issue:** `add_stray` drops every stray line where `"-->" in line`. Plan decision 35-D15 meant to drop broken timing lines, and the tests pin only timing-shaped lines (`tests/test_ingest_captions.py:322`, `tests/test_ingest_vtt.py:448`). But the check also removes ordinary prose. `WEBVTT\n\n00:01.000 --> 00:02.000\nhi\n\nprices --> up today\n` gives `[Utterance(None, 1, 'hi', 2.0)]` with `appended_lines == ()`. The words `prices up today` are gone, and the parse report does not show it. The SRT reader behaves the same. SRC-007 says such a line SHALL be appended. SRC-009 says it SHALL be listed. A plan decision cannot override that. The same text inside a cue payload (`A --> B`) is kept, so the behaviour depends on where the line happens to be.
**Fix:** Drop a stray line only when it looks like a timing line, for example when time-like tokens sit around the arrow:
```python
_BROKEN_TIMING_RE = re.compile(r"[0-9:.,]+[ \t]*-->(?:[ \t]*[0-9:.,]+)?(?:[ \t].*)?")
... if not _BROKEN_TIMING_RE.fullmatch(line) and (text := _caption_text(line, dialect))
```
Keep every other line as stray text and report its number. The existing malformed-timing tests stay green, because all their dropped lines are timing-shaped. Add a test with a prose `-->` line.

### WR-03: A file with only Unicode whitespace is accepted as a meeting with blank text (SRC-009)

**File:** `src/mnv/ingest.py:133-134` (also `225-231`, `263-285`); downstream `src/mnv/index.py:179-186` and `src/mnv/store.py:176`
**Issue:** `_blank` strips only space and tab. A line that holds only U+00A0 (NBSP), U+3000 or other Unicode whitespace therefore counts as non-blank. The paragraphs reader then makes an utterance whose text is only whitespace, so `EmptyTranscriptError` is never raised. `parse_transcript_bytes(" \n　\n".encode())` returns `Utterance(None, None, '\xa0 　')`.

This was reproduced with `index_folder` on a folder holding `a.txt` (one real line) and such a `b.txt`. The index has a meeting `b` with 0 chunks. `GET /api/meetings/b` returns 200 with one utterance of blank text, and the web page renders it. That is the "empty meeting" that SRC-009 forbids.

In `store.py`, `build_layers` raises later. Line 176 is `detail = "cannot build layers" if transcript.utterances else "no nonblank utterances"`. Readers now always return at least one utterance, so the `else` branch can no longer be reached, and the user sees the misleading "cannot build layers". In speaker-lines files the same lines are appended as whitespace and listed in `appended_lines`.
**Fix:** After reading, drop every utterance whose `text.strip()` is empty, and raise `EmptyTranscriptError` when none remain. Alternatively, define blank as `not line.strip()`. Line numbers do not change, because `_numbered_lines` numbers lines before it filters them. Then simplify `store.py:176`. Add tests for NBSP-only and U+3000-only files.

### WR-04: Malformed DOCX packages raise AttributeError instead of the promised ValueError

**File:** `src/mnv/docx_text.py:30-40`
**Issue:** The docstring and `parse_transcript_bytes` promise `ValueError("cannot read the file as DOCX")` for bytes that are not a readable DOCX. The `except` tuple misses errors that python-docx raises on well-formed XML with the wrong structure. Reproduced with a valid package:
- `word/document.xml` as `<w:document/>` (no `w:body`) raises `AttributeError: 'NoneType' object has no attribute 'p_lst'`;
- a root that is not `w:document` raises `AttributeError: 'lxml.etree._Element' object has no attribute 'body'`.

Callers catch only `ValueError` and `OSError` (`src/mnv/index.py:172-178`, `src/mnv/store.py:164-171`). The CLI catches only the error types listed at `src/mnv/cli.py:183`. A crafted `.docx` therefore ends in a traceback. No shipped command reads `.docx` yet, which is why this is a Warning and not Critical. It becomes reachable as soon as ticket #77 wires sources.
**Fix:**
```python
    except (
        zipfile.BadZipFile, KeyError, ValueError, AttributeError, TypeError,
        etree.XMLSyntaxError, PackageNotFoundError,
    ) as error:
        raise ValueError(_NOT_DOCX) from error
```
Add a test for a `document.xml` with no body.

### WR-05: Whisper times have no upper bound, so one bad segment fails the whole store ingest

**File:** `src/mnv/ingest.py:531-546`
**Issue:** `_json_ms` accepts any finite non-negative float. The WebVTT and SRT readers bound hours to 9 digits on purpose (lines 291-300), but JSON has no bound. Content-based choice routes a `.txt` file that holds Whisper JSON to the Whisper reader, so `mnv index` and `mnv ingest` reach this path today. Reproduced with `{"segments":[{"text":"hello there","start":1e300,"end":1e300}]}` in `a.txt`:
- `store.ingest` fails with `StoreError: cannot write layer store ...`. The cause is DuckDB `InvalidInputException: Python integer too large for 128-bit integer type`. The whole transaction is rolled back, and the message does not name the bad file.
- `index_folder` succeeds and stores a start of about 10^300. `/api/search` then returns a 300-digit `start_seconds` and an equally long `time`.
**Fix:** Treat times above a cap that matches the caption readers as bad times (the text is kept, with no time):
```python
_MAX_SECONDS = 999_999_999 * 3600  # same bound as the 9-digit caption hours
...
if not math.isfinite(milliseconds) or seconds < 0 or seconds > _MAX_SECONDS:
    return None
```

## Info

### IN-01: A UTF-32 BOM is decoded as UTF-16 and gives garbage text

**File:** `src/mnv/ingest.py:126-130`
**Issue:** The UTF-32-LE BOM `FF FE 00 00` starts with the UTF-16-LE BOM. A UTF-32 file therefore decodes "successfully" as UTF-16 into text full of NUL characters. `"Anna: hi\n".encode("utf-32")` gives a paragraphs utterance `'\x00A\x00n\x00n\x00a...'`. The docstring says anything else is strict UTF-8 and should raise.
**Fix:** Check `codecs.BOM_UTF32_LE` and `codecs.BOM_UTF32_BE` first, and either decode as `utf-32` or raise `ValueError`.

### IN-02: The SRT tag pattern removes free text that looks like a tag with words

**File:** `src/mnv/ingest.py:309`
**Issue:** `_SRT_TAG_RE` (`</?(?:i|b|u|font)(?:\s[^<>]*)?>`) matches `<i love you>` or `<b careful here>`. SRT does not escape `<`, so the words inside are lost: `x <i love you> y` becomes `x y`. The tests pin `1<2` and autolinks as kept, but not this shape.
**Fix:** For SRT, accept only bare `<i>`, `<b>` and `<u>`, and `<font ...>` with attribute syntax (`\s+[a-z]+=`).

### IN-03: In a DOCX, one late `Label: text` paragraph turns all earlier prose into header, and nothing stores the header

**File:** `src/mnv/ingest.py:753-768`
**Issue:** `_read_docx` runs the speaker-lines rule when at least one speaker line exists, with no at-least-half threshold. `35-07-SUMMARY.md` records this as a deliberate deviation from 35-D13, because the threshold would break the `document.docx` oracle. The code follows the literal SRC-008 text: the lines before the first speaker line are header.

But `index.py` and `store.py` never read `transcript.header`, so the header text never reaches search, the API or the meeting page. Reproduced: a DOCX with 10 prose paragraphs and a final `Next steps: Anna sends the contract.` gives a 10-line `header`, one utterance (`speaker='Next steps'`), and a title equal to the first prose paragraph. Meeting-notes documents that end with "Next steps:", "Owner:" or "Decision:" would lose nearly all their content from search. No shipped command reads `.docx` yet.
**Fix:** This needs an owner decision or a new ticket, not a code change in this phase. Either persist `header` in the index and the store (SRC-008 says it is "stored as metadata"), or change the DOCX header rule in the spec.

### IN-04: DOCX tables and tracked insertions are dropped with no sign in the parse report

**File:** `src/mnv/docx_text.py:9-10, 31-32`
**Issue:** Decision 35-D16 documents this limitation. It was reproduced: a table cell `Bob: table text` and a run inside `w:ins` both disappear. The parse report gives no hint that content was skipped, which makes the SRC-007 guarantee hard to trust for DOCX.
**Fix:** Track it in a new ticket, as the plan suggests. Meanwhile, consider counting the skipped table and `w:ins` paragraphs and showing the count in the report.

### IN-05: `lxml` is imported directly but is not a declared dependency

**File:** `src/mnv/docx_text.py:18`, `pyproject.toml:7-19`
**Issue:** `from lxml import etree` relies on `lxml` arriving through `python-docx`. `uv.lock` pins it only by transitive resolution. If python-docx changes that dependency, the import breaks.
**Fix:** Add `lxml` to `[project] dependencies`.

---

_Reviewed: 2026-12-13T18:30:07Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
