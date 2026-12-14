---
phase: 39-collections-routing-and-duplicates
verified: 2026-12-14T13:35:00Z
status: human_needed
score: 8/9 must-haves verified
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
covered_digest: "v4:sha256:8e76cf88c105f682cc034b90aad529b029b81b49a1ad5476e2a578e3259aecf1"
behavior_unverified: 0
overrides_applied: 0
deferred:
  - truth: "COL-005: non-primary meetings are left out of search unless duplicates are asked for"
    addressed_in: "Phase 40"
    evidence: "Phase 40 requirement SEM-004 (`mnv find --include-duplicates`), scenario 'Duplicates hidden': only the primary's items are returned, and with `--include-duplicates` both are. No search code reads `duplicate_of` today; the 'stored' half of the sentence is verified in this phase."
human_verification:
  - test: "Decide whether `mnv route --dry-run` may upgrade an old (version 1) manifest. Make a manifest with user_version 1 (no routing tables, no files.source_path), then run `mnv route --dry-run` before any `mnv sync`."
    expected: "COL-003 says the dry run prints each decision 'without changing anything'. Today the dry run prints the right decisions and stores none, but it raises user_version from 1 to 2, adds files.source_path and creates the empty tables routing, person_decisions, duplicate_pairs and classify_scores (open_manifest in src/mnv/manifest.py:88-90, called from src/mnv/cli.py:375). Either accept this as a schema-only upgrade (add an override) or ask for a fix (open the manifest read-only for the dry run and the review listing)."
    why_human: "The scenarios all start from a built (already migrated) manifest, where the dry run writes nothing (proved by test and by a manual run). Whether a one-time schema upgrade counts as 'changing anything' is a reading of the requirement, not a fact grep can settle."
---

# Phase 39: Collections, routing and duplicates Verification Report

**Phase Goal:** Deliver OpenSpec task group 2 (COL-001 to COL-006, `mnv build`, `mnv route`, `mnv review`; README with a worked two-collection routing example and the folders to back up).
**Verified:** 2026-12-14T13:35:00Z
**Status:** human_needed
**Re-verification:** No, initial verification

Requirement text: `openspec/changes/add-collections-and-hybrid-search/specs/collections/spec.md`. Every scenario there was read as an acceptance criterion.

## Goal Achievement

### Acceptance checks (rows 1-8 are the ticket checks; row 9 is a verifier-added observation)

| # | Check | Status | Evidence |
|---|-------|--------|----------|
| 1 | Routing: folder prefix, name/participants regex ignoring case, keywords on first 5,000 chars; first matching rule wins; `mnv route --dry-run` names the rule; a changed rule moves meetings on the next `mnv build`, which re-routes every manifest file (person decision, rules, pre-score); unmatched files held with `no rule matched` | VERIFIED | Code: `src/mnv/routing.py:186-198` (`_matches`: `folder` uses `startswith`, `name`/`participants`/`keywords` use `re.search`), `src/mnv/config.py:713` (patterns compiled with `re.IGNORECASE`), `src/mnv/routing.py:30,182` (`TEXT_CHARS = 5000`, text cut to 5,000), `src/mnv/routing.py:212-220` (person decision, then first matching rule, else `no rule matched`), `src/mnv/routing.py:223-255` (every non-removed manifest file routed; pre-score only when basis is `none`), `src/mnv/build.py:213-266` (build routes and saves decisions on every run). Tests (all pass): `test_folder_condition_is_a_literal_prefix`, `test_keywords_rule_routes_on_the_first_5000_characters` (also shows rule 1 `eng/` beats an `invoice` keyword), `test_participants_rule_matches_any_speaker`, `test_rules_load_in_order_with_compiled_name_patterns`, `test_readme_routing_example_first_matching_rule_wins` (dry run prints `rule 1`), `test_dry_run_after_rule_change_shows_new_decisions`, `test_changed_rule_moves_meeting_on_next_build`, `test_unmatched_file_is_held_and_not_stored`, `test_person_decision_wins_over_the_rules`. Manual run: a `name: "BUDGET"` rule routed `2026-11-05-budget-sync` to finance as `rule 3`. This is the only end-to-end proof of a `name` rule. |
| 2 | Pre-score: 0.92 vs 0.10 routes to eng; 0.85 vs 0.75 held and `mnv review` shows both scores | VERIFIED | Code: `src/mnv/routing.py:32` (question `Does this meeting belong here: {description}?`), `src/mnv/routing.py:90-116` (threshold, then a 0.2 margin with 1e-9 tolerance), `src/mnv/review.py:31-35,38-58` (scores in the review line). Tests: `test_confident_score_routes_to_best_collection`, `test_unsure_score_holds_with_both_scores`, `test_review_shows_both_unsure_scores` (review line ends `classify not confident\teng=0.85 finance=0.75`), `test_threshold_and_margin_edges`. |
| 3 | Review: a person decision to finance survives a file change, `mnv sync` and `mnv build`; no text of a held file reaches the fake embed server or the fake summarize command | VERIFIED | Code: `src/mnv/review.py:80-125` (`person_decisions` row keyed by meeting id), `src/mnv/routing.py:201-215` (person decision wins first). Tests: `test_person_decision_survives_change_sync_and_build` (file text changed and a new rule names eng; the meeting stays in finance with the new SHA-256 and has no rows in eng), `test_held_and_excluded_text_never_reaches_embed_or_summarize` (fake OpenAI embed transport records every input; `ROUTEDMARKER` reaches it as a positive control, `HELDMARKER` and `EXCLUDEDMARKER` never do). Summarize half: `grep summarize src/mnv/*.py` finds the role only in `config.py` defaults. No code path sends any text to `summarize`, so held text cannot reach it. The test's summarize assertion cannot fail today (review IN-08). |
| 4 | Duplicates: exact copy (one CRLF) linked; every-10th-word copy (~0.54) linked; every-7th (~0.40) not linked and listed by `mnv review` with its similarity; two different meetings on one day not linked; meetings in different collections never linked, each collection stores its copy | VERIFIED | Code: `src/mnv/duplicates.py:27-31` (NFKC, casefold, whitespace collapsed over utterance text, so speaker labels and time marks are gone), `src/mnv/duplicates.py:91-140` (hash path; Jaccard path only for equal known dates and durations within 10 percent; review band kept as pairs), `src/mnv/build.py:216-249,387-400` (links computed per collection over that collection's members only), `src/mnv/review.py:59-71` (pair line with `similarity`). Tests: `test_exact_copy_with_crlf_is_linked` (asserts the raw bytes differ), `test_word_shingle_jaccard_matches_design_d4` (0.53 to 0.55 and 0.39 to 0.41), `test_second_transcription_is_linked`, `test_review_band_pair_is_listed_not_linked` (review prints `similarity 0.40`), `test_two_meetings_on_one_day_are_not_linked`, `test_copies_in_two_collections_are_never_linked` (each store holds its copy with `duplicate_of` NULL). The fixtures use 600-word synthetic meetings. |
| 5 | Primary: with `source_priority: [notes, recorder]` the notes meeting is primary | VERIFIED | Code: `src/mnv/duplicates.py:142-158` (listed sources first, unlisted after, then earlier first sync, then id). Tests: `test_source_priority_chooses_primary` (notes is primary; reversing the list flips it without touching content), `test_unlisted_sources_then_first_sync_then_id_break_ties`, `test_removed_primary_promotes_next_without_touching_content`. |
| 6 | Stores: `mnv build` with eng and finance creates `index/eng/layers.duckdb` and `index/finance/layers.duckdb`, each with only its meetings; a read-only reader of the old store is not blocked; a second concurrent build prints one line, exits 1, changes nothing; a meeting moved eng to finance leaves no rows in eng | VERIFIED | Code: `src/mnv/build.py:159-169` (non-blocking `fcntl.flock` on `index/.build.lock` before any manifest or store change; `BuildError("a build is running")`), `src/mnv/build.py:441-510` (copy to `layers.duckdb.tmp`, commit, `os.replace` at line 499), `src/mnv/build.py:224` (removals = stored minus members). Tests: `test_build_two_collections_each_hold_only_their_own_meetings` (every table), `test_reader_keeps_old_store_while_build_swaps` (a second process holds a read-only connection; the build exits 0; that connection still reads 1 meeting; a new process reads 2), `test_second_build_exits_while_first_holds_the_lock` (real second `mnv build` process during the first build's swap: exit 1, stderr exactly `mnv: error: a build is running`, empty stdout, routing rows and store bytes unchanged), `test_build_refuses_while_lock_file_is_held`, `test_person_move_leaves_no_rows_in_old_store` (no rows in meetings, segments, windows, utterances, term_docs or terms). |
| 7 | README has the two-collection routing example and the backup folders | VERIFIED | `README.md:59-101`: `## Collections and routing`, `### Routing example` (YAML with `eng` and `finance`, rules `{folder: "eng/", collection: eng}` and `{keywords: "invoice", collection: finance}`, and an explanation of which rule wins), and `### What to back up` (configuration file and `.mnv`, which holds the manifest with person decisions and the only copy of `mnv add` files; `index` can be rebuilt with `mnv build`). Tests: `test_readme_routing_example_loads`, `test_readme_routing_example_first_matching_rule_wins` (runs the README YAML through sync, dry run and build), `test_readme_backup_section_names_the_folders`. |
| 8 | Full suite and lint pass; `mnv route --dry-run` leaves manifest and stores unchanged | VERIFIED | `uv run pytest`: **2004 passed, 5 deselected** (`pyproject.toml` `addopts = "-m 'not model'"`, the real-model tests), exit 0, 148 s. `uv run ruff check .`: **All checks passed!** No `skip` or `xfail` in the phase 39 test files. Dry run: `test_route_dry_run_changes_nothing` compares every manifest table, `user_version`, store bytes and the `index` and `.mnv` folder listings before and after, with a patched clock so any write would show. Manual run on a fresh project: after `mnv sync` and `mnv build`, `mnv route --dry-run` printed `rule 1`, `rule 2`, `rule 3` and `held / no rule matched`. The SHA-1 of `manifest.sqlite`, both stores, the routing rows and the folder listings were identical before and after. |
| 9 | Verifier-added observation, not a ticket check: does COL-003 "without changing anything" also hold on a manifest from before this phase (version 1)? | UNCERTAIN (human) | Reproduced: a manifest with `user_version` 1 and no routing tables went to `user_version` 2, with `routing`, `person_decisions`, `duplicate_pairs` and `classify_scores` created by `mnv route --dry-run`. No decisions were stored. Cause: `src/mnv/cli.py:375` calls `open_manifest`, which always runs the schema script and the migration (`src/mnv/manifest.py:88-90`); `_migrate` also adds `files.source_path` (`src/mnv/manifest.py:103-104`). Same as review finding IN-01. See Human Verification. |

**Score:** 8/9 truths verified, 1 needs a human decision, 0 failed (0 present but behavior-unverified).

### Plan must-haves

All 8 PLAN files were read. Their `must_haves.truths` refine the checks above, and none removes a roadmap criterion. Truths not cited in the table above have these tests, all passing in the full run: plan 39-03 `test_build_one_collection_removes_moved_held_and_excluded_meetings_elsewhere`, `test_build_one_collection_adds_nothing_elsewhere`, `test_unreadable_cache_keeps_rows_and_exits_1`, `test_embedder_mismatch_changes_nothing_and_loads_no_model`, `test_failed_write_leaves_store_and_no_temp_files`, `test_stale_temp_wal_is_not_replayed`, `test_removed_source_file_leaves_the_store`, `test_collection_without_meetings_gets_no_store`, `test_unconfigured_folder_is_warned_once_and_left_alone` (COL-006 warning clause); plan 39-05 (Drive) `test_drive_path_is_stored_on_every_sync`, `test_folder_rule_routes_drive_subfolder_file`, `test_drive_doc_export_builds_as_text_with_created_date`, `test_drive_row_without_path_routes_after_next_sync`, `test_upload_has_no_folder_but_a_source_rule_matches`; plan 39-01 `test_version_1_manifest_migrates_to_version_2`, `test_second_build_reports_unchanged_and_rewrites_nothing`; plan 39-02 `test_classify_failure_holds_with_a_safe_reason`, `test_scores_are_cached_by_file_and_question`, `test_rule_and_person_decided_files_are_never_scored`. No plan declares `prohibitions` or `<human-check>` blocks.

### Deferred Items

| # | Item | Addressed In | Evidence |
|---|------|-------------|----------|
| 1 | COL-005: non-primary meetings left out of search unless duplicates are asked for | Phase 40 | SEM-004 scenario "Duplicates hidden" (`mnv find --include-duplicates`). Phase 39 stores non-primaries with `duplicate_of` set, which is the part this phase owns. |

### Required Artifacts

`gsd-tools verify.artifacts` across all 8 plans: 28/28 passed. `verify.key-links`: 21/21 verified.

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `src/mnv/routing.py` | Routing conditions, order, pre-score, decision storage | VERIFIED | 330 lines; used by `build.py` and `cli.py` |
| `src/mnv/build.py` | Per-collection stores, lock, copy and swap, removals, links | VERIFIED | Called by `cli._run_build` |
| `src/mnv/duplicates.py` | Normalized hash, shingle Jaccard, review band, primary | VERIFIED | Called by `build._links` |
| `src/mnv/review.py` | `mnv review` list and person decisions | VERIFIED | Called by `cli._run_review` |
| `src/mnv/config.py` | `index_dir`, `collections`, `routing`, `duplicates` | VERIFIED | Loaded by every command |
| `src/mnv/manifest.py` | Version 2 schema with routing tables | VERIFIED | See truth 9 for the dry-run side effect |
| `README.md` | Routing example and backup section | VERIFIED | Tested by `tests/test_readme_collections.py` |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Folder rule beats keyword rule; name rule ignores case; held file | `mnv sync && mnv build && mnv route --dry-run` on a scratch project with eng and finance | `rule 1` / `rule 2` / `rule 3` / `held  no rule matched`; build exit 0; both stores saved | PASS |
| Dry run writes nothing (migrated manifest) | hash of manifest, stores, routing rows and listings before and after | identical | PASS |
| `mnv review` lists the held file | `mnv review` | `2026-11-06-demo  team  2026-11-06-demo.txt  2026-11-06  no rule matched  -` | PASS |
| Dry run on a version 1 manifest | `mnv route --dry-run` | user_version 1 to 2, four tables created | Needs decision (truth 9) |

### Probe Execution

No probes are declared by the phase, and the project has no `scripts/*/tests/probe-*.sh`. Skipped.

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|-------------|-------------|--------|----------|
| COL-001 | 39-01, 39-02, 39-04, 39-05, 39-07 | Routing rules | SATISFIED | Checks 1 and 8 |
| COL-002 | 39-02, 39-07 | Classifier pre-score | SATISFIED | Check 2 |
| COL-003 | 39-03, 39-04, 39-07 | Review and the privacy gate | SATISFIED (one wording question) | Check 3; truth 9 needs a decision |
| COL-004 | 39-06 | Duplicate recordings | SATISFIED | Check 4 |
| COL-005 | 39-06 | Primary of a duplicate group | SATISFIED for this phase | Check 5; search half deferred to Phase 40 |
| COL-006 | 39-01, 39-03, 39-08 | Collection stores | SATISFIED | Check 6 |

No orphaned requirements: REQUIREMENTS.md maps only COL-001 to COL-006 to this phase.

### Anti-Patterns Found

No `TBD`, `FIXME`, `XXX`, `TODO` or `HACK` markers in any file changed by this phase.

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| `src/mnv/cli.py` / `src/mnv/manifest.py` | 375 / 88-90 | Dry run opens the manifest read-write | Warning | Truth 9 |
| `tests/test_collections_acceptance.py` | 145-170 | Summarize assertion cannot fail (no caller) | Info | Requirement still met: no code sends text to summarize |
| `src/mnv/review.py` | 40-44 | Held list does not filter removed files | Info | Logged in `deferred-items.md`; gone after the next route or build |

### Notes carried from the code review

- `39-REVIEW-FIX.md` marks the fixes for WR-02 to WR-05 "fixed: requires human verification". Each has a regression test that passes in this run: `test_failed_store_write_still_applies_removals_everywhere`, `test_failed_removal_retry_is_recorded_and_the_build_goes_on`, `test_person_exclusion_of_unreadable_file_removes_its_rows`, `test_person_move_of_unreadable_file_leaves_other_stores`, `test_person_decision_for_removed_collection_removes_unreadable_rows`, `test_review_pairs_of_a_removed_collection_are_dropped`. The verifier does not add them as gaps.
- WR-01 was declined: a classify outage holds score-routed files, so the build removes them from their stores. This follows COL-002 and COL-003 as written. The fix report suggests a new OpenSpec ticket.

### Human Verification Required

### 1. Dry run on a manifest from before phase 39

**Test:** Make a manifest with `user_version` 1 (no routing tables, no `files.source_path`), then run `mnv route --dry-run` before any `mnv sync`.
**Expected:** COL-003 says the dry run changes nothing. Today it prints correct decisions and stores none, but it upgrades the manifest schema to version 2. Decide: accept this, or ask for a read-only open in the dry run and the review listing.
**Why human:** Every scenario starts from a built manifest, where the dry run writes nothing. Whether a one-time schema upgrade counts as a change is a reading of the requirement.

**This looks intentional.** Plan 39-01 declares migrate-on-open as a must-have (D-14, "a version 1 manifest opens as version 2"), `test_version_1_manifest_migrates_to_version_2` pins it, and `README.md:97` tells users to run `mnv sync` once after an upgrade. To accept it, add to this file's frontmatter:

```yaml
overrides:
  - must_have: "COL-003 without changing anything also holds on a manifest from before this phase (version 1)"
    reason: "The dry run stores no decision; it only performs the one-time, idempotent schema upgrade that any mnv command performs on first open."
    accepted_by: "<name>"
    accepted_at: "<ISO timestamp>"
```

### Gaps Summary

No blocking gaps. All 8 ticket checks are met with passing tests, and the full suite and lint are green. One item needs a person's decision: on a manifest from before this phase, `mnv route --dry-run` upgrades the schema. One clause of COL-005 (non-primaries hidden from search) belongs to Phase 40 (SEM-004).

---

_Verified: 2026-12-14T13:35:00Z_
_Verifier: Claude (gsd-verifier)_
