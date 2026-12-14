---
phase: 40-keyword-and-hybrid-search
verified: 2026-12-14T18:19:03Z
status: human_needed
score: 24/24 must-haves verified
covered_files:
  - .planning/phases/40-keyword-and-hybrid-search/40-01-PLAN.md
  - .planning/phases/40-keyword-and-hybrid-search/40-01-SUMMARY.md
  - .planning/phases/40-keyword-and-hybrid-search/40-02-PLAN.md
  - .planning/phases/40-keyword-and-hybrid-search/40-02-SUMMARY.md
  - .planning/phases/40-keyword-and-hybrid-search/40-03-PLAN.md
  - .planning/phases/40-keyword-and-hybrid-search/40-03-SUMMARY.md
  - .planning/phases/40-keyword-and-hybrid-search/40-04-PLAN.md
  - .planning/phases/40-keyword-and-hybrid-search/40-04-SUMMARY.md
  - .planning/phases/40-keyword-and-hybrid-search/40-05-PLAN.md
  - .planning/phases/40-keyword-and-hybrid-search/40-05-SUMMARY.md
  - README.md
  - src/mnv/build.py
  - src/mnv/cli.py
  - src/mnv/find.py
  - src/mnv/show.py
  - tests/conftest.py
  - tests/test_build.py
  - tests/test_build_lifecycle.py
  - tests/test_cli_find.py
  - tests/test_cli_semantic.py
  - tests/test_cli_show.py
  - tests/test_config_docs.py
  - tests/test_find.py
  - tests/test_gdrive.py
  - tests/test_routing_paths.py
covered_digest: "v4:sha256:25ee9abd14aef3bde522ab0d59de0070994f5a626f4bd916dcfbd8925637470f"
behavior_unverified: 0
overrides_applied: 0
decision_coverage:
  honored: 18
  total: 18
  not_honored: []
human_verification:
  - test: "Prohibition P1 (40-03, judgment tier): 'MUST NOT print a configured credential value that appears in transcript text, a title or a speaker name in mnv find output'"
    expected: "Confirm the evidence is enough. LLM-judge verdict (non-authoritative): HOLDS. Every result line goes through _print_output(secrets, ...) (src/mnv/cli.py _run_find). tests/test_cli_find.py::test_find_output_redacts_credentials ingests a transcript that holds the secret and asserts it is in neither stdout nor stderr; it passes."
    why_human: "Judgment-tier prohibition; an unattended verifier may only flag it, not sign it off (unverified-prohibition, human review recommended)."
  - test: "Prohibition P2 (40-04, judgment tier): 'MUST NOT send query text to an embedding provider for a store whose stored embedder identity differs from the configured embed role'"
    expected: "Decide whether this holds. LLM-judge verdict (non-authoritative): HOLDS for a different model, DOES NOT HOLD for a different query prefix. Model: tests/test_cli_find.py::test_openai_model_mismatch passes (exit 1, one line naming openai:remote:small:3 and openai:remote:large, no request after the ingest). Prefix: observed in <scratch>/pfx with a mock httpx transport. An openai store was built with query_prefix 'question: ', the config was changed to query_prefix 'other: ', and `mnv find x --store index` exited 0, sent a 'dimension probe' request and then the query as 'other: x'. STO-002 (re-ingest and embedder identity) says a query on an openai store SHALL refuse when the model or prefixes differ. 40-RESEARCH Open Question 1 and 40-04-SUMMARY (Next Phase Readiness) moved the prefix check out of phase 40 to a new ticket on purpose. Phase 40 is the last phase of the milestone, and REQUIREMENTS.md still has STO-002 unchecked. Confirm that the follow-up ticket exists before the milestone closes, or reopen the phase."
    why_human: "Judgment-tier prohibition with a known, documented scope cut; only the operator can accept the deferral (unverified-prohibition, human review recommended)."
  - test: "Prohibition P3 (40-05, judgment tier): 'MUST NOT print a configured credential value that appears in a title, speaker or utterance text in mnv show output'"
    expected: "Confirm the evidence is enough. LLM-judge verdict (non-authoritative): HOLDS. _run_show prints every line through _print_output(secrets, ...). tests/test_cli_show.py::test_show_output_redacts_credentials passes."
    why_human: "Judgment-tier prohibition; flagged, not signed off (unverified-prohibition, human review recommended)."
  - test: "Prohibition P4 (40-05, judgment tier): 'MUST NOT create, change or delete any file under the project: mnv find and mnv show only read stores'"
    expected: "Confirm the evidence is enough. LLM-judge verdict (non-authoritative): HOLDS. Both commands open stores only through open_find_store, which calls open_store_reader(..., guarded=True) (read_only=True, enable_external_access false, lock_configuration true). tests/test_cli_show.py::test_find_and_show_write_nothing snapshots every file before and after and passes. Observed: `mnv find` on a store file with mode 444 and an empty HOME succeeded and left HOME empty."
    why_human: "Judgment-tier prohibition; flagged, not signed off (unverified-prohibition, human review recommended)."
---

# Phase 40: Keyword and hybrid search Verification Report

**Phase Goal:** Deliver OpenSpec task group 3 of `openspec/changes/add-collections-and-hybrid-search/tasks.md`: SEM-001 (modified), SEM-002 ranking, SEM-003 to SEM-005 (`mnv find`, `mnv show`), and the README configuration table rows of CFG-001.
**Verified:** 2026-12-14T18:19:03Z
**Status:** human_needed
**Re-verification:** No. Initial verification.

All roadmap success criteria, all 13 ticket acceptance criteria and all 5 backstop truths are met with evidence. The status is `human_needed` only because the plans carry 4 judgment-tier prohibitions, which an unattended verifier may flag but not sign off. One of them (P2) depends on a deliberate scope cut: the openai query-prefix check of STO-002 is not in phase 40.

## Goal Achievement

### Ticket acceptance criteria (ticket 100)

| # | Criterion | Status | Evidence |
|---|-----------|--------|----------|
| 1 | Cyrillic: `mnv find "п'ятницю"` and `"РЕЛІЗ"` return the release window first; `"йосип"` finds a window containing `Йосип` | MET | `tests/test_find.py:56-72` `test_cyrillic_keywords_find_release_window[pyatnytsiu, upper-reliz]` asserts the first line id is `ukrainian-meeting#w0001`, which holds `перенесли реліз на п'ятницю`, and `keyword_matched` is True. `tests/test_find.py:207` `test_accents_fold_the_same_way` asserts the first window contains `Йосип` and that `йосип`, `ЙОСИП` and `Йосип` give equal BM25 maps. Observed (`<scratch>/ua`, `mnv ingest tests/fixtures/ukrainian-meeting.txt --embedder hash`): `п'ятницю` and `РЕЛІЗ` give `ukrainian-meeting#w0001` first (0.0328); `йосип` gives `#w0002` first (0.0328), and its text contains `Йосип`. |
| 2 | Keyword search succeeds on a read-only store with external access off; no DuckDB extension installed or loaded | MET | `tests/test_find.py:246` `test_keyword_search_offline_and_locked`: the network is blocked, a guarded reader is held open, `mnv find "РЕЛІЗ"` succeeds, `enable_external_access` is False, every function's extension is statically linked, and `fts` is absent. Observed: with the store file at mode 444 and `HOME` set to an empty folder, `mnv find "РЕЛІЗ"` exited 0 and `HOME` stayed empty, so nothing was installed. On the guarded connection, the only extension names were `core_functions, icu, json, parquet`, all built in. `src/mnv/find.py`, `show.py` and `store.py` contain no `INSTALL` or `LOAD`. |
| 3 | Fusion: BM25 rank 1 + vector rank 3 = 1/61 + 1/63 and outranks rank 2 in both (2/62); merge ties by collection, then id | MET | `tests/test_find.py:98` `test_fusion_arithmetic`: `a` = 1/61 + 1/63, `b` = 2/62, `a > b` on the unrounded sums, though both print `0.0323`. `tests/test_find.py:142` `test_merge_order_and_hit_fields`: three hits tied at 0.5 sort as `dev/q`, `eng/a`, `eng/z`, and with limit 3 the result is `zeta/m` (0.7), `dev/q`, `eng/a` (`eng/z` is cut by the limit); and each hit keeps its vector score and keyword flag. Code: `merge_hits` sorts by `(-fused, collection, item_id)` (`src/mnv/find.py`). |
| 4 | `--collection finance` returns only `finance` results | MET | `tests/test_cli_find.py:410` `test_one_collection`: a positive control without the option shows both `eng` and `finance`; with `--collection finance`, every collection field is `finance`. |
| 5 | `--from 2026-11-10` returns only results dated 2026-11-10 or later; undated meetings are dropped; `--to` includes the end date | MET | `tests/test_cli_find.py:79` `test_date_filter_from`: without the filter, `2026-11-03` and `no date` appear; with it, there is no `no date` and every date is `>= 2026-11-10`. `tests/test_cli_find.py:98` `test_date_filter_to_includes_end_date` and `:108` `test_date_filter_same_day` cover the inclusive end. The predicate is in the candidate SQL and in the BM25 `allowed` CTE, so it applies before ranking. |
| 6 | Linked duplicates: only the primary's items by default; both with `--include-duplicates` | MET | `tests/test_cli_find.py:639` `test_duplicates_hidden`: `mnv sync` and `mnv build` link two copies. Utterance and meeting results show only the primary, and with `--include-duplicates` both meetings appear. |
| 7 | `--type decision` on a store without extracted items: no results, one stderr line, exit 0; several types: one line per empty type, then the other results | MET | `tests/test_cli_find.py:326` `test_types_not_built`: `(0, [], ["mnv: the store has no items of type decision"])`; with `--type decision --type window --type quote`, two stderr lines followed by window results. Observed the same on a `data/` store. |
| 8 | `--limit 0` gives a usage error on stderr and a non-zero exit | MET | `tests/test_cli_find.py:215-249` `test_find_usage_errors[limit-0]` (also `limit-51` and `limit-abc`): exit 2, empty stdout, `usage: mnv find` and `argument --limit: must be a whole number from 1 to 50` on stderr. Observed: exit 2 with the same message. |
| 9 | `mnv show 2026-11-10-product-review --store index`: 9 numbered lines in order; unknown id gives one error line and exit 1; with neither option, reads every configured collection | MET | `tests/test_cli_show.py:39` `test_sample_meeting_positions`: a title and date header, then 9 lines `i <hh:mm:ss> <speaker>: <text>` for i = 1 to 9, equal to the stored rows. `:75` `test_unknown_meeting_id` covers an unknown id and `""`: one `mnv: error:` line and exit 1. `:94` `test_show_reads_every_configured_collection` covers D-13 (with neither option, every collection is read). `:189` `test_show_untimed_and_cleaned_lines` covers `--:--:--` and `Unknown`. Observed: 9 lines `1 00:00:03 Lena: ...` to `9 00:02:52 Lena: ...`; `mnv show nope` printed `mnv: error: unknown meeting id nope`, exit 1. |
| 10 | `mnv semantic` still meets SEM-001; with `--layer all`, no result is a window | MET | `tests/test_cli_semantic.py:101` `test_no_windows_on_format_2_store` runs the default and every `--layer` on a format-2 store with windows, and no line is `window` or `#w`. The other SEM-001 scenarios still pass: `test_result_fields:65`, `test_batch_job_console:27`, `test_meeting_sample_in_custom_store:48`, `test_stored_hash_overrides_environment:39`, `test_missing_store:273`, `test_invalid_arguments_before_store:262`. Observed: `mnv semantic status --layer all --limit 20` on a store with 3 windows gave 15 utterance, 2 segment and 3 meeting lines, and no window. |
| 11 | README configuration table lists every key of this milestone with its default | MET | README `## Configuration` rows include `index_dir` (`index`), `collections`, `collections.<name>.description`, `routing.rules`, the 5 rule conditions and the 3 rule actions, `routing.classify_threshold` (`0.8`), `duplicates.threshold` (`0.5`), `duplicates.review_threshold` (`0.3`), `duplicates.source_priority` (`[]`), and the `layers.*` keys from phase 38. `tests/test_config_docs.py:41` `test_readme_configuration_table_matches_loader` builds the expected rows from loader constants (`INDEX_DIR_DEFAULT`, `CLASSIFY_THRESHOLD_DEFAULT`, `RULE_CONDITIONS`, `RULE_ACTIONS`, `DUPLICATE_KEYS`, `RoutingConfig()`, `DuplicateSettings()`) and requires an exact match. The loader accepts the top-level keys `models`, `data_dir`, `sources`, `layers`, `index_dir`, `collections`, `routing` and `duplicates` (allow-list in `src/mnv/config.py` `_file_models`, lines 467-474), plus `collections.<name>.description` only (`_file_collections`, line 563), `routing.{rules,classify_threshold}` only (`_file_routing`, line 576), rule keys from `RULE_CONDITIONS` and `RULE_ACTIONS` (line 586) and `DUPLICATE_KEYS` only (`_file_duplicates`, line 600). Every one of them has a row. |
| 12 | Operator decisions: `--store` label = folder base name; `--speaker` exact, case-insensitive, accent-folded, any speaker of a window; result line format | MET | Label: `tests/test_cli_find.py:175` `test_store_label_is_folder_name` (`index`, `custom`, `custom/`, `./custom`, `.`) and `:195` (a symlink keeps its name). Speaker: `tests/test_cli_find.py:347` `test_speaker_filter` covers `йосип` = `ЙОСИП`, `йос` matching nothing, and `lena` keeping the Lena/Tom/Anna window; `:373` `test_speaker_filter_before_top_50`. Accent folding has no automated test with an accented name (see I-2), so it was observed: in `<scratch>/sp` with speaker `José`, `--speaker jose`, `JOSÉ` and `José` all returned `accents#w0001`; `--speaker ada` returned the same `José, Ada` window; `--speaker jos` returned nothing, exit 0. Line format: `tests/test_cli_find.py:122` `test_result_lines` checks 9 tab-separated fields: collection, type, id, `f"{fused:.4f}"`, title, date (`no date`), `00:00:05`, speakers, and `text[:200]`, not the header. `:155` `test_untimed_window_line` checks `--:--:--` and `Unknown`. |
| 13 | Missing store: `mnv build` writes an empty store for a collection with no meetings; default `mnv find` / `mnv show` with a configured collection that has no store file give one error line naming the collection and `mnv build`, exit 1 | MET | `tests/test_build_lifecycle.py:566` `test_collection_without_meetings_gets_an_empty_store`; `tests/test_cli_find.py:496-526` `test_collection_errors[store-not-built, named-store-not-built]`; `tests/test_cli_show.py:159` `test_show_missing_collection_store_is_an_error[False, True]`; `tests/test_cli_find.py:529` and `tests/test_cli_show.py:138` read the empty store without error. Observed in `<scratch>/col` (collections `eng` and `archive`, hash embedder): `mnv build` printed `archive: no meetings` and `saved: index/archive/layers.duckdb`. After the archive store was deleted, `mnv find status` and `mnv show 2026-11-10-product-review` each printed `mnv: error: collection archive has no store at index/archive/layers.duckdb; run mnv build first`, exit 1. |

### Roadmap success criteria

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| SC1 | SEM-001 scenarios (Result lines, batch job, Meetings only, store's embedder, No store, Bad arguments, No windows) | VERIFIED | Ticket row 10. `src/mnv/semantic.py` `_PROJECTIONS` still lists only utterance, segment and meeting. |
| SC2 | SEM-002 scenarios (Cyrillic keywords, Offline and locked, Accents fold the same way); BM25 k1 1.5, b 0.75 at query time | VERIFIED | Ticket rows 1 and 2. `tests/test_find.py:192` `test_bm25_matches_reference_formula` compares the SQL BM25 with a Python reference that uses per-type N, avgdl and df (`rel=1e-9`), and asserts that window and utterance statistics differ. |
| SC3 | SEM-003 Fusion arithmetic; top 50 per list; RRF k = 60; merge by score, then collection, then id; each hit keeps its vector score and keyword flag | VERIFIED | Ticket row 3. `tests/test_find.py:115` `test_lists_hold_top_50` (rank 50 = 1/110, rank 51 dropped); `:286` `test_repeated_find_is_identical`; `tests/test_cli_find.py:422` `test_default_reads_every_collection_in_order` checks the cross-store merge. |
| SC4 | SEM-004 scenarios (Result lines, One collection, Date filter, Duplicates hidden, Types not built yet, A bad limit) | VERIFIED | Ticket rows 4 to 8 and 12. |
| SC5 | SEM-005 The sample meeting, and an unknown id | VERIFIED | Ticket row 9. |
| SC6 | tasks.md group 3: README configuration table (CFG-001, one reference table) | VERIFIED | Ticket row 11. Note: CFG-001 is not in the phase 40 roadmap requirement list or in `REQUIREMENTS.md`. tasks.md group 3 and CONTEXT D-10 put it in this phase. This is recorded as information, not a gap. |

### Backstop truths (`verification: backstop`), observed directly

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| B1 | (40-01) SEM-002 keyword search only reads, on a guarded read-only connection, and never blocks another reader or an `mnv build` swap | VERIFIED (observed) | In `<scratch>/col`, a separate process held `open_store_reader(index/eng, guarded=True)`. While it was open, `mnv find status`, `mnv show 2026-11-10-product-review` and `mnv semantic status --store index/eng` all exited 0. Then a new meeting was synced and `mnv build` exited 0 (`saved: index/eng/layers.duckdb`). The held connection still read the old meeting count (2, then 2), and a new `mnv find zebra` returned the new meeting `2026-12-01-new#w0001`. `tests/test_find.py:246` also holds a guarded reader during `mnv find`. |
| B2 | (40-01) SEM-003 `fuse`, `ranked_ids`, `hits_for_store` and `merge_hits` keep no module-level mutable state | VERIFIED (observed) | The module-level names in `src/mnv/find.py` are constants only (`RRF_K`, `LIST_SIZE`, type tuples, limits, SQL strings, and the `_FIND_PROJECTIONS` dict, which is never written). 16 `find` calls in an 8-thread pool over two collection stores matched the serial results (`threads_equal_serial True`). |
| B3 | (40-02) `mnv semantic` reads through a read-only connection and never blocks a reader or a build swap | VERIFIED (observed) | B1 run: `mnv semantic` exited 0 while a guarded reader was held. The `mnv build` swap in the same run exited 0. |
| B4 | (40-04) `mnv find` holds no build lock; a build swap can run beside it | VERIFIED (observed) | B1 run. `src/mnv/find.py` takes no lock and opens a connection per call inside `closing(...)`. |
| B5 | (40-05) `mnv show` reads on a guarded read-only connection and holds no build lock | VERIFIED (observed) | B1 run. `src/mnv/show.py` uses only `open_find_store` inside `closing(...)`. |

**Score:** 24/24 (13 ticket criteria, 6 roadmap and task-group criteria, 5 backstop truths). 0 are present but behavior-unverified.

The other PLAN truths are edge cases of the same scenarios. Together they name 36 distinct tests plus the module `tests/test_no_local_paths.py`. `uv run pytest --collect-only -q` lists all 36, and the full run had 0 failures (2074 passed), so each one passed. That includes `tests/test_eval.py::test_hash_thresholds`, which 40-02 and 40-05 name; it was also run on its own: `1 passed`. A few edge truths name no test (the backstop truths B1 to B5, and the 40-04 truth that every store and embedder is checked before printing). The backstop truths were observed. The checking-order truth is pinned by `test_every_store_is_checked_before_any_embedder` and `test_every_embedder_is_checked_before_the_query_is_embedded` (`tests/test_cli_find.py:554`, `:576`).

### Required Artifacts

`gsd-tools query verify.artifacts`, run for each plan: 40-01 3/3, 40-02 3/3, 40-03 3/3, 40-04 4/4, 40-05 3/3, with no issues.

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `src/mnv/find.py` | BM25, vector list, RRF, merge, filters, `resolve_stores`, `open_find_store` | VERIFIED | 372 lines. Imported by `cli.py` and `show.py`. |
| `src/mnv/show.py` | `ShownMeeting`, `show_meeting` | VERIFIED | 49 lines. Called by `_run_show`. |
| `src/mnv/cli.py` | `find` and `show` subparsers, `_run_find`, `_run_show`, `_find_line`, `_parse_find_limit` | VERIFIED | Wired into `main`. |
| `README.md` | Configuration rows for this milestone's keys | VERIFIED | Ticket row 11. |
| `tests/test_find.py`, `tests/test_cli_find.py`, `tests/test_cli_show.py`, `tests/test_cli_semantic.py`, `tests/test_config_docs.py`, `tests/conftest.py` | Tests and fixtures | VERIFIED | All pass. |

### Key Link Verification

`gsd-tools query verify.key-links`: 40-01 4/4, 40-02 3/3, 40-03 2/2, 40-04 3/3, 40-05 2/2.

| From | To | Via | Status |
|------|----|-----|--------|
| `cli.py` `_run_find` | `find.find` / `resolve_stores` / `Filters` | direct call | WIRED |
| `cli.py` `_run_show` | `show.show_meeting` | direct call | WIRED |
| `find.open_find_store` | `store.open_store_reader(..., guarded=True)` | direct call | WIRED |
| `find.find` | `semantic.open_store_embedder(conn, role=role)` | per store, before any query embed | WIRED |
| `find` | `terms.keyword_tokens` / `terms.fold` | query folding and speaker match | WIRED |
| `show.show_meeting` | `find.open_find_store` | reuse | WIRED |
| `tests/test_config_docs.py` | `README.md` and `config.py` | parsing the table, loader constants | WIRED |

### Data-Flow Trace (Level 4)

| Artifact | Data | Source | Real data | Status |
|----------|------|--------|-----------|--------|
| `mnv find` lines | hits | `terms`/`term_docs` BM25 SQL plus per-type projections over `windows`/`utterances`/`segments`/`meetings` in the store | Yes (observed on real stores) | FLOWING |
| `mnv show` lines | utterances | `SELECT ... FROM utterances WHERE meeting_id = ? ORDER BY position` | Yes | FLOWING |

### Behavioral Spot-Checks

All runs used `.venv/bin/mnv` on hash-embedder stores in a scratch folder outside the repo. No model was downloaded and no `-m model` test was run.

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Cyrillic keywords | `mnv find "п'ятницю"` / `"РЕЛІЗ"` / `"йосип"` `--store index` | `#w0001`, `#w0001`, `#w0002` (contains `Йосип`) first | PASS |
| Locked, no extension | `chmod 444` store, `HOME=<empty>`, `mnv find "РЕЛІЗ"` | exit 0; HOME empty; extensions `core_functions, icu, json, parquet` only | PASS |
| Speaker accent folding | `--speaker jose` / `JOSÉ` / `ada` / `jos` | window matched, matched, matched (any speaker), none | PASS |
| show | `mnv show 2026-11-10-product-review --store index`; `mnv show nope` | 9 numbered lines; `mnv: error: unknown meeting id nope`, exit 1 | PASS |
| bad limit / unbuilt types | `--limit 0`; `--type decision`; `--type decision --type quote --type window` | exit 2 with usage; exit 0 with one line; two lines, then results | PASS |
| empty and missing collection store | `mnv build` with an empty `archive`; delete its store; `mnv find` / `mnv show` | empty store saved; one error line naming `archive` and `mnv build`, exit 1 | PASS |
| semantic has no windows | `mnv semantic status --layer all --limit 20` | 15 utterance, 2 segment, 3 meeting | PASS |
| openai prefix change (STO-002) | mock transport; query_prefix changed after ingest; `mnv find x --store index` | exit 0; `dimension probe` and `other: x` sent | Not phase 40 scope (see P2 and W-1) |

### Probe Execution

Step 7c: SKIPPED. No `scripts/*/tests/probe-*.sh` exists, and no plan declares a probe.

### Test and lint results

| Command | Result |
|---------|--------|
| `uv run pytest` (hash embedder, offline; the 5 `model` tests deselected by default) | `2074 passed, 5 deselected in 149.86s` |
| `uv run ruff check .` | `All checks passed!` |
| `git status --short` after the run | clean |

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|-------------|-------------|--------|----------|
| SEM-001 | 40-02 | Semantic search across layers (modified) | SATISFIED | SC1 |
| SEM-002 | 40-01 | Keyword index for any script (ranking part) | SATISFIED | SC2 |
| SEM-003 | 40-01, 40-04 | Hybrid ranking | SATISFIED | SC3 |
| SEM-004 | 40-01, 40-03, 40-04 | Find command | SATISFIED | SC4 |
| SEM-005 | 40-05 | Show a meeting with positions | SATISFIED | SC5 |
| CFG-001 | 40-02 | README table (tasks.md group 3) | SATISFIED | SC6 |
| STO-002 (query scenario, via `mnv find`) | 40-04 (model case only) | Query on an openai store | PARTIAL, by design | The model case passes (`test_openai_model_mismatch`). The prefix case was moved to a new ticket (40-RESEARCH OQ-1, 40-04-SUMMARY). See W-1. |

Orphaned requirements: none. `REQUIREMENTS.md` maps SEM-001 to SEM-005 to this phase, and every plan claims them.

### Decision Coverage

All 18 trackable CONTEXT.md decisions are honored by shipped artifacts (`check.decision-coverage-verify`: honored 18/18, not_honored []).

### Test Quality Audit

- There are no `skip` or `xfail` markers in the phase's test files.
- The assertions are value-level: exact ids, exact lines, exact fused scores, and BM25 compared with an independent Python reference.
- Fusion and BM25 expectations come from formulas (PARTIAL provenance by design). This is right for arithmetic requirements.
- Three older tests changed one assertion each: `tests/test_build.py`, `tests/test_gdrive.py` and `tests/test_routing_paths.py` now expect an empty `eng` store instead of no store. This follows the operator's "option A" decision for ticket 100, which replaced phase 39 "resolution 8". The test was replaced, not weakened.

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| (all modified src and test files) | — | `TBD` / `FIXME` / `XXX` / `TODO` / `HACK` | none found | — |

### Warnings and Info

| ID | Severity | Finding | Where |
|----|----------|---------|-------|
| W-1 | Warning | STO-002 says a query on an openai store SHALL refuse when the configured model **or prefixes** differ. `mnv find` (and `mnv semantic`) checks only the model and the dimension. With a changed `query_prefix`, it probes the provider and sends the query with the new prefix (observed). Phase 38 verification deferred this to phase 40 (its W-04). Phase 40 cut it on purpose (40-RESEARCH OQ-1) and recorded it as a follow-up ticket (40-04-SUMMARY). Phase 40 is the last phase of the milestone and STO-002 is unchecked in REQUIREMENTS.md, so the follow-up must be filed before `openspec archive`. | `src/mnv/semantic.py` `load_openai_store_embedder`; `src/mnv/store.py` `openai_store_dimension` |
| I-2 | Info | No automated test uses an accented speaker name (`José` against `jose`). `test_speaker_filter` covers case only: `й` folds the same on both sides. The behaviour was observed correct. A test would pin D-14 accent folding. | `tests/test_cli_find.py:347` |
| I-1 | Info | The 40-VALIDATION.md sign-off checklist is unchecked (`Approval: pending`). | `40-VALIDATION.md` |

### Human Verification Required

1. **P1 (40-03): find output redaction.** Confirm that `test_find_output_redacts_credentials` and the `_print_output` path are enough. LLM verdict: HOLDS.
2. **P2 (40-04): no query to a provider for a store with a different embedder identity.** LLM verdict: HOLDS for the model; does NOT hold for a changed query prefix (observed). Decide whether the deliberate deferral is acceptable, and confirm that the follow-up ticket for the STO-002 prefix check exists.
3. **P3 (40-05): show output redaction.** Confirm. LLM verdict: HOLDS.
4. **P4 (40-05): find and show write nothing.** Confirm. LLM verdict: HOLDS (`test_find_and_show_write_nothing`, plus the read-only file and empty-HOME observation).

### Gaps Summary

There are no blocking gaps. Every roadmap success criterion and all 13 ticket acceptance criteria are met with test or observed evidence. Tests and lint are green. The phase needs a person to sign off the 4 judgment-tier prohibitions. The important one is P2: the openai query-prefix half of STO-002 is not built, by an explicit scope decision. It needs a follow-up ticket before the milestone closes.

---

_Verified: 2026-12-14T18:19:03Z_
_Verifier: Claude (gsd-verifier)_
