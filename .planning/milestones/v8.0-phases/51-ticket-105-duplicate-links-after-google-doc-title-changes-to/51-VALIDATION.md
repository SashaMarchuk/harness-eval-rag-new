---
phase: "51"
slug: ticket-105-duplicate-links-after-google-doc-title-changes-to
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-25"
---

# Phase 51 validation strategy

## Test Infrastructure

Use pytest from pyproject.toml, the fake Drive service in tests/test_gdrive.py and the hash embedder. Keep model weights and network services out of every run.

## Sampling Rate

Run the focused selection after each change. Record the initial failing assertion before the fix and the passing result afterwards. Run the full suite and Ruff at the end of wave 1. Record actual timings during execution.

## Per-Task Verification Map

The table records the earlier checks at review commit `ec97f3c`. After further fixes, [final verification](51-VERIFICATION.md) passed all 15 rename cases.

| Task | Wave | References | Check | Command | Status |
| --- | --- | --- | --- | --- | --- |
| 51-01-01 | 1 | SRC-008, COL-004, COL-005, COL-006 | Synthetic sync and build with both retention paths | `uv run pytest tests/test_gdrive.py -k p9` | 6 passed |
| 51-01-02 | 1 | SRC-008, COL-004, COL-005, COL-006, STO-001 | Date controls, compatibility, build and source regressions | `uv run pytest tests/test_duplicates.py tests/test_build*.py tests/test_gdrive.py tests/test_cli_sync.py tests/test_cli_add.py tests/test_sources_config.py tests/test_ingest_header.py tests/test_manifest.py tests/test_routing*.py tests/test_store.py` | 396 passed |
| 51-01-02 | 1 | All phase references | Offline suite and lint | `uv run pytest && uv run ruff check .` | 2,233 passed, 5 deselected. Ruff passed. |

## Wave 0 Requirements

Existing infrastructure covers the phase. Add the new P9 tests first in task 1.

## Manual-Only Verifications

None. Compare both the actual detection input and persisted links. Inspect the unreadable case's diagnostic to rule out an accidental successful parse.

## Validation Sign-Off

- [x] Capture failing and passing evidence for the same selection.
- [x] Record task results, suite counts and Ruff status.
- [x] Confirm all checks used offline fixtures.
