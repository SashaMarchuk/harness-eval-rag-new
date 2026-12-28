---
phase: 85-ticket-174-reader-input-limits
verified: 2026-12-28T06:07:44Z
status: passed
score: 7/7 must-haves verified
covered_files: [
  ".planning/phases/85-ticket-174-reader-input-limits/85-01-PLAN.md",
  ".planning/phases/85-ticket-174-reader-input-limits/85-01-SUMMARY.md",
  ".planning/phases/85-ticket-174-reader-input-limits/85-02-PLAN.md",
  ".planning/phases/85-ticket-174-reader-input-limits/85-02-SUMMARY.md",
  ".planning/phases/85-ticket-174-reader-input-limits/85-03-PLAN.md",
  ".planning/phases/85-ticket-174-reader-input-limits/85-03-SUMMARY.md",
  "README.md",
  "src/mnv/cli.py",
  "src/mnv/config.py",
  "src/mnv/demo.py",
  "src/mnv/docx_text.py",
  "src/mnv/gdrive.py",
  "src/mnv/index.py",
  "src/mnv/ingest.py",
  "src/mnv/limits.py",
  "src/mnv/manifest.py",
  "src/mnv/routing.py",
  "src/mnv/sources.py",
  "src/mnv/store.py",
  "src/mnv/upload.py",
  "tests/test_build_lifecycle.py",
  "tests/test_cli_errors.py",
  "tests/test_cli_index.py",
  "tests/test_cli_sync.py",
  "tests/test_config_docs.py",
  "tests/test_gdrive.py",
  "tests/test_ingest_captions.py",
  "tests/test_ingest_header.py",
  "tests/test_ingest_segments.py",
  "tests/test_reader_limits.py"
]
covered_digest: "v4:sha256:705a4b4dae770e1d70e921938c0c346ad4f0dd347b1983c6bc82bbe99c8a3737"
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: passed
  previous_score: 7/7
  gaps_closed: []
  gaps_remaining: []
  regressions: []
---

# Phase 85 verification

Repeat verification of ticket 174 (reader input limits) at 4adb57c after the retry and cache fixes. The roadmap lists SEC-001 (reader input limits) without separate success criteria. Plans 85-01 through 85-03 supply seven distinct checks. I read the proposal, design and canonical specs before testing.

## Observable results

| Check | Status | Evidence |
| --- | --- | --- |
| SEC-001 / Oversized file | Verified | `tests/test_reader_limits.py:23` exercised `main(["sync"])` twice. The 2 MiB VTT produced `refused` at 1 MiB. SQLite stored `("refused", None)`. The neighbor showed `new` then `unchanged`. Both exits were 0. |
| SEC-001 / Compressed bomb | Verified | `test_bomb` built two 101 MiB members in a file below 1 MiB. The reader raised `limits.max_unpacked_mb` in 0.000261 seconds with zero bytes unpacked. `docx_text.py:88` checks the aggregate before opening members. |
| SEC-001 / Deep JSON | Verified | `test_deep_json` passed for automatic and explicit Whisper handling. An object around 999 arrays raised `limits.max_json_depth` in both parser and routing text paths. `ingest.py:654` checks depth after decoding and on recursion or integer conversion failure. `test_non_json_heading_preserves_speaker_lines` retained speech after an invalid JSON heading. |
| SEC-001 / Boundaries | Verified | `test_line_length` covered seven format choices with four decoded characters at limits 3 and 4. The refusal named `limits.max_line_chars`. File, archive and JSON boundary tests passed. The forged archive test counted decoder output and confirmed the 200 MiB ceiling. The exact-budget test accepted an archive with 14,000 empty deflate blocks before the end marker. |
| SEC-001 / Direct and cached paths | Verified | `test_direct_commands`, `test_cached_route` and `test_wrappers` passed. Drive tests covered streamed bytes and document identifiers. `store.py:497`, `index.py:178`, `upload.py:68` and `routing.py:162` forward the active limits. |
| ONB-003 (error contract) | Verified | `test_oversized` checked one stderr line starting with `mnv: error:` and one occurrence of `limits.max_file_mb`. Direct commands and cached routing checked the same structure for `limits.max_line_chars` with exit 1. `test_mixed_batch` observed two distinct keys on two lines and a new neighbor. `cli.py:733-760` supplies retry guidance. |
| CFG-001 (configuration lookup) | Verified | `test_config` checked all four defaults and file value 2 followed by environment value 3. `test_readme_configuration_table_matches_loader` checked uniqueness and exact agreement. README lines 112–115 show 50, 200, 64 and 100000 in order. Line 121 describes the observed refusal behavior. |

## Artifact and wiring checks

The GSD artifact query passed 3/3, 2/2 and 2/2 for the three plans. Pytest collected the scenario tests and the documentation test read the README. The automated link query returned 0/2, 0/3 and 0/2 because it missed Python module imports and the inferred return type. Direct inspection and behavioral tests confirmed each connection.

| Link | Evidence |
| --- | --- |
| CLI to sources | `cli.py:743-760` calls `sync` and consumes its result. `sources.py:46,397-420` separates refusals from failures and commits the status. |
| Sources to ingestion | `sources.py:75-81,471,554` passes actual folder and Drive bytes and configured limits to `parse_transcript_bytes`. |
| Ingestion to DOCX | `ingest.py:923,1026` imports `docx_lines` for parsing and routing. `docx_text.py:108` checks the archive before loading the document. |
| Settings to readers | `config.py:1238` builds `Limits` from merged settings. `sources.py:597-605` starts sync with the loaded configuration. |

`git diff --name-only 4a9079e^ 71c141a -- src tests README.md` and `git diff --name-only a14df00 HEAD` covered reader, configuration, ingestion, sync and test files. Neither phase diff changed ranking or translation. The roadmap lists phase 79 for ticket 204 (milestone setup) and phase 85 under v12.0. The scan found no unresolved debt markers or stub implementations. No declared probes or orphaned requirements appeared. The configuration module’s empty dictionaries represent empty settings and missing optional files.

## Test quality audit

| Evidence | Linked ID | Active cases | Skipped | Circular | Strongest assertion |
| --- | --- | --- | --- | --- | --- |
| test_reader_limits.py | SEC-001, ONB-003, CFG-001 | 30 | 0 | 0 | CLI output, SQLite state and byte counts |
| test_config_docs.py | CFG-001 | 15 | 0 | 0 | Exact keys and values |
| test_gdrive.py | SEC-001 | 4 | 0 | 0 | Refusal, retry and document identity |

The lifecycle case `test_refused_replacement_keeps_indexed_meeting` passed. The prior routing decision and indexed meeting survived a refusal and subsequent build. Both `test_removed_file_returns_after_refusal` cases reported `new` with the original ID after a refused return. `sources.py:212-214,237` checks the cache path and `routing.py:241-242` selects rows with a cache.

The tests use fixed values and synthetic inputs. No disabled acceptance tests, circular expected values or insufficient assertions surfaced. The README comparison checks consistency and the independent literal defaults in `test_config` verify the values. The line test checks excess on every format and equality on DOCX and paragraph dispatch. The other dispatch paths use the same decoder.

## Additional runtime evidence

A synthetic folder sync with 1 MiB file and archive limits through `uv run --offline python -c` and `mnv.cli.main(["sync"])` returned 0. The valid text file was new. Each of the four refused files produced a separate `mnv: error:` line with retry guidance. The VTT, DOCX, JSON and text errors respectively named `limits.max_file_mb`, `limits.max_unpacked_mb`, `limits.max_json_depth` and `limits.max_line_chars`.

The configuration probe using `uv run --offline python -c` selected 2 from `mnv.yaml`, 3 from `MNV_CONFIG`, 4 from the explicit path and 5 from scalar overrides for all four keys. A separate in-memory ZIP check accepted exactly 1 MiB for stored, deflate, bzip2 and LZMA members.

The stream checker in `docx_text.py:60-79` stops at zero remaining budget. The forged archive test counted decoded bytes independently of the declared size.

## Commands and results

- `HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 uv run --offline pytest -q -s tests/test_reader_limits.py tests/test_config_docs.py tests/test_gdrive.py::test_streaming_refusal tests/test_gdrive.py::test_doc_id_after_refusal tests/test_build_lifecycle.py::test_refused_replacement_keeps_indexed_meeting` passed 50 tests in 2.96 seconds.
- Individual `HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 uv run --offline pytest -q` checks for `tests/test_reader_limits.py::test_oversized`, `test_mixed_batch`, `test_cached_route` and `test_removed_file_returns_after_refusal` passed all five cases.
- `HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 uv run --offline pytest -q` completed with 3837 passed, 5 deselected and 1 expected failure in 429.69 seconds.
- `uv run --offline ruff check .` passed.
- `OPENSPEC_TELEMETRY=0 openspec validate --all --strict` passed all 26 items.
- `git diff --check` and `git diff --check a14df00 HEAD` returned 0.

No gaps or human checks remain.
