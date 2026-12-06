---
phase: 10-command-line-search-with-citations-ticket-6-srch-001
verified: 2026-12-06T00:51:41Z
status: human_needed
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
overrides_applied: 0
human_verification:
  - test: "Prohibition P1 (no network call, no process start): decide whether the verifier's observation is enough or a test must enforce it. Observed: src/mnv/search.py imports json, math, textwrap, collections, dataclasses, pathlib, mnv.index; src/mnv/cli.py imports argparse, sys, pathlib, mnv.*."
    expected: "Accept the observation, or open a follow-up ticket for an import-guard test. Note: search.py also imports collections (defaultdict, added by review fix ecc9ba9), which the prohibition's literal allow-list does not name; the intent (no network/process) still holds."
    why_human: "unverified-prohibition — human review recommended. Declared verification: test, but the plan authored it with no check descriptor and no test enforces it (fail-closed rule)."
  - test: "Prohibition P2 (no embeddings, no language model, no learned ranking): review the partial enforcement."
    expected: "tests/test_console_script.py::test_entry_point_declared asserts pyproject dependencies == [] (enforced half). The BM25-only half is observed in search.py and pinned indirectly by hand-computed score tests in tests/test_search.py. Accept, or add an explicit guard."
    why_human: "unverified-prohibition — human review recommended. Only half of the prohibition has wired test enforcement."
  - test: "Prohibition P3 (no CLI flag beyond SRCH-001): review the observation."
    expected: "Observed: `mnv search --help` prints `usage: mnv search [-h] query`; cli.py has exactly two add_argument calls (folder, query); `mnv search a b` exits 2 with `unrecognized arguments: b`. Accept, or add a parser-shape test."
    why_human: "unverified-prohibition — human review recommended. SUMMARY itself names `grep` as the check; no test enforces it."
  - test: "Prohibition P4 (test suite never creates or leaves index/ at the repo root): review the observation."
    expected: "Observed: `test ! -e index` succeeds after `uv run pytest` (157 passed); every search/index test chdirs into tmp_path. No test asserts the repo root stays clean. Accept, or add a session-end guard."
    why_human: "unverified-prohibition — human review recommended. Declared verification: test, no wired test."
  - test: "Prohibition P5 (no edit under openspec/): review the observation."
    expected: "Observed: `git diff --stat 9fadd0f HEAD -- openspec` is empty; the phase diff from 33c1701 outside .planning/ is exactly the 5 planned files. Accept (this is a process rule, normally checked in review)."
    why_human: "unverified-prohibition — human review recommended. Declared verification: test, no wired test."
---

# Phase 10: Command-line search with citations (ticket 6, SRCH-001) Verification Report

**Phase Goal:** SRCH-001 (Command-line search with citations) holds — see openspec/changes/add-search-core/specs/search/spec.md
**Verified:** 2026-12-06T00:51:41Z
**Status:** human_needed
**Re-verification:** No — initial verification

Requirement text was read in `openspec/changes/add-search-core/specs/search/spec.md` and `openspec/changes/add-search-core/proposal.md`. It is not restated here.

## Summary

Every ticket acceptance check, the roadmap goal and all 13 plan truths are verified with code, tests and a real CLI run. The status is `human_needed`, not `passed`, for one reason only. Five of the six plan prohibitions are declared `verification: test` but have no test that enforces them. The fail-closed rule says such items are flagged for a person, never green. The verifier observed no violation of any of them.

## Goal Achievement

### Ticket acceptance (owner) mapped to evidence

| # | Acceptance check | Status | Evidence |
|---|------------------|--------|----------|
| A1 | `mnv search "<query>"` loads the saved index (default `index/`) | ✓ VERIFIED | `cli.py::_run_search` calls `load_index(DEFAULT_INDEX_DIR)`; `DEFAULT_INDEX_DIR = Path("index")` in `index.py`. E2E: search after `mnv index` in a scratch dir works; in an empty dir it prints `mnv: error: no index at index/index.json; build it first with: mnv index <folder>`, exit 1, and creates nothing |
| A2 | Prints the best matching chunks, best first | ✓ VERIFIED | BM25 with saved k1/b, sort key `(-score, chunk_index)`, cap 5 (`search.py`). Tests `test_sample_ranking_matches_hand_computation[4]`, `test_ties_break_by_chunk_index`, `test_ties_are_stable_when_query_terms_are_reordered`, `test_results_are_capped_at_max_results` pass. E2E `status page` gives incident-retro then product-review |
| A3 | Each result: meeting id (file name without extension), speaker, start time `hh:mm:ss`, short snippet | ✓ VERIFIED | E2E header `1. 2026-11-17-incident-retro, Priya, 00:00:04`; data file `data/2026-11-17-incident-retro.vtt` has first cue `00:00:04.000` by `<v Priya>`. Snippet line is the chunk start, whitespace collapsed, at most 160 chars, `...` when cut. Tests `test_format_time[6]`, `test_snippet_*`, `test_format_hit_prints_citation_then_snippet`, `test_hit_cites_first_speaker_and_chunk_start` pass |
| A4 | No match: clear message, exit 0 | ✓ VERIFIED | E2E `mnv search "xylophonequux"` and `mnv search ""` print `no matches found`, exit 0. Test `test_search_no_match_prints_message[unknown_word, empty, punctuation]` asserts stdout `no matches found\n`, stderr empty |
| A5 | No extra flags beyond what the spec needs | ✓ VERIFIED (observed) | `mnv search --help` → `usage: mnv search [-h] query`; only two `add_argument` calls in `cli.py` (`folder`, `query`); `mnv search a b` exits 2. No test enforces this (see prohibition P3) |
| A6 | No LLM, embeddings or network | ✓ VERIFIED (observed) | Imports in `search.py`/`cli.py` are stdlib (json, math, textwrap, collections, dataclasses, pathlib, argparse, sys) and `mnv.*`; `pyproject.toml` dependencies `[]` (asserted by `test_entry_point_declared`). Ranking is BM25 over saved postings. Network/process half not test-enforced (see P1, P2) |
| A7 | After `mnv index data`, `mnv search "database connections outage"` cites `2026-11-17-incident-retro` first | ✓ VERIFIED | E2E (real console script, scratch dir): index exit 0 (`meetings: 3`, `chunks: 4`), search exit 0, first line `1. 2026-11-17-incident-retro, Priya, 00:00:04`. Tests `tests/test_cli_search.py::test_search_outage_cites_incident_retro_first` (exact stdout) and `tests/test_console_script.py::test_console_script_searches_sample_data` (installed script) pass |

### Observable Truths (roadmap + plan must_haves)

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| R1 | Roadmap: SRCH-001 holds | ✓ VERIFIED | A1–A7 above; spec scenario reproduced end to end |
| T1 | Scenario: first output line is `1. 2026-11-17-incident-retro, Priya, 00:00:04`, exit 0 | ✓ VERIFIED | Same as A7 |
| T2 | Citation layout `<rank>. <meeting id>, <speaker>, <hh:mm:ss>` + 3-space snippet line; speakers[0]; hours not capped; snippet ≤160 chars, `...` only when cut | ✓ VERIFIED | `format_hit`, `format_time`, `make_snippet` (`textwrap.shorten(width=160, placeholder="...")`); `test_format_time` includes 360005 → `100:00:05`; tests pass |
| T3 | BM25 Lucene idf `ln(1 + (N-df+0.5)/(df+0.5))`, score > 0, sort by score desc then chunk index, cap 5, repeated words once, query via `mnv.index.tokenize` | ✓ VERIFIED | `search.py` lines with `math.log(1 + ...)`, `dict.fromkeys(tokenize(query))`, `key=lambda item: (-item[1], item[0])`, `[:MAX_RESULTS]`. Hand-computed score tests pass |
| T4 | No-match prints exactly `no matches found\n`, nothing on stderr, exit 0 | ✓ VERIFIED | Same as A4 |
| T5 | Missing index: exit 1, one `mnv: error:` stderr line naming index/index.json and `mnv index`, empty stdout, no index/ created | ✓ VERIFIED | `test_search_missing_index_is_a_clear_error` passes; E2E reproduced the message and exit 1, `ls` empty afterwards |
| T6 | Unreadable or not-JSON index: exit 1, one `mnv: error:` line, no traceback | ✓ VERIFIED | `load_index` maps `OSError` and `ValueError` to `SearchError`; `test_search_invalid_index_file_is_a_clear_error[invalid_json, index_path_is_a_folder]` passes |
| T7 | No regression in `mnv index` | ✓ VERIFIED | `git diff 33c1701 HEAD -- tests/test_cli_index.py` is empty (0 lines); 16 tests collected and passing; `tests/test_console_script.py` diff has additions only |
| T8 | Phase gate: pytest green, ruff clean, no repo-root index/, diff scope = 5 files | ✓ VERIFIED (with note) | `uv run ruff check .` → `All checks passed!` (exit 0). `uv run pytest` → **157 passed** (exit 0). The plan said 156; the extra test is `test_ties_are_stable_when_query_terms_are_reordered`, added by review fix `ecc9ba9`. `test ! -e index` succeeds. `git diff --stat 33c1701 HEAD` outside `.planning/` = exactly cli.py, search.py, test_cli_search.py, test_console_script.py, test_search.py |
| T9 | Edge adjacency: bit-identical ties print in chunk order regardless of query word order; snippet boundary at 160 | ✓ VERIFIED | `math.fsum` per chunk (review fix WR-01); `test_ties_break_by_chunk_index`, `test_ties_are_stable_when_query_terms_are_reordered`, snippet tests pass |
| T10 | Edge empty: empty, whitespace, punctuation, unknown queries give no hits | ✓ VERIFIED | `test_no_query_token_gives_no_hits[4]` passes; E2E empty query → `no matches found`, exit 0 |
| T11 | Edge ordering: `the` prints incident-retro 00:00:04, product-review 00:00:03, weekly-sync 00:00:05, weekly-sync 00:03:01 | ✓ VERIFIED | E2E `mnv search "the"` printed exactly that order; `test_search_prints_best_first_with_citations` passes |
| T12 | Edge encoding: code-point lengths; `Database, OUTAGE!` equals `database outage` | ✓ VERIFIED | `test_query_uses_the_index_tokenizer` passes |
| T13 | Edge concurrency (backstop): search only reads; atomic `os.replace` in IDX-001 means a parallel search sees old or new complete file | ✓ VERIFIED (direct observation) | `search.py` only calls `read_text`; `index.py::save_index` writes a `NamedTemporaryFile` then `os.replace`. Observed: 57 real `mnv search` runs during 60 back-to-back `mnv index` rebuilds in the same folder, 0 failures, every first line correct. This sample cannot prove the race window was hit |

**Score:** 21/21 truths verified (0 present, behavior-unverified)

### Prohibitions (must-NOT, fail-closed routing)

| # | Prohibition | Tier | Wired test | Disposition |
|---|-------------|------|------------|-------------|
| P1 | No network call or process start | test | none | ⚠️ unverified-prohibition — human review recommended (observed clean) |
| P2 | No embeddings / LLM / learned ranking; deps stay `[]` | test | partial: `test_entry_point_declared` (deps `[]`) | ⚠️ unverified-prohibition — human review recommended (observed clean) |
| P3 | No CLI flag beyond SRCH-001 | test | none | ⚠️ unverified-prohibition — human review recommended (observed clean) |
| P4 | Tests never create or leave repo-root index/ | test | none | ⚠️ unverified-prohibition — human review recommended (observed clean) |
| P5 | No edit under openspec/ | test | none | ⚠️ unverified-prohibition — human review recommended (observed clean: empty diff) |
| P6 | No composed or generated answer; snippet is a slice of the cited chunk text | test | yes: `test_search_outage_cites_incident_retro_first` asserts exact stdout equal to the chunk text start; `test_snippet_*`, `test_format_hit_*` | ✓ enforced |

The plan states the six prohibitions were "authored with no check descriptor" (10-01-PLAN.md, "Probe lift" section). That is why five of them stay flagged.

### Required Artifacts

`gsd-tools verify.artifacts` → exit 0, 5/5 passed.

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `src/mnv/search.py` | load index, BM25, citation formatting | ✓ VERIFIED | 107 lines, contains `math.log(1 + `, all listed exports present, imported by cli.py |
| `src/mnv/cli.py` | `search` subcommand | ✓ VERIFIED | `add_parser("search"`, `_run_search` wired; console script `mnv = mnv.cli:main` |
| `tests/test_cli_search.py` | scenario, layout, no-match, error tests | ✓ VERIFIED | 8 cases, pass |
| `tests/test_search.py` | hand-computed BM25 and formatting unit tests | ✓ VERIFIED | 23+ cases, pass |
| `tests/test_console_script.py` | scenario through installed script | ✓ VERIFIED | `test_console_script_searches_sample_data` passes |

### Key Link Verification

`gsd-tools verify.key-links` → exit 0, 4/4 verified.

| From | To | Via | Status |
|------|----|-----|--------|
| `src/mnv/cli.py` | `src/mnv/search.py` | `from mnv.search import ...`; `SearchError` → `mnv: error:`, exit 1 | ✓ WIRED |
| `src/mnv/search.py` | `src/mnv/index.py` | `DEFAULT_INDEX_DIR, INDEX_FILE, tokenize` (same tokenizer as the saved index) | ✓ WIRED |
| `tests/test_console_script.py` | `pyproject.toml` | `[project.scripts] mnv = mnv.cli:main` | ✓ WIRED |
| `tests/test_cli_search.py` | `data/2026-11-17-incident-retro.vtt` | copies `data/` into tmp_path, runs index then search | ✓ WIRED |

### Data-Flow Trace (Level 4)

| Artifact | Data | Source | Real data | Status |
|----------|------|--------|-----------|--------|
| `mnv search` output | meeting id, speaker, start, snippet | `index/index.json` chunks written by `mnv index` from `data/` | Yes: E2E output matches the VTT file's first cue (00:00:04, Priya) and its text | ✓ FLOWING |
| ranking | scores | saved `postings`, `params.k1/b`, `num_chunks`, `total_length` | Yes | ✓ FLOWING |

### Behavioral Spot-Checks (real CLI, scratch dir `/private/tmp/claude-501/s/609845021836/scratchpad/p10-e2e`)

Command form: `uv run --project <repo> mnv ...`, run from the scratch dir.

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Build index | `mnv index <repo>/data` | `meetings: 3` / `chunks: 4` / `saved: index/index.json`, exit 0 | ✓ PASS |
| Acceptance query | `mnv search "database connections outage"` | `1. 2026-11-17-incident-retro, Priya, 00:00:04` + snippet `   This is the retro for the outage on November 15th. The API was down for 47 minutes. The database ran out of connections. A new batch job opened a connection...`, exit 0 | ✓ PASS |
| No match | `mnv search "xylophonequux"` | `no matches found`, exit 0 | ✓ PASS |
| Empty query | `mnv search ""` | `no matches found`, exit 0 | ✓ PASS |
| Ordering | `mnv search "status page"` | 1. incident-retro Priya 00:00:04, 2. product-review Lena 00:00:03, exit 0 | ✓ PASS |
| Ordering | `mnv search "the"` | incident-retro 00:00:04, product-review 00:00:03, weekly-sync 00:00:05, weekly-sync 00:03:01, exit 0 | ✓ PASS |
| No extra flags | `mnv search --help` | `usage: mnv search [-h] query`, exit 0 | ✓ PASS |
| Extra argument rejected | `mnv search a b` | `mnv: error: unrecognized arguments: b`, exit 2 | ✓ PASS |
| Missing index | `mnv search outage` in an empty dir | `mnv: error: no index at index/index.json; build it first with: mnv index <folder>`, exit 1, no folder created | ✓ PASS |
| Concurrent rebuild | 57 searches during 60 rebuilds | 0 failures | ✓ PASS |

The repository has no `index/` folder after these runs (`test ! -e index` succeeds; all runs used the scratch dir).

### Lint and tests

| Command | Result |
|---------|--------|
| `uv run ruff check .` | `All checks passed!`, exit 0 |
| `uv run pytest` | `157 passed in 0.30s`, exit 0 |

### Probe Execution

No `scripts/*/tests/probe-*.sh` exist and the plan declares no probe scripts. The plan's "probe" truths (edge adjacency, empty, ordering, encoding, concurrency) are verified above by tests and direct runs. Step 7c: not applicable.

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|-------------|-------------|--------|----------|
| SRCH-001 | 10-01-PLAN.md | Command-line search with citations — openspec/changes/add-search-core/specs/search/spec.md | ✓ SATISFIED | A1–A7, T1–T13; spec scenario reproduced end to end |

No orphaned requirements: REQUIREMENTS.md maps only SRCH-001 to this phase.

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| (phase files) | — | No TBD / FIXME / XXX / TODO / HACK / placeholder; no skip or xfail added | — | none |
| `src/mnv/search.py` | 9 | imports `collections` (defaultdict), not in prohibition P1's literal allow-list | ℹ️ Info | stdlib, no network or process; intent of P1 holds |
| `src/mnv/search.py` | `search` | Cited speaker is `speakers[0]` (chunk start). In the acceptance result the snippet also holds Omar's line "The database ran out of connections" under a header citing Priya | ℹ️ Info | Matches the plan decision and the spec's chunk-level citation; a later ticket may want per-utterance citation |
| `src/mnv/search.py` | `load_index` / `search` | Review IN-01: a parseable but foreign index can raise a traceback | ℹ️ Info | Skipped in review; listed in SUMMARY "Deferred to a follow-up ticket" item 3 |
| `src/mnv/search.py` | `format_hit` | Review IN-02: control characters in transcripts are printed as is | ℹ️ Info | Skipped in review; SUMMARY deferred item 5 |

### Human Verification Required

Each item is a test-tier prohibition with no wired test. The verifier saw no violation; a person decides whether observation is enough or a guard test should follow in a new ticket.

#### 1. P1 — no network call, no process start
**Test:** Review imports of `src/mnv/search.py` and `src/mnv/cli.py`.
**Expected:** Stdlib (json, math, textwrap, collections, dataclasses, pathlib, argparse, sys) and `mnv.*` only. Accept, or ticket an import-guard test.
**Why human:** unverified-prohibition — human review recommended; no enforcing test.

#### 2. P2 — no embeddings, LLM or learned ranking
**Test:** Review BM25-only ranking in `search.py`.
**Expected:** Deps `[]` is enforced by `test_entry_point_declared`; BM25-only is observed and pinned by hand-computed score tests. Accept, or add a guard.
**Why human:** unverified-prohibition — human review recommended; partial enforcement only.

#### 3. P3 — no CLI flag beyond SRCH-001
**Test:** `mnv search --help`.
**Expected:** `usage: mnv search [-h] query` (observed). Accept, or ticket a parser-shape test.
**Why human:** unverified-prohibition — human review recommended; SUMMARY's check is a grep.

#### 4. P4 — test suite leaves no repo-root index/
**Test:** `uv run pytest && test ! -e index`.
**Expected:** Succeeds (observed). Accept, or ticket a session-end guard.
**Why human:** unverified-prohibition — human review recommended; no enforcing test.

#### 5. P5 — no edit under openspec/
**Test:** `git diff --stat 9fadd0f HEAD -- openspec`.
**Expected:** Empty (observed). Accept as a review-checked process rule.
**Why human:** unverified-prohibition — human review recommended; no enforcing test.

### Gaps Summary

No gaps. The phase goal is achieved: `mnv search` loads the saved index, prints up to five BM25-ranked chunks best first with `meeting id, speaker, hh:mm:ss` and a snippet, prints `no matches found` with exit 0 when nothing matches, adds no flags, and uses no network, LLM or embeddings. The acceptance check cites `2026-11-17-incident-retro` first, in tests and in a real CLI run. The status is `human_needed` only because five test-tier prohibitions have no wired test, and the fail-closed rule does not let observation alone turn them green.

---

_Verified: 2026-12-06T00:51:41Z_
_Verifier: Claude (gsd-verifier)_
