---
phase: "36"
slug: "sources-and-the-manifest"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-13"
---

# Phase 36 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest >=8 (dev group) |
| **Config file** | `pyproject.toml` (`testpaths = ["tests"]`, `addopts = "-m 'not model'"`) |
| **Quick run command** | `uv run pytest -q tests/test_sources_config.py tests/test_manifest.py tests/test_cli_sync.py tests/test_cli_add.py tests/test_gdrive.py` |
| **Full suite command** | `uv run pytest && uv run ruff check .` |
| **Estimated runtime** | ~60 seconds (full suite) |

---

## Sampling Rate

- **After every task commit:** Run the quick run command plus any touched existing test file
- **After every plan wave:** Run the full suite command
- **Before `/gsd-verify-work`:** Full suite must be green; `uv sync --locked` succeeds
- **Max feedback latency:** 60 seconds

---

## Per-Task Verification Map

Filled from the requirement test map in `36-RESEARCH.md` § Validation Architecture; task IDs are bound when the plans are written.

| Requirement | Behavior | Test Type | Automated Command | File Exists | Status |
|-------------|----------|-----------|-------------------|-------------|--------|
| SRC-001 | `data_dir` / `sources` keys, defaults, overrides, unknown keys, `credentials_env` redacted | unit | `uv run pytest -q tests/test_sources_config.py` | ❌ W0 | ⬜ pending |
| SRC-001 | README table lists every new key | unit | `uv run pytest -q tests/test_config_docs.py` | ✅ extend | ⬜ pending |
| SRC-001 | Drive fake: Doc export `text/plain`, `.vtt` downloaded, both cached, scope only `drive.readonly`, all-drives flags on list | unit (fake) | `uv run pytest -q tests/test_gdrive.py` | ❌ W0 | ⬜ pending |
| SRC-001 | Folder walk recursive, symlinks not followed | CLI in-process | `uv run pytest -q tests/test_cli_sync.py -k symlink` | ❌ W0 | ⬜ pending |
| SRC-002 | `a.txt` new, others skipped; `suffixes: [.txt, .md]` makes `README.md` new | CLI in-process | `uv run pytest -q tests/test_cli_sync.py -k accepted` | ❌ W0 | ⬜ pending |
| SRC-002 | `mnv add` on unaccepted / dot file: one error line, exit 1 | CLI in-process | `uv run pytest -q tests/test_cli_add.py -k refuse` | ❌ W0 | ⬜ pending |
| SRC-003 | Sync twice: `new` ×2 then `unchanged` ×2, two rows, all columns, WAL | CLI in-process | `uv run pytest -q tests/test_cli_sync.py -k twice` | ❌ W0 | ⬜ pending |
| SRC-003 | `changed` and `removed`, removed cache copy gone | CLI in-process | `uv run pytest -q tests/test_cli_sync.py -k changed` | ❌ W0 | ⬜ pending |
| SRC-003 | Unreadable file: `error` line, other cached, exit 1 | CLI in-process | `uv run pytest -q tests/test_cli_sync.py -k unreadable` | ❌ W0 | ⬜ pending |
| SRC-004 | Id rule | unit | `uv run pytest -q tests/test_manifest.py -k slug` | ❌ W0 | ⬜ pending |
| SRC-004 | `mnv add "notes/Weekly Sync.txt"` → source `upload`, id `weekly-sync` | CLI in-process | `uv run pytest -q tests/test_cli_add.py -k upload` | ❌ W0 | ⬜ pending |
| SRC-004 | Id clash across two sources → `weekly-sync-<8 hex>` | CLI in-process | `uv run pytest -q tests/test_cli_sync.py -k clash` | ❌ W0 | ⬜ pending |
| SRC-004 | Drive rename, same id: no new row, id unchanged | unit (fake) | `uv run pytest -q tests/test_gdrive.py -k rename` | ❌ W0 | ⬜ pending |
| SRC-004 | `add --source <configured>`: one error line, exit 1 | CLI in-process | `uv run pytest -q tests/test_cli_add.py -k source` | ❌ W0 | ⬜ pending |
| pending #76 | Format reaches reader; `add --format` honoured; SRC-009 line per file | tracked | — (STATE.md deferred items) | n/a | ⬜ pending #76 |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_sources_config.py` — SRC-001 config behaviour
- [ ] `tests/test_manifest.py` — schema, WAL, id rule, clash, uniqueness
- [ ] `tests/test_cli_sync.py` — SRC-002 / SRC-003 scenarios
- [ ] `tests/test_cli_add.py` — SRC-004 upload and refusals
- [ ] `tests/test_gdrive.py` — fake Google modules, Drive scenario, rename, lazy import
- [ ] Extend `tests/test_config_docs.py` and `tests/test_console_script.py`

No framework install needed.

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| A shared-drive root folder id lists correctly against the real Drive API | SRC-001 | Needs a real account and the network; tests never call the network | With the `gdrive` extra and a service account, configure a shared-drive folder id and run `mnv sync --source <name>` |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 60s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
