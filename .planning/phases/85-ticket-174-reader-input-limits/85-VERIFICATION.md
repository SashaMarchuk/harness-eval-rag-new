---
phase: 85-ticket-174-reader-input-limits
verified: 2026-12-28T02:51:15Z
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
covered_digest: "v4:sha256:e71d5e5d58ca7632d26cb75aa60d43cb362ed8a7877c9028946669eb7303e1eb"
behavior_unverified: 0
overrides_applied: 0
---

# Phase 85 verification

Initial verification of ticket 174. The roadmap lists SEC-001 (reader input limits) without separate success criteria. Plans 85-01 through 85-03 supply seven distinct checks. I read the proposal, design and canonical specs before testing.

## Observable results

| Check | Status | Evidence |
| --- | --- | --- |
| SEC-001 / Oversized file | Verified | `tests/test_reader_limits.py:23` exercised `main(["sync"])` twice. The 2 MiB VTT produced `refused` at 1 MiB. SQLite stored `("refused", None)`. The neighbor showed `new` then `unchanged`. Both exits were 0. |
| SEC-001 / Compressed bomb | Verified | `test_bomb` built two 101 MiB members in a file below 1 MiB. The reader raised `limits.max_unpacked_mb` in 0.045425 seconds with zero bytes unpacked. `docx_text.py:79` checks the aggregate before opening members. |
| SEC-001 / Deep JSON | Verified | `test_deep_json` passed for automatic and explicit Whisper handling. An object around 999 arrays raised `limits.max_json_depth` in both parser and routing text paths. `ingest.py:654` checks depth before decoding JSON. |
| SEC-001 / Boundaries | Verified | `test_line_length` covered seven format choices with four decoded characters at limits 3 and 4. The refusal named `limits.max_line_chars`. File, archive and JSON boundary tests passed. The forged archive test exercised actual stream size checking. |
| SEC-001 / Direct and cached paths | Verified | `test_direct_commands`, `test_cached_route` and `test_wrappers` passed. Drive tests covered streamed bytes and document identifiers. `store.py:497`, `index.py:178`, `upload.py:68` and `routing.py:162` forward the active limits. |
| ONB-003 (error contract) | Verified | `test_oversized` checked one stderr line starting with `mnv: error:` and one occurrence of `limits.max_file_mb`. Direct commands and cached routing checked the same structure for `limits.max_line_chars` with exit 1. `test_mixed_batch` observed two distinct keys on two lines and a new neighbor. `cli.py:733-760` supplies retry guidance. |
| CFG-001 (configuration lookup) | Verified | `test_config` checked all four defaults and file value 2 followed by environment value 3. `test_readme_configuration_table_matches_loader` checked uniqueness and exact agreement. README lines 107–110 show 50, 200, 64 and 100000 in order. Line 116 describes the observed refusal behavior. |

## Artifact and wiring checks

The GSD artifact query passed 3/3, 2/2 and 2/2 for the three plans. Pytest collected the scenario tests and the documentation test read the README. The automated link query missed Python module imports. Direct inspection and behavioral tests confirmed each connection.

| Link | Evidence |
| --- | --- |
| CLI to sources | `cli.py:85,745-760` calls `sync` and consumes its result. `sources.py:46,395-418` separates refusals from failures and commits the status. |
| Sources to ingestion | `sources.py:75-81,469,552` passes actual folder and Drive bytes and configured limits to `parse_transcript_bytes`. |
| Ingestion to DOCX | `ingest.py:920,1023` imports `docx_lines` for parsing and routing. `docx_text.py:101` checks the archive before loading the document. |
| Settings to readers | `config.py:1238` builds `Limits` from merged settings. `sources.py:595` starts sync with the loaded configuration. |

The phase diff covered reader, configuration, ingestion, sync and test files. No ranking or translation changes appeared. The scan found no unresolved debt markers or stub implementations. No declared probes or orphaned requirements appeared.

## Commands and results

- `uv run --offline pytest -q tests/test_reader_limits.py tests/test_config_docs.py` passed 41 tests.
- `uv run --offline pytest -qs tests/test_reader_limits.py::test_bomb` passed with `unpacked=0 elapsed=0.045425s`.
- Individual `uv run --offline pytest -q` checks for `tests/test_reader_limits.py::test_oversized`, `test_mixed_batch` and `test_cached_route` each passed.
- `uv run --offline pytest -q tests/test_gdrive.py::test_streaming_refusal tests/test_gdrive.py::test_doc_id_after_refusal` passed four cases.
- `uv run --offline pytest -q` completed with 3775 passed, 5 deselected and 1 expected failure in 476.09 seconds.
- `uv run --offline ruff check .` passed.
- `openspec validate --all --strict` passed all 26 items.

No gaps or human checks remain.
