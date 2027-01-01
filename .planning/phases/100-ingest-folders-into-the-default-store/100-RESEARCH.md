# Phase 100 research

## User Constraints

Ticket 231 (folder ingestion), group 2 only. Use the canonical change under `openspec/changes/one-store/` including proposal, tasks, design D2 and D3, and the store delta. [VERIFIED: openspec/changes/one-store/tasks.md:7-8, `## 2. Ingest folders into the default store`]

## Project Constraints (from AGENTS.md)

See AGENTS.md for planning, testing and media rules.

<phase_requirements>
## Phase Requirements

| ID | Research support |
|---|---|
| STO-001 | Discovery, identity and transaction boundaries below |
| STO-003 | Configuration and store resolution below |

</phase_requirements>

## Summary

Preserve the existing write boundary and make the selected identity explicit before parsing. Keep store lookup free of filesystem writes. [VERIFIED: src/mnv/store.py:652-655, `conn.commit()`; src/mnv/find.py:135-137, `return config.index_dir if option is None else option`]

## Architectural Responsibility Map

| Capability | Owner | Evidence |
|---|---|---|
| Argument parsing | CLI | [VERIFIED: src/mnv/cli.py:332-334, `ingest_parser.add_argument("path", type=Path)`] |
| Source selection | Backend | [VERIFIED: src/mnv/store.py:497-505, `sources = discover_files(`] |
| Persistence | Storage | [VERIFIED: src/mnv/store.py:687-694, `os.link(staged, destination)`] |

## Standard Stack

Reuse the locked project stack. No new dependencies. [VERIFIED: pyproject.toml:6-8,46-47, `requires-python = ">=3.11"`, `"duckdb==2.0.1"`, `"pytest>=8"`, `"ruff>=0.6"`]

## Architecture Patterns

CLI → source discovery per root → identity assignment → existing or staged write → commit → report. Keep single-path callers compatible and pass the batch through one writer. [VERIFIED: src/mnv/store.py:662-710, `sources = _find_sources(path, skipped=discovered_skips)`, `if destination.exists():`, `os.link(staged, destination)`]

Preserve explicit setting provenance through overrides. The current default masks omission. Audit direct consumers alongside the shared resolver, including collection roots. [VERIFIED: src/mnv/config.py:662,1243-1263, `"index_dir": document.get("index_dir", INDEX_DIR_DEFAULT)`, `index_dir=Path(index_dir)`; src/mnv/find.py:156-163, `base = store_directory(config, index_dir)`; src/mnv/build.py:202, `with build_lock(config.index_dir):`]

## Don't Hand-Roll

Reuse existing name validation and containment checks. Keep recursion specific to ingestion because other consumers use top-level discovery. [VERIFIED: src/mnv/ingest.py:122-155, `contained(root, entry)`, `paths = discover_files(Path(directory), lambda p: p.suffix == ".txt")`]

## Common Pitfalls

Track the resolved ID through parsing, translation groups, replacement and reporting. Basename alone loses source identity. Check legacy rows, repeat imports, changed files and reversed order. [VERIFIED: src/mnv/store.py:357,549,607-652, `meeting_id=source.stem`, `meetings[source.stem] = _parse(source, raw, limits)`, `source_file=source.name`, `lines = [report[source.stem] for source in sources]`]

Distinguish the existing same-directory mixed-extension test from D3. Preserve its validation coverage. [VERIFIED: tests/test_cli_ingest.py:265-269, `detail = "duplicate meeting id: sync"`]

## Code Examples

Use the installed CLI harness for cross-directory checks. Explicit environment dictionaries replace inherited values. Include the temporary store override there too. [VERIFIED: tests/test_cli_ingest.py:26-31, `cwd=cwd, env=env`; tests/test_cli_ingest.py:794, `env={"TEST_KEY": secret}`]

## Validation Architecture

Use a per-test temporary MNV_HOME fixture and sandbox all platform fallback roots before clearing it. Keep subprocesses isolated. Use offline hash fixtures and run the full suite after targeted checks. [VERIFIED: tests/conftest.py:187-191, `monkeypatch.setenv("HF_HUB_OFFLINE", "1")`; pyproject.toml:57-60, `addopts = "-m 'not model'"`]

| ID | Scenario numbers in source order | Test targets |
|---|---|---|
| STO-001 | 1, 7 | `test_existing_store_rejects_incompatible_metadata` and `test_old_store_refusal_leaves_bytes_unchanged` [VERIFIED: tests/test_cli_ingest.py:421-424, tests/test_store.py:450-466] |
| STO-001 | 2–5 | Review `test_ingest_sample_writes_format_2_store`, `test_console_script_ingests_product_review` and `test_ingest_folder_in_order_leaves_bm25_and_other_files_alone` against the delta. Set explicit configuration for the sample. [VERIFIED: tests/test_cli_ingest.py:34,57,126] |
| STO-001 | 6, 8 | Extend `test_bad_input_leaves_no_partial_import` with mixed paths and exact rejected filename. Add nested identity and repeat tests. [VERIFIED: tests/test_cli_ingest.py:234-274, `def test_bad_input_leaves_no_partial_import(tmp_path, case, populated):`] |
| STO-003 | 1–2 | Extend `test_store_selection` with real subprocesses, competing locations and a missing fallback directory. [VERIFIED: tests/test_store_selection.py:51, `def test_store_selection(tmp_path, monkeypatch, capsys, command, args, setting, option, expected):`] |

Targeted command after fixture setup: `nice -n 10 uv run --offline pytest tests/test_store_selection.py tests/test_cli_ingest.py tests/test_store.py`.

## Security Domain

Apply access control and input validation to directory creation and traversal. Test escaping links, loops and owner permissions. Authentication, sessions and cryptography are outside this local path change. [VERIFIED: src/mnv/ingest.py:135-143, `check_name(entry.name)`, `contained(root, entry)`; openspec/changes/one-store/specs/store/spec.md:91-92, STO-003]

## Environment Availability

Local probes returned `uv 0.13.8` and OpenSpec `1.16.0`. [VERIFIED: uv --version, openspec --version]

## Assumptions Log

No external dependencies or new decisions proposed. Confidence is high for code locations and existing test entry points. Execution remains pending.
