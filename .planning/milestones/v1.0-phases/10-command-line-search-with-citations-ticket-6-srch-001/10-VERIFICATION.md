---
phase: 10-command-line-search-with-citations-ticket-6-srch-001
verified: 2026-12-06T00:57:40Z
status: passed
score: 21/21 must-haves verified
covered_files:
  - ".planning/phases/10-command-line-search-with-citations-ticket-6-srch-001/10-01-PLAN.md"
  - ".planning/phases/10-command-line-search-with-citations-ticket-6-srch-001/10-01-SUMMARY.md"
  - "src/mnv/cli.py"
  - "src/mnv/search.py"
  - "tests/test_cli_search.py"
  - "tests/test_console_script.py"
  - "tests/test_search.py"
covered_digest: "v4:sha256:5d83a2f8aada6f1f8c938754df34eb99b6126cc4db261cd2415447f630f4e135"
behavior_unverified: 0
overrides_applied: 5
overrides:
  - must_have: "MUST NOT make a network call or start a process: src/mnv/search.py and src/mnv/cli.py import only json, math, textwrap, dataclasses, pathlib, argparse, sys and mnv modules"
    reason: "Test-tier prohibition with no wired test. Re-observed clean on 2026-12-06 at 19d727b: search.py/cli.py import only json, math, textwrap, collections (defaultdict), dataclasses, pathlib, argparse, sys and mnv.*; no socket, subprocess, urllib, http or os.system/popen/exec/spawn anywhere in src/mnv. The extra stdlib import collections (review fix ecc9ba9) was named in the observation the human accepted. Accepted on observation, no follow-up ticket (ticket #6 comment 18)."
    accepted_by: "SashaMarchuk"
    accepted_at: "2026-12-06"
  - must_have: "MUST NOT use embeddings, a language model or any learned ranking: ranking is BM25 over the saved postings only, and pyproject.toml dependencies stay []"
    reason: "Test-tier prohibition, only half wired (test_entry_point_declared asserts dependencies == []). BM25-only ranking re-observed in search.py and pinned by hand-computed score tests. Accepted on observation, no follow-up ticket (ticket #6 comment 18)."
    accepted_by: "SashaMarchuk"
    accepted_at: "2026-12-06"
  - must_have: "MUST NOT add a CLI flag or option beyond what SRCH-001 needs: `mnv search` takes exactly one positional query and `mnv index` keeps its one positional folder"
    reason: "Test-tier prohibition with no wired test. Re-observed 2026-12-06: `mnv search --help` prints `usage: mnv search [-h] query`; cli.py has exactly two add_argument calls (folder, query); `mnv search a b` exits 2. Accepted on observation, no follow-up ticket (ticket #6 comment 18)."
    accepted_by: "SashaMarchuk"
    accepted_at: "2026-12-06"
  - must_have: "MUST NOT create, read or leave an index/ folder at the repository root from the test suite: every test that runs main or the console script works inside tmp_path, and `test ! -e index` succeeds after the suite"
    reason: "Test-tier prohibition with no wired test. Re-observed 2026-12-06: no index/ at repo root before or after `uv run pytest` (157 passed). Accepted on observation, no follow-up ticket (ticket #6 comment 18)."
    accepted_by: "SashaMarchuk"
    accepted_at: "2026-12-06"
  - must_have: "MUST NOT edit anything under openspec/: requirement text lives only there and GSD never edits it"
    reason: "Test-tier prohibition with no wired test (process rule). Re-observed 2026-12-06: `git diff --stat 9fadd0f HEAD -- openspec` and the working-tree diff are empty. Accepted on observation, no follow-up ticket (ticket #6 comment 18)."
    accepted_by: "SashaMarchuk"
    accepted_at: "2026-12-06"
re_verification:
  previous_status: human_needed
  previous_score: 21/21
  gaps_closed:
    - "P1-P5 test-tier prohibitions: resolved by human acceptance (ticket #6 comment 18), recorded as overrides"
  gaps_remaining: []
  regressions: []
---

# Phase 10: Command-line search with citations (ticket 6, SRCH-001) Verification Report

**Phase Goal:** SRCH-001 (Command-line search with citations) holds — see openspec/changes/add-search-core/specs/search/spec.md
**Verified:** 2026-12-06T00:57:40Z
**Status:** passed
**Re-verification:** Yes — after human acceptance of five test-tier prohibitions (previous: human_needed, 21/21, verified 2026-12-06T00:51:41Z)

Requirement text was read in `openspec/changes/add-search-core/specs/search/spec.md` and `openspec/changes/add-search-core/proposal.md`. It is not restated here.

## Summary

The phase goal holds. Every ticket acceptance check, the roadmap goal and all 13 plan truths are verified. The previous run stopped at `human_needed` only because five plan prohibitions (P1-P5) are declared `verification: test` and have no enforcing test. A person with write access (SashaMarchuk) accepted the verifier's observation for all five on ticket #6, comment 18: "Accepted, SashaMarchuk: I accept the verifier's observation for all five must-NOT rules (no network call or process start, no embeddings, no extra CLI flag, tests leave no `index/` at the repo root, no edit under `openspec/`). I checked the imports of `src/mnv/search.py` myself. No follow-up ticket for these. Go on."

This re-verification re-checked every observation first. All still hold. The five items are now recorded as `PASSED (override)`.

## Re-verification checks (2026-12-06)

| Check | Command | Result |
|-------|---------|--------|
| Code unchanged since previous verification | `git rev-parse HEAD`; `git diff --stat 19d727b HEAD`; `git status --porcelain` | HEAD = `19d727b`, empty diff, clean tree |
| Fingerprint unchanged | `verification.fingerprint` over the 5 phase files + PLAN/SUMMARY | `v4:sha256:5d83a2f8…135`, identical to the previous report |
| openspec untouched | `git diff --stat 9fadd0f HEAD -- openspec`; `git diff --stat 9fadd0f -- openspec` | both empty |
| Phase diff scope | `git diff --stat 33c1701 HEAD -- . ':!.planning'` | exactly cli.py, search.py, test_cli_search.py, test_console_script.py, test_search.py |
| Tests | `uv run pytest` | `157 passed in 0.37s`, exit 0 |
| Lint | `uv run ruff check .` | `All checks passed!`, exit 0 |
| No repo-root index/ | `test -e index` before and after pytest and the E2E runs | absent each time |
| Artifacts | `gsd-tools verify.artifacts 10-01-PLAN.md` | exit 0, 5/5 passed |
| Key links | `gsd-tools verify.key-links 10-01-PLAN.md` | exit 0, 4/4 verified |

## Goal Achievement

### Ticket acceptance (owner) mapped to evidence

| # | Acceptance check | Status | Evidence |
|---|------------------|--------|----------|
| A1 | `mnv search "<query>"` loads the saved index (default `index/`) | ✓ VERIFIED | `cli.py::_run_search` calls `load_index(DEFAULT_INDEX_DIR)`; `DEFAULT_INDEX_DIR = Path("index")`. Re-run E2E: search after `mnv index data` works; in an empty dir it prints `mnv: error: no index at index/index.json; build it first with: mnv index <folder>`, exit 1, creates nothing |
| A2 | Prints the best matching chunks, best first | ✓ VERIFIED | BM25 with saved k1/b, sort key `(-score, chunk_index)`, cap 5. Ranking tests pass. Re-run E2E `status page` → incident-retro then product-review |
| A3 | Each result: meeting id (file name without extension), speaker, start time `hh:mm:ss`, short snippet | ✓ VERIFIED | Re-run E2E header `1. 2026-11-17-incident-retro, Priya, 00:00:04` + 3-space snippet line; formatting tests pass |
| A4 | No match: clear message, exit 0 | ✓ VERIFIED | Re-run E2E `mnv search "xylophonequux"` and `mnv search ""` → `no matches found`, exit 0; `test_search_no_match_prints_message[3]` passes |
| A5 | No extra flags beyond what the spec needs | ✓ VERIFIED | Re-run `mnv search --help` → `usage: mnv search [-h] query`; two `add_argument` calls in `cli.py`; `mnv search a b` exits 2. Test enforcement absent but accepted by the human (override P3) |
| A6 | No LLM, embeddings or network | ✓ VERIFIED | All `src/mnv/*.py` imports are stdlib (json, math, textwrap, collections, dataclasses, pathlib, argparse, sys, os, re, html, tempfile, typing) and `mnv.*`; `os` is used only for `os.replace` and `os.PathLike`; no socket/subprocess/urllib/http. `pyproject.toml` dependencies `[]` (asserted by `test_entry_point_declared`). Network/process half accepted by the human (overrides P1, P2) |
| A7 | After `mnv index data`, `mnv search "database connections outage"` cites `2026-11-17-incident-retro` first | ✓ VERIFIED | Re-run E2E: index exit 0 (`meetings: 3`, `chunks: 4`), search exit 0, first line `1. 2026-11-17-incident-retro, Priya, 00:00:04`. Tests `test_search_outage_cites_incident_retro_first` and `test_console_script_searches_sample_data` pass |

### Observable Truths (roadmap + plan must_haves)

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| R1 | Roadmap: SRCH-001 holds | ✓ VERIFIED | A1–A7 above; spec scenario reproduced end to end |
| T1 | Scenario: first output line is `1. 2026-11-17-incident-retro, Priya, 00:00:04`, exit 0 | ✓ VERIFIED | Same as A7 |
| T2 | Citation layout `<rank>. <meeting id>, <speaker>, <hh:mm:ss>` + 3-space snippet line; speakers[0]; hours not capped; snippet ≤160 chars, `...` only when cut | ✓ VERIFIED | `format_hit`, `format_time`, `make_snippet`; `test_format_time` includes 360005 → `100:00:05`; tests pass |
| T3 | BM25 Lucene idf, score > 0, sort by score desc then chunk index, cap 5, repeated words once, query via `mnv.index.tokenize` | ✓ VERIFIED | `search.py`; hand-computed score tests pass |
| T4 | No-match prints exactly `no matches found\n`, nothing on stderr, exit 0 | ✓ VERIFIED | Same as A4 |
| T5 | Missing index: exit 1, one `mnv: error:` stderr line naming index/index.json and `mnv index`, empty stdout, no index/ created | ✓ VERIFIED | `test_search_missing_index_is_a_clear_error` passes; re-run E2E reproduced it, `ls -A` empty afterwards |
| T6 | Unreadable or not-JSON index: exit 1, one `mnv: error:` line, no traceback | ✓ VERIFIED | `test_search_invalid_index_file_is_a_clear_error[2]` passes |
| T7 | No regression in `mnv index` | ✓ VERIFIED | `tests/test_cli_index.py` unchanged since `33c1701`; passes in the 157 |
| T8 | Phase gate: pytest green, ruff clean, no repo-root index/, diff scope = 5 files | ✓ VERIFIED (with note) | 157 passed, ruff clean, no `index/`, diff scope 5 files. The plan said 156; the extra test is `test_ties_are_stable_when_query_terms_are_reordered` from review fix `ecc9ba9` |
| T9 | Edge adjacency: bit-identical ties print in chunk order regardless of query word order; snippet boundary at 160 | ✓ VERIFIED | `math.fsum` per chunk; tie and snippet tests pass |
| T10 | Edge empty: empty, whitespace, punctuation, unknown queries give no hits | ✓ VERIFIED | `test_no_query_token_gives_no_hits[4]` passes; re-run E2E empty query → `no matches found`, exit 0 |
| T11 | Edge ordering: `the` prints incident-retro 00:00:04, product-review 00:00:03, weekly-sync 00:00:05, weekly-sync 00:03:01 | ✓ VERIFIED | Re-run E2E `mnv search "the"` printed exactly that order; `test_search_prints_best_first_with_citations` passes |
| T12 | Edge encoding: code-point lengths; `Database, OUTAGE!` equals `database outage` | ✓ VERIFIED | `test_query_uses_the_index_tokenizer` passes |
| T13 | Edge concurrency (backstop): search only reads; atomic `os.replace` means a parallel search sees old or new complete file | ✓ VERIFIED (direct observation, carried forward) | `search.py` only calls `read_text`; `index.py::save_index` writes a temp file then `os.replace`. The 57-search / 60-rebuild sample (0 failures) was run in the previous verification and is carried forward: the code at `19d727b` is byte-identical (same fingerprint). Not re-run today |

**Score:** 21/21 truths verified (0 present, behavior-unverified). The score counts truths only, as before. The six prohibitions are reported separately below: 1 enforced by tests, 5 `PASSED (override)` (`overrides_applied: 5`).

### Prohibitions (must-NOT, fail-closed routing)

| # | Prohibition | Tier | Wired test | Disposition |
|---|-------------|------|------------|-------------|
| P1 | No network call or process start | test | none | PASSED (override) — re-observed clean; accepted by SashaMarchuk on 2026-12-06 (ticket #6 comment 18) |
| P2 | No embeddings / LLM / learned ranking; deps stay `[]` | test | partial: `test_entry_point_declared` (deps `[]`) | PASSED (override) — re-observed clean; accepted by SashaMarchuk on 2026-12-06 |
| P3 | No CLI flag beyond SRCH-001 | test | none | PASSED (override) — re-observed clean; accepted by SashaMarchuk on 2026-12-06 |
| P4 | Tests never create or leave repo-root index/ | test | none | PASSED (override) — re-observed clean; accepted by SashaMarchuk on 2026-12-06 |
| P5 | No edit under openspec/ | test | none | PASSED (override) — re-observed clean (empty diff); accepted by SashaMarchuk on 2026-12-06 |
| P6 | No composed or generated answer; snippet is a slice of the cited chunk text | test | yes: `test_search_outage_cites_incident_retro_first` (exact stdout), `test_snippet_*`, `test_format_hit_*` | ✓ enforced |

The human chose no follow-up ticket for guard tests on P1-P5.

### Advisory (New Scope, Unevidenced)

None.

### Required Artifacts

`gsd-tools verify.artifacts` → exit 0, 5/5 passed (re-run 2026-12-06).

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `src/mnv/search.py` | load index, BM25, citation formatting | ✓ VERIFIED | contains `math.log(1 + `, exports present, imported by cli.py |
| `src/mnv/cli.py` | `search` subcommand | ✓ VERIFIED | `add_parser("search"`, `_run_search` wired; console script `mnv = mnv.cli:main` |
| `tests/test_cli_search.py` | scenario, layout, no-match, error tests | ✓ VERIFIED | pass |
| `tests/test_search.py` | hand-computed BM25 and formatting unit tests | ✓ VERIFIED | pass |
| `tests/test_console_script.py` | scenario through installed script | ✓ VERIFIED | `test_console_script_searches_sample_data` passes |

### Key Link Verification

`gsd-tools verify.key-links` → exit 0, 4/4 verified (re-run 2026-12-06).

| From | To | Via | Status |
|------|----|-----|--------|
| `src/mnv/cli.py` | `src/mnv/search.py` | `from mnv.search import ...`; `SearchError` → `mnv: error:`, exit 1 | ✓ WIRED |
| `src/mnv/search.py` | `src/mnv/index.py` | `DEFAULT_INDEX_DIR, INDEX_FILE, tokenize` | ✓ WIRED |
| `tests/test_console_script.py` | `pyproject.toml` | `[project.scripts] mnv = mnv.cli:main` | ✓ WIRED |
| `tests/test_cli_search.py` | `data/2026-11-17-incident-retro.vtt` | copies `data/` into tmp_path, runs index then search | ✓ WIRED |

### Data-Flow Trace (Level 4)

| Artifact | Data | Source | Real data | Status |
|----------|------|--------|-----------|--------|
| `mnv search` output | meeting id, speaker, start, snippet | `index/index.json` chunks written by `mnv index` from `data/` | Yes: output matches the VTT file's first cue (00:00:04, Priya) and its text | ✓ FLOWING |
| ranking | scores | saved `postings`, `params.k1/b`, `num_chunks`, `total_length` | Yes | ✓ FLOWING |

### Behavioral Spot-Checks (re-run 2026-12-06, scratch dir `/private/tmp/claude-501/s/469722442048/scratchpad/p10-reverify`)

`data/` was copied into the scratch dir. Command form: `uv run --project <repo> mnv ...`, run from the scratch dir.

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Build index | `mnv index data` | `meetings: 3` / `chunks: 4` / `saved: index/index.json`, exit 0 | ✓ PASS |
| Acceptance query | `mnv search "database connections outage"` | `1. 2026-11-17-incident-retro, Priya, 00:00:04` + snippet `   This is the retro for the outage on November 15th. The API was down for 47 minutes. The database ran out of connections. A new batch job opened a connection...`, exit 0 | ✓ PASS |
| No match | `mnv search "xylophonequux"` | `no matches found`, exit 0 | ✓ PASS |
| Empty query | `mnv search ""` | `no matches found`, exit 0 | ✓ PASS |
| Ordering | `mnv search "status page"` | 1. incident-retro Priya 00:00:04, 2. product-review Lena 00:00:03, exit 0 | ✓ PASS |
| Ordering | `mnv search "the"` | incident-retro 00:00:04, product-review 00:00:03, weekly-sync 00:00:05, weekly-sync 00:03:01, exit 0 | ✓ PASS |
| No extra flags | `mnv search --help` | `usage: mnv search [-h] query`, exit 0 | ✓ PASS |
| Extra argument rejected | `mnv search a b` | `mnv: error: unrecognized arguments: b`, exit 2 | ✓ PASS |
| Missing index | `mnv search outage` in an empty subdir | `mnv: error: no index at index/index.json; build it first with: mnv index <folder>`, exit 1, nothing created | ✓ PASS |
| Concurrent rebuild | 57 searches during 60 rebuilds | 0 failures (previous run; carried forward on byte-identical code) | ✓ PASS (carried forward) |

The repository has no `index/` folder after these runs, and `git status --porcelain` stayed empty.

### Lint and tests

| Command | Result |
|---------|--------|
| `uv run ruff check .` | `All checks passed!`, exit 0 |
| `uv run pytest` | `157 passed in 0.37s`, exit 0 |

### Probe Execution

No `scripts/*/tests/probe-*.sh` exist and the plan declares no probe scripts. Step 7c: not applicable.

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|-------------|-------------|--------|----------|
| SRCH-001 | 10-01-PLAN.md | Command-line search with citations — openspec/changes/add-search-core/specs/search/spec.md | ✓ SATISFIED | A1–A7, T1–T13; spec scenario reproduced end to end |

No orphaned requirements: REQUIREMENTS.md maps only SRCH-001 to this phase.

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| (phase files) | — | No TBD / FIXME / XXX / TODO / HACK / placeholder; no skip or xfail added | — | none |
| `src/mnv/search.py` | 9 | imports `collections` (defaultdict), not in prohibition P1's literal allow-list | ℹ️ Info | stdlib, no network or process; named in the observation the human accepted (override P1) |
| `src/mnv/search.py` | `search` | Cited speaker is `speakers[0]` (chunk start); the acceptance snippet also holds Omar's line under a header citing Priya | ℹ️ Info | Matches the plan decision and the spec's chunk-level citation |
| `src/mnv/search.py` | `load_index` / `search` | Review IN-01: a parseable but foreign index can raise a traceback | ℹ️ Info | SUMMARY "Deferred to a follow-up ticket" item 3 |
| `src/mnv/search.py` | `format_hit` | Review IN-02: control characters in transcripts are printed as is | ℹ️ Info | SUMMARY deferred item 5 |

### Human Verification Required

None. The five items from the previous report (P1-P5) were resolved by the human acceptance on ticket #6, comment 18, and are recorded as overrides in the frontmatter.

### Gaps Summary

No gaps. The phase goal is achieved: `mnv search` loads the saved index, prints up to five BM25-ranked chunks best first with `meeting id, speaker, hh:mm:ss` and a snippet, prints `no matches found` with exit 0 when nothing matches, adds no flags, and uses no network, LLM or embeddings. The acceptance check cites `2026-11-17-incident-retro` first, in tests and in a real CLI run. The code is unchanged since the previous verification (`19d727b`, same fingerprint), and every P1-P5 observation still holds.

---

_Verified: 2026-12-06T00:57:40Z_
_Verifier: Claude (gsd-verifier)_
