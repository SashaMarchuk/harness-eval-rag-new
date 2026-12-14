# Phase 37: Wire readers into sync and add - Pattern Map

**Mapped:** 2026-12-14
**Files analyzed:** 10 (5 source/doc, 4 test, 1 planning state)
**Analogs found:** 10 / 10 (all analogs are in the same files being changed)

Requirement text is in `openspec/changes/add-providers-and-readers/specs/sources/spec.md` (SRC-004, SRC-005, SRC-009). It is not restated here.

## File Classification

| Modified File | Role | Data Flow | Closest Analog | Match Quality |
|---|---|---|---|---|
| `src/mnv/sources.py` (`_sync_folder`, `_sync_drive`, `_record`, new parse helper) | service | batch (file-I/O + manifest) | same file: read-error branch at `sources.py:360-367`, `_record` at `:245-263` | exact |
| `src/mnv/upload.py` (`add_file`) | service | request-response (file-I/O) | same file: read refusal at `upload.py:59-61` | exact |
| `src/mnv/cli.py` (`_parse_format`, `_run_add`, module docstring) | controller (argparse) | request-response | `_parse_limit` at `cli.py:50-53`; `_run_sync` output at `:300-304` | exact |
| `src/mnv/config.py` (`validate_sources`) | config validation | transform | same method `config.py:269-277`; "invalid value" message at `:464` | exact |
| `README.md` (line 21 prose) | docs | n/a | existing sentence | n/a |
| `tests/test_cli_sync.py` | test | integration (CLI) | `test_sync_stores_source_format` `:666-693` | exact |
| `tests/test_cli_add.py` | test | integration (CLI) | `test_add_stores_format` `:149-163`, `_assert_refused` `:63-68` | exact |
| `tests/test_gdrive.py` | test | integration (fake Drive) | tests using `fake_drive.blobs` (`:280`, `:332`, `:339`) | exact |
| `tests/test_sources_config.py` | test | unit | "invalid value" cases `:91-151` | exact |
| `.planning/STATE.md` | planning state | n/a | `pending_checks` rows "blocked by #76" | n/a |

## Pattern Assignments

### `src/mnv/sources.py` (service, batch)

**Imports** (lines 9-22). Add `from mnv.ingest import format_parse_report, parse_transcript_bytes`. `mnv.ingest` imports nothing from `mnv`, so there is no import cycle.
```python
from mnv import gdrive
from mnv.config import Config, SourceConfig
from mnv.manifest import ManifestError, assign_meeting_id, name_suffix, now_utc, open_manifest
from mnv.search import strip_control_chars
```

**Per-file error pattern to copy for a parse failure** (lines 360-367, folder read error). The D-01 parse error uses the same three steps: error line, `_mark_error` under `suppress(sqlite3.Error)`, `continue`.
```python
        present.add(label)
        try:
            content = path.read_bytes()
            modified_time = _modified_time(path)
        except OSError as exc:
            result.lines.append(format_line("error", name, label, exc.strerror or "cannot read"))
            with suppress(sqlite3.Error):
                _mark_error(conn, name, label)
            continue
```
Drive twin (lines 424-431): same shape with `item.id` as key and `item.label` as label. Keep `present.add(...)` before the read and the parse (`:359`, `:424`). Otherwise a file that fails to parse looks removed.

`_mark_error` (lines 279-285) only updates an existing non-removed row. A new key therefore gets no row (D-01) without extra code.

**Status-line pattern** (`_record`, lines 245-263). Per D-07, append the `parsed` line directly after the success line, and only on success:
```python
    try:
        status, meeting_id = record_entry(conn, data_dir, source=source, key=key, **fields)
    except RECORD_ERRORS as exc:
        result.lines.append(format_line("error", source, label, _write_reason(exc)))
        with suppress(sqlite3.Error):
            _mark_error(conn, source, key)
        return
    result.lines.append(format_line(status, source, label, meeting_id))
```
The `parsed\t<source>\t<label>\t<summary>` line is `format_line("parsed", source, label, summary)` (lines 55-62). It strips control characters and U+2028/U+2029. `SyncResult.failed` (line 47) checks only the `error\t` prefix, so `parsed` lines do not change the exit code.

**Call sites:** `_record(...)` at `:368-381` (folder, `name=part`, `format=source.format`) and `:432-446` (Drive, `name=item.name`, `format=source.format`). Pass `filename=` the file's own name and `format=source.format` to the parser (D-04). Note for Drive: a Google Doc (`DOC_MIME`, line 413) is exported as text. Do not let a Doc named `*.docx` be read by the docx reader (RESEARCH SRC-005-f). Pass a filename that is not a `.docx` name, or `format` handling that avoids it, for Docs.

**Do not** put the parse inside `record_entry` (`:149`). `test_failed_commit_keeps_the_committed_cache_copy` calls it directly with non-transcript bytes.

---

### `src/mnv/upload.py` (service, request-response)

**Refusal pattern to copy** (lines 59-62): all checks raise `SourceError` before `open_manifest`.
```python
    try:
        content = path.read_bytes()
    except OSError as exc:
        raise SourceError(f"cannot read {label}: {exc.strerror or 'read failed'}") from None
    modified_time = datetime.fromtimestamp(info.st_mtime, UTC).isoformat(timespec="seconds")

    with closing(open_manifest(config.data_dir)) as conn:
```
Insert the parse between the read and `with closing(open_manifest(...))`. Map `ValueError` to `SourceError(f"{label}: {reason}")` (D-01).

**Return** (line 78): `return format_line(status, source, key, meeting_id)`. Change it to a list: `[format_line(status, ...), format_line("parsed", source, key, summary)]`. The return type becomes `list[str]`. The only caller is `cli._run_add`. Update the docstring (lines 28-32): "return its output line" and "reader names are not checked here".

---

### `src/mnv/cli.py` (controller)

**Argparse type-check analog** (lines 50-53, `_parse_limit`):
```python
def _parse_limit(raw: str) -> int:
    """--limit N (SRCH-002): a whole number from 1 to MAX_K, else a usage error."""
    if _LIMIT_RE.fullmatch(raw) is None or not 1 <= int(raw) <= MAX_K:
        raise argparse.ArgumentTypeError(f"must be a whole number from 1 to {MAX_K}")
    return int(raw)
```
Current `_parse_format` (lines 56-60) to extend with a `READERS` check (exit 2, lists readers):
```python
def _parse_format(raw: str) -> str:
    """--format READER (SRC-004): stored as given; reader names are not checked here."""
    if not raw.strip():
        raise argparse.ArgumentTypeError("must not be empty")
    return raw
```
**`_run_add`** (lines 307-310). Unpack the list, because `_print_output` redacts per line (`cli.py:110`):
```python
def _run_add(args: argparse.Namespace, config: Config, secrets: set[str]) -> int:
    line = add_file(config, args.file, source=args.source, format=args.format)
    _print_output(secrets, line)
    return 0
```
→ `_print_output(secrets, *lines)`, like `_run_sync` at line 301: `_print_output(secrets, *result.lines)`.

---

### `src/mnv/config.py` (config validation)

**Analog** (lines 269-277, `validate_sources`). Add the `format` check in this loop. `_run_sync` and `mnv config check` already call it.
```python
    def validate_sources(self, names: Collection[str] | None = None) -> None:
        """Require the type and mandatory options of each named source (default: all)."""
        for name in sorted(self.sources if names is None else names):
            source = self.sources[name]
            if source.type is None:
                raise ConfigError(f"missing required key sources.{name}.type")
            for key, description in source_fields(source.type).items():
                if description.required and key not in source.options:
                    raise ConfigError(f"missing required key sources.{name}.{key}")
```
Message shape to reuse (line 464): `raise ConfigError(f"{path}.{key} has an invalid value")`. RESEARCH proposes `sources.<name>.format has an invalid value: expected one of <READERS>`, without echoing the user value. Field declaration today: `"format": Field(_nonempty),` (line 147). Import `READERS` from `mnv.ingest` (no cycle).

---

### `tests/test_cli_sync.py` (test)

**Analog** (lines 666-693, `test_sync_stores_source_format`). It shows the helpers `_write_config`, `_sync(capsys) -> (code, out_lines, err_lines)` and `_rows(tmp_path)`:
```python
    _write_config(tmp_path, config.format(format="webvtt"))
    ...
    assert _sync(capsys) == (0, ["new\tplain\tb.txt\tb", "new\tteam\ta.txt\ta"], [])
    assert [(row["source"], row["format"]) for row in _rows(tmp_path)] == [
        ("plain", None),
        ("team", "webvtt"),
    ]
```
Rewrite the `no-such-reader` loop to expect `(1, [], ["mnv: error: sources.team.format has an invalid value: ..."])` (RESEARCH line 303). New tests copy `tests/fixtures/formats/*` (`turns.txt`, `teams.vtt`, `numbered.srt`, `whisper.json`, `document.docx`, `ukrainian.txt`, each with `*.expected.json`) into `tmp_path` with `shutil.copy`. Zero-utterance edits: `test_sync_suffix_edges`, `test_sync_never_writes_to_the_source_folder`, and the `_not_accepted_folder` README bytes (line 404, plus line 446 assertion). See RESEARCH lines 290-295 for each one.

### `tests/test_cli_add.py` (test)

**Refusal helper to reuse as-is** (lines 63-68):
```python
def _assert_refused(tmp_path: Path, code: int, out: list[str], err: list[str]) -> None:
    assert code == 1
    assert out == []
    assert len(err) == 1, err
    assert err[0].startswith("mnv: error: ")
    assert _rows(tmp_path) == []
```
**Usage-error pattern** (lines 157-160) for an unknown `--format`:
```python
    with pytest.raises(SystemExit) as excinfo:
        main(["add", "d.txt", "--format", ""])
    assert excinfo.value.code == 2
    assert "--format" in capsys.readouterr().err
```
Change line 155 (`anything-at-all` exit 0) and line 163 (expected `formats`) per RESEARCH line 304.

### `tests/test_gdrive.py` (test)

Fake blob pattern (line 339): `fake_drive.blobs["v1"] = b"WEBVTT\n"`. Replace zero-cue blobs with `b"WEBVTT\n\n00:01.000 --> 00:02.000\nhi\n"` in the two tests that D-03 names. Add `parsed\tdrive\t<label>\treader=...` lines to the exact output lists (10 tests, RESEARCH line 312).

### `tests/test_sources_config.py` (test)

Parametrised "invalid value" rows (lines 91-151), for example `("MNV_SOURCES__TEAM__PATH", "''", "sources.team.path has an invalid value")`. Add a bad-`format` case via `validate_sources` / `mnv config check`.

## Shared Patterns

### Output lines
**Source:** `src/mnv/sources.py:55-62` (`format_line`). **Apply to:** every new `parsed` and `error` line in sync and add. Never build tab lines by hand.

### Per-file error in sync (SRC-003)
**Source:** `src/mnv/sources.py:364-367`. **Apply to:** a parse `ValueError` in `_sync_folder` and `_sync_drive`. Error line, then `_mark_error` under `suppress(sqlite3.Error)`, then `continue`. Keep the parse outside the `RECORD_ERRORS` try in `_record`.

### Refuse before the manifest opens
**Source:** `src/mnv/upload.py:59-61`. **Apply to:** a parse failure in `add_file` (`SourceError`, exit 1 via `cli.py:211-215`).

### Redacted output
**Source:** `src/mnv/cli.py:301` (`_print_output(secrets, *result.lines)`). **Apply to:** `_run_add`. Pass separate lines, never a string joined with `"\n"`.

### Reader allow-list
**Source:** `src/mnv/ingest.py:106` (`READERS`) and the message at `:840`. **Apply to:** `cli._parse_format` and `Config.validate_sources`.

## No Analog Found

None. Every change extends an existing pattern in the same module.

## Metadata

**Analog search scope:** `src/mnv/` (sources, upload, cli, config, ingest), `tests/test_cli_sync.py`, `tests/test_cli_add.py`, `tests/test_gdrive.py`, `tests/test_sources_config.py`, `tests/fixtures/formats/`
**Files scanned:** 10
**Pattern extraction date:** 2026-12-14
