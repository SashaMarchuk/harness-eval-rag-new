---
phase: 39-collections-routing-and-duplicates
plan: 02
subsystem: routing
tags: [routing, classify, regex, config, overrides, sqlite]

requires:
  - phase: 39-01
    provides: "route_manifest, save_decisions, ManifestFile, Decision, RoutingRun, manifest classify_scores table, collections and routing.rules config"
provides:
  - "mnv.ingest.transcript_text(raw, *, filename, format): the reader text for keywords and classify"
  - "routing conditions participants and keywords (case-insensitive patterns; keywords on the first 5,000 characters)"
  - "COL-002 classify pre-score with routing.classify_threshold, a 0.2 margin, safe failure reasons and a classify_scores cache"
  - "DuplicateSettings and Config.duplicates (threshold 0.5, review_threshold 0.3, source_priority ())"
  - "MNV_INDEX_DIR, MNV_ROUTING__CLASSIFY_THRESHOLD, MNV_DUPLICATES__THRESHOLD, MNV_DUPLICATES__REVIEW_THRESHOLD, MNV_COLLECTIONS__<NAME>__DESCRIPTION overrides"
  - "tests/conftest.py fixture fake_classify"
affects: [39-04, 39-06, 39-07, phase-40]

actuals:
  tokens: 13145
  tasks: 3
  commits: 5
plan_head_before: 16594a3bcfd52ba01765b8d73a109eca42e28e66
plan_head_after: 5530b1b8d2abde280283fa2d7b843bc510b21e0c

tech-stack:
  added: []
  patterns:
    - "Pre-score only after person and rules: a decision with basis `none` is the only one sent to classify"
    - "Scores cached by (sha256, question); route_manifest only reads the cache, save_decisions writes new scores in its transaction"
    - "Provider failures keep only the redacted first line of the error"

key-files:
  created:
    - tests/test_routing.py
  modified:
    - src/mnv/ingest.py
    - src/mnv/config.py
    - src/mnv/routing.py
    - tests/conftest.py
    - tests/test_collections_config.py

key-decisions:
  - "transcript_text keeps empty segment texts as empty lines, as the plan states (stripped text of every segment object with a string text)"
  - "A classify failure stops scoring that file; scores already asked for it in this run are still cached"
  - "A collection override (MNV_COLLECTIONS__<NAME>__DESCRIPTION) can create a collection the file does not name, as source overrides do"
  - "duplicates.source_priority checks names with SOURCE_NAME, not against configured sources, so `upload` is allowed"

patterns-established:
  - "Override branches for list or mapping keys raise `<path> does not accept a scalar override`; other unknown paths under routing, duplicates, collections or index_dir raise `unknown key <path>`"

# Not ticked: the orchestrator marks requirements when the phase is verified. COL-001 and
# COL-002 condition and score scenarios are done here; the `mnv review` display (39-07),
# duplicate detection (39-06) and `mnv route --dry-run` (39-04) remain.
requirements-completed: []

coverage:
  - id: D1
    description: "A keywords rule matches case-insensitively in the first 5,000 characters only; a word after character 5,000 does not match"
    requirement: COL-001
    verification:
      - kind: integration
        ref: "tests/test_routing.py#test_keywords_rule_routes_on_the_first_5000_characters"
        status: pass
    human_judgment: false
  - id: D2
    description: "A participants rule matches when any speaker matches, ignoring case"
    requirement: COL-001
    verification:
      - kind: integration
        ref: "tests/test_routing.py#test_participants_rule_matches_any_speaker"
        status: pass
    human_judgment: false
  - id: D3
    description: "The routing text is the reader text (decoded lines, DOCX paragraphs, Whisper segment texts); JSON syntax never matches"
    requirement: COL-001
    verification:
      - kind: unit
        ref: "tests/test_routing.py#test_transcript_text_follows_the_reader"
        status: pass
      - kind: integration
        ref: "tests/test_routing.py#test_keywords_never_match_json_syntax"
        status: pass
    human_judgment: false
  - id: D4
    description: "0.92 / 0.10 routes to eng; 0.85 / 0.75 is held with both scores stored"
    requirement: COL-002
    verification:
      - kind: integration
        ref: "tests/test_routing.py#test_confident_score_routes_to_best_collection"
        status: pass
      - kind: integration
        ref: "tests/test_routing.py#test_unsure_score_holds_with_both_scores"
        status: pass
    human_judgment: false
  - id: D5
    description: "Threshold and margin edges, including the 1e-9 tolerance, one described collection and routing.classify_threshold"
    requirement: COL-002
    verification:
      - kind: integration
        ref: "tests/test_routing.py#test_threshold_and_margin_edges"
        status: pass
    human_judgment: false
  - id: D6
    description: "Only described collections are scored with the spec question on 5,000 characters; rule and person decided files and classify off send nothing"
    requirement: COL-002
    verification:
      - kind: integration
        ref: "tests/test_routing.py#test_only_described_collections_are_scored_with_the_spec_question"
        status: pass
      - kind: integration
        ref: "tests/test_routing.py#test_rule_and_person_decided_files_are_never_scored"
        status: pass
      - kind: integration
        ref: "tests/test_routing.py#test_classify_off_holds_without_calls"
        status: pass
    human_judgment: false
  - id: D7
    description: "A classify failure holds the file with `classify failed: <first line>`, no meeting text in reason or output, other files stored, exit 1"
    requirement: COL-002
    verification:
      - kind: integration
        ref: "tests/test_routing.py#test_classify_failure_holds_with_a_safe_reason"
        status: pass
    human_judgment: false
  - id: D8
    description: "Scores cached by file SHA-256 and question; route_manifest writes nothing"
    requirement: COL-002
    verification:
      - kind: integration
        ref: "tests/test_routing.py#test_scores_are_cached_by_file_and_question"
        status: pass
    human_judgment: false
  - id: D9
    description: "duplicates.* keys load with validation; new scalar keys take MNV_* overrides; list and mapping keys refuse them"
    requirement: COL-004
    verification:
      - kind: unit
        ref: "tests/test_collections_config.py#test_duplicate_settings_errors"
        status: pass
      - kind: unit
        ref: "tests/test_collections_config.py#test_scalar_overrides_for_new_keys"
        status: pass
      - kind: unit
        ref: "tests/test_collections_config.py#test_list_and_mapping_keys_refuse_scalar_overrides"
        status: pass
    human_judgment: false

duration: 12min
completed: 2026-12-14
status: complete
---

# Phase 39 Plan 02: Routing conditions, classify pre-score and remaining keys Summary

**Routing now matches `keywords` (first 5,000 characters of the reader text) and `participants` (any speaker). Files no person or rule decides get a cached classify pre-score per described collection. That pre-score has a threshold, a 0.2 margin and failure reasons that never carry meeting text. The `duplicates.*` keys and the `MNV_*` overrides of this phase now load.**

## Performance

- **Duration:** about 12 min
- **Started:** 2026-12-14T11:08:05Z
- **Completed:** 2026-12-14T11:20Z
- **Tasks:** 3
- **Files modified:** 6 (1 created, 5 modified)

## Accomplishments

- `mnv.ingest.transcript_text` picks its reader the same way `parse_transcript_bytes` does. Plain text files give the decoded file text. DOCX gives its paragraph lines. Whisper JSON gives the segment texts joined by `\n` (resolution 2).
- `RULE_CONDITIONS` now holds five keys. `participants` and `keywords` are compiled with `re.IGNORECASE`. Errors name `routing.rules[N].<key>` and never quote the pattern.
- Pre-score (COL-002, D-09): it asks `Does this meeting belong here: <description>?` for each described collection, in name order. A file routes when the best score is at least `routing.classify_threshold - 1e-9` and at least `0.2 - 1e-9` above the next score; otherwise it is held as `classify not confident` with the scores kept. A `ProviderError` holds the file with `classify failed: <redacted first line>` and adds a `<meeting_id>: <reason>` error line, so the build exits 1.
- `classify_scores` is a cache keyed by file SHA-256 and question. `route_manifest` only reads it and collects `RoutingRun.new_scores`. `save_decisions` inserts those scores in the same transaction as the decisions.
- A classify mapping without `type` gives `missing required key models.classify.type` before any file is read.
- `DuplicateSettings` and `Config.duplicates` load. `review_threshold <= threshold` is checked after the overrides are merged. No README configuration row was added, and `tests/test_config_docs.py` passes unchanged.

## Task Commits

1. **Task 1 (tracer): `keywords` and `participants` rules over the reader text**: `2f61643` (feat). The tracer gate re-ran `uv run pytest tests/test_routing.py -q` and it passed before expansion.
2. **Task 2: classify pre-score and score cache**: `c4118de` (test, RED), then `1bfe368` (feat, GREEN).
3. **Task 3: `duplicates.*` and the `MNV_*` overrides**: `aa02c16` (test, RED), then `5530b1b` (feat, GREEN).

## Files Created/Modified

- `src/mnv/ingest.py`: `transcript_text`.
- `src/mnv/config.py`: `RULE_PATTERNS`, the `participants` and `keywords` fields, `_fraction`, `routing.classify_threshold`, `DuplicateSettings`, `DUPLICATE_KEYS`, `_file_duplicates`, `_build_duplicates`, `_collection_override` and the new `_apply_overrides` branches.
- `src/mnv/routing.py`: `TEXT_CHARS`, `CLASSIFY_QUESTION`, `ManifestFile.text`, `RoutingRun.new_scores`, `_PreScore`, `_pre_score`, the new conditions in `_matches`, and score inserts in `save_decisions`.
- `tests/conftest.py`: the `fake_classify` fixture. No existing fixture was changed.
- `tests/test_routing.py`: 13 test functions (19 cases).
- `tests/test_collections_config.py`: new pattern, threshold, duplicates and override cases.

## Decisions Made

- I kept the `transcript_text` Whisper branch literal to the plan. Every segment object with a string `text` contributes its stripped text, even an empty one.
- When classify fails on a file, scoring of that file stops. Scores already received for it in that run stay in `new_scores`, so they are cached.
- `MNV_COLLECTIONS__<NAME>__DESCRIPTION` can create a collection entry, as `_set_override` does for sources. The name check (`COLLECTION_NAME` plus the credential check) runs before the entry is kept (T-39-11).

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 2 - Missing test] Config tests for the new rule pattern keys and `routing.classify_threshold`**
- **Found during:** Tasks 1 and 2
- **Issue:** The plan adds error messages for `participants`, `keywords` and `routing.classify_threshold`, but no listed test covered them, and AGENTS.md needs a test for every change.
- **Fix:** I added invalid-pattern and empty-value cases to `test_rule_errors_name_the_rule_number`. I added `test_participants_and_keywords_compile_ignoring_case`. I added seven invalid `classify_threshold` values, plus a check of the default and an int value.
- **Files modified:** `tests/test_collections_config.py`
- **Commits:** `2f61643`, `1bfe368`

**2. [Rule 2 - Missing test] Missing `models.classify.type`, a float-margin edge and the override credential check**
- **Found during:** Tasks 2 and 3
- **Issue:** Three planned behaviours had no listed test: the missing-type config error, the 1e-9 tolerance and the credential check on collection names from overrides. No listed edge case needed the tolerance: 0.9 - 0.7 is above 0.2 in floats.
- **Fix:** I added `test_classify_without_type_is_one_error_line`. I added the edge case `(0.85, 0.65)` to `test_threshold_and_margin_edges`; 0.85 - 0.65 is 0.19999999999999996, so it routes only with the tolerance. I added `test_override_values_are_checked_after_merging` and `test_override_collection_name_holding_a_credential_is_refused`.
- **Files modified:** `tests/test_routing.py`, `tests/test_collections_config.py`
- **Commits:** `c4118de`, `aa02c16`

**3. [Rule 3 - Blocking] `DuplicateSettings` dataclass in the RED commit**
- **Found during:** Task 3
- **Issue:** The test module imports `DuplicateSettings`. Without it, the RED run would be a collection error, not a test failure.
- **Fix:** The RED commit `aa02c16` adds only the frozen dataclass, not wired into `Config` or the loader. The GREEN commit wires it.
- **Commit:** `aa02c16`

## TDD Gate Compliance

- **Task 2 RED** (`c4118de`): `uv run pytest tests/test_routing.py --junitxml=...` exited 1, with 13 failed and 6 passed. The classifier returned `RED_EVIDENCE_OK` for the target `test_confident_score_routes_to_best_collection`. Semantic assessment: the target ran and failed on the decision assertion. The file was held with `no rule matched` because there was no pre-score yet. The threshold-0.9 case failed on `unknown key routing.classify_threshold`. There were no import or fixture faults. The six tests that passed are guards for behaviour that already existed: rule, person and classify-off routing, plus the Task 1 tests.
- **Task 2 GREEN** (`1bfe368`): all 19 cases pass. Mutation checks each made at least one test fail: storing the whole `str(exc)`, setting the tolerance to 0, skipping the cache, not inserting scores, and scoring decided files.
- **Task 3 RED** (`aa02c16`): `uv run pytest tests/test_collections_config.py --junitxml=...` exited 1, with 32 failed and 48 passed. The classifier returned `RED_EVIDENCE_OK` for the target `test_scalar_overrides_for_new_keys`. Semantic assessment: the target failed with `ConfigError: unknown key duplicates`. The planned `duplicates` section and the override branches did not exist yet.
- **Task 3 GREEN** (`5530b1b`): 155 tests pass across the config test files. Mutation checks each made a test fail: removing the override credential check, the `review_threshold <= threshold` check, or the repeat check in `source_priority`.

## Issues Encountered

- One test bug during GREEN: the cache test changed a description but did not give the fake a score for the new question, so the fake printed nothing. The test now passes the new description to the fake as well.
- The full suite `uv run pytest` gave 1938 passed and 5 deselected in one run, with no flaky failures. `uv run ruff check .` is clean.

## Known Stubs

None.

## Threat Flags

None beyond the plan's threat model. T-39-08: the reason is built only from the redacted first line, and the failure test checks that the command really echoed the marker and that the marker is absent from the reason, stdout and stderr. T-39-09: only files with basis `none` are scored, on `file.text` (5,000 characters), for described collections only. T-39-11: an override collection name goes through `COLLECTION_NAME.fullmatch` and the credential check. T-39-12: the cache key holds the full question. T-39-SC: no package was installed.

## Next Phase Readiness

- Plan 39-04 (`mnv route --dry-run`) can call `route_manifest` without writing; new scores stay in `run.new_scores`.
- Plan 39-06 reads `config.duplicates`.
- Plan 39-07 (`mnv review`) reads the `routing.scores` JSON written for held files.

## Self-Check: PASSED

- Files found: src/mnv/ingest.py, src/mnv/routing.py, src/mnv/config.py, tests/conftest.py, tests/test_routing.py, tests/test_collections_config.py
- Commits found in HEAD history: 2f61643, c4118de, 1bfe368, aa02c16, 5530b1b
