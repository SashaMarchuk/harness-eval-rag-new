---
phase: 37-wire-readers-into-sync-and-add
verified: 2026-12-14T01:32:08Z
status: human_needed
score: 33/35 must-haves verified (10/10 acceptance criteria; 2 backstop truths routed to human review)
covered_files:
  - .planning/phases/37-wire-readers-into-sync-and-add/37-01-PLAN.md
  - .planning/phases/37-wire-readers-into-sync-and-add/37-01-SUMMARY.md
  - .planning/phases/37-wire-readers-into-sync-and-add/37-02-PLAN.md
  - .planning/phases/37-wire-readers-into-sync-and-add/37-02-SUMMARY.md
  - .planning/phases/37-wire-readers-into-sync-and-add/37-03-PLAN.md
  - .planning/phases/37-wire-readers-into-sync-and-add/37-03-SUMMARY.md
  - README.md
  - src/mnv/cli.py
  - src/mnv/config.py
  - src/mnv/docx_text.py
  - src/mnv/sources.py
  - src/mnv/upload.py
  - tests/conftest.py
  - tests/test_cli_add.py
  - tests/test_cli_sync.py
  - tests/test_docx_text.py
  - tests/test_gdrive.py
  - tests/test_ingest_docx.py
  - tests/test_sources_config.py
covered_digest: "v4:sha256:5b80ca46d2a85b94fd1782559e00f76b897674a29c07ed22466ae4e155ab7012"
behavior_unverified: 0
overrides_applied: 0
human_verification:
  - test: "Prohibition 37-01/SRC-005 (judgment): MUST NOT silently fall back to a different reader when --format or a source format names one."
    expected: "A named reader reads the file or the file is refused. LLM-judge verdict (non-authoritative): HOLDS. ingest.py:856 uses the named format and never calls _choose_reader; ingest.py:848-849 refuses non-Whisper text for format whisper; ingest.py:841 sends format docx to the DOCX reader. Tests: test_cli_add.py::test_add_unreadable_bytes_are_refused, test_cli_sync.py::test_sync_docx_format_on_a_text_file_is_an_error_line. Smoke: format paragraphs on document.docx gave an error line, not reader=docx."
    why_human: "unverified-prohibition, human review recommended. Judgment-tier prohibition; an unattended verify may not resolve it alone."
  - test: "Prohibition 37-01/SRC-009 (judgment): MUST NOT print transcript text in a parsed line or in a refusal reason."
    expected: "LLM-judge verdict (non-authoritative): HOLDS. format_parse_report (ingest.py:868-876) prints only the reader, counts and line numbers. Every explicit raise site gives a fixed text: ingest.py:626, 840, 849, 861 and docx_text.py:22/56. parse_error_reason passes any other ValueError text through, so an unseen raise site in a library could still leak text. A UnicodeDecodeError becomes a fixed reason (sources.py:78-83). Refusals name the file path, not its content."
    why_human: "unverified-prohibition, human review recommended. Judgment-tier prohibition."
  - test: "Prohibition 37-02/SRC-009 and 37-03/SRC-009 (judgment): MUST NOT hide a folder or Drive file the reader cannot read."
    expected: "LLM-judge verdict (non-authoritative): HOLDS. sources.py:399-404 and 478-483 append an error line naming the file; SyncResult.failed (sources.py:49-50) makes exit 1. Tests: test_cli_sync.py::test_sync_suffix_edges, ::test_sync_undecodable_file_is_an_error_line, test_gdrive.py::test_drive_file_without_utterances_is_an_error_line."
    why_human: "unverified-prohibition, human review recommended. Judgment-tier prohibition."
  - test: "Prohibition 37-02/SRC-009 values (judgment): MUST NOT delete, mark removed or give a new meeting id to an existing meeting because its file now fails to read."
    expected: "LLM-judge verdict (non-authoritative): HOLDS. _mark_error (sources.py:305-311) only sets status error and last_sync. Tests: test_cli_sync.py::test_sync_file_that_becomes_empty_keeps_its_row (sha256, meeting_id, cache_path and first_sync unchanged, no removed line) and the third sync in test_gdrive.py::test_drive_file_without_utterances_is_an_error_line."
    why_human: "unverified-prohibition, human review recommended. Judgment-tier prohibition."
  - test: "Backstop truths 37-01 (SRC-004 concurrency) and 37-02 (SRC-009 concurrency): an interrupted or parallel mnv add or mnv sync leaves no partial row or cache file for a file that failed to read."
    expected: "Code order supports it. upload.py:71-74 refuses before open_manifest at upload.py:77, and sources.py:398 and 473 parse before _record. No test interrupts or runs two commands in parallel. The phase-36 database-is-locked gap is unchanged."
    why_human: "insufficient_spec. A backstop truth needs a held-out or property test, or observed behaviour. Presence and wiring do not qualify."
---

# Phase 37: Wire readers into sync and add Verification Report

**Phase Goal:** `mnv sync` and `mnv add` read each file they register with the reader that SRC-005 chooses, and print the SRC-009 parse summary (ticket #93).
**Verified:** 2026-12-14T01:32:08Z
**Status:** human_needed
**Re-verification:** No. This is the initial verification.

The goal is achieved in the code. All 10 acceptance criteria and all 3 roadmap success criteria are met. No gap was found. The status is `human_needed` only because the plans declare 5 judgment-tier prohibitions and 2 backstop truths. GSD rules do not let an unattended verifier resolve these on its own. Each has a non-authoritative verdict of HOLDS with evidence (see frontmatter `human_verification`).

Scope note: `main` is behind this branch and does not hold phases 35 and 36. So `git diff main...HEAD` also shows their work. Phase 37 starts after `ac8e32b` (the refresh from origin/main). Phase 37 claims below use `git diff ac8e32b..HEAD`.

## Goal Achievement

### Acceptance criteria (ticket #93)

| # | Criterion | Status | Evidence |
| --- | --- | --- | --- |
| 1 | A source with `format` reads its files with that reader, not the detected one (SRC-005) | ✓ VERIFIED | `src/mnv/sources.py:398` (folder) and `:473-477` (Drive) pass `format=source.format` to `parse_summary` (`:68-75`). `parse_summary` calls `parse_transcript_bytes`, where `ingest.py:856` uses the named reader. Tests: `test_cli_sync.py::test_sync_source_format_chooses_the_reader` (turns.txt with `format: paragraphs` gives `reader=paragraphs utterances=1`; after `format` is removed it gives `reader=speaker-lines utterances=5`) and `test_gdrive.py::test_drive_source_format_chooses_the_reader` (teams.vtt gives `reader=paragraphs utterances=8`). Smoke: see below. |
| 2 | `mnv add --format READER` reads the file with that reader (SRC-005) | ✓ VERIFIED | `src/mnv/upload.py:72` `parse_summary(content, filename=path.name, format=format)`. The value comes from `cli.py:58-62`, which allows only `READERS` names. Test: `test_cli_add.py::test_add_format_chooses_the_reader`. Smoke: `--format paragraphs` on turns.txt gave `reader=paragraphs utterances=1`. |
| 3 | Without a format, the reader follows the SRC-005 detection order | ✓ VERIFIED | `format=None` makes `ingest.py:841` (`.docx` by name) and then `:847` (Whisper JSON) and `:856` (`_choose_reader`) run. Tests: `test_cli_sync.py::test_sync_reads_each_fixture_with_the_detected_reader` (all 6 fixtures in `tests/fixtures/formats/`, each `reader=` checked against its `*.expected.json`) and `test_cli_add.py::test_add_without_format_detects_the_reader` (docx and whisper). For Drive, `test_gdrive.py::test_drive_docx_file_is_detected_by_its_name`. Cross-check run by the verifier: all 6 hand-written `FIXTURE_SUMMARIES` match their oracle in both reader and utterance count. |
| 4 | `mnv sync` and `mnv add` print a one-line parse summary (SRC-009) | ✓ VERIFIED | `sources.py:289` appends `format_line("parsed", source, label, summary)` right after a successful status line. `upload.py:91` returns `[status line, parsed line]`, and `cli.py:311` prints both. The text is `format_parse_report` as is (`ingest.py:868-876`): reader, utterances, appended, no_speaker, no_time, timed=k/n. Tests: `test_cli_sync.py::test_sync_twice_reports_new_then_unchanged`, `test_gdrive.py::test_drive_source_exports_doc_and_downloads_vtt`, `test_cli_add.py::test_add_upload_registers_weekly_sync`, plus exact output lists in about 40 updated tests. |
| 5 | A file with zero utterances is an error, not an empty meeting, in sync and add; no row and no cache copy | ✓ VERIFIED | `ingest.py:859-861` raises `EmptyTranscriptError`. Sync: `sources.py:399-404` / `:478-483` print an `error` line and `continue` before `_record`, so a new key gets no row and no cache copy. An existing row only gets `_mark_error` (`:305-311`). Add: `upload.py:73-74` raises `SourceError` before `open_manifest` (`:77`). Tests: `test_cli_sync.py::test_sync_suffix_edges` (exit 1, only `a.tar.txt` row and cache copy), `::test_sync_file_that_becomes_empty_keeps_its_row`, `test_gdrive.py::test_drive_file_without_utterances_is_an_error_line`, `test_cli_add.py::test_add_file_without_utterances_is_refused[empty, blank-lines]` (no `.mnv` folder). |
| 6 | `mnv add "notes/Weekly Sync.txt"` gives a row with source `upload`, meeting id `weekly-sync`; clash and rename rules unchanged (SRC-004) | ✓ VERIFIED | Tests: `test_cli_add.py::test_add_upload_registers_weekly_sync`, `::test_add_id_clash_with_a_synced_meeting`, `::test_add_twice_is_unchanged`, `test_cli_sync.py::test_sync_id_clash_across_two_sources` (`weekly-sync-57ea6b9d`), `::test_sync_folder_move_gets_new_key_and_clash_id`, `test_gdrive.py::test_drive_rename_keeps_row_and_meeting_id`. Smoke: `upload\|Weekly Sync.txt\|\|new\|weekly-sync` in the manifest. The clash rule also showed up live: the synced `turns.txt` got `turns-03c7d50c` because the upload already held `turns`. |
| 7 | `.planning/STATE.md` no longer says these checks are blocked by #76 | ✓ VERIFIED | `grep -n "blocked by #76" .planning/STATE.md` finds nothing (exit 1). Rows at STATE.md:176-178 read `resolved by phase 37 (ticket #93)` and name the covering tests. The Blockers bullet at :153 is resolved too. |
| 8 | Tests for sync with source `format` and `mnv add --format` on fixtures; summary on sync and add; empty-file error; unknown format rejected clearly | ✓ VERIFIED | Format: see rows 1-2 (all use `tests/fixtures/formats/`). Summary and empty-file error: see rows 4-5. Unknown name: `test_cli_add.py::test_add_unknown_format_is_a_usage_error[SRT, " srt", "webvtt ", no-such-reader]` gives exit 2 and `mnv add: error: argument --format: must be one of docx, whisper, webvtt, srt, speaker-lines, paragraphs`. `test_sources_config.py::test_config_check_rejects_an_unknown_source_format`, `::test_unknown_source_format_override_stops_sync_before_reading` and `test_cli_sync.py::test_sync_stores_source_format` give exit 1 and `sources.team.format has an invalid value: expected one of ...` (`config.py:282-286`). 18 named tests were run by the verifier: 24 passed in 0.29s (parametrised cases included). |
| 9 | Existing sync/add/manifest tests still pass; no skip, delete or xfail; changes match D-03 | ✓ VERIFIED | `git diff main...HEAD -- tests/` and `git diff ac8e32b..HEAD -- tests/` each add 0 `skip`/`xfail`/`skipif` lines. The phase-37 diff removes no `def test_` line. Test counts only grow: add 12→18, sync 41→47, gdrive 19→24, sources_config 15→18. Test changes, classified below. |
| 10 | `uv run pytest`, `uv run ruff check .` and the type check pass | ✓ VERIFIED | `uv run pytest -q -p no:randomly` gave **1714 passed, 4 deselected** (the `model` tests) in 102.61s. `uv run ruff check .` gave `All checks passed!`. **There is no type checker**: `pyproject.toml` and `.github/workflows/ci.yml` name no mypy, pyright or similar. CI runs only `ruff check` and `pytest`. |

### Test changes in phase 37 (criterion 9)

The phase changed more than the 4 tests that D-03 lists. Each change was checked:

| Test | Change | Classification |
| --- | --- | --- |
| `test_cli_sync.py::test_sync_suffix_edges` | `empty.txt`: an empty meeting changed to an `error` line, exit 1, no row, no cache copy | D-03 as written; stricter |
| `test_cli_sync.py::test_sync_never_writes_to_the_source_folder` | `sub/b.vtt` now holds one cue | D-03 as written; subject assertions kept |
| `test_gdrive.py::test_drive_name_holding_a_slash_keeps_it_in_the_meeting_id`, `::test_drive_file_listed_twice_is_one_row` | blobs now one-cue `CUE`; `len(out) == 2` became `== 4` because of the `parsed` lines | D-03 as written |
| `_not_accepted_folder` helper (used by `test_sync_skips_files_that_are_not_accepted`, `test_sync_no_longer_accepted_file_is_removed`) | `README.md` changed from `# Notes\n` (title only, so zero utterances) to `# Notes\nfirst point\n`; the cache-bytes assert follows | Not listed in D-03 by name, but it applies the D-03 rule; named in the 37-02 must-haves |
| `test_cli_add.py::test_add_stores_format`, `test_cli_sync.py::test_sync_stores_source_format` | an unknown reader name was stored before; now it is refused with an exact exit code and message, and no row or an unchanged row | D-05 refusal; stricter; named in the 37-01 must-haves |
| about 40 sync, add, gdrive and config tests | exact output lists gained the `parsed` lines; no list became a membership check | D-03 last bullet |

### Roadmap success criteria

| # | Success criterion | Status | Evidence |
| --- | --- | --- | --- |
| SC1 | SRC-005 scenarios verified through `mnv sync` (source `format`) and `mnv add --format` | ✓ VERIFIED | Criteria 1-3 |
| SC2 | SRC-009 scenarios verified through `mnv sync` and `mnv add` | ✓ VERIFIED | Criteria 4-5. The stray-line scenario shows as `appended=7` for turns.txt in sync and in add. |
| SC3 | SRC-004 scenarios still pass | ✓ VERIFIED | Criterion 6 |

**Score:** 10/10 acceptance criteria verified (3/3 roadmap SCs). Plan truths: 33/35 verified. The 2 backstop truths are `insufficient_spec` and go to human review. 0 truths are present but behavior-unverified.

### Plan must-have truths (35)

| Plan | Truth (short) | Status | Covering evidence |
| --- | --- | --- | --- |
| 37-01 | `--format paragraphs` then no format on turns.txt | ✓ | `test_add_format_chooses_the_reader`; smoke |
| 37-01 | add prints exactly status + `parsed` line, built with `format_line` | ✓ | `test_add_upload_registers_weekly_sync`; upload.py:91 |
| 37-01 | `timed=k/n` exact, `format_parse_report` text verbatim | ✓ | `timed=3/5` asserted in `test_add_format_chooses_the_reader` |
| 37-01 | zero utterances on add: exit 1, one stderr line, no `.mnv` | ✓ | `test_add_file_without_utterances_is_refused` |
| 37-01 | empty and blank-line `.txt` both refused | ✓ | same test, `[empty]` and `[blank-lines]` |
| 37-01 | undecodable, docx-on-text, whisper-on-text refusal reasons | ✓ | `test_add_unreadable_bytes_are_refused` |
| 37-01 | unknown `--format`: exit 2, exact usage line, nothing written | ✓ | `test_add_unknown_format_is_a_usage_error` |
| 37-01 | names case-sensitive, no trimming (`SRT`, ` srt`, `webvtt `) | ✓ | same test; `test_config_check_rejects_an_unknown_source_format[SRT]` |
| 37-01 | no format: docx by name, whisper by content; empty `--format` exit 2 | ✓ | `test_add_without_format_detects_the_reader`; `test_add_stores_format` |
| 37-01 | unknown source `format`: `validate_sources` error, exit 1, no file read | ✓ | `test_config_check_rejects_an_unknown_source_format`, `test_unknown_source_format_override_stops_sync_before_reading` |
| 37-01 | `Weekly Sync.txt` row: upload, origin add, resolved path, `weekly-sync`; clash id unchanged | ✓ | `test_add_upload_registers_weekly_sync`, `test_add_id_clash_with_a_synced_meeting` |
| 37-01 | add twice unchanged, then changed, with `parsed` each time | ✓ | `test_add_twice_is_unchanged` |
| 37-01 | backstop: refused add never opens the manifest under interruption or parallel runs | ? insufficient_spec | human review |
| 37-01 | D-03 for the D-05 group: no skip/delete/xfail; exact refusals | ✓ | `test_add_stores_format`, `test_sync_stores_source_format` |
| 37-02 | folder `format: paragraphs` then detection on turns.txt; row format follows config | ✓ | `test_sync_source_format_chooses_the_reader` |
| 37-02 | one `parsed` per new/changed/unchanged; none for error/removed/skipped | ✓ | `test_sync_reports_changed_and_removed`, `test_sync_skips_files_that_are_not_accepted`, `test_sync_suffix_edges` |
| 37-02 | adjacency; identical files each get their own line | ✓ | `test_sync_identical_files_get_two_ids` |
| 37-02 | ordering kept; removed lines last | ✓ | `test_sync_lists_removed_lines_last`, `test_sync_source_option_selects_one_source` |
| 37-02 | `empty.txt` accepted by suffix rule, then error, exit 1, no row or cache | ✓ | `test_sync_suffix_edges` |
| 37-02 | one utterance accepted; empty folder prints nothing | ✓ | `PARAGRAPH_ONE` lines; `test_sync_empty_folder_prints_nothing` (full suite) |
| 37-02 | file that becomes empty keeps row, cache, id, first_sync | ✓ | `test_sync_file_that_becomes_empty_keeps_its_row` |
| 37-02 | undecodable and docx-on-text error lines; explicit format wins over name | ✓ | `test_sync_undecodable_file_is_an_error_line`, `test_sync_docx_format_on_a_text_file_is_an_error_line` |
| 37-02 | six fixtures read with their oracle reader | ✓ | `test_sync_reads_each_fixture_with_the_detected_reader` |
| 37-02 | D-03 inputs (`sub/b.vtt`, README.md) now hold one utterance | ✓ | diff of `test_sync_never_writes_to_the_source_folder`, `_not_accepted_folder` |
| 37-02 | meeting ids unchanged (`weekly-sync`, `нарада`, `-57ea6b9d`, `-c77a0954`) | ✓ | `test_sync_unicode_names_keep_letters`, `test_sync_id_clash_across_two_sources`, `test_sync_folder_move_gets_new_key_and_clash_id` |
| 37-02 | backstop: interrupted or concurrent sync leaves nothing for a failed read | ? insufficient_spec | human review |
| 37-03 | Drive `parsed` line after each Drive status line | ✓ | `test_drive_source_exports_doc_and_downloads_vtt` |
| 37-03 | Drive source `format` reaches the reader | ✓ | `test_drive_source_format_chooses_the_reader` |
| 37-03 | Doc parsed with `filename=None`; real `.docx` file detected by name | ✓ | `test_drive_doc_named_like_a_docx_file_is_read_as_text`, `test_drive_docx_file_is_detected_by_its_name` |
| 37-03 | Drive zero utterances: error, no new row or cache; existing row kept | ✓ | `test_drive_file_without_utterances_is_an_error_line` |
| 37-03 | two D-03 Drive tests use one-cue bytes | ✓ | `test_drive_name_holding_a_slash_keeps_it_in_the_meeting_id`, `test_drive_file_listed_twice_is_one_row` |
| 37-03 | Drive rename keeps row and id | ✓ | `test_drive_rename_keeps_row_and_meeting_id` |
| 37-03 | STATE.md has no `blocked by #76` | ✓ | criterion 7 |
| 37-03 | README line 21 describes readers, `parsed` line and the error | ✓ | `README.md:21` |
| 37-03 | full suite at least 1708 passed, ruff clean, no local paths | ✓ | 1714 passed; ruff clean; `tests/test_no_local_paths.py` passed |

### Required Artifacts

`verify.artifacts` gave 37-01 5/5, 37-02 2/2 and 37-03 4/4.

| Artifact | Expected | Status | Details |
| --- | --- | --- | --- |
| `src/mnv/sources.py` | `parse_summary`, `parse_error_reason`; folder and Drive parse before `_record`; `parsed` line | ✓ VERIFIED | Lines 68-83, 394-404, 470-483, 289 |
| `src/mnv/upload.py` | parse before the manifest opens; return status and `parsed` lines | ✓ VERIFIED | Lines 71-77, 91 |
| `src/mnv/cli.py` | `--format` allow-list; print every add line | ✓ VERIFIED | Lines 58-62, 311 |
| `src/mnv/config.py` | `validate_sources` rejects unknown `format` | ✓ VERIFIED | Lines 282-286; called by `_run_sync` at cli.py:300 and by `config check` at cli.py:256 |
| `src/mnv/docx_text.py` | CR-01 fix: `EOFError` becomes the DOCX `ValueError` | ✓ VERIFIED | Line 49 |
| `README.md` | prose for `format`, the `parsed` line and the zero-utterance error | ✓ VERIFIED | Line 21 |
| `.planning/STATE.md` | `pending_checks` resolved | ✓ VERIFIED | Lines 153, 176-178 |

### Key Link Verification

`verify.key-links` gave 37-01 4/4, 37-02 2/2 and 37-03 2/2.

| From | To | Via | Status |
| --- | --- | --- | --- |
| upload.py | sources.py | `parse_summary(...)` before `open_manifest` | ✓ WIRED |
| sources.py | ingest.py | `parse_transcript_bytes` + `format_parse_report` | ✓ WIRED |
| cli.py / config.py | ingest.py | `READERS` allow-list | ✓ WIRED |
| `_sync_folder` / `_sync_drive` | `_record` → `SyncResult.lines` → `_print_output` | `summary=summary`, `"parsed"` | ✓ WIRED |

### Data-Flow Trace (Level 4)

| Artifact | Data | Source | Real data | Status |
| --- | --- | --- | --- | --- |
| `parsed` line | summary text | `parse_transcript_bytes(content, ...)` on the real file bytes, then `format_parse_report` | Yes; the values differ per file and per format in the smoke | ✓ FLOWING |

### Behavioral Spot-Checks (end-to-end CLI smoke)

These ran in a scratch folder (`<scratch>`, outside the repo). `MNV_*` variables were unset and `MNV_EMBEDDER=hash` was set. Sync and add never load an embedder. Commands used `uv run --project <repo> mnv`. Fixtures were copied from `tests/fixtures/formats/`.

```
=== mnv add up/turns.txt                                     (exit 0)
new     upload  <scratch>/up/turns.txt  turns
parsed  upload  <scratch>/up/turns.txt  reader=speaker-lines utterances=5 appended=7 no_speaker=0 no_time=2 timed=3/5
=== mnv add up/turns.txt --format paragraphs                 (exit 0)
unchanged  upload  <scratch>/up/turns.txt  turns
parsed     upload  <scratch>/up/turns.txt  reader=paragraphs utterances=1 appended=none no_speaker=1 no_time=1 timed=0/1
=== mnv add "notes/Weekly Sync.txt"                          (exit 0)
new     upload  <scratch>/notes/Weekly Sync.txt  weekly-sync
parsed  upload  <scratch>/notes/Weekly Sync.txt  reader=speaker-lines utterances=1 appended=none no_speaker=0 no_time=1 timed=0/1
=== mnv add up/empty.txt   (blank lines only)                (exit 1)
mnv: error: cannot read up/empty.txt: transcript contains no utterances
=== mnv add up/turns.txt --format bogus                      (exit 2)
mnv add: error: argument --format: must be one of docx, whisper, webvtt, srt, speaker-lines, paragraphs
=== mnv sync   (source team, format: paragraphs)             (exit 1)
error   team  document.docx  cannot decode the file as UTF-8 or UTF-16
new     team  teams.vtt      teams
parsed  team  teams.vtt      reader=paragraphs utterances=8 appended=none no_speaker=8 no_time=8 timed=0/8
new     team  turns.txt      turns-03c7d50c
parsed  team  turns.txt      reader=paragraphs utterances=1 appended=none no_speaker=1 no_time=1 timed=0/1
new     team  whisper.json   whisper
parsed  team  whisper.json   reader=paragraphs utterances=1 appended=none no_speaker=1 no_time=1 timed=0/1
=== mnv sync   (format removed)                              (exit 0)
new     team  document.docx  document
parsed  team  document.docx  reader=docx utterances=2 appended=5,7 no_speaker=0 no_time=1 timed=1/2
unchanged team teams.vtt     teams
parsed  team  teams.vtt      reader=webvtt utterances=5 appended=none no_speaker=1 no_time=0 timed=5/5
unchanged team turns.txt     turns-03c7d50c
parsed  team  turns.txt      reader=speaker-lines utterances=5 appended=7 no_speaker=0 no_time=2 timed=3/5
unchanged team whisper.json  whisper
parsed  team  whisper.json   reader=whisper utterances=3 appended=none no_speaker=0 no_time=0 timed=3/3
=== mnv sync   (src/blank.txt added, blank lines only)       (exit 1)
error   team  blank.txt      transcript contains no utterances
... (the other four files: unchanged + parsed, as above)
=== mnv sync   (format: nope)                                (exit 1)
mnv: error: sources.team.format has an invalid value: expected one of docx, whisper, webvtt, srt, speaker-lines, paragraphs
=== manifest rows (source|name|format|status|meeting_id)
team|document.docx||unchanged|document
team|teams.vtt||unchanged|teams
team|turns.txt||unchanged|turns-03c7d50c
team|whisper.json||unchanged|whisper
upload|Weekly Sync.txt||new|weekly-sync
upload|turns.txt|paragraphs|unchanged|turns
cache/team: 4 files (no blank.txt); cache/upload: 2 files (no empty.txt)
```

The real output separates fields with tabs. They are aligned above for reading.

| Behavior | Result | Status |
| --- | --- | --- |
| add with and without `--format` chooses the reader | reader=paragraphs vs reader=speaker-lines | ✓ PASS |
| sync with source `format` chooses the reader | every file reader=paragraphs; the binary docx is refused, with no silent fallback | ✓ PASS |
| sync without `format` follows the SRC-005 order | docx, webvtt, speaker-lines, whisper | ✓ PASS |
| zero utterances is an error in add and sync; no row and no cache copy | exit 1; no `blank.txt` or `empty.txt` row or cache file | ✓ PASS |
| unknown format refused | add: exit 2 usage error; sync: exit 1 config error | ✓ PASS |
| SRC-004 upload row and clash id | `upload`/`weekly-sync`; `turns-03c7d50c` | ✓ PASS |

### Probe Execution

None. No phase plan declares a probe, and the repo has no `scripts/*/tests/probe-*.sh`.

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
| --- | --- | --- | --- | --- |
| SRC-005 | 37-01, 37-02, 37-03 | Reader choice | ✓ SATISFIED | Criteria 1-3 |
| SRC-009 | 37-01, 37-02, 37-03 | Parse report | ✓ SATISFIED | Criteria 4-5 |
| SRC-004 | 37-01, 37-02, 37-03 | Upload and meeting ids | ✓ SATISFIED | Criterion 6 |

No requirement is orphaned. ROADMAP maps exactly SRC-005, SRC-009 and SRC-004 to phase 37, and every plan claims all three.

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
| --- | --- | --- | --- | --- |
| src/mnv/{cli,config,sources,upload,docx_text}.py | - | TBD/FIXME/XXX/TODO/HACK | none found | - |
| `.planning/STATE.md` | 11, 32 | `last_activity` still says "Phase 37 execution started" | ℹ️ Info | Stale status text only. It does not affect the resolved rows. |

### Notes outside the criteria

- The 37-REVIEW Info findings were declined in 37-REVIEW-FIX with reasons. None is a gap for this ticket, but each is worth a follow-up ticket:
  - IN-01: a Drive source with `format: docx` or `whisper` fails every Google Doc. This matches SRC-005 as written.
  - IN-02: sync unpacks a DOCX with no size cap, so a zip bomb in a shared folder is a new exposure.
  - IN-03: the summary constants are copied in four test files.
- `mnv add --source NAME` with a configured source name is refused (upload.py:54-55). So a source `format` never applies to `mnv add`, and only `--format` does. This is consistent with the CONTEXT deferral.
- Every `unchanged` file is parsed again on every sync (D-06). That is by design, but sync cost now grows with DOCX parse time.
- `uv run ruff format --check` would reformat 51 files. CI does not enforce formatting, and this is not specific to phase 37.
- PRC-001 (the screenshot rule) does not apply. No user-facing page or the module that serves it changed.

### Human Verification Required

These are not defects. The GSD rules route them to a person in unattended runs. Each has a non-authoritative verdict of HOLDS.

1. **No silent reader fallback (SRC-005, judgment).** Confirm that a named reader never falls back to detection. The evidence is in the frontmatter.
2. **No transcript text in `parsed` or refusal lines (SRC-009, judgment).** Confirm that the summary and the reasons are fixed texts or counts only.
3. **An unreadable file is never hidden (SRC-009, judgment; folder and Drive).** Confirm it always gets an error line and exit 1.
4. **An existing meeting is never removed or renumbered on a read failure (SRC-009, judgment).**
5. **Backstop: interrupted or parallel add/sync (SRC-004/SRC-009 concurrency).** The code order supports it. No test interrupts a run or runs two at once.

### Gaps Summary

There are no gaps. Every acceptance criterion and roadmap success criterion is met. The evidence is code, named passing tests and a real CLI run. The full suite gave 1714 passed, and ruff is clean. The status is `human_needed` only for the 4 judgment-prohibition groups and 1 backstop group above.

---

_Verified: 2026-12-14T01:32:08Z_
_Verifier: Claude (gsd-verifier)_
