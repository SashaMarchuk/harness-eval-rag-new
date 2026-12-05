---
phase: 08-bm25-index-and-mnv-index-command-ticket-5-idx-001
verified: 2026-12-05T23:07:13Z
status: human_needed
score: 16/16 must-haves verified
covered_files:
  - ".planning/phases/08-bm25-index-and-mnv-index-command-ticket-5-idx-001/08-01-PLAN.md"
  - ".planning/phases/08-bm25-index-and-mnv-index-command-ticket-5-idx-001/08-01-SUMMARY.md"
  - ".planning/phases/08-bm25-index-and-mnv-index-command-ticket-5-idx-001/08-02-PLAN.md"
  - ".planning/phases/08-bm25-index-and-mnv-index-command-ticket-5-idx-001/08-02-SUMMARY.md"
  - ".planning/phases/08-bm25-index-and-mnv-index-command-ticket-5-idx-001/08-03-PLAN.md"
  - ".planning/phases/08-bm25-index-and-mnv-index-command-ticket-5-idx-001/08-03-SUMMARY.md"
  - "pyproject.toml"
  - "src/mnv/cli.py"
  - "src/mnv/index.py"
  - "tests/test_cli_index.py"
  - "tests/test_console_script.py"
  - "tests/test_index.py"
covered_digest: "v4:sha256:5f3f5f0e7b9eee293ffd3c629e6ace32126239b2b2cb7b9ef5b266160ed70763"
behavior_unverified: 0
overrides_applied: 0
human_verification:
  - test: "Review the pyproject.toml diff (3 added lines: [project.scripts] mnv = \"mnv.cli:main\") before merge"
    expected: "Only the [project.scripts] table is added; dependencies stay []; uv.lock is unchanged"
    why_human: "pyproject.toml is on autonomy.always_human_paths in .harness/config.sashko.json, and 08-03-SUMMARY marks this item human_judgment: true. Verifier evidence: git diff ce8940a -- pyproject.toml shows +3/-0; git diff --quiet ce8940a -- uv.lock openspec exits 0."
  - test: "Confirm the flagged prohibitions (unverified-prohibition, human review recommended): 4 judgment-tier items and 5 test-tier items with no wired enforcing test"
    expected: "Each prohibition holds. The verifier's non-authoritative verdict is 'holds' for 8 and 'likely holds, actor not recorded' for the reader-provenance item (a rebase onto main brought the ING-002 reader in before execution); evidence is in the Prohibitions table of this report"
    why_human: "Judgment-tier prohibitions need a human decision in an unattended run. Test-tier prohibitions without a test that enforces them fail closed as unverified; the verifier's own grep and git checks are not wired enforcement."
---

# Phase 8: BM25 index and mnv index command (ticket #5, IDX-001) Verification Report

**Phase Goal:** IDX-001 (Build and save a BM25 index) holds. Requirement source: `openspec/changes/add-search-core/specs/index/spec.md`.
**Verified:** 2026-12-05T23:07:13Z
**Status:** human_needed
**Re-verification:** No, initial verification

All code-level must-haves and all four ticket acceptance criteria are verified with tests and with real CLI runs. The status is `human_needed` only because of two review items: the human-gated `pyproject.toml` change and the flagged prohibitions. No gaps were found.

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | IDX-001: `mnv index <folder>` reads every `.txt` and `.vtt` transcript in the folder, chunks it, builds BM25 over the chunks, and saves it to `index/` by default | VERIFIED | `src/mnv/index.py` `index_folder` lists top-level files (`collect_transcripts`), reads each with `read_transcript` (dispatches `.txt` to `read_txt`, `.vtt` to `read_vtt`), chunks with `chunk_utterances`, builds postings, chunk lengths, total length and params (`build_index`), and saves `index.json` atomically. `src/mnv/cli.py` passes `DEFAULT_INDEX_DIR = Path("index")`. Real run wrote `index/index.json`. |
| 2 | IDX-001: building twice from the same files gives the same ranking | VERIFIED | Inferred from byte identity: the saved BM25 statistics are byte-identical across builds (truth 6), so any scorer gives the same ranking. No scorer exists in this phase; SRCH-001 (search requirement, ticket #6) will exercise ranking. |
| 3 | IDX-001 scenario: `mnv index data` saves an index and reports the number of meetings and chunks | VERIFIED | Real run printed `meetings: 3`, `chunks: 4`, `saved: index/index.json`, exit 0. Tests `test_index_sample_data` and `test_console_script_indexes_sample_data` (installed `mnv` script) assert the exact output. |
| 4 | AC1: `mnv index data` completes and creates a saved index on local disk | VERIFIED | Real run from a copy of `data/` in a scratch folder: exit 0, `index/index.json` created, SHA-256 `600512cd...722dfd`. |
| 5 | AC2: the index covers all transcripts under `data` (top level, per D-02) | VERIFIED | Saved meetings: `2026-11-03-weekly-sync.txt` (2 chunks), `2026-11-10-product-review.txt` (1), `2026-11-17-incident-retro.vtt` (1). `find data -type f` shows exactly these 3 files and no subfolders, so top-level and recursive give the same result here. D-02 (top-level only, from the spec wording "in the folder") is the binding decision; the brief said recursive. |
| 6 | AC3: two runs on unchanged input give byte-identical index output | VERIFIED | Real runs: two consecutive builds in one folder, one build from a copied `data/`, one build with `PYTHONHASHSEED=7` all gave SHA-256 `600512cdb452078c89c06b1fbdc1eb59b51d2be7d81c32cad8ed29b91c722dfd`. Tests `test_two_builds_are_byte_identical` (incl. absolute path) and `test_builds_are_hashseed_independent` (seeds 1 and 2, separate processes) pass. |
| 7 | AC4: rebuilding over an existing index gives the same result as a fresh build | VERIFIED | Real run: built a different 1-meeting corpus first (SHA-256 `2cba5431...7a3c`), then built `data` over it: SHA-256 `600512cd...722dfd`, equal to the fresh build. Test `test_rebuild_over_existing_equals_fresh` passes and asserts `index/` then holds only `index.json`. Note: a foreign file placed in `index/` (`stale.txt`) is left in place; `index.json` is still identical. |
| 8 | Brief check: a fixture index exists with every transcript represented | VERIFIED | `test_every_transcript_represented`: `a.txt`, title-only `b.txt` (0 chunks, still listed) and `c.vtt` all appear as meetings; `index.json` exists. `test_only_top_level_lowercase_suffixes` covers D-02 exclusions. |
| 9 | Brief check: two builds compared by hash | VERIFIED | See truth 6 (SHA-256 in tests and in the verifier's real runs). |
| 10 | Brief check: shuffled input listing gives unchanged output | VERIFIED | `test_listing_order_does_not_change_output` patches `Path.iterdir` to return reversed and rotated order, asserts the patch was really called, and the bytes equal the baseline. `collect_transcripts` sorts by `p.name`. `test_files_are_ordered_by_name` pins the order. |
| 11 | Brief check: BM25 stats (doc freqs, doc lengths, avg length) match hand-computed values | VERIFIED | `test_statistics_match_hand_computation`. Verifier hand-check of the fixture: "Database database outage" = database, database, outage (3); "The outage, the fix!" = the, outage, the, fix (4); "Fix-it: DB_pool 80%" = fix, it, db, pool, 80 (5); total 12; average 12/3 = 4.0; df fix 2, outage 2, all others 1. All match the test's expected values. Average length is derived from `total_length / num_chunks`, not stored as its own field. The sample-data index also passed an independent recompute of lengths and postings (373 tokens, 4 chunks, 216 terms). |
| 12 | D-08: k1=1.5, b=0.75, tokenizer lowercases and splits on non-alphanumerics | VERIFIED | Saved params `{"b":0.75,"k1":1.5,"tokenizer":"lower-unicode-alnum-v1"}` in the real index. `TOKEN_RE = [^\W_]+` on `text.lower()`. Tests `test_params_record_bm25_settings` and `test_tokenizer_lowercases_and_splits_on_non_alphanumerics` pass. |
| 13 | D-01: the `.vtt` meeting goes through the ING-002 reader, with no stand-in | VERIFIED | Real index chunk for `2026-11-17-incident-retro`: start_seconds 4, speakers `[Priya, Omar, Anna]`, matching the first cue of the `.vtt` (`00:00:04.000`, `<v Priya>`). `read_transcript`/`read_vtt` came in through merge `c4c2077` (PR #13, lane t3); no commit after it touches `src/mnv/ingest.py`. |
| 14 | 08-03: expected failures are clear errors before any write (missing folder, file as folder, empty folder, no utterances, duplicate meeting id, invalid UTF-8, unreadable folder, reader ValueError, usage error) | VERIFIED | Named tests in `tests/test_cli_index.py` lines 173-292 pass. Seven of them assert exit code 1, the `mnv: error:` prefix and that no `index/` is created. `test_unreadable_directory_is_a_clear_error` and `test_reader_value_error_is_a_clear_error` assert exit 1, the message text and no `index/`. `test_missing_subcommand_is_a_usage_error` asserts exit code 2 and `usage: mnv`. |
| 15 | 08-03: a failed build or failed swap never changes an existing `index.json` | VERIFIED | `test_failed_build_keeps_existing_index`, `test_save_is_atomic` (patched `os.replace` failure keeps old bytes, no temp file), `test_index_path_blocked_by_a_file_is_a_clear_error`, `test_overlapping_saves_use_separate_staging_files` pass. |
| 16 | `uv run pytest` and `uv run ruff check .` exit 0; no `index/` at the repo root afterwards | VERIFIED | `uv run --locked --offline pytest --basetemp=.pytest_cache/t5-verify`: 110 passed in 0.22s. `uv run --locked --offline ruff check .`: All checks passed! `test ! -e index` succeeds; `git status --short` clean. |

**Score:** 16/16 truths verified (0 present, behavior-unverified)

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `src/mnv/index.py` | IDX-001 library | VERIFIED | 161 lines; `verify.artifacts` passed (plans 01, 03); imported by `cli.py` and tests |
| `src/mnv/cli.py` | `main(argv)` with `index` subcommand | VERIFIED | Wired from `pyproject.toml` `[project.scripts]` and tests |
| `tests/test_cli_index.py` | end-to-end, determinism and error tests | VERIFIED | 16 tests, all pass |
| `tests/test_index.py` | statistics, tokenizer, selection, save tests | VERIFIED | 11 tests, all pass |
| `tests/test_console_script.py` | console entry point tests | VERIFIED | 3 tests, all pass |
| `pyproject.toml` | `mnv = "mnv.cli:main"` | VERIFIED | +3/-0 lines vs run base `ce8940a`; human review pending (human-gated path) |

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| `cli.py` | `index.py` | `index_folder(args.folder, DEFAULT_INDEX_DIR)` | WIRED | tool: pattern found |
| `index.py` | `ingest.py` | plan text: `READERS` map | PARTIAL (tool: pattern not found) | Tool JSON: `verified: false`, `Pattern "READERS" not found`. Manual evidence: the review fix `773c457` (WR-03, "Indexing bypasses the shared transcript reader") replaced the `READERS` map with the shared `read_transcript` dispatcher in `ingest.py`; `index.py` has `from mnv.ingest import read_transcript`, and the real `.vtt` chunk (start 4, Priya) proves the path. The intent of the link holds; only the plan's literal pattern is stale. Not counted as a gap; see the override suggestion below. |
| `index.py` | `chunking.py` | `chunk_utterances(transcript.utterances, path.stem)` | WIRED | tool: pattern found |
| `tests/test_cli_index.py` | `cli.py` | `from mnv.cli import main` | WIRED | tool: pattern found |
| `tests/test_index.py` | `index.py` | `from mnv.index import ...` | WIRED | tool: pattern found |
| `tests/test_cli_index.py` | `index.py` | `Path.iterdir` patch | WIRED | tool: pattern found |
| `tests/test_cli_index.py` | `cli.py` | `PYTHONHASHSEED` subprocesses | WIRED | tool: pattern found |
| `pyproject.toml` | `cli.py` | `mnv.cli:main` | WIRED | tool: pattern found; `.venv/bin/mnv` runs |
| `cli.py` | `index.py` | `except IndexBuildError` | WIRED | tool: pattern found |
| `tests/test_console_script.py` | `pyproject.toml` | `tomllib` | WIRED | tool: pattern found |

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
|----------|---------------|--------|--------------------|--------|
| `cli.py` output | `index['num_meetings']`, `index['num_chunks']` | dict returned by `index_folder` after reading real files | Yes (3 / 4 on sample data) | FLOWING |
| `index/index.json` | `serialize(index)` | `build_index` over real chunks | Yes (373 tokens, 216 terms) | FLOWING |

### Behavioral Spot-Checks

All CLI runs used scratch folders under `/private/tmp/claude-501/s/305954073999/scratchpad/t5verify/`. The command has no `--out` flag (output folder option is a deferred idea in 08-CONTEXT.md); it always writes `index/` in the working directory, so the runs used scratch working directories.

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| CLI flags | `uv run --locked --offline mnv index --help` | `usage: mnv index [-h] folder` | PASS |
| Build 1 | `cd w1 && uv run --project <repo> --locked --offline mnv index <repo>/data` | `meetings: 3` / `chunks: 4` / `saved: index/index.json`, exit 0, sha256 `600512cd...722dfd` | PASS |
| Build 2, same folder | same command again | exit 0, sha256 `600512cd...722dfd`; `index/` holds only `index.json` | PASS |
| Build from copied data | `cd w2 && mnv index data` | exit 0, sha256 `600512cd...722dfd` | PASS |
| Rebuild over a different index | `cd w3 && mnv index other` (sha256 `2cba5431...7a3c`), then `PYTHONHASHSEED=7 mnv index <repo>/data` | sha256 `600512cd...722dfd`, equal to fresh build | PASS |
| `.vtt` included | parse saved `index.json` | meeting `2026-11-17-incident-retro.vtt`, chunk start 4, first speaker Priya | PASS |
| Clear error, no write | `mnv index other` with a title-less, timestamp-less `.txt` | `mnv: error: no utterances found in the transcripts in other`, no `index.json` written | PASS |
| Repo stays clean | `git status --short; test ! -e index` | clean, no `index/` | PASS |

### Probe Execution

Step 7c: not applicable. No `scripts/*/tests/probe-*.sh` exist and no plan declares a probe.

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|-------------|-------------|--------|----------|
| IDX-001 | 08-01, 08-02, 08-03 | Build and save a BM25 index (`openspec/changes/add-search-core/specs/index/spec.md`) | SATISFIED | Truths 1-3 and 4-16 |

No orphaned requirements found: `.planning/REQUIREMENTS.md` has no phase-mapping table (a `Phase 8` grep returns nothing); ROADMAP lists only IDX-001 for this phase, and every plan declares IDX-001.

### Decision Coverage

All trackable CONTEXT.md decisions are honored by shipped artifacts. (`check.decision-coverage-verify`: honored 9 of 9, not_honored [].)

### Test Quality Audit

| Test File | Linked Req | Active | Skipped | Circular | Assertion Level | Verdict |
|-----------|-----------|--------|---------|----------|-----------------|---------|
| `tests/test_index.py` | IDX-001 | 11 | 0 | No (expected values hand-computed; verifier re-derived them) | Value | OK |
| `tests/test_cli_index.py` | IDX-001 | 16 | 0 | No (determinism tests compare builds with each other, which is the property) | Value / Behavioral | OK |
| `tests/test_console_script.py` | IDX-001, D-09 | 3 | 0 | No | Value | OK |

**Disabled tests on requirements:** 0. **Circular patterns detected:** 0. **Insufficient assertions:** 0.
Test history: no commit after a test's creation removed a test line (`0068075`, `aef05e1`, `1489a8b`, `773c457` only add lines).

### Prohibitions (non-authoritative verifier verdicts, flagged for human review)

| Plan | Prohibition | Tier | Enforcing test | Verifier verdict |
|------|-------------|------|----------------|------------------|
| 08-01 | No stand-in for the ING-002 reader | judgment | none | Holds: `index.py` imports `read_transcript` from `ingest.py`; no cue parsing in `index.py`, `cli.py` or tests |
| 08-01 | Do not bring the reader in by merge/rebase/cherry-pick/copy | judgment | none | Likely holds, actor not recorded. The reader commits (`897271e`, `96bf738`, `ec0035f`) came in through merge `c4c2077` (PR #13, lane t3) on main. The lane was rebased onto main before execution: commit `68f41a7` is titled "keep phase 07 records in STATE.md after rebase on main", and the planning commits sit above `c4c2077`. 08-01-SUMMARY line 105 says the executor started its worktree at `68f41a7`, so the executor did not run the rebase. No record names who ran it (harness or orchestrator expected). Phase 8 commits do not touch `ingest.py`. |
| 08-02 | Do not change expected test values to match output | judgment | none | Holds: no test line removed after creation; fixture values match a hand computation |
| 08-03 | No output-folder option or recursive search | judgment | none | Holds: argparse has only `folder`; `collect_transcripts` uses `iterdir` (top level) |
| 08-01 | Do not leave `.vtt` out; no conditional tests | test | `.vtt` part: `test_index_sample_data`, `test_every_transcript_represented` | No-skip part unwired: verifier grep finds no `skip`/`xfail` markers in phase tests |
| 08-01/02/03 | Tests never write into the repo's `index/` | test | none wired | Holds: all tests chdir into `tmp_path`; `test ! -e index` after the full run |
| 08-01/02 | No edits under `openspec/`, no dependency, `uv.lock` untouched | test | `dependencies == []` part: `test_entry_point_declared` | Rest unwired: `git diff --quiet ce8940a -- uv.lock openspec` exits 0 |
| 08-03 | `pyproject.toml` only gains `[project.scripts]` | test | partial: `test_entry_point_declared` | `git diff ce8940a -- pyproject.toml` shows +3/-0 |
| 08-03 | No catch-all exception handling | test | none wired | Holds: `cli.py` catches only `IndexBuildError`; `index.py` catches only `OSError`, `ValueError`, `TypeError` |
| 08-03 | No transcript text in error messages | test | `test_unreadable_file_is_a_clear_error`, `test_reader_value_error_is_a_clear_error` | Enforced (not flagged) |

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| (none) | - | No TBD/FIXME/XXX/TODO/HACK/placeholder in `src/mnv/index.py`, `src/mnv/cli.py` or the three phase test files | - | - |
| `src/mnv/index.py` | `save_index` | `save_index` writes `index.json` only; it does not clear other files in `index/` | Info | A foreign file in `index/` survives a rebuild. `index.json` is still identical (AC4 holds). |

Code review record (`08-REVIEW-DISPOSITION.md`): 4 findings, 0 open (WR-01..03 fixed; IN-01 recursion skipped per D-02).

### Human Verification Required

#### 1. Review the human-gated `pyproject.toml` change

**Test:** Look at `git diff ce8940a -- pyproject.toml` before merge.
**Expected:** Only the 3-line `[project.scripts]` table with `mnv = "mnv.cli:main"` is added; `dependencies = []`; `uv.lock` unchanged.
**Why human:** `pyproject.toml` is on `autonomy.always_human_paths` in `.harness/config.sashko.json`; 08-03-SUMMARY marks it `human_judgment: true`.

#### 2. Confirm the flagged prohibitions

**Test:** Read the Prohibitions table above.
**Expected:** Each of the 9 flagged prohibitions holds (verifier's non-authoritative verdict: 8 hold; the reader-provenance item likely holds, but the record does not say who ran the rebase onto main).
**Why human:** Judgment-tier items need a human decision in an unattended run; test-tier items without a wired enforcing test fail closed as unverified.

### Gaps Summary

No gaps. The phase goal (IDX-001) is achieved: the command reads all top-level `.txt` and `.vtt` transcripts in `data/` (including the `.vtt`), builds BM25 statistics over the chunks with k1 1.5 and b 0.75, saves `index/index.json`, reports 3 meetings and 4 chunks, and produces byte-identical output across repeated builds, different hash seeds, reordered listings and rebuilds over an existing index.

Notes for the reader:
- D-02 (top-level only) differs from the brief's "recursive"; it follows the spec wording and changes nothing for the sample data, which has no subfolders.
- "Same ranking" is inferred from byte identity; no scorer exists until SRCH-001.
- There is no `--out` flag; the output folder is always `index/` in the working directory.
- Upper-case suffixes (`C.TXT`) are left out. This is a plan choice (08-02 truth, `test_only_top_level_lowercase_suffixes`), not part of D-02, which only fixes top-level reading. `read_transcript` is also case-sensitive on the suffix.

### Override suggestion (key link)

The `index.py` to `ingest.py` link looks intentionally changed by review fix WR-03. To accept it, a person can add to this frontmatter:

```yaml
overrides:
  - must_have: "READERS maps .txt to read_txt and .vtt to the ING-002 reader found in ingest.py"
    reason: "Review fix WR-03 (773c457) replaced READERS with the shared read_transcript dispatcher in ingest.py, which maps .txt to read_txt and .vtt to read_vtt"
    accepted_by: "{name}"
    accepted_at: "{ISO timestamp}"
```

Complete with 9 flagged prohibitions and 1 human-gated file review.

---

_Verified: 2026-12-05T23:07:13Z_
_Verifier: Claude (gsd-verifier)_
