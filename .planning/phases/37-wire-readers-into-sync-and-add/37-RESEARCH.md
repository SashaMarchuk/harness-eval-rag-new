# Phase 37: Wire readers into sync and add - Research

**Researched:** 2026-12-14
**Domain:** Python CLI wiring (`mnv sync`, `mnv add`) to the existing byte readers; output-line contract; test migration
**Confidence:** HIGH (every claim below was checked against the code in this worktree, and the test impact was measured by a simulation run)

## Summary

All the parts already exist. `mnv.ingest.parse_transcript_bytes` picks the reader (an explicit `format`, else the detection order) and raises `ValueError`, including `EmptyTranscriptError`, for every unreadable case. `format_parse_report` gives the one-line summary text. The phase only has to call the parser between "bytes read" and `record_entry` at three call sites: `_sync_folder`, `_sync_drive` and `add_file`. It also has to print a `parsed\t...` line after each status line. Then it has to reject unknown reader names early: in `Config.validate_sources` for a source `format`, and in argparse for `mnv add --format`.

Most of the work is test migration, not code. I ran the existing suite against a simulation of D-01, D-06 and D-07. The simulation was a scratchpad pytest plugin; no tracked file changed. **50 existing tests fail**, and they fall into three groups:
- **6 tests feed zero-utterance input.** These are the four D-03 names plus two that D-03 missed: the `README.md` file holding `# Notes\n`.
- **2 tests assert the opposite of D-05.** They check that "no reader name is checked".
- **42 tests compare exact output lists.** They only need the new `parsed` lines added.

The baseline is green: 1679 passed, 4 deselected.

One gap in D-04: a **Google Doc** whose title ends in `.docx` fails with `cannot read the file as DOCX` if its Drive name goes to the parser as `filename`. The reason is that `.docx` detection is by name, and the Drive export is plain text. Docs must pass a name that cannot match `.docx`.

**Primary recommendation:** Add one helper in `sources.py` that parses the bytes and returns the summary text. Call it before `record_entry` in all three paths, outside the `RECORD_ERRORS` try. `_record` appends `parsed\t<source>\t<label>\t<summary>` after a successful status line. `add_file` returns two lines. Check `format` in `validate_sources` and in `_parse_format` (argparse, exit 2). Migrate the 50 tests in three explicit groups.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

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

### Deferred Ideas (OUT OF SCOPE)
- Letting `mnv add --source` use a source's custom suffixes. The ticket marks this outside acceptance. It belongs in a new ticket.
- Writing synced meetings into the DuckDB store or the BM25 index. This is not part of ticket #93.
</user_constraints>

<phase_requirements>
## Phase Requirements

The requirement text is only in the spec. Read it there; it is not restated here (AGENTS.md).

| ID | Title (spec heading) | Spec | Research Support |
|----|----------------------|------|------------------|
| SRC-005 | Reader choice | `openspec/changes/add-providers-and-readers/specs/sources/spec.md` | Pattern 1 and Pattern 3 (format to parser; D-05 checks); Pitfall 1 (Google Doc named `*.docx`); Pitfall 5 (an explicit format overrides `.docx`); test map rows SRC-005-a to SRC-005-e |
| SRC-009 | Parse report | same | Pattern 1 and Pattern 2 (`parsed` line, error line, `SourceError` in add); the Test Migration Inventory; test map rows SRC-009-a to SRC-009-f |
| SRC-004 | Upload and meeting ids | same | Pattern 2: `add_file` keeps its key, id, origin and refusal order; it only adds a parse step and a second returned line. Upload regression tests stay; only their exact output lists grow |
</phase_requirements>

## Project Constraints (from CLAUDE.md / AGENTS.md)

- Install `uv sync`; tests `uv run pytest`; lint `uv run ruff check .`. In this unattended run, use `uv run --offline --frozen ...`.
- Tests and CI never call a network model and never download weights. Nothing in this phase needs either: the readers are stdlib, and python-docx is already locked.
- **Every change comes with tests. Never skip or weaken a test.** This governs the 50-test migration below: no `skip`, no `xfail`, no deleted test, and no exact-list comparison loosened to a membership check.
- **Do only what the ticket asks.** Put extra ideas in a new ticket. The deferred items stay out.
- **Never write a local user folder** (`/Users/<name>/`, `/home/<name>/`) into a tracked file, plans included. `tests/test_no_local_paths.py` scans every tracked file. Examples for `mnv add` output must use a placeholder such as `<resolved path>`, never a real absolute path.
- PRs and code comments are in English.
- PRC-001 (screenshot) applies only to user-visible page files: HTML, CSS, JS, templates, static files or `web.py`/`api.py`. This phase touches none of them, so no screenshot is needed. [VERIFIED: AGENTS.md]
- Requirements live only in `openspec/`. GSD never edits `openspec/`, and no requirement text is restated in plans.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Reader choice and parse report | Library (`mnv.ingest`) | — | It already exists. Do not duplicate any detection logic |
| Per-file parse in sync (folder and Drive) | `mnv.sources` (`_record` or a helper) | — | Per-file error lines and `_mark_error` live here |
| Per-file parse in add | `mnv.upload.add_file` | `mnv.sources` helper | `add_file` owns the rule that every refusal comes before the manifest |
| Unknown source `format` | `mnv.config.Config.validate_sources` | `parse_transcript_bytes` (backstop) | `_run_sync` and `config check` already call it, and it runs before any file read |
| Unknown `--format` | `mnv.cli._parse_format` (argparse) | `add_file` parse, `ValueError` mapped to `SourceError` (backstop) | Same pattern as `--limit` and the empty `--format`: exit 2 before the config loads |
| Output and redaction | `mnv.cli._print_output` | `format_line` | Secrets are redacted per line, and control characters are stripped per field |

## Standard Stack

No new library. Everything is in the repo already.

| Component | Where | Use |
|-----------|-------|-----|
| `parse_transcript_bytes(raw, *, filename=None, format=None, meeting_id=None, drive_created_time=None) -> Transcript` | `src/mnv/ingest.py:826-865` | The single entry point. `Transcript.report` is a `ParseReport` |
| `format_parse_report(report) -> str` | `src/mnv/ingest.py:868-876` | The summary text. Do not reformat it (D-06) |
| `READERS` | `src/mnv/ingest.py:106` | The valid names, in SRC-005 order |
| `EmptyTranscriptError(ValueError)` | `src/mnv/ingest.py:109-113` | Message `transcript contains no utterances` |
| `format_line`, `_mark_error`, `_record`, `SyncResult`, `SourceError`, `RECORD_ERRORS` | `src/mnv/sources.py` | Output shape and per-file error handling |
| pytest ≥ 8 (via uv), Python 3.12.16, uv 0.13.8 | `pyproject.toml:31,42-45` | `addopts = "-m 'not model'"` |

Verbatim quotes of the values used in this document:
- `READERS = ("docx", "whisper", "webvtt", "srt", "speaker-lines", "paragraphs")` [VERIFIED: src/mnv/ingest.py:106]
- `super().__init__("transcript contains no utterances")` [VERIFIED: src/mnv/ingest.py:113]
- `raise ValueError(f"unknown reader {format!r}: expected one of {', '.join(READERS)}")` [VERIFIED: src/mnv/ingest.py:840]
- `if format == "docx" or (format is None and _is_docx_name(filename)):` [VERIFIED: src/mnv/ingest.py:841]
- `raise ValueError("cannot read the file as Whisper JSON")` [VERIFIED: src/mnv/ingest.py:849]
- `f"reader={report.reader} utterances={report.utterance_count} appended={appended}"` / `f" no_speaker={report.missing_speaker} no_time={report.missing_time}"` / `f" timed={timed}/{report.utterance_count}"` [VERIFIED: src/mnv/ingest.py:873-875]
- `"format": Field(_nonempty),` [VERIFIED: src/mnv/config.py:147]
- `validate_sources` raises only `f"missing required key sources.{name}.type"` and `f"missing required key sources.{name}.{key}"` today [VERIFIED: src/mnv/config.py:269-277]
- `DOC_MIME = "application/vnd.google-apps.document"` [VERIFIED: src/mnv/gdrive.py:20]
- `_NOT_DOCX = "cannot read the file as DOCX"` [VERIFIED: src/mnv/docx_text.py:22]
- `return bool(self.errors) or any(line.startswith("error\t") for line in self.lines)` [VERIFIED: src/mnv/sources.py:47]
- `RECORD_ERRORS = (OSError, sqlite3.Error, ManifestError, UnicodeError)` [VERIFIED: src/mnv/sources.py:30]

## Package Legitimacy Audit

No external package is installed or added by this phase. `python-docx==1.2.0` is already pinned and locked (35-D20). **Packages removed:** none. **Packages flagged:** none.

## Architecture Patterns

### Data flow (after this phase)

```
mnv sync ──► _run_sync ──► validate_sources(selected)  ── bad format ──► ConfigError ► stderr, exit 1, nothing read
                              │ ok
                              ▼
            sync() ─► _sync_folder / _sync_drive
                         │ list ─► skipped? ─► "skipped" line
                         │ present.add(key)              (before read and parse, unchanged)
                         │ read bytes (OSError ─► error line + _mark_error)
                         ▼
                      _record:  parse(content, filename, format)
                         │ ValueError ─► "error\t<src>\t<label>\t<reason>" + _mark_error   (no parsed line)
                         │ ok
                         ▼
                      record_entry (RECORD_ERRORS ─► error line, no parsed line)
                         │ ok
                         ▼
                      "<status>\t<src>\t<label>\t<id>"  then  "parsed\t<src>\t<label>\t<summary>"
            removal pass ─► "removed" lines (no parsed line)

mnv add ──► argparse _parse_format (not in READERS ─► usage error, exit 2, before config loads)
        ──► add_file: path checks ─► read ─► parse (ValueError ─► SourceError, exit 1, no manifest)
                     ─► open_manifest ─► record_entry ─► [status line, parsed line] ─► _print_output(*lines)
```

### Pattern 1: one parse helper and `_record` owning both lines (recommended)

```python
# src/mnv/sources.py  (sketch; names are a recommendation)
from mnv.ingest import format_parse_report, parse_transcript_bytes

def parse_summary(content: bytes, *, filename: str | None, format: str | None) -> str:
    """SRC-005, SRC-009: read the bytes with the chosen reader; return the summary text.

    Raises ValueError (including EmptyTranscriptError) when the file cannot be read.
    """
    report = parse_transcript_bytes(content, filename=filename, format=format).report
    return format_parse_report(report)

def _parse_reason(exc: ValueError) -> str:
    if isinstance(exc, UnicodeDecodeError):
        return "cannot decode the file as UTF-8 or UTF-16"   # fixed text; see Pitfall 4
    return " ".join(str(exc).split()) or "cannot read"

def _record(conn, data_dir, result, *, source, key, label, filename, **fields) -> None:
    try:
        summary = parse_summary(fields["content"], filename=filename, format=fields["format"])
    except ValueError as exc:                      # its own try, BEFORE record_entry (D-02)
        result.lines.append(format_line("error", source, label, _parse_reason(exc)))
        with suppress(sqlite3.Error):
            _mark_error(conn, source, key)
        return
    try:
        status, meeting_id = record_entry(conn, data_dir, source=source, key=key, **fields)
    except RECORD_ERRORS as exc:
        ...                                        # unchanged: error line, _mark_error, no parsed line
        return
    result.lines.append(format_line(status, source, label, meeting_id))
    result.lines.append(format_line("parsed", source, label, summary))   # D-07
```

Call sites:
- `_sync_folder`: `filename=part`. This is the file's own name; `.docx` gets detected (D-04).
- `_sync_drive`, a non-Doc file: `filename=item.name`.
- `_sync_drive`, a Google Doc (`item.mime_type == gdrive.DOC_MIME`): pass `filename=None`, or a name that cannot end in `.docx`. See Pitfall 1. This **narrows D-04** for Docs only, and it keeps D-04's purpose: the export is `text/plain`, never a DOCX package.

`record_entry` keeps its signature. **Do not** move the parse into `record_entry`. `tests/test_cli_sync.py::test_failed_commit_keeps_the_committed_cache_copy` calls `record_entry` directly with bytes `b"first\n"` and `b"second\n"`. Its subject is commit rollback, not reading.

### Pattern 2: `add_file` parses before the manifest and returns two lines

```python
# src/mnv/upload.py  (sketch)
    try:
        content = path.read_bytes()
    except OSError as exc:
        raise SourceError(f"cannot read {label}: {exc.strerror or 'read failed'}") from None
    try:
        summary = parse_summary(content, filename=path.name, format=format)
    except ValueError as exc:
        raise SourceError(f"cannot read {label}: {_parse_reason(exc)}") from None   # before open_manifest (D-01)
    ...
    with closing(open_manifest(config.data_dir)) as conn:
        status, meeting_id = record_entry(...)                                         # unchanged
    return [format_line(status, source, key, meeting_id), format_line("parsed", source, key, summary)]

# src/mnv/cli.py
def _run_add(args, config, secrets) -> int:
    _print_output(secrets, *add_file(config, args.file, source=args.source, format=args.format))
    return 0
```

Return **separate lines**, not a string joined with `"\n"`. `_print_output` decides redaction **per line** (`masked = [redact_diagnostic(line, secrets) != line for line in lines]`, `src/mnv/cli.py:110`). The return type changes from `str` to `list[str]`. The only caller is `_run_add` (checked by grep: `tests/` never calls `add_file` directly). Update the docstring, which says "return its output line" and "`format` is stored as given; reader names are not checked here".

`SourceError` already maps to `mnv: error: ...` on stderr with exit 1 (`src/mnv/cli.py:211-215`). The refusal tests' helper `_assert_refused` (`tests/test_cli_add.py:63-68`) fits as-is: exit 1, empty stdout, one stderr line, no manifest rows.

### Pattern 3: unknown reader names (D-05)

**Source `format` goes in `validate_sources`:**
```python
# src/mnv/config.py — import at top: `from mnv.ingest import READERS`
# (no cycle: mnv.ingest imports only the stdlib at module level; python-docx is imported lazily)
    def validate_sources(self, names=None) -> None:
        for name in sorted(...):
            ...existing checks...
            if source.format is not None and source.format not in READERS:
                raise ConfigError(
                    f"sources.{name}.format has an invalid value:"
                    f" expected one of {', '.join(READERS)}"
                )
```
- The message reuses the existing shape `sources.<name>.<key> has an invalid value` (`tests/test_sources_config.py:168`). It lists the readers and does not echo the user's value.
- Do **not** put the check in `SOURCE_COMMON_FIELDS` or `_build_sources`. Those run at `load_config` for **every** command, so a bad `format` would break `mnv search` and `mnv serve` too. D-05 names `validate_sources`, and it covers `mnv sync`, `mnv sync --source NAME` (only that source) and `mnv config check`. Environment overrides are merged before `validate_sources` runs, so they are covered too.

**`mnv add --format` goes in argparse (recommended over `SourceError`):**
```python
# src/mnv/cli.py
def _parse_format(raw: str) -> str:
    """--format READER (SRC-004, SRC-005): one of the reader names in mnv.ingest.READERS."""
    if raw not in READERS:
        raise argparse.ArgumentTypeError(f"must be one of {', '.join(READERS)}")
    return raw
```
- The discriminator is the exit code and its consistency. An empty `--format` is already a usage error with exit 2 (`tests/test_cli_add.py:157-160`), and `--limit` uses the same argparse-type pattern (STATE Phase 20). A bad name belongs with them. It also fails before the config loads and before any file access.
- Keep a usage error for `""`. The membership check covers it, because `""` is not in `READERS`. The existing assertion `"--format" in err` still holds, since argparse prefixes `argument --format:`.
- Backstop: if `add_file` is called with a bad name, the parser's `ValueError("unknown reader ...")` becomes a `SourceError` through Pattern 2. The CLI never reaches that path.

### Anti-patterns to avoid
- **Parse inside `try: ... except RECORD_ERRORS`.** `UnicodeDecodeError` is a `UnicodeError`, which is in `RECORD_ERRORS`. A non-UTF-8 file would then print the write reason `cannot record`, not a read reason. The parse needs its own `except ValueError`.
- **Moving `present.add(...)` after the parse.** It must stay before the read and parse (`sources.py:359`, `:424`). Otherwise a file that fails to parse looks gone, and the removal pass deletes its row and cache copy.
- **Printing a `parsed` line for an `error` line**, or for `removed` or `skipped` lines (D-07).
- **Re-deriving the reader from the suffix.** The reader comes from content (or `.docx` by name). For example, a `.srt`-named file holding WebVTT reads as `reader=webvtt`. This was measured in `test_drive_rename_with_new_suffix_replaces_cache_copy`'s data.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Reader detection | suffix maps or `if name.endswith(...)` | `parse_transcript_bytes(..., format=None)` | SRC-005 order, the BOM and UTF-16 handling, and the DOCX-by-name rule are already done and tested (phase 35) |
| Summary text | f-strings in sources or cli | `format_parse_report` | D-06 forbids reformatting; `timed=k/n` is exact (35-D08) |
| Reader-name list in messages | a literal tuple in cli/config | `mnv.ingest.READERS` | One source of truth |
| Field sanitising of output | manual `.replace("\t", ...)` | `format_line` | It strips C0, DEL, C1, U+2028 and U+2029 per field |

## Test Migration Inventory (the main planning input)

Method: a scratchpad pytest plugin, never committed, wrapped `mnv.sources._record` and `mnv.cli.add_file` to act as Patterns 1 and 2. I ran the whole suite with it. Without the plugin: **1679 passed**. With error lines only: **8 failed**. With error lines and `parsed` lines: **50 failed, 1629 passed**, and every failure is in the four files below. [VERIFIED: simulation run this session]

### Group Z: zero-utterance inputs (6 tests). D-03 applies.

| Test | Zero-utterance input | Action |
|------|----------------------|--------|
| `tests/test_cli_sync.py::test_sync_suffix_edges` | `empty.txt` = `b""` | D-03: keep the file. Expect exit 1, `error\tteam\tempty.txt\ttranscript contains no utterances` in the list position of `empty.txt` (sorted after `a.tar.txt` and its `parsed` line), no row and no cache copy for `empty.txt` |
| `tests/test_cli_sync.py::test_sync_never_writes_to_the_source_folder` | `sub/b.vtt` = `WEBVTT\n` | D-03: give it a cue, `WEBVTT\n\n00:01.000 --> 00:02.000\nhi\n` |
| `tests/test_gdrive.py::test_drive_name_holding_a_slash_keeps_it_in_the_meeting_id` | blobs `v1` = `WEBVTT\n`, `v2` = `WEBVTT\n\n` | D-03: give both blobs a cue. Expected list gets two `parsed` lines |
| `tests/test_gdrive.py::test_drive_file_listed_twice_is_one_row` | blob `v1` = `WEBVTT\n` | D-03: give it a cue. Expected `["new\tdrive\tcall.vtt\tcall", "parsed\tdrive\tcall.vtt\treader=webvtt ..."]` |
| **`tests/test_cli_sync.py::test_sync_skips_files_that_are_not_accepted`** (missed by D-03) | `README.md` = `# Notes\n`. In paragraphs, a first `#` line is the header, so there are 0 utterances. It is read only in the second sync, with `suffixes: [.txt, .md]` | Apply D-03's "other subject" rule. Change `_not_accepted_folder`'s README bytes (`tests/test_cli_sync.py:404`) to hold one text line, for example `# Notes\nfirst point\n` |
| **`tests/test_cli_sync.py::test_sync_no_longer_accepted_file_is_removed`** (missed by D-03) | same helper, README read in the first sync | Same helper change. Also update `assert readme_cache.read_bytes() == b"# Notes\n"` (`tests/test_cli_sync.py:446`) to the new bytes |

### Group D5: tests that assert the old "no reader name is checked" contract (2 tests). D-05 changes them.

They need a rewrite, not just extra lines. Justification, in the same form as D-03: the old expectation (an unknown name accepted and stored) is exactly what D-05 forbids. The new assertions are at least as strict: exit code, exact stderr text, and nothing written.

| Test | Old assertion | New expectation |
|------|---------------|-----------------|
| `tests/test_cli_sync.py::test_sync_stores_source_format` (lines 666-693) | loop `("srt", "no-such-reader")`, both exit 0, comment "No reader name is checked" | Keep `webvtt` and `srt`. The parsed lines now show `reader=webvtt` and then `reader=srt` for the unchanged `a.txt` bytes. That proves the source format reaches the reader (SRC-005) and that `format` is still stored. For `no-such-reader`: `ConfigError` before any read. So `(1, [], ["mnv: error: sources.team.format has an invalid value: expected one of docx, whisper, webvtt, srt, speaker-lines, paragraphs"])`, and the manifest rows are unchanged, including `plain`, which is not synced. **Do not** expect a per-file error line; that was only an artifact of the simulation |
| `tests/test_cli_add.py::test_add_stores_format` (lines 149-163) | `--format anything-at-all` exit 0 and stored | `--format anything-at-all` gives `SystemExit` code 2, stderr names `--format` and lists the readers, no `.mnv` row for `b.txt`. Keep `a.srt --format srt` (summary `reader=srt ...`), `c.txt` with no format (stored `None`), and the empty `--format` gives exit 2. Expected `formats == {"a.srt": "srt", "c.txt": None}`, or give `b.txt` a valid name such as `paragraphs` |

### Group P: exact output lists that gain `parsed` lines (42 tests). Mechanical.

Each `new`, `changed` or `unchanged` line is followed by `parsed\t<source>\t<label>\t<summary>`. `error`, `removed` and `skipped` lines get none.

- `tests/test_cli_sync.py` (26): `test_sync_twice_reports_new_then_unchanged`, `test_sync_reports_changed_and_removed`, `test_sync_detects_a_same_size_change`, `test_sync_unreadable_file_is_an_error_line`, `test_sync_error_keeps_the_existing_row`, `test_sync_unreadable_subfolder_removes_nothing`, `test_sync_source_option_selects_one_source`, `test_sync_control_characters_in_names`, `test_sync_unicode_line_separators_in_names`, `test_sync_lists_removed_lines_last`, `test_sync_skips_symlinks_without_reading_targets`, `test_sync_skips_the_data_dir_inside_a_source`, `test_sync_suffix_case_is_exact`, `test_sync_id_clash_across_two_sources`, `test_sync_folder_move_gets_new_key_and_clash_id`, `test_sync_reappearing_file_keeps_its_id`, `test_sync_identical_files_get_two_ids`, `test_sync_unicode_names_keep_letters`, `test_sync_cache_write_failure_does_not_stop_the_others`, `test_sync_cache_delete_failure_keeps_the_row_for_the_next_sync`, `test_sync_name_that_is_not_utf8_gets_a_safe_label`, `test_sync_restores_a_missing_cache_copy_of_an_unchanged_file`, `test_sync_reads_a_source_folder_beside_the_cache_in_the_data_dir`, `test_sync_source_option_checks_only_that_source`, `test_sync_manifest_failure_on_a_read_error_does_not_stop_the_others`, `test_sync_manifest_failure_in_one_source_keeps_lines_and_other_sources`
- `tests/test_cli_add.py` (4): `test_add_upload_registers_weekly_sync`, `test_add_other_source_name`, `test_add_twice_is_unchanged`, `test_add_id_clash_with_a_synced_meeting` (this one also asserts a `mnv sync` output list)
- `tests/test_gdrive.py` (10): `test_drive_source_exports_doc_and_downloads_vtt`, `test_drive_rename_keeps_row_and_meeting_id`, `test_drive_cache_write_failure_does_not_stop_the_others`, `test_drive_authorized_user_credentials_use_readonly_scope`, `test_drive_skips_shortcuts_other_google_files_and_unaccepted_names`, `test_drive_download_error_is_an_error_line`, `test_drive_listing_failure_removes_nothing`, `test_drive_incomplete_search_removes_nothing`, `test_drive_folder_id_outside_the_id_alphabet_is_never_queried`, `test_drive_without_extra_is_one_error_line`
- `tests/test_sources_config.py` (2): `test_source_path_override_reaches_sync`, `test_data_dir_override_moves_the_manifest`

Tests that already use membership checks (`"..." in out`) or only check the exit code are not affected, for example `test_sync_never_enters_the_cache_through_a_linked_folder`. Do not convert any exact comparison into a membership check (AGENTS.md).

**Summary texts measured for the inputs these tests use** (`format_parse_report`, measured this session):

| Bytes | format | Summary |
|-------|--------|---------|
| `Anna: hello\n`, `Marco: hi\n`, `Anna: hi\n`, `Анна: привіт\n`, BOM + `Anna: plan for Q3\r\n` (Doc) | None | `reader=speaker-lines utterances=1 appended=none no_speaker=0 no_time=1 timed=0/1` |
| any one plain line (`first\n`, `a\n`, `hello\n`, `same words\n`, `aaaa\n`, ...) | None | `reader=paragraphs utterances=1 appended=none no_speaker=1 no_time=1 timed=0/1` |
| `WEBVTT\n\n00:01.000 --> 00:02.000\nhi\n` | None | `reader=webvtt utterances=1 appended=none no_speaker=1 no_time=0 timed=1/1` |
| `WEBVTT\n\n00:01.000 --> 00:02.000\n<v Anna>hi\n` | None | `reader=webvtt utterances=1 appended=none no_speaker=0 no_time=0 timed=1/1` |
| `a.txt\n` | `webvtt` | `reader=webvtt utterances=1 appended=none no_speaker=1 no_time=1 timed=0/1` |
| `a.txt\n` or `Anna: hello\n` | `srt` | `reader=srt utterances=1 appended=none no_speaker=1 no_time=1 timed=0/1` |

**Fixture summaries** for the new tests (`tests/fixtures/formats/`, read with their own names, no format):
- `document.docx`: `reader=docx utterances=2 appended=5,7 no_speaker=0 no_time=1 timed=1/2`
- `numbered.srt`: `reader=srt utterances=4 appended=none no_speaker=2 no_time=0 timed=4/4`
- `teams.vtt`: `reader=webvtt utterances=5 appended=none no_speaker=1 no_time=0 timed=5/5`
- `turns.txt`: `reader=speaker-lines utterances=5 appended=7 no_speaker=0 no_time=2 timed=3/5`
- `ukrainian.txt`: `reader=paragraphs utterances=8 appended=none no_speaker=8 no_time=8 timed=0/8`
- `whisper.json`: `reader=whisper utterances=3 appended=none no_speaker=0 no_time=0 timed=3/3`
- `turns.txt` with `format=paragraphs`: `reader=paragraphs utterances=1 appended=none no_speaker=1 no_time=1 timed=0/1`. This is the CONTEXT example for an explicit choice that differs from detection.
- `turns.txt` with `format=docx`: `ValueError cannot read the file as DOCX`. With `format=whisper`: `ValueError cannot read the file as Whisper JSON`.

Rather than hard-coding summary strings next to fixtures, new tests can compute the expected text with `format_parse_report(parse_transcript_bytes(...).report)`. They can also assert the `reader=` field from `*.expected.json`'s `"reader"` key, which ties the CLI line to the phase 35 oracle.

## Common Pitfalls

### Pitfall 1: A Google Doc whose name ends in `.docx`
**What goes wrong:** `_sync_drive` passes `filename=item.name` for a Doc titled for example `Plan.docx`, which is common when a Word file is converted to a Doc. The parser then picks DOCX by name, the exported `text/plain` bytes fail, and the Doc becomes `error\t...\tcannot read the file as DOCX`. [VERIFIED: measured with `parse_transcript_bytes(b"\xef\xbb\xbfAnna: plan for Q3\r\n", filename="notes.docx")` gives `ValueError cannot read the file as DOCX`. With `filename="Q3 plan"` it reads as `reader=speaker-lines`.]
**How to avoid:** For `item.mime_type == gdrive.DOC_MIME`, pass `filename=None`, or a name with the cache suffix appended. Only the report is used in this phase, so the title fallback does not matter.
**Test:** a fake Doc named `Plan.docx` gives `new` and then `parsed\t...\treader=speaker-lines ...`.

### Pitfall 2: Parse errors caught as write errors
**What goes wrong:** If the parse sits inside `record_entry` or inside `except RECORD_ERRORS`, a `UnicodeDecodeError` is reported as `cannot record`, and the file may already be cached. **How to avoid:** use a separate `try/except ValueError` before `record_entry` (D-02).

### Pitfall 3: Losing the row of a file that fails to parse
**What goes wrong:** `present.add(key)` placed after the parse lets the removal pass mark the row `removed` and delete its cache copy. **How to avoid:** leave `present.add` where it is, before the read. `_mark_error` keeps the row, its sha256, its cache copy and its id. Its `status != 'removed'` guard keeps a removed row removed (36-01).
**Test:** sync a good file, then overwrite it with `b""` and sync again. Expect the `error` line and exit 1. The row has `status == "error"` with the old sha256, meeting id and cache bytes.

### Pitfall 4: Noisy or unstable error reasons
`str(UnicodeDecodeError)` is a codec message, for example `'utf-16-le' codec can't decode byte 0x00 in position 2: truncated data`. The other `ValueError` texts are fixed mnv texts: `transcript contains no utterances`, `unknown reader ...`, `cannot read the file as DOCX`, `cannot read the file as Whisper JSON`, `cannot read Whisper JSON: segment N ...`. **Recommendation:** reuse the message for mnv's own `ValueError`s (CONTEXT discretion), and use one fixed text for `UnicodeDecodeError`, for example `cannot decode the file as UTF-8 or UTF-16`. Check `UnicodeDecodeError` before `ValueError`. No reason text contains file content, and output passes `_print_output` redaction anyway.

### Pitfall 5: An explicit `format` overrides `.docx` detection
Per SRC-005 and 35-07, an explicit format wins over the `.docx` name. So a folder source with `format: speaker-lines` that holds a `.docx` decodes the zip as UTF-8 and gets an error line. With `format: docx`, every `.txt` file and every Google Doc fails. This is correct behaviour, not a bug. Add one test so the behaviour is pinned (`format: docx` + a `.txt` gives an `error` line, exit 1, and the other files go on).

### Pitfall 6: Existing manifests that hold empty files
A row recorded by phase 36 for an empty file becomes an `error` line with status `error` on the next sync. Its old cache copy and id are kept. This is expected and needs no migration.

### Pitfall 7: Cost of parsing every file on every sync
D-06 parses `unchanged` files too. DOCX parsing goes through python-docx and lxml. That is acceptable for local folders, but note it in the SUMMARY. Do not add a sha256-based skip; it would break D-06.

## Runtime State Inventory

This is not a rename phase. One runtime effect matters: the **manifest rows** of files that now fail to parse move to `status = 'error'` on the next sync (Pitfall 6). That is a code effect, and no data migration is needed. Live service config: none. OS-registered state: none. Secrets and env vars: none changed. Build artifacts: none.

## Code Examples

The new-test skeleton for an explicit source format (SRC-005), in the style of `tests/test_cli_sync.py`:
```python
import shutil
from mnv.ingest import format_parse_report, parse_transcript_bytes

FORMATS = Path(__file__).parent / "fixtures" / "formats"

def test_sync_source_format_chooses_the_reader(tmp_path, monkeypatch, capsys):
    source = _team_source(tmp_path, monkeypatch)
    shutil.copy(FORMATS / "turns.txt", source / "turns.txt")
    _write_config(tmp_path, TEAM_CONFIG + "    format: paragraphs\n")
    code, out, err = _sync(capsys)
    assert (code, err) == (0, [])
    assert out[0] == "new\tteam\tturns.txt\tturns"
    assert out[1].startswith("parsed\tteam\tturns.txt\treader=paragraphs ")   # detection alone gives speaker-lines
```

## State of the Art

| Old (phase 36) | New (phase 37) |
|----------------|----------------|
| `format` stored on the row, never used | `format` chooses the reader, and is still stored |
| Any non-empty `format` / `--format` accepted | Only `READERS` names; others give a config error (exit 1) or a usage error (exit 2) |
| Empty file recorded as a meeting | Error line, exit 1, nothing recorded (SRC-009) |
| `add_file(...) -> str` | `add_file(...) -> list[str]` (status line + parsed line) |

Docs that become stale: `README.md:21` says "`format` names a reader and is stored as given." Update that sentence to name the six readers and the summary line. README is not a PRC-001 page. The README key table (`sources.<name>.format | — | Any | Optional`) stays correct: "Any" is the provider column. `tests/test_config_docs.py` checks that table, not the prose. Also update the `cli.py` module docstring to mention SRC-005 and SRC-009. Then update the comments that D-05 names (`cli.py:57`, `upload.py:31`).

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | Passing `filename=None` for Google Docs is acceptable under D-04's intent | Pattern 1, Pitfall 1 | Low. If the owner wants the name passed, Docs titled `*.docx` fail; the alternative is `item.name + ".txt"` |
| A2 | A fixed text for `UnicodeDecodeError` fits "reuses the ValueError message" (discretion) | Pitfall 4 | Low. It is wording only |
| A3 | argparse (exit 2) is preferred over `SourceError` (exit 1) for `--format` | Pattern 3 | Low. CONTEXT leaves the choice to the planner. Only `test_add_stores_format` depends on it |
| A4 | The exact config message `sources.<name>.format has an invalid value: expected one of ...` | Pattern 3 | Low. Wording only; it must list the readers (D-05) |

## Open Questions (RESOLVED)

1. **Should README.md line 21 change in this ticket?** What we know: the sentence becomes false. Recommendation: yes, one sentence. Correct docs are part of the changed behaviour, not an extra feature.
   RESOLVED: yes. 37-03 Task 2 rewrites README.md line 21 only (the six reader names, detection without `format`, the config error, the `parsed` line and the zero-utterance error). Its grep gates check that `stored as given` is gone and `speaker-lines` is present.
2. **`mnv config check` with a bad `format`.** It now exits 1 with the D-05 message, because it calls `validate_sources()`. Recommendation: add one test in `tests/test_sources_config.py` or `tests/test_cli_config.py`.
   RESOLVED: 37-01 Task 3 adds `test_config_check_rejects_an_unknown_source_format` (cases `nope` and `SRT`) to `tests/test_sources_config.py`. It asserts exit 1 and the single D-05 stderr line. 37-01 frontmatter truth D-05 states the same behaviour.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| uv | tests, lint | ✓ | 0.13.8 | — |
| Python | runtime | ✓ | 3.12.16 (via uv) | — |
| python-docx / lxml | DOCX fixture in tests | ✓ (locked) | 1.2.0 | — |
| Network | — | not needed | — | — |

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest ≥ 8 (uv-managed), `addopts = "-m 'not model'"` |
| Config file | `pyproject.toml` `[tool.pytest.ini_options]` |
| Quick run command | `uv run --offline --frozen pytest -q tests/test_cli_sync.py tests/test_cli_add.py tests/test_gdrive.py tests/test_sources_config.py` (~2 s) |
| Full suite command | `uv run --offline --frozen pytest -q` (~110 s, 1679 tests at baseline) plus `uv run --offline --frozen ruff check .` |

### Phase Requirements → Test Map
| Req ID | Behaviour | Type | Automated Command | File Exists? |
|--------|-----------|------|-------------------|-------------|
| SRC-005-a | Source `format` reaches the reader (`turns.txt` + `format: paragraphs` gives `reader=paragraphs`) | integration (CLI) | `uv run --offline --frozen pytest -q tests/test_cli_sync.py -k format` | ❌ new test |
| SRC-005-b | `mnv add --format` chooses the reader (`turns.txt --format paragraphs`) | integration | `... tests/test_cli_add.py -k format` | ❌ new test |
| SRC-005-c | No format: detection order per fixture via sync (reader per `*.expected.json`, including `document.docx` detected by name) | integration | `... tests/test_cli_sync.py -k fixture` | ❌ new test |
| SRC-005-d | Unknown source `format` gives a `ConfigError` listing the readers, nothing read (sync and `config check`) | integration | `... tests/test_cli_sync.py tests/test_sources_config.py -k format` | ❌ rewrite `test_sync_stores_source_format` + new |
| SRC-005-e | Unknown `--format` gives exit 2, readers listed, nothing written | integration | `... tests/test_cli_add.py -k format` | ❌ rewrite `test_add_stores_format` |
| SRC-005-f | Google Doc named `*.docx` reads as text (Pitfall 1) | integration (fake Drive) | `... tests/test_gdrive.py -k docx` | ❌ new test |
| SRC-009-a | `parsed` line after each new, changed or unchanged line in sync (folder) | integration | `... tests/test_cli_sync.py` | ❌ Group P edits + new |
| SRC-009-b | `parsed` line in sync (Drive) | integration | `... tests/test_gdrive.py` | ❌ Group P edits |
| SRC-009-c | `parsed` line after the `mnv add` status line | integration | `... tests/test_cli_add.py` | ❌ Group P edits + new |
| SRC-009-d | Zero-utterance file in sync: error line, exit 1, others go on, no row and no cache (new key) | integration | `... tests/test_cli_sync.py::test_sync_suffix_edges` | ✅ rewrite per D-03 |
| SRC-009-e | Zero-utterance file in sync for an existing key: `_mark_error` keeps sha256, cache and id | integration | `... tests/test_cli_sync.py -k empty` | ❌ new test |
| SRC-009-f | Zero-utterance file in add: `SourceError`, exit 1, no `.mnv` created | integration | `... tests/test_cli_add.py -k empty` | ❌ new test |
| SRC-004 | Upload key, id, origin and refusals unchanged | regression | `... tests/test_cli_add.py` | ✅ (Group P edits only) |
| D-08 | STATE.md has no `blocked by #76` | doc check | `grep -c 'blocked by #76' .planning/STATE.md` gives `0` | n/a |
| AGENTS | No local user paths in tracked files | unit | `uv run --offline --frozen pytest -q tests/test_no_local_paths.py` | ✅ |

### Sampling Rate
- **Per task commit:** the quick run command above.
- **Per wave merge:** the full suite and ruff.
- **Phase gate:** full suite green (expected: 1679 plus the new tests, 0 skipped beyond the 4 `model` deselections) before `/gsd-verify-work`.

### Wave 0 Gaps
- [ ] The new tests listed as ❌ above. No new framework, conftest or fixture file is needed: copy `tests/fixtures/formats/*` into `tmp_path` with `shutil.copy`. The Drive fake (`fake_drive.blobs`) takes `fixtures/formats` bytes directly.
- [ ] Order the work so that Group Z, Group D5 and Group P change **in the same plan or wave** as the code they depend on. Otherwise the suite is red between commits.

## Security Domain

### Applicable ASVS Categories (Level 1)

| ASVS Category | Applies | Standard Control |
|---------------|---------|------------------|
| V2 Authentication | no | — |
| V3 Session Management | no | — |
| V4 Access Control | no | the read-only source rule is unchanged (`test_sync_never_writes_to_the_source_folder`) |
| V5 Input Validation | yes | Reader names allow-listed against `READERS` (config and argparse). File bytes are untrusted: the parser maps every failure to `ValueError`, and the docx module maps zip, XML and package failures (`docx_text.py:35-54`). Malformed or deeply nested JSON is caught (`_whisper_segments`, `ValueError`/`RecursionError`) |
| V6 Cryptography | no | sha256 use is unchanged |
| V7 Errors and Logging | yes | Error reasons are fixed texts or codec text. No file content appears in output. Output goes through `format_line` (control characters stripped) and `_print_output` (secret redaction per line) |
| V12 Files and Resources | yes | No new file writes. The parse runs in memory on bytes that were already read. A file that fails to parse is never cached (D-02) |

### Known Threat Patterns

| Pattern | STRIDE | Mitigation |
|---------|--------|------------|
| Control or line-separator characters in a file name forging extra output lines | Tampering / Spoofing | `format_line` on the `parsed` line too (D-07). The summary text itself holds no tabs |
| A secret value appearing in a reason or summary | Information disclosure | `_print_output` per-line redaction. Keep `add_file`'s lines separate |
| Malicious DOCX (XXE, damaged zip) | Tampering / DoS | python-docx `resolve_entities=False`; failures become `ValueError` (35-03). A decompression bomb is a pre-existing LOW risk and out of scope |
| Huge or binary file read as text | DoS | Unchanged from phase 36: sync already reads the whole file into memory. The parse adds CPU only |

## Sources

### Primary (HIGH confidence)
- This worktree: `src/mnv/sources.py`, `src/mnv/upload.py`, `src/mnv/cli.py`, `src/mnv/config.py`, `src/mnv/ingest.py`, `src/mnv/docx_text.py`, `src/mnv/gdrive.py`, `tests/test_cli_sync.py`, `tests/test_cli_add.py`, `tests/test_gdrive.py`, `tests/test_sources_config.py`, `tests/test_no_local_paths.py`, `README.md`, `pyproject.toml`, all read this session.
- Spec: `openspec/changes/add-providers-and-readers/specs/sources/spec.md` (SRC-004, SRC-005, SRC-009) and `design.md` D2, read this session and not restated.
- Measurements: the baseline suite run (1679 passed); the simulation runs (errors only: 8 failed; full: 50 failed); `parse_transcript_bytes` probes for fixtures, test inputs, `.docx`-named Doc text, undecodable and nested-JSON bytes.

### Secondary / Tertiary
- None. No web sources were needed. This phase is wiring inside the codebase.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH. Everything is in the repo, read and quoted.
- Architecture: HIGH. The call sites and constraints were read, and the simulation proved the line order and error handling.
- Test inventory: HIGH. It was measured, not inferred. Group D5's exact new stderr text depends on A4 wording.
- Pitfalls: HIGH for 1 to 4 (measured or read); MEDIUM for 7 (no performance measurement).

**Research date:** 2026-12-14
**Valid until:** until the next change to `mnv.sources`, `mnv.upload` or `mnv.ingest` on this branch
