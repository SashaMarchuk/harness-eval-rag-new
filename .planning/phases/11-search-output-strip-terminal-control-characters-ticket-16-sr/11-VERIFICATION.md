---
phase: 11-search-output-strip-terminal-control-characters-ticket-16-sr
verified: 2026-12-06T01:58:00Z
verified_head: a54bbef
status: passed
score: 15/15 must-haves verified
covered_files:
  - ".planning/phases/11-search-output-strip-terminal-control-characters-ticket-16-sr/11-01-PLAN.md"
  - ".planning/phases/11-search-output-strip-terminal-control-characters-ticket-16-sr/11-01-SUMMARY.md"
  - "src/mnv/search.py"
  - "tests/test_cli_search.py"
covered_digest: "v4:sha256:ac915f1e36cb082c8d36fc1af9a79d8aeee80252450b7d957a9133fa5d3268d1"
behavior_unverified: 0
overrides_applied: 1
overrides:
  - must_have: "Ticket 16 AC1 / CHK1: test_search_output_has_no_control_characters indexes a tmp_path transcript whose file name, speaker and text hold ESC (U+001B) sequences"
    reason: "WR-01 fix aaecc47 moved the file name to U+009B (C1 CSI) because Windows rejects ESC in file names. ESC stays in speaker and text; verifier end-to-end run proved ESC is stripped from a meeting id."
    accepted_by: "SashaMarchuk"
    accepted_at: "2026-12-06"
    source: "https://github.com/SashaMarchuk/harness-eval-rag-new/issues/16#issuecomment-7449535640"
human_accepted:
  - item: "Unverified prohibition (test tier, no wired test): MUST NOT edit any file other than src/mnv/search.py and tests/test_cli_search.py."
    accepted_by: "SashaMarchuk"
    accepted_at: "2026-12-06"
    quote: "(2) Only search.py and test_cli_search.py changed: I checked the diff."
    source: "https://github.com/SashaMarchuk/harness-eval-rag-new/issues/16#issuecomment-7449535640"
    reobserved_at_head: "a54bbef: git diff --name-only origin/main...HEAD lists only src/mnv/search.py, tests/test_cli_search.py and .planning/ files."
  - item: "Unverified prohibition (test tier, no wired test): MUST NOT edit, delete, skip or weaken an existing test; exactly one new test function."
    accepted_by: "SashaMarchuk"
    accepted_at: "2026-12-06"
    quote: "(3)-(4) accepted on the verifier's observation."
    source: "https://github.com/SashaMarchuk/harness-eval-rag-new/issues/16#issuecomment-7449535640"
    reobserved_at_head: "a54bbef: the tests diff removes 0 lines and adds one def test_; origin/main tree 157 passed, HEAD 158 passed."
  - item: "Unverified prohibition (judgment tier): MUST NOT bring ticket 6 code onto this branch by merge, rebase, cherry-pick or copy; no stand-in search.py."
    accepted_by: "SashaMarchuk"
    accepted_at: "2026-12-06"
    quote: "(3)-(4) accepted on the verifier's observation."
    source: "https://github.com/SashaMarchuk/harness-eval-rag-new/issues/16#issuecomment-7449535640"
    reobserved_at_head: "a54bbef: git log --merges origin/main..HEAD is empty; merge base is origin/main 347e67c (PR #17, ticket 6)."
re_verification:
  previous_status: human_needed
  previous_score: 14/15
  previous_head: df6b5c0
  gaps_closed: []
  gaps_remaining: []
  regressions: []
  human_items_resolved:
    - "Plan truth AC1/CHK1 deviation (fixture file name holds U+009B, not ESC): override accepted by SashaMarchuk"
    - "Prohibition: only search.py and test_cli_search.py edited: human-accepted by SashaMarchuk"
    - "Prohibition: no existing test edited, exactly one new test: human-accepted by SashaMarchuk"
    - "Prohibition: ticket 6 code not merged or copied in: human-accepted by SashaMarchuk"
---

# Phase 11: Search output: strip terminal control characters (ticket 16, SRCH-001) Verification Report

**Phase Goal:** `mnv search` prints no C0/C1 control characters from transcripts in the snippet, speaker and meeting id. Nothing else in SRCH-001 (command-line search with citations) changes.
**Verified:** 2026-12-06T01:58:00Z at HEAD a54bbef
**Status:** passed
**Re-verification:** Yes. The previous run (HEAD df6b5c0) was human_needed with 4 human items. All 4 are now accepted by a person.

**Result in one line:** All four ticket 16 acceptance criteria still hold at a54bbef, every check was re-run in this session, and the 4 human items are closed by SashaMarchuk's acceptance on ticket 16.

## What changed since the previous verification

- The only commit since df6b5c0 is a54bbef (docs: add phase verification). `git diff --name-only df6b5c0 HEAD` lists only this file.
- `verification.fingerprint` gives the same `covered_digest` as before (`v4:sha256:ac915f1e...`), so search.py, test_cli_search.py, the plan and the summary are unchanged.
- Human acceptance: the comment on issue 16 by SashaMarchuk (association OWNER, 2026-12-06T01:54:08Z), checked directly with `gh`. Exact words: "Accepted, SashaMarchuk: all 4 items. (1) U+009B in the fixture file name instead of ESC is fine; ESC is still tested in speaker and text. (2) Only search.py and test_cli_search.py changed: I checked the diff. (3)-(4) accepted on the verifier's observation. Go on."

## Baseline note

Local `main` is stale at da5f13b. `origin/main` is 347e67c, includes ticket 6 (PR #17), and is the merge base of this branch. All diffs below are against `origin/main`. The code change is 2 files: `src/mnv/search.py` (+13/-2) and `tests/test_cli_search.py` (+23).

## Ticket 16 acceptance criteria

All evidence below was re-run in this session at a54bbef.

| # | Criterion | Verdict | Evidence |
|---|-----------|---------|----------|
| 1 | An escape sequence in a transcript gives `mnv search` output with no C0/C1 control characters in snippet, speaker or meeting id. Tab, newline and CR count. | MET | `CONTROL_RE = re.compile(r"[\x00-\x1f\x7f-\x9f]")`. Checked against every code point to U+10FFFF: it equals the Unicode Cc set, 65 code points. `format_hit` runs `strip_control_chars` on all three fields. `cli._run_search` prints hits only through `print(format_hit(rank, hit))` (cli.py line 55). End-to-end fixture: file name `esc\x1b[31m  two\tsp\x9bid.txt`, speaker `Bo\x1b[1m  b\tx\x9b2J\x8f`, text with BEL, DEL, NUL, U+0080, U+008F, U+009B, U+009F and ESC. Baseline output holds 0x00, 0x07, 0x09, 0x1b, 0x7f, 0x80, 0x8f, 0x9b, 0x9f. HEAD output holds only the newline 0x0a. Real console script (`uv run mnv search outage`) output equals the in-process output byte for byte. |
| 2 | Normal spaces in those fields are kept. | MET | Same run. Meeting id prints `esc [31m  two sp id` and speaker prints `Bo [1m  b x 2J `, so the double U+0020 spaces survive. HEAD stdout equals baseline stdout with each non-newline Cc replaced by one space. The new test asserts the whole stdout exactly. Info: the snippet already collapsed whitespace runs before this phase (`textwrap.shorten`); ticket 16 did not change that. |
| 3 | No other SRCH-001 behaviour changes: matching, ranking, output format and stored data unchanged. Sanitising only on printed output. | MET | Only `format_hit` changed; `search()`, `load_index`, `make_snippet`, `format_time`, cli.py, index.py, ingest.py and chunking.py are unchanged. The index built by origin/main code and by HEAD code from the same fixture is byte-identical (`cmp`). The SRCH-001 scenario still holds: `mnv search "database connections outage"` on the sample data cites `2026-11-17-incident-retro` first. A no-match query prints `no matches found` with exit 0. |
| 4 | Exactly one new test with an escape sequence in a transcript, and it passes. Existing suite passes. Lint clean. | MET | The tests diff adds one `def test_` and removes 0 lines. `uv run pytest -q tests/test_cli_search.py::test_search_output_has_no_control_characters` gives 1 passed. `uv run pytest -q` gives 158 passed. The `git archive origin/main` tree gives 157 passed (confirmed `mnv.search` loads from that tree and has no `strip_control_chars`). `uv run ruff check .` prints `All checks passed!`. No repo-root `index/` after the suite. |

## Goal Achievement

### Observable Truths (plan 11-01 must_haves)

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | Gate: ticket 6 search code tracked, cli prints via `format_hit`, suite green | VERIFIED | Files are tracked. Key link `print(format_hit(rank, hit))` found. Suite green. |
| 2 | AC1/CHK1: the new test's file name, speaker and text hold ESC sequences plus DEL, BEL and U+009B; asserts no Cc; 1 passed | PASSED (override) | Override: WR-01 fix aaecc47 moved the file name to U+009B because Windows rejects ESC in file names; ESC stays in speaker and text. Accepted by SashaMarchuk on 2026-12-06. Current evidence: the test passes; the speaker holds `\x1b[31m\x7f`, the text holds ESC, BEL and U+009B; this session's end-to-end run proves ESC is stripped from a meeting id. |
| 3 | AC2: U+0020 spaces kept; exact stdout assert | VERIFIED | See criterion 2. |
| 4 | AC3/CHK2: N+1 tests, ruff clean, no root index/ | VERIFIED | 157 to 158, ruff clean, no `index/`. |
| 5 | Each control character becomes exactly one space, same rule for all fields | VERIFIED | `CONTROL_RE.sub(" ", text)` on all three fields. Length kept over U+0000-U+01FF. Baseline-to-HEAD transform holds byte for byte. |
| 6 | Character set is exactly C0, DEL and C1 | VERIFIED | Exhaustive check: regex set equals the Cc set, 65 code points. |
| 7 | Printable rest of an escape sequence such as `[31m` may show | VERIFIED | The test expects `[31m` and `[0m`. The end-to-end output shows them. |
| 8 | Output only: index, tokenizing, matching, ranking and Hit values unchanged | VERIFIED | Index byte-identical; ranking and Hit tests unchanged and passing. |
| 9 | openspec/ not edited; new test in tests/test_cli_search.py | VERIFIED | `git diff origin/main...HEAD -- openspec` is empty. |
| 10 | Adjacent control characters are not merged | VERIFIED | The test pins `bell   31m`. End-to-end shows `c1    end` (U+008F, U+009B, U+009F plus spaces). |
| 11 | A field without control characters prints byte for byte as before | VERIFIED | `SCENARIO_OUTPUT`, `test_format_hit_prints_citation_then_snippet` and the no-match tests pass unedited. |
| 12 | Unit is the code point; U+00A0 and everything above U+009F untouched | VERIFIED | Exhaustive code point check. |
| 13 | Hit count and order unchanged | VERIFIED | `test_search_prints_best_first_with_citations` passes unedited. Sanitising runs per hit after ranking. |
| 14 | Idempotency (backstop) | VERIFIED | Observed directly this session: `strip(strip(s)) == strip(s)` over U+0000-U+01FF; two console runs of `mnv search outage` on one index gave identical bytes. |
| 15 | Concurrency (backstop) | VERIFIED | Observed directly this session: 4 parallel `mnv search` processes on one index gave byte-identical output and left no extra files in the work folder or `index/`. The function is pure and adds no I/O. |

**Score:** 15/15 truths verified (14 VERIFIED, 1 PASSED by override; 0 present-but-behavior-unverified)

### Prohibitions

| Prohibition | Tier | Disposition | Evidence |
|-------------|------|-------------|----------|
| MUST NOT change stored data, tokenizing, matching, ranking or Hit values | test | VERIFIED | Wired by unchanged tests (test_index, test_search). Index byte-identical between baseline and HEAD. |
| MUST NOT remove or alter printable characters in printed fields | test | VERIFIED | Wired by the new test's exact-stdout assert and the existing exact-output tests. Baseline-to-HEAD transform is exactly Cc to space. |
| MUST NOT edit files other than search.py and test_cli_search.py | test | HUMAN-ACCEPTED (SashaMarchuk, 2026-12-06) | No wired test. Re-observed clean at a54bbef via `git diff --name-only origin/main...HEAD`. |
| MUST NOT edit, skip or weaken an existing test; exactly one new | test | HUMAN-ACCEPTED (SashaMarchuk, 2026-12-06) | No wired test. Re-observed clean: 0 removed lines, 1 new test, 157 to 158. |
| MUST NOT bring ticket 6 code in by merge, cherry-pick or copy | judgment | HUMAN-ACCEPTED (SashaMarchuk, 2026-12-06) | No merge commits in origin/main..HEAD. Ticket 6 arrived via origin/main 347e67c. |

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `src/mnv/search.py` | `CONTROL_RE`, `strip_control_chars`, sanitising `format_hit` | VERIFIED | `verify.artifacts`: 2/2 passed, exit 0. Imported and used by cli.py. |
| `tests/test_cli_search.py` | `test_search_output_has_no_control_characters` | VERIFIED | Exists and passes. |

### Key Link Verification

| From | To | Via | Status |
|------|----|-----|--------|
| src/mnv/cli.py | src/mnv/search.py | `print(format_hit(rank, hit))` | WIRED |
| format_hit | strip_control_chars | all three fields | WIRED |
| tests/test_cli_search.py | src/mnv/cli.py | `from mnv.cli import main`, in-process index and search | WIRED |

(`verify.key-links`: 3/3 verified, exit 0.)

### Data-Flow Trace (Level 4)

| Artifact | Data | Source | Real data | Status |
|----------|------|--------|-----------|--------|
| format_hit output | meeting_id, speaker, snippet | `search()` reads chunk rows from saved `index/index.json` built from transcript files | Yes, end-to-end from a real transcript | FLOWING |

### Behavioral Spot-Checks (all re-run at a54bbef)

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| New test passes | `uv run pytest -q tests/test_cli_search.py::test_search_output_has_no_control_characters` | 1 passed | PASS |
| Full suite | `uv run pytest -q` | 158 passed | PASS |
| Baseline suite count | `git archive origin/main` tree, `PYTHONPATH=<tree>/src python -m pytest -q` | 157 passed | PASS |
| Lint | `uv run ruff check .` | All checks passed! | PASS |
| Regex equals Cc | exhaustive loop over U+0000-U+10FFFF | True, 65 code points | PASS |
| End-to-end, console script | `uv run --project <worktree> mnv search outage` in scratch dir, ESC fixture | exit 0; only Cc is 0x0a; equals in-process HEAD output | PASS |
| Baseline vs HEAD output | same index, origin/main vs HEAD `main(["search","outage"])` | HEAD == baseline with each non-newline Cc to one space | PASS |
| Stored data unchanged | `cmp` of index built by origin/main and HEAD | identical | PASS |
| SRCH-001 scenario | `mnv search "database connections outage"` on sample data | first hit `2026-11-17-incident-retro` | PASS |
| No-match | `mnv search zzzqqq` | `no matches found`, exit 0 | PASS |
| Repeat and parallel runs | 2 sequential and 4 parallel `mnv search outage` | all byte-identical; no extra files | PASS |

### Probe Execution

No probes found: no `scripts/*/tests/probe-*.sh`, and none declared in PLAN or SUMMARY. Step 7c is not applicable.

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|-------------|-------------|--------|----------|
| SRCH-001 | 11-01-PLAN.md | Command-line search with citations (openspec/changes/add-search-core/specs/search/spec.md) | SATISFIED | Citation format, snippet, no-match message (exit 0) and the outage scenario are unchanged and tested. Output is now free of terminal control characters. No orphaned requirements. |

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| (none) | - | No TBD, FIXME, XXX, TODO or HACK in search.py or test_cli_search.py | - | - |

Info, out of scope and pre-existing (carried from the previous report, unchanged code): the transcript reader splits lines on VT, FF, U+001C-U+001E and U+0085 (`str.splitlines`). Text after such a character on a timestamp line can drop out of the chunk. Phase 11 did not change this, and those characters never reach the output. A new ticket could track it if wanted.

### Human Verification Required

None outstanding. The 4 items from the previous run were accepted by SashaMarchuk on ticket 16 (2026-12-06). They are recorded in the `overrides:` and `human_accepted:` frontmatter.

### Gaps Summary

No gaps. The code, the test, the wiring and the end-to-end bytes all agree at a54bbef, and every human item is closed.

---

_Verified: 2026-12-06T01:58:00Z_
_Verifier: Claude (gsd-verifier)_
