---
phase: 08-bm25-index-and-mnv-index-command-ticket-5-idx-001
verified: 2026-12-05T23:16:07Z
status: passed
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
overrides_applied: 1
overrides:
  - must_have: "READERS maps .txt to read_txt and .vtt to the ING-002 reader found in ingest.py by the Task 1 gate"
    reason: "Review fix WR-03 (commit 773c457, 'Indexing bypasses the shared transcript reader') replaced the READERS map in index.py with the shared read_transcript dispatcher in ingest.py, which maps .txt to read_txt and .vtt to read_vtt (ingest.py lines 126-133). index.py imports read_transcript (line 15) and calls it (line 149). SashaMarchuk's ticket comment 12 says 'Use read_transcript for the folder walk. No change to IDX-001.' The verifier applied this override on that basis; the person did not sign this override text directly."
    accepted_by: "SashaMarchuk"
    accepted_at: "2026-12-05"
re_verification:
  previous_status: human_needed
  previous_score: 16/16
  gaps_closed: []
  gaps_remaining: []
  regressions: []
  human_items_resolved:
    - "pyproject.toml change approved by SashaMarchuk, 2026-12-05"
    - "9 flagged prohibitions accepted as holding by SashaMarchuk, 2026-12-05"
human_verification:
  - test: "Review the pyproject.toml diff (3 added lines: [project.scripts] mnv = \"mnv.cli:main\") before merge"
    expected: "Only the [project.scripts] table is added; dependencies stay []; uv.lock is unchanged"
    why_human: "pyproject.toml is on autonomy.always_human_paths in .harness/config.sashko.json; 08-03-SUMMARY marks it human_judgment: true."
    status: resolved
    resolution: "Approved. Ticket comment 17: 'pyproject.toml: approved. The only change is [project.scripts] mnv = \"mnv.cli:main\" (+3 lines). No dependency added, uv.lock untouched. This protected-path change is accepted by me.' Verifier re-check: git diff --numstat ce8940a -- pyproject.toml gives 3/0; git diff --quiet ce8940a -- uv.lock openspec exits 0."
    accepted_by: "SashaMarchuk"
    accepted_at: "2026-12-05"
  - test: "Confirm the flagged prohibitions (unverified-prohibition, human review recommended): 4 judgment-tier items and 5 test-tier items with no wired enforcing test"
    expected: "Each prohibition holds"
    why_human: "Judgment-tier prohibitions need a human decision in an unattended run. Test-tier prohibitions without a wired enforcing test fail closed as unverified."
    status: resolved
    resolution: "Accepted. Ticket comment 17: 'The 9 flagged prohibitions in 08-VERIFICATION.md: all accepted as holding, as listed in its Prohibitions table. On the reader-provenance item: I asked for the lane to be rebased onto main after #3 merged; that is the intended path, not a stand-in.' The test-tier items still have no wired enforcing test; they pass on this human acceptance, not on test enforcement."
    accepted_by: "SashaMarchuk"
    accepted_at: "2026-12-05"
---

# Phase 8: BM25 index and mnv index command (ticket #5, IDX-001) Verification Report

**Phase Goal:** IDX-001 (Build and save a BM25 index) holds. Requirement source: `openspec/changes/add-search-core/specs/index/spec.md`.
**Verified:** 2026-12-05T23:16:07Z
**Status:** passed
**Re-verification:** Yes, after human review of the two open items from the 2026-12-05T23:07:13Z verification

The phase passes. The code is unchanged since the prior verification. Tests, lint and the real CLI checks pass again. Both human items are resolved by SashaMarchuk (ticket comment 17, 2026-12-05). The one stale key link (`READERS`) is closed by an override, based on SashaMarchuk's ticket comment 12 ("Use read_transcript for the folder walk").

## Re-verification Basis

- **Code unchanged.** `git diff --stat 70572db HEAD` shows only `08-VERIFICATION.md` (commit `922c886`, the prior report). `git diff --stat 70572db HEAD -- src tests pyproject.toml uv.lock openspec data` is empty.
- **Fingerprint unchanged.** `verification.fingerprint` over the same file set returns `v4:sha256:5f3f5f0e...0763`, identical to the prior report.
- **Shared reader unchanged.** `git log c4c2077..HEAD -- src/mnv/ingest.py` lists 0 commits. `c4c2077` is the merge of PR #13 (ticket #3, the ING-002 reader).
- **Approval provenance.** The orchestrator relayed both comments in the task message. The verifier also found them in the local ticket copy `.harness/runs/20261205-204632-bb49e2/orch/5/ticket.txt`: comment 12 (rebase onto main, "Use read_transcript for the folder walk") and comment 17 (the review). The harness posts under the same account, so the account name alone proves little. The real evidence: comment 17 has no `harness:v1` marker (comment 16, the worker's question, has one), and comment 18 is the orchestrator's status change "blocked -> in-progress" with the reason "a person with write access (SashaMarchuk) answered the questions". The verifier cannot check write access itself.

## Goal Achievement

### Ticket Acceptance Criteria

| AC | Criterion | Status | Fresh evidence (this run) |
|----|-----------|--------|---------------------------|
| AC1 | `mnv index data` completes and creates a saved index on local disk | MET | `cd w2 && mnv index data` (copy of `data/`): output `meetings: 3`, `chunks: 4`, `saved: index/index.json`, exit 0. `index/index.json` exists. Same result from `w1` with the repo `data` path. |
| AC2 | The index covers all transcripts under `data` | MET | `find data -type f`: `2026-11-03-weekly-sync.txt`, `2026-11-10-product-review.txt`, `2026-11-17-incident-retro.vtt`; no subfolders. Saved `meetings`: the same 3 files (2, 1 and 1 chunks). The `.vtt` chunk has `start_seconds` 4 and speakers `[Priya, Omar, Anna]`, so it went through `read_vtt`. |
| AC3 | Two runs on unchanged input give byte-identical output | MET | `w1` build 1 and build 2: both SHA-256 `600512cdb452078c89c06b1fbdc1eb59b51d2be7d81c32cad8ed29b91c722dfd`. `w2` (copied `data/`, `PYTHONHASHSEED=7`): same hash; `cmp` with `w1` succeeds. |
| AC4 | Rebuilding over an existing index equals a fresh build | MET | `w3`: built a 1-meeting corpus first (SHA-256 `ff867d649bb474091f5dd4ac48d82e6839b962208826c591810cbe14f36b2095`), then built `data` over it: SHA-256 `600512cd...722dfd`. `cmp w1/index/index.json w3/index/index.json` succeeds. `index/` holds only `index.json`. |

### Observable Truths

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | IDX-001: `mnv index <folder>` reads every `.txt` and `.vtt` transcript in the folder, chunks it, builds BM25 over the chunks, and saves it to `index/` by default | VERIFIED | Code unchanged (digest identical). `index.py` imports `read_transcript` (line 15) and calls it per file (line 149); `cli.py` passes `DEFAULT_INDEX_DIR`. Real runs this session wrote `index/index.json` with keys `chunks, meetings, num_chunks, num_meetings, params, postings, total_length, version`. |
| 2 | IDX-001: building twice from the same files gives the same ranking | VERIFIED | Inferred from byte identity (AC3): the saved BM25 statistics are byte-identical, so any scorer ranks the same. No scorer exists until SRCH-001 (search requirement, ticket #6). |
| 3 | IDX-001 scenario: `mnv index data` saves an index and reports meetings and chunks | VERIFIED | Real run printed `meetings: 3`, `chunks: 4`, `saved: index/index.json`, exit 0. `test_index_sample_data` and `test_console_script_indexes_sample_data` are in the 110 passing tests. |
| 4 | AC1 | VERIFIED | See AC table. |
| 5 | AC2 (top level, per D-02) | VERIFIED | See AC table. D-02 (top-level only) is the binding decision; the sample data has no subfolders, so top-level and recursive agree here. |
| 6 | AC3 | VERIFIED | See AC table. `test_two_builds_are_byte_identical` and `test_builds_are_hashseed_independent` pass. |
| 7 | AC4 | VERIFIED | See AC table. `test_rebuild_over_existing_equals_fresh` passes. |
| 8 | Brief check: a fixture index exists with every transcript represented | VERIFIED | `test_every_transcript_represented`, `test_only_top_level_lowercase_suffixes` pass (in the 110). |
| 9 | Brief check: two builds compared by hash | VERIFIED | AC3 hashes above; tests as in truth 6. |
| 10 | Brief check: shuffled input listing gives unchanged output | VERIFIED | `test_listing_order_does_not_change_output`, `test_files_are_ordered_by_name` pass. |
| 11 | Brief check: BM25 stats match hand-computed values | VERIFIED | `test_statistics_match_hand_computation` passes; code and test unchanged since the prior hand re-derivation. |
| 12 | D-08: k1=1.5, b=0.75, lowercase tokenizer splitting on non-alphanumerics | VERIFIED | Real index this session: params `{"b":0.75,"k1":1.5,"tokenizer":"lower-unicode-alnum-v1"}`. Tokenizer tests pass. |
| 13 | D-01: the `.vtt` meeting goes through the ING-002 reader, with no stand-in | VERIFIED | Real `.vtt` chunk: start 4, first speaker Priya. `read_transcript` dispatches `.vtt` to `read_vtt`. Reader provenance (rebase onto main) confirmed as intended by SashaMarchuk (comments 12 and 17). |
| 14 | 08-03: expected failures are clear errors before any write | VERIFIED | The named error tests in `tests/test_cli_index.py` pass (in the 110). Not re-run as separate CLI commands this session. |
| 15 | 08-03: a failed build or failed swap never changes an existing `index.json` | VERIFIED | `test_failed_build_keeps_existing_index`, `test_save_is_atomic`, `test_index_path_blocked_by_a_file_is_a_clear_error`, `test_overlapping_saves_use_separate_staging_files` pass (in the 110). |
| 16 | `uv run pytest` and `uv run ruff check .` exit 0; no `index/` at the repo root afterwards | VERIFIED | `uv run pytest -q`: 110 passed in 0.36s. `uv run ruff check .`: All checks passed! Also run with `--locked --offline` (110 passed, ruff clean). `test ! -e index` succeeds; `git status --short` clean. |

**Score:** 16/16 truths verified (0 present, behavior-unverified)

### Advisory (New Scope, Unevidenced)

None.

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `src/mnv/index.py` | IDX-001 library | VERIFIED | Unchanged since prior verification (digest identical) |
| `src/mnv/cli.py` | `main(argv)` with `index` subcommand | VERIFIED | Unchanged; console script `mnv` runs |
| `tests/test_cli_index.py` | end-to-end, determinism and error tests | VERIFIED | Unchanged; passes |
| `tests/test_index.py` | statistics, tokenizer, selection, save tests | VERIFIED | Unchanged; passes |
| `tests/test_console_script.py` | console entry point tests | VERIFIED | Unchanged; passes |
| `pyproject.toml` | `mnv = "mnv.cli:main"` | VERIFIED | +3/-0 vs run base `ce8940a`; human review resolved (approved by SashaMarchuk, 2026-12-05) |

### Key Link Verification

`verify.key-links` re-run this session: 08-01 3/4, 08-02 3/3, 08-03 3/3. The only miss is the `READERS` pattern.

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| `cli.py` | `index.py` | `index_folder(args.folder, DEFAULT_INDEX_DIR)` | WIRED | tool: pattern found |
| `index.py` | `ingest.py` | plan text: `READERS` map | PASSED (override) | Tool: `Pattern "READERS" not found`. Override: review fix WR-03 (`773c457`) replaced `READERS` with the shared `read_transcript` dispatcher, which maps `.txt` to `read_txt` and `.vtt` to `read_vtt`. SashaMarchuk's comment 12 says "Use read_transcript for the folder walk." Real `.vtt` chunk proves the path. Accepted on that basis, 2026-12-05. |
| `index.py` | `chunking.py` | `chunk_utterances(transcript.utterances, path.stem)` | WIRED | tool: pattern found |
| `tests/test_cli_index.py` | `cli.py` | `from mnv.cli import main` | WIRED | tool: pattern found |
| `tests/test_index.py` | `index.py` | `from mnv.index import ...` | WIRED | tool: pattern found |
| `tests/test_cli_index.py` | `index.py` | `Path.iterdir` patch | WIRED | tool: pattern found |
| `tests/test_cli_index.py` | `cli.py` | `PYTHONHASHSEED` subprocesses | WIRED | tool: pattern found |
| `pyproject.toml` | `cli.py` | `mnv.cli:main` | WIRED | tool: pattern found; `uv run mnv` runs |
| `cli.py` | `index.py` | `except IndexBuildError` | WIRED | tool: pattern found |
| `tests/test_console_script.py` | `pyproject.toml` | `tomllib` | WIRED | tool: pattern found |

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
|----------|---------------|--------|--------------------|--------|
| `cli.py` output | `index['num_meetings']`, `index['num_chunks']` | dict returned by `index_folder` after reading real files | Yes (3 / 4 on sample data, this session) | FLOWING |
| `index/index.json` | `serialize(index)` | `build_index` over real chunks | Yes (4 chunks, lengths 116, 58, 103, 96) | FLOWING |

### Behavioral Spot-Checks

All CLI runs used scratch folders under `/private/tmp/claude-501/s/566335870181/scratchpad/t5reverify/`, with `uv run --project <repo> --locked --offline mnv`. The command always writes `index/` in the working directory (no `--out` flag), so each run used its own scratch working directory.

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Build 1 | `cd w1 && mnv index <repo>/data` | `meetings: 3` / `chunks: 4` / `saved: index/index.json`, exit 0, sha256 `600512cd...722dfd` | PASS |
| Build 2, same folder | same command again | exit 0, sha256 `600512cd...722dfd`; `index/` holds only `index.json` | PASS |
| Build from copied data, other hash seed | `cd w2 && PYTHONHASHSEED=7 mnv index data` | exit 0, sha256 `600512cd...722dfd`; `cmp` with `w1` succeeds | PASS |
| Rebuild over a different index | `cd w3 && mnv index other` (sha256 `ff867d64...2095`), then `mnv index <repo>/data` | sha256 `600512cd...722dfd`; `cmp` with `w1` succeeds | PASS |
| `.vtt` included | parse saved `index.json` | meeting `2026-11-17-incident-retro.vtt`, chunk start 4, speakers Priya, Omar, Anna | PASS |
| Repo stays clean | `git status --short; test ! -e index` | clean, no `index/` | PASS |
| `--help`, clear-error CLI run, foreign file in `index/` | not re-run this session | covered by the 110 passing tests; code unchanged | SKIP (covered) |

### Probe Execution

Step 7c: not applicable. No `scripts/*/tests/probe-*.sh` exist and no plan declares a probe.

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|-------------|-------------|--------|----------|
| IDX-001 | 08-01, 08-02, 08-03 | Build and save a BM25 index (`openspec/changes/add-search-core/specs/index/spec.md`) | SATISFIED | Truths 1-16, AC1-AC4 |

No orphaned requirements: ROADMAP lists only IDX-001 for this phase, and every plan declares it.

### Decision Coverage

All trackable CONTEXT.md decisions are honored by shipped artifacts. (`check.decision-coverage-verify`, re-run this session: honored 9 of 9, not_honored [], exit 0.)

### Test Quality Audit

| Test File | Linked Req | Active | Skipped | Circular | Assertion Level | Verdict |
|-----------|-----------|--------|---------|----------|-----------------|---------|
| `tests/test_index.py` | IDX-001 | 11 | 0 | No (expected values hand-computed) | Value | OK |
| `tests/test_cli_index.py` | IDX-001 | 16 | 0 | No (determinism tests compare builds with each other, which is the property) | Value / Behavioral | OK |
| `tests/test_console_script.py` | IDX-001, D-09 | 3 | 0 | No | Value | OK |

Counts re-taken this session (`grep -c '^def test_'`); 0 `skip`/`xfail` markers. Test history: `git log -p` over the three files shows 0 removed lines. Circularity and assertion verdicts are carried from the prior report; the test files are unchanged (digest identical).

### Prohibitions (accepted by SashaMarchuk, 2026-12-05)

The verifier verdicts below are carried from the prior report; the code they describe is unchanged. SashaMarchuk accepted all 9 flagged items as holding (ticket comment 17). Test-tier items are still not enforced by a wired test; they pass on this human acceptance.

| Plan | Prohibition | Tier | Enforcing test | Verifier verdict | Human decision |
|------|-------------|------|----------------|------------------|----------------|
| 08-01 | No stand-in for the ING-002 reader | judgment | none | Holds: `index.py` imports `read_transcript` from `ingest.py`; no cue parsing in `index.py`, `cli.py` or tests | Accepted |
| 08-01 | Do not bring the reader in by merge/rebase/cherry-pick/copy | judgment | none | Reader came in through merge `c4c2077` (PR #13) on main, then the lane was rebased onto main before execution. Phase 8 commits do not touch `ingest.py` (0 commits since `c4c2077`). | Accepted: "I asked for the lane to be rebased onto main after #3 merged; that is the intended path, not a stand-in." |
| 08-02 | Do not change expected test values to match output | judgment | none | Holds: no test line removed after creation; fixture values match a hand computation | Accepted |
| 08-03 | No output-folder option or recursive search | judgment | none | Holds: argparse has only `folder`; `collect_transcripts` uses `iterdir` (top level) | Accepted |
| 08-01 | Do not leave `.vtt` out; no conditional tests | test | `.vtt` part: `test_index_sample_data`, `test_every_transcript_represented` | No-skip part unwired; grep finds 0 `skip`/`xfail` in phase tests (re-checked) | Accepted |
| 08-01/02/03 | Tests never write into the repo's `index/` | test | none wired | Holds: `test ! -e index` after the full run (re-checked) | Accepted |
| 08-01/02 | No edits under `openspec/`, no dependency, `uv.lock` untouched | test | `dependencies == []` part: `test_entry_point_declared` | `git diff --quiet ce8940a -- uv.lock openspec` exits 0 (re-checked) | Accepted |
| 08-03 | `pyproject.toml` only gains `[project.scripts]` | test | partial: `test_entry_point_declared` | `git diff ce8940a -- pyproject.toml` shows +3/-0 (re-checked) | Accepted |
| 08-03 | No catch-all exception handling | test | none wired | Holds: `cli.py` catches only `IndexBuildError`; `index.py` catches only `OSError`, `ValueError`, `TypeError` (re-checked) | Accepted |
| 08-03 | No transcript text in error messages | test | `test_unreadable_file_is_a_clear_error`, `test_reader_value_error_is_a_clear_error` | Enforced (not flagged) | n/a |

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| (none) | - | 0 TBD/FIXME/XXX/TODO/HACK in `src/mnv/index.py`, `src/mnv/cli.py` or the three phase test files (re-checked) | - | - |
| `src/mnv/index.py` | `save_index` | writes `index.json` only; does not clear other files in `index/` | Info | A foreign file in `index/` survives a rebuild. `index.json` is still identical (AC4 holds). |

Code review record (`08-REVIEW-DISPOSITION.md`): 4 findings, 0 open (WR-01..03 fixed; IN-01 recursion skipped per D-02).

### Human Verification Required

None open. Both items from the prior report are resolved:

1. **`pyproject.toml` change.** Approved by SashaMarchuk, 2026-12-05 (ticket comment 17). Verifier re-check: +3/-0, `dependencies = []`, `uv.lock` unchanged.
2. **9 flagged prohibitions.** Accepted as holding by SashaMarchuk, 2026-12-05 (ticket comment 17), including the reader-provenance item.

No `<human-check>` blocks exist in the phase PLANs.

### Gaps Summary

No gaps. IDX-001 is achieved. `mnv index data` reads all top-level `.txt` and `.vtt` transcripts in `data/`, builds BM25 statistics with k1 1.5 and b 0.75, saves `index/index.json`, and reports 3 meetings and 4 chunks. Output is byte-identical across repeated builds, a different hash seed, a copied input folder and a rebuild over an existing index. All human items are resolved and the one stale key link is closed by an override.

Notes for the reader:
- D-02 (top-level only) differs from the brief's "recursive"; it follows the spec wording and changes nothing for the sample data.
- "Same ranking" is inferred from byte identity; no scorer exists until SRCH-001.
- There is no `--out` flag; the output folder is always `index/` in the working directory.
- Upper-case suffixes (`C.TXT`) are left out; `read_transcript` is also case-sensitive on the suffix.

---

_Verified: 2026-12-05T23:16:07Z_
_Verifier: Claude (gsd-verifier)_
