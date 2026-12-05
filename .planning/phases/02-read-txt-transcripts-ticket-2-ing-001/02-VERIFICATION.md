---
phase: 02-read-txt-transcripts-ticket-2-ing-001
verified: 2026-12-05T19:48:16Z
status: passed
score: 9/9 must-haves verified
covered_files:
  - ".planning/phases/02-read-txt-transcripts-ticket-2-ing-001/02-01-PLAN.md"
  - ".planning/phases/02-read-txt-transcripts-ticket-2-ing-001/02-01-SUMMARY.md"
  - "src/mnv/ingest.py"
  - "tests/test_ingest_txt.py"
covered_digest: "v4:sha256:a6e64f3e55ecbec59beaf4b9ba01644bb4a57d3e3faaae3b88bf4216187ab3d8"
behavior_unverified: 0
overrides_applied: 0
---

# Phase 2: Read .txt transcripts (ticket 2, ING-001) Verification Report

**Phase Goal:** Read the plain-text transcripts in data/ into utterances with speaker, start seconds and text (ING-001)
**Requirement source:** `openspec/changes/add-search-core/specs/ingest/spec.md` (Requirement ING-001 and its scenario). There is no `openspec/specs/` directory.
**Verified:** 2026-12-05T19:48:16Z
**Status:** passed
**Re-verification:** No (initial verification)

## Goal Achievement

### Ticket Acceptance Criteria

| # | Criterion | Status | Evidence |
|---|-----------|--------|----------|
| 1 | Each utterance line yields one record with speaker, start_seconds and text | VERIFIED | `src/mnv/ingest.py:12-16` frozen dataclass `Utterance(speaker: str, start_seconds: int, text: str)`; one `append` per matching line at `ingest.py:37-46`. Tests: `test_data_dir_returns_utterances` (field types on every real record, `tests/test_ingest_txt.py:71-76`), `test_non_matching_lines_skipped`. Real data: 13 bracket lines in weekly-sync give 13 utterances; 9 bracket lines in product-review give 9 utterances (see Real-Data Run). |
| 2 | `[00:01:02] Marco: ...` gives speaker `Marco` and start seconds 62 | VERIFIED | Conversion at `ingest.py:45` (`h*3600 + m*60 + s`). `test_marco_line_gives_62_seconds` (`tests/test_ingest_txt.py:49-58`) checks the real line 5 of `data/2026-11-03-weekly-sync.txt` and a bare `[00:01:02] Marco: Hello.` string. Also `test_timestamp_and_speaker` (sample line with a second colon in the text). Independent spot-check: `Utterance('Marco', 62, 'Hello there.')`. |
| 3 | The title line (first line starting with `#`) is not returned as an utterance | VERIFIED | `ingest.py:33-35` removes line 1 when it starts with `#` and stores it as `Transcript.title`; any later `#` line fails `UTTERANCE_RE` and is skipped. Tests: `test_title_not_utterance`, `test_weekly_sync_scenario` (title `Weekly sync — 2026-11-03`, no `#` in any record), `test_later_hash_line_is_skipped`, `test_no_title`. |
| 4 | Blank lines and lines that do not match the format are skipped | VERIFIED | `ingest.py:38-40` uses `fullmatch` on the stripped line and `continue` on no match. `SAMPLE` (`tests/test_ingest_txt.py:17-30`) has an empty line, a whitespace-only line, a junk line, `[bad]`, a one-digit hour and a line with no colon. `test_non_matching_lines_skipped` asserts only the 3 valid records remain. Also `test_empty_speaker_or_text_skipped`, `test_long_line_without_colon_is_skipped`. Independent spot-check with CRLF line ends, blank lines, `[12:00]` and a later `#` line returned only the 2 valid records and raised nothing. |
| 5 | All `.txt` files in data/ are read (other file types ignored) | VERIFIED | `ingest.py:54-56` keeps entries with suffix `.txt` that are regular files, sorted by path. `test_data_dir_returns_utterances` checks both real `.txt` files are read and the `.vtt` is not. `test_dir_reads_only_txt` checks `.vtt`, `.md`, upper-case `.TXT` and a directory named `x.txt` are ignored. `test_dir_ignores_non_txt_entries_without_checking_file_type` covers the WR-01 review fix. |

### Observable Truths (ROADMAP goal, ING-001 spec and PLAN must_haves)

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | ING-001 scenario: reading `data/2026-11-03-weekly-sync.txt` gives first utterance `Anna` at 5 and title `Weekly sync — 2026-11-03` | VERIFIED | `test_weekly_sync_scenario` passes; real-data run prints the same title and first record. |
| 2 | `[00:01:02] Marco: ...` gives `Marco`, 62 | VERIFIED | Criterion 2 above. |
| 3 | Every record has exactly `speaker`, `start_seconds` (int) and `text` | VERIFIED | `Utterance.__dataclass_fields__` is `['speaker', 'start_seconds', 'text']`; `test_data_dir_returns_utterances` checks `type(start_seconds) is int`. |
| 4 | The `#` title line is never an utterance and is exposed as `Transcript.title` without `#` | VERIFIED | Criterion 3 above. |
| 5 | Blank and non-matching lines are skipped without raising | VERIFIED | Criterion 4 above. |
| 6 | Utterances come back in file order, even when timestamps are out of order | VERIFIED | `test_file_order` asserts `[62, 5, 3723]` for the sample. |
| 7 | `read_txt_dir` reads every direct `.txt` file in sorted order and ignores other entries; on data/ it returns 13 and 9 utterances | VERIFIED | Criterion 5 above and the Real-Data Run. |
| 8 | `uv run pytest` and `uv run ruff check .` pass; `pyproject.toml`, `uv.lock` and `openspec/` are unchanged | VERIFIED | 18 passed, ruff clean (see Spot-Checks). `git diff --stat 440ec75 HEAD -- pyproject.toml uv.lock openspec/ src tests data` lists only `src/mnv/ingest.py` and `tests/test_ingest_txt.py`. |
| 9 | ROADMAP goal: the plain-text transcripts in data/ are read into utterances | VERIFIED | Real-Data Run returns 2 files and 22 utterances. |

**Score:** 9/9 truths verified (0 present but behavior-unverified)

### Real-Data Run

Command (run by the verifier, from the repo root):

```
uv run python -c "from mnv.ingest import read_txt_dir; ..."   # prints per-file counts
```

Output:

```
2026-11-03-weekly-sync.txt | title= 'Weekly sync — 2026-11-03' | utterances= 13
  first: Utterance(speaker='Anna', start_seconds=5, text='Morning everyone. Three items today: the onboarding flow, the billing bug and the Q4 hiring plan.')
  last : Utterance(speaker='Anna', start_seconds=260, text='Agreed. Action items: Marco, link lifetime; Priya, billing post-mortem; me, hiring posts by Friday.')
2026-11-10-product-review.txt | title= 'Product review — 2026-11-10' | utterances= 9
  first: Utterance(speaker='Lena', start_seconds=3, text="Let's review the search feature demo. Tom, go ahead.")
  last : Utterance(speaker='Lena', start_seconds=172, text='Decision: remove the banner this week. Tom, add meeting search to the roadmap for December.')
files read: 2 total utterances: 22
data dir entries: ['2026-11-03-weekly-sync.txt', '2026-11-10-product-review.txt', '2026-11-17-incident-retro.vtt']
```

Cross-check against the raw files: weekly-sync has 14 lines (1 title + 13 lines starting with `[`); product-review has 10 lines (1 title + 9 lines starting with `[`). The counts match. The `.vtt` file is not read.

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `src/mnv/ingest.py` | `Utterance`, `Transcript`, `UTTERANCE_RE`, `parse_txt`, `read_txt`, `read_txt_dir` | VERIFIED | 56 lines, all six names defined. `verify.artifacts`: passed. |
| `tests/test_ingest_txt.py` | ING-001 unit and real-data tests | VERIFIED | 208 lines, 17 tests (16 planned + 1 regression test from the WR-01 fix). `verify.artifacts`: passed. |

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| `tests/test_ingest_txt.py` | `src/mnv/ingest.py` | `from mnv.ingest import ...` (line 11) | WIRED | `verify.key-links`: pattern found |
| `tests/test_ingest_txt.py` | `data/2026-11-03-weekly-sync.txt` | `DATA_DIR` from `Path(__file__).resolve().parent.parent` (line 13) | WIRED | `verify.key-links`: pattern found |

`mnv.ingest` has no production caller yet. This is expected: ING-003 (chunking), IDX-001 and SRCH-001 consume it in later tickets. The phase goal is the reader itself.

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
|----------|---------------|--------|--------------------|--------|
| `read_txt_dir` | `list[tuple[Path, Transcript]]` | `Path.iterdir()` + `Path.read_text(encoding="utf-8-sig")` | Yes (22 utterances from data/) | FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Full test suite | `uv run pytest -v` | `18 passed in 0.03s` (17 in `test_ingest_txt.py`, 1 in `test_package.py`) | PASS |
| Lint | `uv run ruff check .` | `All checks passed!` | PASS |
| Parser on real data/ | see Real-Data Run | 2 files, 13 + 9 = 22 utterances | PASS |
| Independent sample (CRLF, blank, junk, `[12:00]`, later `#`, colon in text) | `uv run python -c "from mnv.ingest import parse_txt ..."` | title `My title`; records `Marco/62`, `Anna/10`; no exception; `parse_txt('')` gives empty transcript | PASS |
| Phase commits exist | `gsd-tools query verify.commits 6644017 46300ba ba105e4 3cf85a7 b496be1 eca7c45 6e08049` | `all_valid: true` (7/7) | PASS |

### Probe Execution

Not applicable. The phase declares no probes and `scripts/` does not exist.

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|-------------|-------------|--------|----------|
| ING-001 | 02-01-PLAN.md | Read plain-text transcripts (`openspec/changes/add-search-core/specs/ingest/spec.md`) | SATISFIED | Format `[hh:mm:ss] Speaker: text` parsed; file order kept; first `#` line used as title; other lines skipped without failing; spec scenario passes in `test_weekly_sync_scenario`. |

No orphaned requirements. ROADMAP maps only ING-001 to phase 2.

### Decision Coverage

No CONTEXT.md - nothing to check. (`check.decision-coverage-verify`: `skipped: true`, `reason: CONTEXT.md missing`.) Status impact: none.

### Test Quality Audit

| Test File | Linked Req | Active | Skipped | Circular | Assertion Level | Verdict |
|-----------|-----------|--------|---------|----------|-----------------|---------|
| `tests/test_ingest_txt.py` | ING-001 | 17 | 0 | No | Value (`==` on full `Utterance`/`Transcript` records and exact counts) | PASS |

**Disabled tests on requirements:** 0 (grep for `pytest.mark.skip`, `unittest.skip`, `xfail` found nothing).
**Circular patterns detected:** 0. The `write_text`/`write_bytes` calls at lines 159-203 write hand-written input fixtures into `tmp_path`; they do not capture parser output. Expected values for real data are literals that match the raw lines of `data/2026-11-03-weekly-sync.txt` (independent oracle).
**Insufficient assertions:** 0.

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| (none) | - | `TBD`/`FIXME`/`XXX`/`TODO`/`HACK`/placeholder grep on `src/` and `tests/` | - | No matches |

Info-level design notes (not gaps, recorded in SUMMARY key-decisions A3-A5):

- A matching line with an empty speaker or empty text is skipped (`ingest.py:43-44`).
- Minutes and seconds are not range-checked: `[00:99:99]` gives 6039.
- The suffix match is case-sensitive, so `NOTES.TXT` is ignored. data/ has only lower-case `.txt` files.

### Human Verification Required

None. This is a foundation (core library) phase with no user-facing elements; all criteria are checked programmatically. No truth is behavior-unverified. The PLAN has no `<human-check>` blocks, 02-VALIDATION.md says "All phase behaviors have automated verification", and every SUMMARY coverage item has `human_judgment: false`.

### Gaps Summary

No gaps. The reader exists, is substantive, is covered by tests that exercise each ticket criterion, and returns 22 utterances from the two real `.txt` transcripts in data/ while ignoring the `.vtt` file.

---

_Verified: 2026-12-05T19:48:16Z_
_Verifier: Claude (gsd-verifier)_
