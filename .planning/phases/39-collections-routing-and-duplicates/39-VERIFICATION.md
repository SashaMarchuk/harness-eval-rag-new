---
phase: 39-collections-routing-and-duplicates
verified: 2026-12-14T14:14:31Z
status: passed
score: 8/8 must-haves verified
covered_files:
  - .planning/phases/39-collections-routing-and-duplicates/39-01-PLAN.md
  - .planning/phases/39-collections-routing-and-duplicates/39-01-SUMMARY.md
  - .planning/phases/39-collections-routing-and-duplicates/39-02-PLAN.md
  - .planning/phases/39-collections-routing-and-duplicates/39-02-SUMMARY.md
  - .planning/phases/39-collections-routing-and-duplicates/39-03-PLAN.md
  - .planning/phases/39-collections-routing-and-duplicates/39-03-SUMMARY.md
  - .planning/phases/39-collections-routing-and-duplicates/39-04-PLAN.md
  - .planning/phases/39-collections-routing-and-duplicates/39-04-SUMMARY.md
  - .planning/phases/39-collections-routing-and-duplicates/39-05-PLAN.md
  - .planning/phases/39-collections-routing-and-duplicates/39-05-SUMMARY.md
  - .planning/phases/39-collections-routing-and-duplicates/39-06-PLAN.md
  - .planning/phases/39-collections-routing-and-duplicates/39-06-SUMMARY.md
  - .planning/phases/39-collections-routing-and-duplicates/39-07-PLAN.md
  - .planning/phases/39-collections-routing-and-duplicates/39-07-SUMMARY.md
  - .planning/phases/39-collections-routing-and-duplicates/39-08-PLAN.md
  - .planning/phases/39-collections-routing-and-duplicates/39-08-SUMMARY.md
  - README.md
  - src/mnv/build.py
  - src/mnv/cli.py
  - src/mnv/config.py
  - src/mnv/duplicates.py
  - src/mnv/ingest.py
  - src/mnv/manifest.py
  - src/mnv/review.py
  - src/mnv/routing.py
  - src/mnv/sources.py
  - src/mnv/store.py
  - tests/conftest.py
  - tests/test_build.py
  - tests/test_build_concurrency.py
  - tests/test_build_lifecycle.py
  - tests/test_cli_route_review.py
  - tests/test_collections_acceptance.py
  - tests/test_collections_config.py
  - tests/test_duplicates.py
  - tests/test_gdrive.py
  - tests/test_manifest.py
  - tests/test_readme_collections.py
  - tests/test_routing.py
  - tests/test_routing_paths.py
covered_digest: "v4:sha256:03c8e9ad67e8b2c69dc9cee7746791135f039e56e64cf185fe7f338a8f111ea8"
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: human_needed
  previous_score: 8/9
  gaps_closed:
    - "COL-003 'without changing anything' also holds on a version 1 manifest: `mnv route --dry-run` (and the `mnv review` listing) no longer migrate it (b1a45d6, c07ce9e)"
  gaps_remaining: []
  regressions: []
deferred:
  - truth: "COL-005: non-primary meetings are left out of search unless duplicates are asked for"
    addressed_in: "Phase 40"
    evidence: "ROADMAP Phase 40 success criterion 4: verify the SEM-004 scenarios; SEM-004 scenario 'Duplicates hidden' says only the primary's items are returned, and with `--include-duplicates` both are. Phase 39 stores non-primaries with `duplicate_of` set, which is the part this phase owns."
coincidental_reliance_items:
  - truth: "Check 8: `mnv route --dry-run` leaves the manifest and stores unchanged, including on a version 1 manifest"
    reason: undeclared-precondition
    harden: "The byte-level claim holds when the manifest was last closed cleanly (no leftover WAL). `manifest_snapshot` opens the source with mode=rw (c07ce9e), so a committed WAL left by a crashed writer is folded into manifest.sqlite when the dry run closes. Logical content stays identical (verified), and the docstring at src/mnv/manifest.py:101-111 declares this, but no test covers it. Either add a test for the leftover-WAL case or state the precondition in COL-003 notes."
---

# Phase 39: Collections, routing and duplicates Verification Report

**Phase Goal:** Deliver OpenSpec task group 2 (COL-001 to COL-006, `mnv build`, `mnv route`, `mnv review`; README with a worked two-collection routing example and the folders to back up).
**Verified:** 2026-12-14T14:14:31Z
**Status:** passed
**Re-verification:** Yes. The earlier report (status human_needed, 8/9) had one open item: `mnv route --dry-run` migrated a version 1 manifest in place. Commits b1a45d6 (dry run and review listing read a manifest copy) and c07ce9e (the copy leaves no `-wal`/`-shm` files) fix it. This report re-checks that fix in full and re-checks checks 1 to 7 for regressions.

Requirement text: `openspec/changes/add-collections-and-hybrid-search/specs/collections/spec.md` (read in full). Every scenario there was read as an acceptance criterion.

## Goal Achievement

### Observable Truths (the 8 ticket checks)

| # | Check | Status | Evidence |
|---|-------|--------|----------|
| 1 | Routing: folder is a path prefix; name/participants/keywords are case-insensitive regexes; keywords read the first 5,000 chars. First matching rule wins and `mnv route --dry-run` names it. A changed rule moves meetings on the next `mnv build`, which re-routes every manifest file (person decision, rules, pre-score). Unmatched files are held with `no rule matched` | VERIFIED | Code (re-read, unchanged since the earlier report): `src/mnv/routing.py:186-198` (`_matches`: `folder` uses `startswith`, `name`/`participants`/`keywords` use `.search`), `src/mnv/config.py:713` (`re.compile(value, re.IGNORECASE)`), `src/mnv/routing.py:30,182` (`TEXT_CHARS = 5000`, text cut to it), `src/mnv/routing.py:212-220` (person decision first, then the first matching rule, else `hold` / `no rule matched`), `src/mnv/routing.py:223-255` (`route_manifest` routes every non-removed file; pre-score only when basis is `none`). Tests (all pass in this run): `test_folder_condition_is_a_literal_prefix`, `test_keywords_rule_routes_on_the_first_5000_characters`, `test_participants_rule_matches_any_speaker`, `test_rules_load_in_order_with_compiled_name_patterns`, `test_readme_routing_example_first_matching_rule_wins`, `test_dry_run_after_rule_change_shows_new_decisions`, `test_changed_rule_moves_meeting_on_next_build`, `test_unmatched_file_is_held_and_not_stored`, `test_person_decision_wins_over_the_rules`. Manual run (this verification): rules `[folder eng/, keywords "INVOICE", name "budget"]` printed `2026-01-05-standup eng rule 1` (an `eng/` file that mentions invoice), `2026-01-07-billing finance rule 2` (lowercase "invoice" matched `INVOICE`), `2026-01-08-budget-sync finance rule 3` (file name `Budget Sync` matched `budget`), `2026-01-09-offsite held no rule matched`. |
| 2 | Pre-score: 0.92 vs 0.10 routes to eng; 0.85 vs 0.75 held and `mnv review` shows both scores | VERIFIED | `src/mnv/routing.py:32` (question text), `src/mnv/routing.py:90-116` (threshold, then a 0.2 margin), `src/mnv/review.py:31-58` (scores in the review line). Tests: `test_confident_score_routes_to_best_collection`, `test_unsure_score_holds_with_both_scores`, `test_review_shows_both_unsure_scores` (line ends `classify not confident\teng=0.85 finance=0.75`), `test_threshold_and_margin_edges`. |
| 3 | Review: a person decision to finance survives a file change, `mnv sync` and `mnv build`; no text of a held file reaches the fake embed server or the fake summarize command | VERIFIED | `src/mnv/review.py:80-125` (`person_decisions` keyed by meeting id), `src/mnv/routing.py:212-215` (person decision wins first). Tests: `test_person_decision_survives_change_sync_and_build`, `test_held_and_excluded_text_never_reaches_embed_or_summarize` (`ROUTEDMARKER` reaches the fake embed transport as a positive control; `HELDMARKER` and `EXCLUDEDMARKER` never do). No code in `src/mnv` sends text to the `summarize` role, so held text cannot reach it (the summarize assertion cannot fail today; see Anti-Patterns). |
| 4 | Duplicates: exact copy (CRLF) linked; every-10th-word copy (~0.54) linked; every-7th (~0.40) not linked and listed by `mnv review` with similarity; two different meetings on one day not linked; meetings in different collections never linked, each collection stores its copy | VERIFIED | `src/mnv/duplicates.py:27-31` (NFKC, casefold, whitespace collapse over utterance text only), `src/mnv/duplicates.py:91-140` (hash path, Jaccard path gated on equal dates and durations within 10 percent, review band), `src/mnv/review.py:59-71` (pair line with similarity). Tests: `test_exact_copy_with_crlf_is_linked`, `test_word_shingle_jaccard_matches_design_d4`, `test_second_transcription_is_linked`, `test_review_band_pair_is_listed_not_linked`, `test_two_meetings_on_one_day_are_not_linked`, `test_copies_in_two_collections_are_never_linked`. |
| 5 | Primary: `source_priority: [notes, recorder]` makes notes primary | VERIFIED | `src/mnv/duplicates.py:142-158` (listed sources first, unlisted after, then earlier first sync, then id). Tests: `test_source_priority_chooses_primary`, `test_unlisted_sources_then_first_sync_then_id_break_ties`, `test_removed_primary_promotes_next_without_touching_content`. |
| 6 | Stores: `index/eng/layers.duckdb` and `index/finance/layers.duckdb` each hold only their meetings; a read-only reader is not blocked (build exits 0, old connection reads old, new reads new); a second concurrent build prints one line, exits 1, changes nothing; a meeting moved eng to finance leaves no rows in eng | VERIFIED | `src/mnv/build.py:159-169` (non-blocking `fcntl.flock`, `BuildError("a build is running")`), `src/mnv/build.py:499` (`os.replace(tmp, store)`), `src/mnv/build.py:224` (removals = stored minus members). Tests: `test_build_two_collections_each_hold_only_their_own_meetings`, `test_reader_keeps_old_store_while_build_swaps`, `test_second_build_exits_while_first_holds_the_lock`, `test_person_move_leaves_no_rows_in_old_store`. Manual run (this verification): `mnv sync && mnv build` printed `saved: index/eng/layers.duckdb`, `saved: index/finance/layers.duckdb`, `held: 1`, exit 0. |
| 7 | README worked two-collection example and folders to back up | VERIFIED | `README.md:59-101` (unchanged since the earlier report): `### Routing example` with `eng` and `finance`, rules `folder: "eng/"` and `keywords: "invoice"`, and which rule wins; `### What to back up` names the configuration file and `<data_dir>` (`.mnv`), and says `<index_dir>` (`index`) can be rebuilt. Tests: `test_readme_routing_example_loads`, `test_readme_routing_example_first_matching_rule_wins`, `test_readme_backup_section_names_the_folders`. |
| 8 | `mnv route --dry-run` leaves the manifest and stores unchanged, including on a version 1 manifest | VERIFIED (coincidental-reliance) | Fix: `src/mnv/cli.py:375-378` (dry run routes inside `manifest_snapshot`, never calls `save_decisions`), `src/mnv/cli.py:398-400` (review listing uses `manifest_snapshot` too), `src/mnv/manifest.py:101-121` (`manifest_snapshot`: SQLite backup API copies the file into a temporary folder; only the copy is opened by `open_manifest` and migrated). The real route still migrates (`src/mnv/cli.py:380-382`). Tests: `test_route_dry_run_changes_nothing` (migrated manifest with built stores), `test_dry_run_and_review_list_leave_a_version_1_manifest_unchanged` (manifest bytes, folder listing incl. `-wal`/`-shm`, `user_version` 1, decisions printed, then a real route migrates). Manual reproduction and a mutation check below. See `coincidental_reliance_items` for the leftover-WAL precondition. |

**Score:** 8/8 truths verified (0 present but behavior-unverified, 0 overrides).

### Re-verification of the closed item (check 8, version 1 manifest)

All runs used scratch projects outside the repository. Scenario A's old `mnv ingest` used the `hash` embedder; scenario B's `mnv build` used the default local model2vec embedder from the Hugging Face cache (no `models` key). No remote provider was called.

| Scenario | Setup | Result |
|----------|-------|--------|
| A. Real old manifest | `mnv sync` and `mnv ingest meetings/eng --embedder hash` run with the pre-phase-39 code (`git archive 1ae216c src`, `SCHEMA_VERSION = 1`), then collections and rules added to the config | Before: `user_version` 1, tables `files` only, no `source_path`. `mnv route --dry-run` printed `rule 1` / `rule 2` / `held no rule matched`, exit 0; `mnv review` printed `nothing to review`, exit 0. After: SHA-256 of `.mnv/manifest.sqlite`, the three cache files and `index/layers.duckdb` identical; `.mnv` listing identical (`cache`, `manifest.sqlite`, no `-wal`/`-shm`); `user_version` 1, tables `files` only. **UNCHANGED.** |
| B. Built stores + version 1 manifest | Current code: `mnv sync`, `mnv build` (eng, finance); then the manifest downgraded (routing tables dropped, `files.source_path` dropped, `user_version` 1) | Dry run and review as above. SHA-256 of manifest, cache, `index/.build.lock`, `index/eng/layers.duckdb`, `index/finance/layers.duckdb` and the `.mnv` listing identical; `user_version` still 1. **UNCHANGED.** |
| D. Real old manifest, name rule | Old-code sync, rules `folder`, `keywords`, `name` | Four correct decisions (see check 1); `.mnv` hashes and listing identical; `user_version` 1. **UNCHANGED.** |
| Control | `mnv route` (no `--dry-run`) on scenario A | `user_version` 2, tables `files,routing,person_decisions,duplicate_pairs,classify_scores`, `source_path` present; hashes differ. The probe detects a real change. |
| Leftover WAL (edge) | Scenario B copy; a writer commits a change and dies without closing (4,152-byte `-wal` left) | Dry run: decisions correct, `-wal`/`-shm` removed, `manifest.sqlite` hash `8e4be6d5…` to `f51c0f89…`. Full SQL dump of a copy before and after: **identical**, `user_version` 1. The committed WAL pages were folded into the main file. Logically unchanged; byte-level change. Declared in the docstring; no test. |

Note on the probe: macOS `/usr/bin/sqlite3` keeps empty `-wal`/`-shm` files after it closes. Inspecting the live manifest with it created files that the dry run then removed. All schema checks above read a copy of the manifest, not the live file.

**Mutation check.** `manifest_snapshot` in `mnv.cli` was swapped in memory (no file edited) for the old behaviour (`open_manifest` on the real folder). `test_dry_run_and_review_list_leave_a_version_1_manifest_unchanged` then **failed** (`tests/test_cli_route_review.py:403`, manifest bytes differ). With the real code it passes. The test guards the fix.

**Test coverage of the version 1 case:** yes, `test_dry_run_and_review_list_leave_a_version_1_manifest_unchanged` (`tests/test_cli_route_review.py:385`). It downgrades a version 2 manifest rather than using one written by old code, and it builds no stores (it asserts `index` does not exist). Scenarios A and B above cover those two parts by hand. `test_route_dry_run_changes_nothing` (`tests/test_cli_route_review.py:135`) covers stores on a migrated manifest.

### Plan must-haves

All 8 PLAN files were re-checked with `gsd-tools`. `verify.artifacts`: 28/28 passed (39-01 7/7, 39-02 5/5, 39-03 2/2, 39-04 3/3, 39-05 3/3, 39-06 4/4, 39-07 3/3, 39-08 1/1). `verify.key-links`: 21/21 verified. Since the earlier report, only `src/mnv/cli.py`, `src/mnv/manifest.py` and `tests/test_cli_route_review.py` changed in code (`git diff 37b5bc1..HEAD --stat`). Every test the earlier report cited still exists and passes in this run. No plan declares `prohibitions` or `<human-check>` blocks.

### Deferred Items

| # | Item | Addressed In | Evidence |
|---|------|-------------|----------|
| 1 | COL-005: non-primary meetings left out of search unless duplicates are asked for | Phase 40 | ROADMAP Phase 40 criterion 4 (SEM-004 scenarios); SEM-004 scenario "Duplicates hidden" (`mnv find --include-duplicates`). |

### Advisory (New Scope, Unevidenced)

None.

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `src/mnv/manifest.py` | Version 2 schema; `manifest_snapshot` read path | VERIFIED | `manifest_snapshot` at line 101; used by `cli._run_route` (dry run) and `cli._run_review` (listing) |
| `src/mnv/cli.py` | `mnv route [--dry-run]`, `mnv review`, `mnv build` | VERIFIED | Dry run and listing on the snapshot; real route and decisions on `open_manifest` |
| `src/mnv/routing.py` | Conditions, order, pre-score, decision storage | VERIFIED | Unchanged; used by `build.py` and `cli.py` |
| `src/mnv/build.py` | Per-collection stores, lock, copy and swap, removals, links | VERIFIED | Unchanged |
| `src/mnv/duplicates.py` | Normalized hash, shingle Jaccard, review band, primary | VERIFIED | Unchanged |
| `src/mnv/review.py` | Review list and person decisions | VERIFIED | Unchanged |
| `README.md` | Routing example and backup section | VERIFIED | Unchanged; tested by `tests/test_readme_collections.py` |

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| `cli._run_route` (dry run) | `manifest.manifest_snapshot` | `with manifest_snapshot(config.data_dir)` | WIRED | `src/mnv/cli.py:377` |
| `cli._run_review` (listing) | `manifest.manifest_snapshot` | `with manifest_snapshot(config.data_dir)` | WIRED | `src/mnv/cli.py:399` |
| `manifest_snapshot` | `open_manifest` | opens the temporary copy only | WIRED | `src/mnv/manifest.py:120` |
| Plan key links | | `gsd-tools verify.key-links` | WIRED | 21/21 |

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
|----------|---------------|--------|--------------------|--------|
| `mnv route --dry-run` output | `run.decisions` | `route_manifest` over the snapshot copy of `files` and `person_decisions` plus the cache files | Yes (manual runs print real decisions from a real old manifest) | FLOWING |
| `mnv review` listing | `review_lines(conn)` | `routing` and `duplicate_pairs` in the snapshot | Yes (`nothing to review` on version 1, where the tables are empty in the migrated copy) | FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Dry run on a real version 1 manifest | `mnv route --dry-run` (scenario A) | correct decisions; hashes, listing and `user_version` unchanged | PASS |
| Dry run with built stores, version 1 manifest | `mnv route --dry-run`, `mnv review` (scenario B) | store and manifest hashes unchanged | PASS |
| name rule ignores case | scenario D | `2026-01-08-budget-sync finance rule 3` | PASS |
| Version 1 test guards the fix | mutant run of the single named test | fails with the old behaviour, passes with the fix | PASS |

### Probe Execution

No probes are declared by the phase, and the project has no `scripts/*/tests/probe-*.sh`. Skipped.

### Gates

- `uv run pytest`: **2005 passed, 5 deselected** in 149.40 s, exit 0. The 5 deselected are the real-model tests (`addopts = "-m 'not model'"`). The count is one more than the earlier report's 2004: the new version 1 test.
- `uv run ruff check .`: **All checks passed!**

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|-------------|-------------|--------|----------|
| COL-001 | 39-01, 39-02, 39-04, 39-05, 39-07 | Routing rules | SATISFIED | Checks 1 and 8 |
| COL-002 | 39-02, 39-07 | Classifier pre-score | SATISFIED | Check 2 |
| COL-003 | 39-03, 39-04, 39-07 | Review and the privacy gate | SATISFIED | Checks 3 and 8 (the version 1 question is closed) |
| COL-004 | 39-06 | Duplicate recordings | SATISFIED | Check 4 |
| COL-005 | 39-06 | Primary of a duplicate group | SATISFIED for this phase | Check 5; search half deferred to Phase 40 |
| COL-006 | 39-01, 39-03, 39-08 | Collection stores | SATISFIED | Check 6 |

No orphaned requirements: ROADMAP Phase 39 lists exactly COL-001 to COL-006 (`.planning/ROADMAP.md:53`), and REQUIREMENTS.md lists those six IDs (lines 11-16) with no other phase-39 mapping.

### Anti-Patterns Found

No `TBD`, `FIXME`, `XXX`, `TODO` or `HACK` markers in `src/mnv/manifest.py`, `src/mnv/cli.py` or `tests/test_cli_route_review.py`.

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| `src/mnv/manifest.py` | 112 | Snapshot source opened `mode=rw`; a leftover committed WAL is folded into `manifest.sqlite` on close | Info | Bytes change, logical content identical (verified by SQL dump); declared in the docstring; untested |
| `src/mnv/manifest.py` | 113 | Each dry run and review listing writes a manifest copy to the system temp folder (IN-15, declined) | Info | 0700 folder, removed on exit and on exception |
| `src/mnv/cli.py` | 377, 399 | A read-only data folder fails the dry run and listing (IN-14, declined) | Info | Same as before b1a45d6 |
| `tests/test_collections_acceptance.py` | 145-170 | Summarize assertion cannot fail (no caller of the role) | Info | Requirement still met: no code sends text to summarize |

### Human Verification Required

None. The one item from the earlier report is closed by b1a45d6 and c07ce9e and proved by test, mutation check and manual reproduction.

### Gaps Summary

No gaps. All 8 ticket checks are met. The earlier human item (dry run migrating a version 1 manifest) is fixed: on a manifest written by the pre-phase-39 code, `mnv route --dry-run` and `mnv review` leave the manifest bytes, the `.mnv` listing, the old store and the per-collection stores unchanged. A committed test guards this and fails against the old behaviour. One advisory: when a crashed writer left a committed WAL, the dry run folds it into the main file. The bytes change but the content does not. COL-005's search clause is Phase 40 (SEM-004).

---

_Verified: 2026-12-14T14:14:31Z_
_Verifier: Claude (gsd-verifier)_
