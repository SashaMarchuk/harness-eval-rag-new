---
phase: "39"
slug: "collections-routing-and-duplicates"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-14"
---

# Phase 39 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest (>=8, dev group), `addopts = "-m 'not model'"` |
| **Config file** | `pyproject.toml` `[tool.pytest.ini_options]` |
| **Quick run command** | `uv run pytest tests/<file>.py -x -q` |
| **Full suite command** | `uv run pytest && uv run ruff check .` |
| **Estimated runtime** | ~130 seconds (baseline 1833 passed in 127.81 s) |

---

## Sampling Rate

- **After every task commit:** Run the task's own test file (quick run command)
- **After every plan wave:** Run `uv run pytest && uv run ruff check .`
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 30 seconds per task, 130 seconds per wave

---

## Per-Task Verification Map

Filled by the planner from the plans; requirement-to-test mapping is in 39-RESEARCH.md "Validation Architecture".

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 39-01-01 | 01 | 1 | COL-001, COL-006 | T-39-01, T-39-02, T-39-05 | Collection names checked before they become paths; only routed meetings are embedded; tmp and tmp.wal deleted before the copy | CLI (tracer) | `uv run pytest tests/test_build.py tests/test_manifest.py -q` and `uv run pytest tests/test_store.py tests/test_cli_ingest.py -q` | ❌ created by task | ⬜ pending |
| 39-01-02 | 01 | 1 | COL-001 | T-39-06 | Config errors name key paths and rule numbers only, never values | unit + CLI | `uv run pytest tests/test_collections_config.py tests/test_config_docs.py -q` | ❌ created by task | ⬜ pending |
| 39-02-01 | 02 | 2 | COL-001 | T-39-10 | `keywords` reads at most 5,000 characters | CLI (tracer) | `uv run pytest tests/test_routing.py -q` | ❌ created by task | ⬜ pending |
| 39-02-02 | 02 | 2 | COL-002, COL-003 | T-39-08, T-39-09, T-39-12 | Classify failure reason holds no text or secret; only undecided files are scored | CLI with fake classify | `uv run pytest tests/test_routing.py -q` | ❌ created by 39-02-01 | ⬜ pending |
| 39-02-03 | 02 | 2 | COL-004, COL-005 | T-39-11 | Override-created collection names pass the name and credential checks | unit | `uv run pytest tests/test_collections_config.py tests/test_config_docs.py tests/test_sources_config.py -q` | ✅ (39-01-02) | ⬜ pending |
| 39-03-01 | 03 | 3 | COL-006, COL-003 | T-39-13 | Excluded and held meetings leave every store, also outside `--collection` | CLI (tracer) | `uv run pytest tests/test_build_lifecycle.py -q` | ❌ created by task | ⬜ pending |
| 39-03-02 | 03 | 3 | COL-006 | T-39-14, T-39-15, T-39-16 | Failures leave the live store and decisions unchanged | CLI with fault injection | `uv run pytest tests/test_build_lifecycle.py -q` | ❌ created by 39-03-01 | ⬜ pending |
| 39-03-03 | 03 | 3 | COL-006 | T-39-17 | Unconfigured folders are warned about and never opened | CLI | `uv run pytest tests/test_build_lifecycle.py -q` | ❌ created by 39-03-01 | ⬜ pending |
| 39-04-01 | 04 | 2 | COL-001, COL-003 | T-39-20 | `mnv route --dry-run` writes nothing (rows, user_version, store bytes, folders) | CLI (tracer) | `uv run pytest tests/test_cli_route_review.py -q` | ❌ created by task | ⬜ pending |
| 39-04-02 | 04 | 2 | COL-003, COL-006 | T-39-18, T-39-19, T-39-21 | Person decisions keyed by meeting id; names cleaned in output | CLI | `uv run pytest tests/test_cli_route_review.py -q` | ❌ created by 39-04-01 | ⬜ pending |
| 39-05-01 | 05 | 3 | COL-001 | T-39-22 | Drive path stored through parameters only, never used as a file path | CLI with fake Drive (tracer) | `uv run pytest tests/test_gdrive.py -q` | ✅ | ⬜ pending |
| 39-05-02 | 05 | 3 | COL-001 | T-39-23, T-39-24 | Uploads never match `folder`; prefix is literal | CLI | `uv run pytest tests/test_routing_paths.py -q` | ❌ created by task | ⬜ pending |
| 39-06-01 | 06 | 4 | COL-004 | T-39-26 | Link maintenance changes only `duplicate_of` | CLI (tracer) | `uv run pytest tests/test_duplicates.py -q` | ❌ created by task | ⬜ pending |
| 39-06-02 | 06 | 4 | COL-004 | T-39-27, T-39-28 | Jaccard only within same-date buckets; pair lines cleaned | unit + CLI | `uv run pytest tests/test_duplicates.py -q` | ❌ created by 39-06-01 | ⬜ pending |
| 39-06-03 | 06 | 4 | COL-005 | T-39-25 | Links never cross collections | CLI | `uv run pytest tests/test_duplicates.py -q` | ❌ created by 39-06-01 | ⬜ pending |
| 39-07-01 | 07 | 3 | COL-001 | T-39-30, T-39-31 | README backup guidance names the manifest and cache | docs + CLI (tracer) | `uv run pytest tests/test_readme_collections.py tests/test_config_docs.py -q` | ❌ created by task | ⬜ pending |
| 39-07-02 | 07 | 3 | COL-002, COL-003 | T-39-29 | Held and excluded text never reaches embed or summarize | CLI with fake embed server and fake commands | `uv run pytest tests/test_collections_acceptance.py -q` | ❌ created by task | ⬜ pending |
| 39-08-01 | 08 | 2 | COL-006 | T-39-04, T-39-32 | Readers keep the old store through the swap; every helper subprocess has a timeout | integration (subprocesses, tracer) | `uv run pytest "tests/test_build_concurrency.py::test_reader_keeps_old_store_while_build_swaps" -q` | ❌ created by task | ⬜ pending |
| 39-08-02 | 08 | 2 | COL-006 | T-39-03, T-39-33 | Second build exits before any change; no test hook in `build.py` | integration (subprocesses) | `uv run pytest tests/test_build_concurrency.py -q` | ❌ created by 39-08-01 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] Test helpers follow the project convention of local helpers per test file. The one shared helper is the `fake_classify` fixture in `tests/conftest.py` (39-02-02). The synthetic 500+ word meeting generator and the replace-every-k-th-word helper live in `tests/test_duplicates.py` (39-06-01).
- [ ] New test files, each created by the first task that lists it: `tests/test_build.py`, `tests/test_collections_config.py` (39-01); `tests/test_routing.py` (39-02); `tests/test_build_lifecycle.py` (39-03); `tests/test_cli_route_review.py` (39-04); `tests/test_routing_paths.py` (39-05); `tests/test_duplicates.py` (39-06); `tests/test_readme_collections.py`, `tests/test_collections_acceptance.py` (39-07); `tests/test_build_concurrency.py` (39-08)

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| `mnv route --dry-run` leaves manifest and stores unchanged | COL-001, COL-003 | Automated by `tests/test_cli_route_review.py::test_route_dry_run_changes_nothing` (39-04-01); the ticket asks for a manual check too, recorded in 39-04-SUMMARY | Run `mnv sync`, `mnv build`, then hash `.mnv/manifest.sqlite` and `index/*/layers.duckdb` with `shasum -a 256`, run `mnv route --dry-run`, compare hashes |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 130s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
