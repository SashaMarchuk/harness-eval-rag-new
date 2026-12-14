---
phase: 38-store-format-2-windows-and-segments
plan: 05
subsystem: config
tags: [config, layers, lay-004, lay-006, sto-001, source-line, d-01, d-02, d-15, d-16]

requires:
  - phase: 38-store-format-2-windows-and-segments
    provides: "38-01 mnv.windows.LayerSettings, build_meeting_layers(settings=...) and store.ingest; 38-03 Utterance.source_line from every reader"
provides:
  - "layers section in the configuration loader: LAYER_FIELDS, MNV_LAYERS__<KEY> overrides, Config.layers (D-01) with D-15 validation"
  - "README configuration rows for layers.window_max_tokens, layers.overlap_max_tokens and layers.segment_max_windows, checked by tests/test_config_docs.py"
  - "mnv ingest builds windows and segments with config.layers (store.ingest keyword layers)"
  - "utterances.source_line holds the reader's starting line; NULL for Whisper JSON (D-02)"
affects: [38-06, 38-07, 38-08, phase-39, phase-40, add-answers-and-evals]

actuals:
  tokens: 3276
  tasks: 2
  commits: 4
plan_head_before: 0b1597e856f3bda62549d64b8861d8ab8635ceb4
plan_head_after: c383ad5af74eef99e99e2ce760bc4ea9a299b5d3

tech-stack:
  added: []
  patterns:
    - "A settings section with fixed keys: file shape check (_file_layers), scalar overrides in _apply_overrides, then one value check after the merge (_build_layers)"
    - "Field defaults read from the dataclass that owns them (LayerSettings), so the README test and the loader share one source"

key-files:
  created: []
  modified:
    - src/mnv/config.py
    - src/mnv/store.py
    - src/mnv/cli.py
    - src/mnv/layers.py
    - README.md
    - tests/test_config.py
    - tests/test_config_docs.py
    - tests/test_cli_ingest.py
    - .planning/WINDOWS.md

key-decisions:
  - "38-05 (D-15): each layers key has its own rule in LAYER_FIELDS (whole number, bool refused, window >= 50, overlap >= 0, segments >= 6); the cross-field rule overlap < window runs after all three and names layers.overlap_max_tokens"
  - "38-05: a bare MNV_LAYERS or a three-part MNV_LAYERS__<KEY>__<X> is 'unknown key <path>', as the plan states and as MNV_MODELS does"
  - "38-05: store.ingest takes layers=DEFAULT_SETTINGS (the module constant from mnv.layers), because ruff B008 refuses a call in an argument default"
  - "38-05: the Whisper NULL source_line test ingests a .txt copy of whisper.json; mnv ingest takes only .txt and .vtt until plan 38-07, and the reader is chosen by content"

patterns-established:
  - "Invalid configuration tests assert the full error text, so 'unknown key' and 'has an invalid value' cannot stand in for each other"

requirements-completed: [LAY-004, LAY-006, LAY-001, STO-001]

coverage:
  - id: D1
    description: "layers.window_max_tokens, layers.overlap_max_tokens and layers.segment_max_windows load with defaults 200, 60 and 15, then the file, then MNV_LAYERS__<KEY> overrides (D-01)"
    requirement: LAY-004
    verification:
      - kind: unit
        ref: "tests/test_config.py#test_layers_settings_defaults_file_and_override"
        status: pass
    human_judgment: false
  - id: D2
    description: "Invalid values and unknown keys under layers are one configuration error that names the key (D-15); a credential used as a key name is redacted (T-38-12)"
    requirement: LAY-006
    verification:
      - kind: unit
        ref: "tests/test_config.py#test_layers_invalid_values"
        status: pass
      - kind: unit
        ref: "tests/test_config.py#test_layers_unknown_key_redacts_credential"
        status: pass
      - kind: integration
        ref: "tests/test_cli_ingest.py#test_ingest_refuses_unknown_layers_key"
        status: pass
    human_judgment: false
  - id: D3
    description: "README configuration table lists the three layers rows and matches the loader"
    requirement: LAY-004
    verification:
      - kind: unit
        ref: "tests/test_config_docs.py#test_readme_configuration_table_matches_loader"
        status: pass
    human_judgment: false
  - id: D4
    description: "mnv ingest uses the configured settings: MNV_LAYERS__WINDOW_MAX_TOKENS=100 gives the weekly sync more than one window, each of at most 100 tokens"
    requirement: LAY-004
    verification:
      - kind: integration
        ref: "tests/test_cli_ingest.py#test_ingest_uses_layers_settings"
        status: pass
    human_judgment: false
  - id: D5
    description: "A changed layers value alone keeps unchanged files unchanged and every row identical (D-16)"
    requirement: STO-001
    verification:
      - kind: integration
        ref: "tests/test_cli_ingest.py#test_layers_settings_change_alone_keeps_unchanged"
        status: pass
    human_judgment: false
  - id: D6
    description: "utterances.source_line holds the reader's starting line (product review lines 2 to 10) and NULL for Whisper JSON (D-02)"
    requirement: LAY-001
    verification:
      - kind: integration
        ref: "tests/test_cli_ingest.py#test_ingest_stores_source_lines"
        status: pass
    human_judgment: false

duration: 10min
completed: 2026-12-14
status: complete
---

# Phase 38 Plan 05: Layers settings and stored source lines Summary

**`mnv ingest` now reads `layers.window_max_tokens`, `layers.overlap_max_tokens` and `layers.segment_max_windows` from the file or `MNV_LAYERS__<KEY>`. It refuses invalid values with the key named, and it stores each utterance's source line from the reader.**

## Performance

- **Duration:** about 10 min
- **Started:** 2026-12-14T06:48:16Z
- **Completed:** 2026-12-14T06:58:09Z
- **Tasks:** 2
- **Files modified:** 8 code and test files, plus `.planning/WINDOWS.md`

## Accomplishments

- The configuration loader has a `layers` section. Defaults come only from `LayerSettings` (200, 60, 15). The file sets values, and `MNV_LAYERS__<KEY>` overrides them (D-01).
- D-15 checks run after the merge. Each value must be a whole number, and a boolean is refused. The bounds are `window_max_tokens >= 50`, `overlap_max_tokens >= 0` and `segment_max_windows >= 6`. The cross-field rule `overlap < window` runs last and names `layers.overlap_max_tokens`.
- The README configuration table has three `layers.*` rows. `test_readme_configuration_table_matches_loader` checks them against `LAYER_FIELDS`.
- `mnv ingest` passes `config.layers` to `store.ingest`, then to `build_meeting_layers`. The settings are not stored, so only the file digest marks a change (D-16).
- `UtteranceItem.source_line` comes from `Utterance.source_line`. The stored column now holds lines 2 to 10 for the product review, and NULL for Whisper JSON (D-02). This closes entry 6 of `.planning/WINDOWS.md` ("source_line is always NULL").

Smoke run on the sample data with `MNV_LAYERS__WINDOW_MAX_TOKENS=100`: weekly sync 3 windows, product review 2, incident retro 2, each in 1 segment. With `MNV_LAYERS__WINDOW_MAX_TOKENS=60`, ingest stops with `mnv: error: layers.overlap_max_tokens has an invalid value` and exit 1.

## Task Commits

1. **Task 1: `layers.*` configuration keys with validation and README rows** - `13481e5` (test, RED), `88d38a2` (feat, GREEN)
2. **Task 2: `mnv ingest` uses the settings and stores source lines** - `b8b3754` (test, RED), `c383ad5` (feat, GREEN)

**Plan metadata:** the docs commit after this SUMMARY.

## TDD Gate Compliance

- **Task 1:**
  - RED is `13481e5`. The run was `uv run pytest tests/test_config.py -q --junitxml=...`: 15 failed and 25 passed.
  - The classifier gave `RED_EVIDENCE_OK` (`target_test_failed`) for the target `test_layers_settings_defaults_file_and_override`.
  - Semantic assessment: the target ran and failed on its first assertion with `AttributeError: 'Config' object has no attribute 'layers'`. That is the missing D-01 attribute, not an import or collection fault. Every value case of `test_layers_invalid_values` failed because the loader said `unknown key layers...` instead of `layers.<key> has an invalid value`.
  - Three unknown-key cases passed at RED: `MNV_LAYERS__X`, bare `MNV_LAYERS`, and `MNV_LAYERS__WINDOW_MAX_TOKENS__X`. The old loader already refused every `layers` path with `unknown key <path>`, so they pin behaviour that must stay.
  - RED excluded `tests/test_config_docs.py`. Its `LAYER_FIELDS` import would be a collection error before GREEN, so that change went into the GREEN commit.
  - GREEN is `88d38a2`: 42 passed in `tests/test_config.py`. GREEN also added `test_layers_unknown_key_redacts_credential` for T-38-12.
- **Task 2:**
  - RED is `b8b3754`. The run was `uv run pytest tests/test_cli_ingest.py -q -k "layers or source_lines" --junitxml=...`: 2 failed and 2 passed.
  - The classifier gave `RED_EVIDENCE_OK` for both targets, `test_ingest_uses_layers_settings` and `test_ingest_stores_source_lines`.
  - Semantic assessment for the first target: `assert 1 > 1` failed because ingest ignored the configured budget.
  - Semantic assessment for the second target: the stored lines were all `None` where the test expects `[2, ..., 10]`.
  - `test_ingest_refuses_unknown_layers_key` and `test_layers_settings_change_alone_keeps_unchanged` (D-16) passed at RED. They pin behaviour that Task 1 and the digest check already give.
  - GREEN is `c383ad5`. GREEN also corrected one expectation in the Whisper part of the RED test (see Deviation 1).

## Files Created/Modified

- `src/mnv/config.py`: `LAYER_FIELDS`, `_file_layers`, `_build_layers`, the `layers` branch in `_apply_overrides`, `Config.layers`, and `layers` in the top-level key list.
- `src/mnv/store.py`: `ingest(..., layers=DEFAULT_SETTINGS)`, passed through `_write_store` and `_insert_transcript` to `build_meeting_layers`.
- `src/mnv/cli.py`: `_run_ingest` passes `layers=config.layers`.
- `src/mnv/layers.py`: `source_line=u.source_line`. The "Plan 38-05 fills the line" comment is removed.
- `README.md`: three `layers.*` rows in the `## Configuration` table.
- `tests/test_config.py`: `test_layers_settings_defaults_file_and_override`, `test_layers_invalid_values` (17 cases) and `test_layers_unknown_key_redacts_credential` (2 cases).
- `tests/test_config_docs.py`: the README table test expects the `LAYER_FIELDS` rows.
- `tests/test_cli_ingest.py`: `test_ingest_uses_layers_settings`, `test_ingest_refuses_unknown_layers_key`, `test_layers_settings_change_alone_keeps_unchanged` and `test_ingest_stores_source_lines`.
- `.planning/WINDOWS.md`: entry 6 is marked fixed.

## Decisions Made

- **Per-key rules in `LAYER_FIELDS`:** each `Field.accepts` checks the whole-number type and its own lower bound. `_build_layers` checks all three keys, then the cross-field rule. So `window_max_tokens: 49` names the window, not the overlap.
- **`DEFAULT_SETTINGS` as the `store.ingest` default:** ruff B008 refuses `LayerSettings()` in an argument default. `mnv.layers.DEFAULT_SETTINGS` is the same frozen value.
- **Bare and three-part overrides:** both give `unknown key <path>`, as the plan states. `MNV_MODELS` does the same.
- **Whisper case through a `.txt` copy:** see Deviation 1.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] The Whisper JSON case goes through a `.txt` copy**
- **Found during:** Task 2 (RED)
- **Issue:** `mnv ingest` accepts only `.txt` and `.vtt` names until plan 38-07. A `.json` copy of `whisper.json` would be refused before any reader runs.
- **Fix:** the test copies `tests/fixtures/formats/whisper.json` to `vendor-review.txt`. `parse_transcript_bytes` picks the reader by content, so the Whisper reader reads it. The test asserts the merged Whisper text of the first utterance, so a paragraphs reading would fail it. My first RED expectation was the unmerged first segment, which was wrong: the Whisper reader merges the two `SPEAKER_00` segments. GREEN corrected that one string and dropped the separate `assert rows` line. The check still holds, because `rows[0][0]` fails on an empty result.
- **Files modified:** `tests/test_cli_ingest.py`
- **Verification:** `test_ingest_stores_source_lines` passes, with 3 utterances and every `source_line` NULL.
- **Committed in:** `b8b3754` (test) and `c383ad5` (correction)

**2. [Rule 2 - Missing test for a mitigation] T-38-12 redaction test**
- **Found during:** Task 1 (GREEN)
- **Issue:** the threat register marks T-38-12 `mitigate`, but no planned test proved the redaction for `layers` key names.
- **Fix:** `test_layers_unknown_key_redacts_credential` covers both a file key and an `MNV_LAYERS__` name that hold a credential value. Each gives `unknown key <redacted>`.
- **Files modified:** `tests/test_config.py`
- **Committed in:** `88d38a2`

**3. [Scope] One extra CLI test name**
- The `MNV_LAYERS__X=1 mnv ingest data` behaviour is in its own test, `test_ingest_refuses_unknown_layers_key`, not inside `test_ingest_uses_layers_settings`.

---

**Total deviations:** 3 (1 blocking test-path fix, 1 missing mitigation test, 1 test split).
**Impact on plan:** no product scope change. `mnv ingest` suffixes are unchanged; plan 38-07 owns them.

## Issues Encountered

None.

## Verification

- `uv run pytest tests/test_config.py tests/test_config_docs.py -q -k layers`: 18 passed.
- `uv run pytest tests/test_config.py tests/test_config_docs.py tests/test_cli_config.py tests/test_sources_config.py -q`: 206 passed.
- `uv run pytest tests/test_cli_ingest.py -q -k "layers_settings or source_lines"`: passed.
- `uv run pytest tests/test_cli_ingest.py tests/test_store.py tests/test_layers.py -q`: 112 passed.
- `uv run pytest -q`: **1796 passed, 4 deselected** (before this plan: 1772 passed).
- `uv run ruff check .`: **All checks passed!**
- `grep -c 'layers.window_max_tokens' README.md` prints 1. `grep -c 'layers=config.layers' src/mnv/cli.py` prints 1.

## Known Stubs

None. Ledger entry 6 (source_line always NULL) is fixed. Entry 8 (openai prefix check) stays open for plan 38-07.

## User Setup Required

None. No external service configuration is required.

## Next Phase Readiness

- Plans 38-06 to 38-08 can rely on `Config.layers` and the `store.ingest(..., layers=...)` keyword.
- The later EVAL change can rebuild a store with `layers.window_max_tokens: 100`.
- LAY-006 and STO-001 wait for their last declaring sibling plans before they are ticked.

## Self-Check: PASSED

- All 8 modified files exist.
- Commits `13481e5`, `88d38a2`, `b8b3754` and `c383ad5` are ancestors of HEAD.
