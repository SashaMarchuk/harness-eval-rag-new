---
phase: "40"
slug: "keyword-and-hybrid-search"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-14"
---

# Phase 40 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.
> The requirement → test map is in `40-RESEARCH.md` § Validation Architecture; the planner fills the per-task map below.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest ≥ 8 (`addopts = "-m 'not model'"`, offline `hash` embedder) |
| **Config file** | `pyproject.toml` |
| **Quick run command** | `uv run pytest tests/test_find.py tests/test_cli_find.py tests/test_cli_show.py tests/test_cli_semantic.py tests/test_config_docs.py -q` |
| **Full suite command** | `uv run pytest && uv run ruff check .` |
| **Estimated runtime** | ~120 seconds (baseline 2005 passed) |

---

## Sampling Rate

- **After every task commit:** Run the quick run command
- **After every plan wave:** Run the full suite command
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 120 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 40-01-01 | 01 | 1 | SEM-002, SEM-003, SEM-004 | T-40-01, T-40-02, T-40-03, T-40-04 | Constant SQL with bound terms; guarded read-only connection; cleaned and redacted lines | CLI (tracer) | `uv run pytest "tests/test_find.py::test_cyrillic_keywords_find_release_window" "tests/test_find.py::test_find_missing_store" -q` | ❌ created by task | ⬜ pending |
| 40-01-02 | 01 | 1 | SEM-003 | — | Pure ranking functions, no shared state | unit | `uv run pytest "tests/test_find.py::test_fusion_arithmetic" "tests/test_find.py::test_lists_hold_top_50" "tests/test_find.py::test_fusion_of_empty_lists" "tests/test_find.py::test_merge_order_and_hit_fields" -q` | ❌ created by 40-01-01 | ⬜ pending |
| 40-01-03 | 01 | 1 | SEM-002 | T-40-02 | No extension, no network; find shares a guarded instance with a held reader | unit + CLI (offline) | `uv run pytest tests/test_find.py -q` | ❌ created by 40-01-01 | ⬜ pending |
| 40-02-01 | 02 | 1 | SEM-001 | T-40-06 | — | CLI (tracer, guard test) | `uv run pytest "tests/test_cli_semantic.py::test_no_windows_on_format_2_store" "tests/test_cli_semantic.py::test_result_fields" "tests/test_cli_semantic.py::test_batch_job_console" "tests/test_cli_semantic.py::test_meeting_sample_in_custom_store" "tests/test_cli_semantic.py::test_stored_hash_overrides_environment" "tests/test_cli_semantic.py::test_missing_store" "tests/test_cli_semantic.py::test_invalid_arguments_before_store" "tests/test_eval.py::test_hash_thresholds" -q` | ✅ (new test added) | ⬜ pending |
| 40-02-02 | 02 | 1 | CFG-001 | T-40-05 | Documented defaults read from the loader | unit (docs) | `uv run pytest tests/test_config_docs.py tests/test_readme_collections.py -q` | ✅ (extended) | ⬜ pending |
| 40-03-01 | 03 | 2 | SEM-004 | T-40-07 | Dates validated and bound; undated meetings dropped | CLI (tracer) | `uv run pytest "tests/test_cli_find.py::test_date_filter_from" "tests/test_cli_find.py::test_date_filter_to_includes_end_date" "tests/test_cli_find.py::test_date_filter_same_day" -q` | ❌ created by task | ⬜ pending |
| 40-03-02 | 03 | 2 | SEM-004 | T-40-03, T-40-08, T-40-09 | Lines cleaned and redacted; limit bounded; usage errors open no store | CLI | `uv run pytest "tests/test_cli_find.py::test_result_lines" "tests/test_cli_find.py::test_untimed_window_line" "tests/test_cli_find.py::test_store_label_is_folder_name" "tests/test_cli_find.py::test_store_embedder_used_whatever_environment" "tests/test_cli_find.py::test_find_usage_errors" "tests/test_cli_find.py::test_find_output_redacts_credentials" -q` | ❌ created by 40-03-01 | ⬜ pending |
| 40-03-03 | 03 | 2 | SEM-004 | T-40-07, T-40-10 | Types from fixed choices; speaker compared in Python, never in SQL | CLI | `uv run pytest "tests/test_cli_find.py::test_type_result_fields" "tests/test_cli_find.py::test_types_not_built" "tests/test_cli_find.py::test_speaker_filter" "tests/test_cli_find.py::test_limit_bounds" "tests/test_cli_find.py::test_find_usage_errors" -q` | ❌ created by 40-03-01 | ⬜ pending |
| 40-04-01 | 04 | 3 | SEM-004 | T-40-11, T-40-13 | Only configured names become paths; only chosen stores are opened | CLI (tracer) | `uv run pytest "tests/test_cli_find.py::test_one_collection" -q` | ❌ created by task | ⬜ pending |
| 40-04-02 | 04 | 3 | SEM-003, SEM-004 | T-40-14 | Store errors raised before any output | CLI | `uv run pytest "tests/test_cli_find.py::test_default_reads_every_collection_in_order" "tests/test_cli_find.py::test_index_dir_option" "tests/test_cli_find.py::test_store_and_collection_are_exclusive" "tests/test_cli_find.py::test_collection_errors" -q` | ❌ created by 40-04-01 | ⬜ pending |
| 40-04-03 | 04 | 3 | SEM-004 | T-40-12 | No query text sent for a mismatched openai store | CLI with fake transport | `uv run pytest "tests/test_cli_find.py::test_duplicates_hidden" "tests/test_cli_find.py::test_openai_model_mismatch" -q` | ❌ created by 40-04-01 | ⬜ pending |
| 40-05-01 | 05 | 4 | SEM-005 | T-40-15 | Bound meeting id; no embedder | CLI (tracer) | `uv run pytest "tests/test_cli_show.py::test_sample_meeting_positions" -q` | ❌ created by task | ⬜ pending |
| 40-05-02 | 05 | 4 | SEM-005 | T-40-16, T-40-17, T-40-18, T-40-19 | Cleaned and redacted lines; configured names only; find and show write nothing | CLI + full suite | `uv run pytest "tests/test_cli_show.py::test_unknown_meeting_id" "tests/test_cli_show.py::test_show_reads_every_configured_collection" "tests/test_cli_show.py::test_show_store_and_collection_are_exclusive" "tests/test_cli_show.py::test_show_untimed_and_cleaned_lines" "tests/test_cli_show.py::test_find_and_show_write_nothing" "tests/test_cli_show.py::test_show_output_redacts_credentials" -q` and `uv run pytest -q` | ❌ created by 40-05-01 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_find.py` — fusion, BM25, SEM-002 scenarios
- [ ] `tests/test_cli_find.py` — SEM-004 and the openai model-mismatch scenario
- [ ] `tests/test_cli_show.py` — SEM-005
- [ ] Shared helpers for a two-collection build and a duplicate pair

---

## Manual-Only Verifications

All phase behaviors have automated verification.

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 120s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
