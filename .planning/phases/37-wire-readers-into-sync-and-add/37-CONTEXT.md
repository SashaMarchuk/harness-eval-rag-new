# Phase 37: Wire readers into sync and add - Context

**Gathered:** 2026-12-14
**Status:** Ready for planning

<domain>
## Phase Boundary

`mnv sync` and `mnv add` read each file they register with a reader, instead of only storing the `format` field. The source `format` field and `mnv add --format` choose the reader; otherwise the SRC-005 order chooses it. Both commands print the SRC-009 one-line parse summary, and a file with zero utterances is an error. The SRC-004 upload behaviour (default source `upload`, meeting id rules) stays as it is. The three stale `blocked by #76` rows in `.planning/STATE.md` are resolved. Ticket #93.

Requirements (full text in the spec, not restated here): SRC-005, SRC-009, SRC-004 in `openspec/changes/add-providers-and-readers/specs/sources/spec.md`.

</domain>

<decisions>
## Implementation Decisions

### Zero-utterance and unreadable files
- **D-01:** A file that the reader cannot read (EmptyTranscriptError, or any other ValueError from `parse_transcript_bytes`, such as undecodable bytes, an unknown reader, a Whisper mismatch or bad DOCX) is an error for that file, not an empty meeting. Source: SRC-009 ("A file with zero utterances SHALL be an error, not an empty meeting"), orchestrator assumption 5 on ticket #93.
  - `mnv sync`: print an `error\t<source>\t<label>\t<reason>` line, so `SyncResult.failed` is true and the exit code is 1. Other files and sources go on (SRC-003 per-file errors). A new key gets no manifest row and no cache copy. A key that already has a row is marked with `_mark_error`, which keeps its sha256, cache copy and meeting id. This is the existing pattern for a file that exists but cannot be read (`src/mnv/sources.py` `_mark_error`).
  - `mnv add`: raise `SourceError` before the manifest is opened, so a refused file creates nothing. This is the existing `add_file` contract ("every check runs before the manifest is opened", `src/mnv/upload.py`).
  — **Reversibility:** reversible — the change is local to `sources.py` and `upload.py`.
- **D-02:** Parse the bytes before `record_entry`, so a file that fails to read is never cached or recorded as new.

### Existing tests that use zero-utterance inputs
- **D-03:** SRC-009 settles this question. Four existing tests feed zero-utterance content and expect success:
  - `tests/test_cli_sync.py::test_sync_suffix_edges`: the empty file `empty.txt`.
  - `tests/test_cli_sync.py::test_sync_never_writes_to_the_source_folder`: `sub/b.vtt` with only `WEBVTT\n`.
  - `tests/test_gdrive.py::test_drive_name_holding_a_slash_keeps_it_in_the_meeting_id` and `test_drive_file_listed_twice_is_one_row`: blobs `WEBVTT\n` and `WEBVTT\n\n`.

  Handle them this way:
  - `test_sync_suffix_edges` keeps `empty.txt`, and it still proves that the suffix rule accepts the file (the file is not `skipped`). Its expected outcome becomes the SRC-009 one: an `error` line for `empty.txt`, exit code 1, and no manifest row or cache copy for it. This is not a weakened test. The old expectation (an empty meeting) is the exact behaviour SRC-009 forbids, and the new assertion is at least as strict.
  - The other three tests are about other things: no writes to the source, Drive names with `/`, and one row for a file listed twice. Give them transcript bytes with at least one utterance (for example `WEBVTT\n\n00:01.000 --> 00:02.000\nhi\n`). Keep each test's assertions on its own subject.
  - No test is skipped, deleted or marked xfail (AGENTS.md).
  - Where the summary line (D-06) adds output lines, the tests that compare the exact output list add the expected summary lines. They do not drop the comparison.

  Reading (b) (keep recording empty files) and reading (c) (make the error apply only to `mnv add`) were rejected because they contradict SRC-009.

### Reader choice
- **D-04:** Pass `format=source.format` (sync) or `format=args.format` (add) to `parse_transcript_bytes`. When it is `None`, the SRC-005 detection order runs. Pass the file's own name as `filename`, so `.docx` is detected by name (35-D13). Source: SRC-005, `src/mnv/ingest.py` `parse_transcript_bytes`.
- **D-05:** An unknown reader name is rejected with a clear error that lists the reader names (`READERS`). Source: orchestrator assumption 6; `parse_transcript_bytes` already raises `ValueError("unknown reader ...")`.
  - For `mnv add --format`, the check runs before anything is written. The planner chooses between the argparse type check and `SourceError`.
  - For a source `format`, the check is part of source validation (`Config.validate_sources`, which `_run_sync` already calls for the selected sources), so no file is read with a bad name.
  - Today's comments that say "reader names are not checked here" (`cli.py` `_parse_format`, `upload.py` `add_file`) are updated.

### Parse summary output
- **D-06:** Every accepted file whose bytes were read gets one summary line, including `unchanged` files. Sync already reads the bytes of every accepted file on every run, and SRC-009 says "Each read file SHALL get a parse report". The text is `format_parse_report(report)` (`src/mnv/ingest.py`, 35-D08). It is not reformatted.
- **D-07:** The summary is its own stdout line, printed directly after that file's status line. It uses the same tab-separated shape: `parsed\t<source>\t<label>\t<format_parse_report text>`. It goes through `format_line`, so control characters in names stay stripped. Status lines stay byte-for-byte as they are now, and the `error\t` prefix check in `SyncResult.failed` is unaffected. Error lines (D-01) get no summary line. `removed` and `skipped` lines get none either, because nothing is read for them.
  — **Reversibility:** costly — output lines are a CLI contract that tests and users match on.

### Planning state
- **D-08:** In `.planning/STATE.md`, the three `pending_checks` rows `blocked by #76` and the Blockers/Concerns bullet about ticket #77 are marked as resolved by phase 37 (ticket #93), with the tests that now cover them. They must no longer say "blocked by #76". Source: ticket #93; orchestrator assumption 3.

### Claude's Discretion
- How the parse is placed in the code: one helper used by `_sync_folder`, `_sync_drive` and `add_file`, or inline calls.
- Whether `meeting_id` / `drive_created_time` are passed to the parser. Only the report is used in this phase.
- The exact wording of the error reason. It reuses the ValueError message, for example `transcript contains no utterances`.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Requirements
- `openspec/changes/add-providers-and-readers/specs/sources/spec.md` — SRC-004 (upload and meeting ids), SRC-005 (reader choice), SRC-009 (parse report and the zero-utterance error)
- `openspec/changes/add-providers-and-readers/specs/ingest/spec.md` — ING-001 and ING-002, which reference the SRC-009 parse report
- `openspec/changes/add-providers-and-readers/proposal.md`
- `openspec/changes/add-providers-and-readers/design.md` — D2 Readers and the parse report
- `openspec/changes/add-providers-and-readers/tasks.md`

### Prior phases
- `.planning/phases/35-readers/` — readers, `parse_transcript_bytes`, `format_parse_report` (35-D08, 35-D13)
- `.planning/phases/36-sources-and-the-manifest/36-04-SUMMARY.md` — `mnv add`, `format` stored, the pending #76 checks
- `.planning/STATE.md` — the `pending_checks` rows to resolve
- `AGENTS.md` — never skip or weaken a test; tests use no network and no model weights

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `mnv.ingest.parse_transcript_bytes(raw, filename=, format=, ...)`: reads bytes and returns `Transcript.report`. Raises ValueError, including `EmptyTranscriptError`.
- `mnv.ingest.format_parse_report(report)`: the one-line SRC-009 text.
- `mnv.ingest.READERS`: the valid reader names, in SRC-005 order.
- `mnv.sources.format_line`, `_mark_error`, `_record`, `SyncResult`: output lines and per-file error handling.
- `tests/fixtures/formats/`: one fixture per reader, with `*.expected.json` (reader, utterance count, first speaker, first start).

### Established Patterns
- Per-file errors in sync are `error\t...` lines, and sync goes on to the next file (SRC-003).
- `add_file` refuses before it opens the manifest, so a refused file creates nothing.
- Output passes through `_print_output`, which redacts secrets.

### Integration Points
- `src/mnv/sources.py` `_sync_folder` and `_sync_drive`: content is read, then `_record`. Parse between those two steps.
- `src/mnv/upload.py` `add_file`: content is read, then `record_entry`. Parse between those two steps.
- `src/mnv/cli.py` `_parse_format`, `_run_add` and `_run_sync`; `src/mnv/config.py`, where the source `format` field is checked by `_nonempty` only.

</code_context>

<specifics>
## Specific Ideas

- Tests use the fixtures in `tests/fixtures/formats/`. Prove the explicit choice with a fixture whose detected reader differs from the configured one. One example is `turns.txt` with `format: paragraphs`: the summary shows `reader=paragraphs`, not `speaker-lines`.
- Test the summary line on sync and on add, and the empty-file error on sync and on add.

</specifics>

<deferred>
## Deferred Ideas

- Letting `mnv add --source` use a source's custom suffixes. The ticket marks this outside acceptance. It belongs in a new ticket.
- Writing synced meetings into the DuckDB store or the BM25 index. This is not part of ticket #93.

</deferred>

---

*Phase: 37-wire-readers-into-sync-and-add*
*Context gathered: 2026-12-14*
