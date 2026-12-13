---
phase: 35-readers
verified: 2026-12-13T20:05:00Z
status: human_needed
score: 10/10 must-haves verified
covered_files:
  - ".planning/phases/35-readers/35-01-PLAN.md"
  - ".planning/phases/35-readers/35-01-SUMMARY.md"
  - ".planning/phases/35-readers/35-02-PLAN.md"
  - ".planning/phases/35-readers/35-02-SUMMARY.md"
  - ".planning/phases/35-readers/35-03-PLAN.md"
  - ".planning/phases/35-readers/35-03-SUMMARY.md"
  - ".planning/phases/35-readers/35-04-PLAN.md"
  - ".planning/phases/35-readers/35-04-SUMMARY.md"
  - ".planning/phases/35-readers/35-05-PLAN.md"
  - ".planning/phases/35-readers/35-05-SUMMARY.md"
  - ".planning/phases/35-readers/35-06-PLAN.md"
  - ".planning/phases/35-readers/35-06-SUMMARY.md"
  - ".planning/phases/35-readers/35-07-PLAN.md"
  - ".planning/phases/35-readers/35-07-SUMMARY.md"
  - ".planning/phases/35-readers/35-08-PLAN.md"
  - ".planning/phases/35-readers/35-08-SUMMARY.md"
  - "pyproject.toml"
  - "src/mnv/chunking.py"
  - "src/mnv/docx_text.py"
  - "src/mnv/index.py"
  - "src/mnv/ingest.py"
  - "src/mnv/layers.py"
  - "src/mnv/search.py"
  - "src/mnv/semantic.py"
  - "src/mnv/store.py"
  - "src/mnv/web.py"
  - "tests/fixtures/formats/document.docx"
  - "tests/fixtures/formats/numbered.srt"
  - "tests/fixtures/formats/teams.vtt"
  - "tests/fixtures/formats/turns.txt"
  - "tests/fixtures/formats/ukrainian.txt"
  - "tests/fixtures/formats/whisper.json"
  - "tests/test_ingest_captions.py"
  - "tests/test_ingest_docx.py"
  - "tests/test_ingest_formats.py"
  - "tests/test_ingest_header.py"
  - "tests/test_ingest_report.py"
  - "tests/test_ingest_segments.py"
  - "tests/test_ingest_speaker_lines.py"
  - "tests/test_null_display.py"
covered_digest: "v4:sha256:7c559baadb032fa6b4d30310a0d1c253861c5d3b83c0df3c92cf7809cc8546d2"
behavior_unverified: 0
overrides_applied: 0
deferred:
  - truth: "Source-configured format selection (a source `format` field) picks the reader"
    addressed_in: "Phase 36"
    evidence: "Phase 36 goal: deliver OpenSpec task group 5 (ticket #77); success criterion 1: verify the SRC-001 scenarios (a source MAY set `format`). 35-CLASSIFY.md: out of scope here, ticket #77."
  - truth: "`mnv add --format READER` names the reader"
    addressed_in: "Phase 36"
    evidence: "Phase 36 success criterion 4: verify the SRC-004 scenarios (`mnv add <file> [--source NAME] [--format READER]`). 35-CLASSIFY.md: out of scope here, ticket #77."
  - truth: "`mnv sync` and `mnv add` print one parse-report summary line per file"
    addressed_in: "Phase 36"
    evidence: "Phase 36 success criteria 3 and 4 (SRC-003 sync, SRC-004 add). 35-CLASSIFY.md: ticket #76 checks the report formatting through the reader interface (format_parse_report); the CLI lines belong to ticket #77."
human_verification:
  - test: "Review the 11 judgment-tier prohibitions in the 35-0x-PLAN.md frontmatter (listed under 'Prohibitions' in this report) and confirm or reject each."
    expected: "Each prohibition holds. The verifier's non-authoritative LLM-judge verdict is 'upheld' for all 11, with the evidence given per item."
    why_human: "unverified-prohibition — human review recommended. All 11 are `verification: judgment`. An unattended verify may not turn a judgment-tier prohibition green by itself (ADR-550 D4)."
  - test: "Decide whether SRT cue text should keep a complete `&amp;` as typed. Today an SRT cue `Sam: Open https://x.test/a?b=1&amp;c=2` gives the text `Open https://x.test/a?b=1&c=2` (WebVTT gives the same)."
    expected: "The owner confirms decision 35-D18 (captions decode complete references in both WebVTT and SRT), or asks for a new ticket so that SRT keeps `&amp;` as typed."
    why_human: "The ticket says only 'literal URL query text is kept'. Its failing case was the semicolon-less `&parameters=all`, which is now kept. WebVTT defines `&amp;` as an escape; SRT defines no escapes. The SRT behaviour is a product choice, not a code fact."
---

# Phase 35: Readers Verification Report

**Phase Goal:** Deliver OpenSpec task group 4 (ticket #76, the transcript readers): SRC-005 to SRC-009, ING-001 and ING-002.
**Verified:** 2026-12-13T20:05:00Z
**Status:** human_needed (complete with 11 flagged judgment-tier prohibitions and 1 owner decision on SRT `&amp;`; no gaps)
**Re-verification:** No. No `35-VERIFICATION.md` exists at HEAD. Earlier verify commits on other branches were read as background only; their must-haves were not imported.

All 10 ticket acceptance criteria are met. All 7 roadmap success criteria (SRC-005 to SRC-009, ING-001, ING-002) are met. The full suite gives `1526 passed, 4 deselected` (exit 0); `ruff check .` is clean. Behaviour was probed through the public interface (`mnv.ingest.parse_transcript_bytes`, `read_transcript`, `format_parse_report`, `mnv index`, `mnv search`, and the FastAPI app through `TestClient`) with synthetic inputs in a scratch folder that is not committed. No `-m model` test ran and no weights were downloaded.

The status is `human_needed` only because the plans carry 11 `verification: judgment` prohibitions, which an unattended verify must flag for a person, and because the SRT `&amp;` behaviour needs an owner decision.

## Goal Achievement

### Observable Truths (ticket acceptance criteria)

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | An explicit reader is honoured. Otherwise the order is DOCX, Whisper/WhisperX JSON with segments, WebVTT, numbered SRT, speaker lines (at least half of the non-blank lines), plain paragraphs. | ✓ VERIFIED | `src/mnv/ingest.py:106` `READERS` is in that order. `parse_transcript_bytes` (`ingest.py:839-857`) checks DOCX by name first, then JSON `segments`, then `_choose_reader` (`ingest.py:638-650`: `WEBVTT` first line, `<n>` then an SRT timing line, `2 * speaker_lines >= len(lines)`, else paragraphs). An unknown name raises `ValueError` (`ingest.py:839-840`). Probes: WebVTT text named `a.txt` gave `webvtt`; segments JSON named `a.txt` gave `whisper`; SRT named `a.vtt` gave `srt`; `Anna: hi` + 1 plain line (exactly half) gave `speaker-lines`; 1 of 3 gave `paragraphs`; `format="srt"` on WebVTT text gave `srt`; `format="pdf"` raised `unknown reader 'pdf'`. Tests: `tests/test_ingest_formats.py` order-conflict and explicit-choice tests (`test_each_reader_is_accepted_by_name`, `test_explicit_paragraphs_wins_over_the_webvtt_signature`, `test_docx_name_wins_over_the_content`). |
| 2 | Speaker lines follow SRC-006, the same name rule applies to a caption `Name:` prefix, and an inline clock is not a speaker. | ✓ VERIFIED | `_speaker_line` (`ingest.py:204-231`) parses `name: text`, `[name]: text`, `[name mark] text` and a leading `[mark]`/`(mark)`. `_speaker_name` (`ingest.py:186-201`) allows `SPEAKER_<digits>` or 1 to 4 words, at most 40 characters, refusing a name that is or ends in a `_RESERVED` word (`ingest.py:143-157`). The caption prefix uses the same `_speaker_name` on the first payload line only (`ingest.py:409-415`). Probes: `[SPEAKER_00]: hello` gave `SPEAKER_00`; `[Anna 0:05] hi` gave `Anna`, 5; `(01:02) Marco: ok` gave `Marco`, 62; `Action items: Omar fixes`, `Meeting notes: x`, `Project Date: x`, `[Note 0:05] hi`, a 5-word name and a 41-character name were all text. `We meet at 10:30: bring notes`, `At 10:30: go`, `Call at 9:15: ok`, `Meeting at 10:00: start` and `at 10:30:00: done` were never speakers, in TXT and in WebVTT/SRT cues, and the cue text stayed whole. In TXT, `Sam: See you soon` / `Meet at 12:30 tomorrow` / `Jo: Thanks` gave 2 utterances with line 2 appended. |
| 3 | WebVTT/SRT give speakers and start/end times. The cue ids `Date: cue-one` and `#cue-one` before a timing line are not text, speaker or title. Genuine title lines and stray text are kept. | ✓ VERIFIED | `_read_captions` (`ingest.py:435-525`) drops exactly one identifier line before each timing line (`ingest.py:490-495`; the WebVTT identifier pattern is `.+`, `ingest.py:367`). Probes with `meeting_id="meeting-76"`, LF and CRLF: each of `Date: cue-one` and `#cue-one` gave exactly `[('Sam', 1, 2.0, 'Hello')]`, header `()` and title `meeting-76`. Also `Title: x`, `# Weekly`, `Anna: hi` as ids gave the same single utterance. `# Product sync` in its own block before the cues became the header and title. A stray block before the first cue became a speakerless, untimed utterance. A stray block after a cue was appended and its line reported. Voice tags `<v.loud Tom Berg>` and `mm:ss.mmm` times worked (62 s to 65.0 s). Test: `test_webvtt_cue_identifier_is_never_header_title_text_or_speaker` in `tests/test_ingest_captions.py`. Scope note: the cue-id rule is WebVTT-only (`35-CLASSIFY.md`, ticket comment 11). In SRT only a digits line is a cue number, so with `format="srt"` a `Date: cue-one` line before a timing line stays as a speakerless utterance. Nothing is lost. |
| 4 | No lost text: equal results across encodings, appended lines with line numbers, a speakerless leading utterance, literal URL query text unchanged in WebVTT and SRT, TXT continuations counted correctly. | ✓ VERIFIED | `_decode` (`ingest.py:121-134`) accepts UTF-8 with or without BOM and UTF-16 with BOM. Lines split on CRLF/CR/LF only (`ingest.py:118`). Probes: one TXT transcript as UTF-8, UTF-8 BOM, UTF-16 LE BOM, UTF-16 BE BOM, CRLF and UTF-16 + CRLF gave equal `Transcript` objects. The same held for WebVTT and SRT. Appended lines: a stray line 7 gave `appended_lines=(7,)`. Blank-separated continuations gave `(3, 7)`. CRLF and CR-only gave physical numbers. Leading caption stray text became `(None, None, None, ...)`. URL probes in WebVTT, SRT (with and without `Name:`) and TXT: `https://x.test/a?b=1&c=2`, `?id=1&parameters=all`, `?b=1&copy=2`, `?b=1&amp=2` and `?x=1&lt=2&gt=3` stayed unchanged. Only complete, semicolon-terminated references are decoded in captions (`_REFERENCE_RE`, `ingest.py:323-325`; decision 35-D18). So `?b=1&amp;c=2` becomes `?b=1&c=2` and `&not;b` becomes `¬b` in WebVTT and SRT. TXT and DOCX keep `&amp;` as typed. This matches the committed oracle that reads `R&amp;D` as `R&D` (`tests/fixtures/formats/teams.expected.json`). See Observations. |
| 5 | Consecutive WebVTT, SRT and JSON cues with the same non-null speaker merge when the next start minus the previous end is under 2 s. | ✓ VERIFIED | `_merge_cues` (`ingest.py:528-557`, `_CUE_MERGE_GAP_MS = 2000` at `ingest.py:341`), used by captions (`ingest.py:525`) and JSON (`ingest.py:635`). Probes: a gap of 1.999 s merged; a gap of 2.000 s did not; different speakers did not; null speakers did not; an overlap merged; an SRT chain of three merged into one; JSON `S` merged at 2.9 − 1.0 = 1.9 s but not at 2.0 s, and null-speaker segments did not. |
| 6 | A 300-word unpunctuated sample keeps every word, with no speaker and no time on any utterance. | ✓ VERIFIED | `tests/fixtures/formats/ukrainian.txt`: 300 words, no punctuation characters. The reader gives `paragraphs`, 8 utterances, and words equal to the source split, all with `speaker=None` and `start_seconds=None`. Synthetic 300-word Ukrainian text as one line, as 25 lines, and as 12 blocks also kept every word in order with null speaker and time. |
| 7 | Header, title and date follow SRC-008 and ticket comment 78. | ✓ VERIFIED | The header is the lines before the first speaker line in speaker lines and DOCX (`ingest.py:243-269`, `ingest.py:808-823`). Other readers take only a `#` line (`ingest.py:280-282`, `ingest.py:479-481`). `_is_date_or_duration` (`ingest.py:714-721`) removes ISO date-time tokens and accepts a line only when each letter run is in the closed set `_DATE_OR_DURATION_WORDS` (`ingest.py:655-700`). `_title_and_date` (`ingest.py:736-766`) applies `#` line, then eligible header line, then meeting id; the date comes from the header ISO date, then the file name prefix, then the Drive time in UTC, else `None`. Probes (`<line>\nProduct sync\nSam: Hello\nJo: Hi`): `1h30`, `1 h, 30`, `1,5 h`, `45-min`, `42 min.`, `1.5 hrs.`, `2026-11-10 14:00`, `2026-11-10T14:00:00Z`, `2026-11-10T14:00:00+02:00`, `10-Nov-2026`, `about 45 minutes`, `an hour`, `approx. 1 hour`, `Date: 2026-11-10`, `Time: 10:00`, `Duration: 42 min` all gave title `Product sync`. `Meeting 2026-11-10` and `Meeting at 10:00` stayed titles. `1 hr and 30` became the title, because `and` is not in comment 78's closed list (locked decision A2). That matches the owner rule. DOCX built with python-docx: `1h30` / `Product sync` / `2026-11-10` gave title `Product sync` and date 2026-11-10. Date: the header date won over the file name. `2026-13-45` was skipped for the next valid date. `2026-11-03-weekly-sync.txt` gave 2026-11-03. A Drive time of 23:30 at −05:00 gave 2026-11-11 (UTC). With no date in any source, the date was `None`. WebVTT `WEBVTT - ...`/`Kind:` lines and a cue id `2026-11-10` stayed out of the metadata. |
| 8 | The parse report has the reader, the utterance count, the appended line numbers, the counts without a speaker and without a time, and the share with a time. Zero utterances is an error. | ✓ VERIFIED | `ParseReport` (`ingest.py:30-39`), `_report` (`ingest.py:778-788`), `format_parse_report` (`ingest.py:868-876`). Probe: `reader=speaker-lines utterance_count=3 appended_lines=(4, 6) missing_speaker=0 missing_time=1 timed_share=0.666…`, line `timed=2/3`. `EmptyTranscriptError` (`ingest.py:109-113`, raised at `ingest.py:858-861`) for: empty bytes, blank lines, NBSP/U+3000-only lines, `# Only title`, `WEBVTT` only, a NOTE-only WebVTT, `{"segments": []}`, whitespace-only segments and an SRT cue without text. |
| 9 | The existing TXT and WebVTT examples keep working (ING-001, ING-002). A missing speaker or time shows as `Unknown` and `--:--:--`. | ✓ VERIFIED | `data/2026-11-03-weekly-sync.txt`: title `Weekly sync — 2026-11-03`, first `Anna` at 5, 13 utterances. `data/2026-11-17-incident-retro.vtt`: first `Priya` at 4, header `()`, title = meeting id. Display mapping: `src/mnv/search.py:21-22,100-111`, used by `api.py:49-51,166-168`, `semantic.py:123-125`, `cli.py:294`. End to end in a scratch folder: `mnv index data` over a `.vtt` with the cue `Just text` and a paragraphs `.txt`, then `mnv search "just text"` gave `1. a, Unknown, 00:00:01`, and `mnv search zebra` gave `1. b, Unknown, --:--:--`. `TestClient`: `/api/search`, `/api/meetings/b`, `/meetings/b` and `/?q=zebra` show `Unknown` and `--:--:--`, with no `#t-0` link. Named tests passed: `test_reader_nulls_flow_from_ingest_to_semantic`, `test_real_reader_nulls_show_unknown_and_dashes_on_the_pages`, `test_real_reader_nulls_show_unknown_and_dashes`. PRC-001 screenshots: `.planning/phases/35-readers/ui-check/*.png` (search page viewed: `Unknown`, `--:--:--`). |
| 10 | Fixture tests under `tests/fixtures/formats/` check, per fixture, the reader, the utterance count, the first speaker, the first start and the words in order after removing only format syntax, speaker labels and time marks. | ✓ VERIFIED | `tests/test_ingest_formats.py:51-78` (`test_fixture_matches_its_oracle_without_a_format`) asserts the reader, the count, the first speaker, the first start and `_words(...) == oracle["words"]` for all 6 fixtures, and `test_every_reader_keeps_exactly_one_fixture` pins one fixture per reader. An independent check rebuilt the word lists from `numbered.srt`, `teams.vtt` and `whisper.json` without the reader (simple tag, number, timing and label stripping). All three matched the reader output. The DOCX words match the paragraphs in `word/document.xml` after the header and labels. |

The roadmap success criteria (SRC-005, SRC-006, SRC-007, SRC-008, SRC-009, ING-001, ING-002 scenarios) map onto truths 1-10 above. Each scenario was exercised (see Requirements Coverage), so they are not counted a second time.

**Score:** 10/10 truths verified (0 present, behavior-unverified). The 7 roadmap criteria restate the same requirements and are all covered by these 10 rows.

### Deferred Items

| # | Item | Addressed In | Evidence |
|---|------|-------------|----------|
| 1 | Source-configured format selection | Phase 36 (ticket #77) | SRC-001 ("A source MAY set `format`"), phase 36 success criterion 1 |
| 2 | `mnv add --format` | Phase 36 (ticket #77) | SRC-004 command form, phase 36 success criterion 4 |
| 3 | One parse-report summary line per file in `mnv sync` / `mnv add` | Phase 36 (ticket #77) | SRC-003 and SRC-004, phase 36 success criteria 3-4; `format_parse_report` is ready at `ingest.py:868` |

These are pending on #77, as the ticket owner decided (comment 11). They are not gaps.

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `src/mnv/ingest.py` | Six readers, choice, header/title/date, report | ✓ VERIFIED | 876 lines; `verify.artifacts` passed for all 8 plans (24/24 artifacts) |
| `src/mnv/docx_text.py` | DOCX paragraphs as lines | ✓ VERIFIED | Imported lazily at `ingest.py:816`; `python-docx==1.2.0`, `lxml` in `pyproject.toml:12,17` |
| `src/mnv/search.py` | `Unknown` / `--:--:--` display | ✓ VERIFIED | Lines 21-22, 100-111 |
| `tests/fixtures/formats/*` | 6 fixtures + 6 hand-written oracles | ✓ VERIFIED | One per reader |
| `.planning/phases/35-readers/ui-check/*.png` | PRC-001 screenshots | ✓ VERIFIED | 3 PNGs, synthetic data |

### Key Link Verification

`verify.key-links` reported "Target not referenced in source" for most links. It looks for a path string, and Python imports name modules (`mnv.search`), so the result is a tool limitation. Each link was checked by hand:

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| `api.py` | `search.py` | `display_speaker`, `format_time` | WIRED | `api.py:15,49-51,166-168` |
| `web.py` | `api.py` | result/meeting dicts | WIRED | `web.py:16`; TestClient pages show the values |
| `index.py` | `ingest.py` | `read_transcript(path, meeting_id=path.stem)` | WIRED | `index.py:15,171` |
| `store.py` | `ingest.py`, `layers.py` | `parse_transcript_bytes`, `build_meeting_layers` | WIRED | `store.py:20-21` |
| `semantic.py` | `search.py` | `display_speaker` | WIRED | `semantic.py:15,123-125` |
| `ingest.py` | `docx_text.py` | `docx_lines(raw)` | WIRED | `ingest.py:816-820` |
| `test_ingest_formats.py` | `tests/fixtures/formats/` | glob of `*.expected.json` | WIRED | `test_ingest_formats.py:22-23` |
| tests | `turns.expected.json`, `teams.expected.json`, `document.docx` | oracle compare | WIRED | `test_ingest_speaker_lines.py:45`, `test_ingest_formats.py:51`, `test_docx_text.py:24` |

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
|----------|---------------|--------|--------------------|--------|
| search/meeting pages, API | `speaker`, `time` | index JSON nulls → `display_speaker`/`format_time` | Yes (scratch index from real reader output) | ✓ FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Full suite | `uv run pytest` | `1526 passed, 4 deselected` | ✓ PASS |
| Lint | `uv run ruff check .` | `All checks passed!` | ✓ PASS |
| Reader probes, criteria 1-8 | ad-hoc Python via `parse_transcript_bytes` | as in the truths table | ✓ PASS |
| CLI null display | `mnv index data`; `mnv search ...` | `Unknown`, `--:--:--` | ✓ PASS |
| API/page null display | FastAPI `TestClient` | `Unknown`, `--:--:--`, no `#t-0` | ✓ PASS |
| Semantic/page/API nulls | 3 named tests | `3 passed` | ✓ PASS |

### Probe Execution

No `scripts/*/tests/probe-*.sh` exists and no plan declares one. Step 7c: not applicable.

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|-------------|-------------|--------|----------|
| SRC-005 | 35-02, 03, 04, 05, 07 | Reader choice | ✓ SATISFIED | Truths 1, 3, 10 |
| SRC-006 | 35-02, 04, 07 | Speaker lines | ✓ SATISFIED | Truth 2; the label-style scenario reproduced exactly |
| SRC-007 | 35-02, 03, 04, 06, 07 | No lost text | ✓ SATISFIED | Truths 4, 5, 6, 10 |
| SRC-008 | 35-02, 04, 05, 06, 07 | Header, title and date | ✓ SATISFIED | Truth 7; header-block, format-syntax and file-name-date scenarios reproduced |
| SRC-009 | 35-02, 04, 05, 06, 07 | Parse report | ✓ SATISFIED (reader part) | Truth 8; the sync/add line is deferred to phase 36 |
| ING-001 | 35-02, 05, 07 | Plain-text transcripts | ✓ SATISFIED | Truth 9; stray-line scenario (`turns.txt` line 7) |
| ING-002 | 35-01, 04, 05, 06, 07, 08 | WebVTT transcripts and null display | ✓ SATISFIED | Truths 3, 9 |

No orphaned requirements: REQUIREMENTS.md maps exactly these 7 IDs to phase 35, and every one is claimed by a plan.

### Anti-Patterns Found

No `TBD`, `FIXME`, `XXX`, `TODO` or `HACK` markers in the phase's changed `src/` and `tests/` files. No skip or xfail markers were added. One old test definition (`test_title_only_meeting_shows_no_lines`) was rewritten in place, not deleted.

### Plan truths and behaviour-dependent checks

The `must_haves.truths` blocks of all 8 plans were read. Each one maps to a row above or to a named test in the full suite, which passed. The behaviour-dependent truths of plan 35-06 (an old store is relaxed inside the write transaction, and a failed ingest rolls back with no partial rows) were run as named tests: `tests/test_store.py::test_pre_phase_store_accepts_null_rows_without_a_format_change`, `tests/test_store.py::test_failed_ingest_leaves_a_pre_phase_store_unchanged` and `tests/test_cli_ingest.py::test_bad_input_leaves_no_partial_import` (18 passed). The merge, cue-id and title rules were exercised directly by the probes. No truth is left present-but-behaviour-unverified.

### Prohibitions (judgment tier; non-authoritative LLM-judge verdicts)

Each item is flagged **unverified-prohibition — human review recommended**.

| Plan | Prohibition (short) | LLM-judge verdict | Evidence |
|------|---------------------|-------------------|----------|
| 35-01 | No fabricated speaker/time; null shown only as `Unknown` / `--:--:--`, no `#t-0` | upheld | `web.py` `meeting_href` drops the fragment for `None`; TestClient pages had no `#t-0` |
| 35-02 | No real meeting content or local paths in fixtures/tests | upheld | Fixtures read as synthetic; `tests/test_no_local_paths.py` passes |
| 35-02 | `ingest.py` stays offline and pure | upheld | Imports at `ingest.py:8-18` are standard library only; no network, subprocess or file write |
| 35-03 | DOCX fixture has no real content or docProps | upheld | `unzip -l`: only `[Content_Types].xml`, `_rels/.rels`, `word/document.xml` |
| 35-04 | No invented cue speaker | upheld | Cues without a voice tag or valid prefix gave `None` in the probes |
| 35-04 | Only known tags and complete references processed | upheld | `&parameters=all`, `&copy=2`, `I said <i love you>` kept in SRT (probe); see the `&amp;` observation |
| 35-05 | No `Unknown` or fake time in the saved index | upheld (spot) | Scratch `index.json` holds `"speaker":null`, `"speakers":[null]`, `"start_seconds":null` and no `"Unknown"`; API returned `start_seconds: null` |
| 35-06 | No `Unknown` or 0 stored in DuckDB | upheld (by test) | Named tests passed: `test_pre_phase_store_accepts_null_rows_without_a_format_change`, `test_failed_ingest_leaves_a_pre_phase_store_unchanged`, `test_bad_input_leaves_no_partial_import` (18 cases) |
| 35-07 | No source `format`, `mnv add --format` or sync/add lines added | upheld | `mnv --help` lists no `sync`/`add`; no `--format` in `cli.py` |
| 35-07 | No old test weakened | upheld (spot) | Removed asserts in `test_ingest_txt.py`/`test_ingest_vtt.py` were rewritten for `end_seconds` and `None` speakers |
| 35-08 | Screenshots synthetic, no real profile or local path | upheld | The search-page PNG shows synthetic `retro`/`notes` meetings only |

### Observations (not gaps)

1. **`&amp;` in caption URLs.** WebVTT and SRT decode complete references, so `https://x.test/a?b=1&amp;c=2` becomes `https://x.test/a?b=1&c=2`, and `&not;b` becomes `¬b`. Look-alikes without a semicolon (`&amp=2`, `&copy=2`, `&parameters=all`, the cause of the earlier verify failure) stay unchanged. This is decision 35-D18, and the committed `teams.vtt` oracle relies on it. It is right for WebVTT, where `&amp;` is the format's escape. SRT has no escape syntax, so an owner may want SRT to keep `&amp;` as typed. The ticket text did not say which; record it for the owner if it matters.
2. **Titles under the closed set.** `1h30m` (`m`), `1 hour and 30 minutes` (`and`), `14:00 UTC` (`UTC`), `Tue, 10 Nov 2026` (`Tue`) and `a 30 min call` (`call`) become titles, because those words are not in comment 78's closed list. This follows the owner rule exactly.
3. **Dotted clock as a name.** `At 10.30: bring notes` gives the speaker `At 10.30`. SRC-006 allows it: 2 words, under 40 characters, not reserved. Colon clocks are never names.
4. **WebVTT header block.** A `# Title` line inside the `WEBVTT` header block (no blank line after `WEBVTT`) is format syntax and is dropped. A `#` line in its own block is kept as the title.
5. **DOCX tables and tracked changes** are not read (decision 35-D16). SRC-005 asks only for paragraphs.
6. **SRT detection** needs the cue number as the first block. An SRT file that starts with a `#` line is read as paragraphs unless `format="srt"` is named. No words are lost.
7. **Timing-sensitive provider tests** (`tests/test_command_provider.py`) sometimes fail under load (`deferred-items.md`). They passed in this run, and they are outside this phase.

### Human Verification Required

### 1. Judgment-tier prohibitions

**Test:** Read the 11 prohibitions in the `must_haves.prohibitions` blocks of `35-01` to `35-08-PLAN.md` and the verdict table above.
**Expected:** Each one holds; the LLM-judge verdict is "upheld" for all 11.
**Why human:** These are `verification: judgment` items. An unattended verify records a non-authoritative verdict and must flag them, never pass them silently.

### 2. SRT `&amp;` decoding

**Test:** Read an SRT cue `Sam: Open https://x.test/a?b=1&amp;c=2`. Today the text is `Open https://x.test/a?b=1&c=2`.
**Expected:** The owner confirms decision 35-D18 for SRT, or opens a new ticket so that SRT keeps `&amp;` as typed.
**Why human:** The ticket says only "literal URL query text is kept". Its failing case (`&parameters=all`) is fixed. SRT has no escape syntax, so this is a product choice.

### Gaps Summary

No gaps. The 10 ticket criteria and the 7 roadmap criteria are met with code, tests and direct probes. The three command-level items belong to ticket #77 (phase 36). The status is `human_needed` only because of the 11 flagged judgment-tier prohibitions and the SRT `&amp;` owner decision.

---

_Verified: 2026-12-13T20:05:00Z_
_Verifier: Claude (gsd-verifier)_
