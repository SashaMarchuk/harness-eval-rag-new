---
phase: 11-search-output-strip-terminal-control-characters-ticket-16-sr
verified: 2026-12-06T01:48:35Z
status: human_needed
score: 14/15 must-haves verified
covered_files:
  - ".planning/phases/11-search-output-strip-terminal-control-characters-ticket-16-sr/11-01-PLAN.md"
  - ".planning/phases/11-search-output-strip-terminal-control-characters-ticket-16-sr/11-01-SUMMARY.md"
  - "src/mnv/search.py"
  - "tests/test_cli_search.py"
covered_digest: "v4:sha256:ac915f1e36cb082c8d36fc1af9a79d8aeee80252450b7d957a9133fa5d3268d1"
behavior_unverified: 0
overrides_applied: 0
human_verification:
  - test: "Accept or reject the plan deviation in truth AC1/CHK1: the new test's fixture file name holds U+009B (C1 CSI), not ESC, since commit aaecc47 (review fix WR-01, Windows cannot create a file name with ESC)."
    expected: "Accept: ESC is still in the test's speaker and text, U+009B is in the file name, and the verifier's own end-to-end run proved ESC is stripped from a meeting id. If accepted, add the suggested override below."
    why_human: "The plan truth says literally 'file name ... hold ESC'; that wording is no longer true. Only a person can accept a deviation from a locked plan truth."
  - test: "Unverified prohibition, human review recommended (test tier, no wired test): MUST NOT edit any file other than src/mnv/search.py and tests/test_cli_search.py."
    expected: "Observed clean: `git diff --name-only origin/main...HEAD` lists only src/mnv/search.py, tests/test_cli_search.py and .planning/ files; openspec/, cli.py, index.py, ingest.py, chunking.py, data/, pyproject.toml and uv.lock are unchanged."
    why_human: "No test enforces it. The evidence is a git observation, so under the fail-closed rule it is flagged, not green."
  - test: "Unverified prohibition, human review recommended (test tier, no wired test): MUST NOT edit, delete, skip or weaken an existing test; exactly one new test function."
    expected: "Observed clean: `git diff origin/main...HEAD -- tests` removes 0 lines and adds exactly one `def test_` (test_search_output_has_no_control_characters). Suite is 157 passed at origin/main and 158 passed at HEAD."
    why_human: "No test enforces it. The evidence is a git observation, so under the fail-closed rule it is flagged, not green."
  - test: "Unverified prohibition, human review recommended (judgment tier): MUST NOT bring ticket 6 code onto this branch by merge, rebase, cherry-pick or copy; no stand-in search.py."
    expected: "Non-authoritative verifier verdict: complies. `git log --merges origin/main..HEAD` is empty. The merge base with origin/main is 347e67c (PR #17, ticket 6 merged to main), so ticket 6 code came in through main. The ticket 16 code diff against origin/main is 15 lines in search.py and 23 lines in test_cli_search.py."
    why_human: "Judgment-tier prohibition. Autonomous verification records an LLM verdict only, never a pass."
---

# Phase 11: Search output: strip terminal control characters (ticket 16, SRCH-001) Verification Report

**Phase Goal:** `mnv search` prints no C0/C1 control characters from transcripts in the snippet, speaker and meeting id. Nothing else in SRCH-001 (command-line search with citations) changes.
**Verified:** 2026-12-06T01:48:35Z at HEAD df6b5c0
**Status:** human_needed
**Re-verification:** No, initial verification

**Result in one line:** All four ticket 16 acceptance criteria are met with evidence. The status is human_needed only because of one plan-wording deviation and three prohibitions that no test enforces. They were observed clean, and they need a person to accept them.

## Baseline note

Local `main` is stale at da5f13b. It does not contain ticket 6 (PR #17), so `git diff main...HEAD -- src tests` also shows all of phase 10. `origin/main` is 347e67c and includes PR #17. It is also the merge base of this branch. All ticket 16 diffs below are against `origin/main`. The ticket 16 code change is 2 files: `src/mnv/search.py` (+13/-2) and `tests/test_cli_search.py` (+23).

## Ticket 16 acceptance criteria

| # | Criterion | Verdict | Evidence |
|---|-----------|---------|----------|
| 1 | An escape sequence in a transcript gives `mnv search` output with no C0/C1 control characters (U+0000-U+001F, U+007F, U+0080-U+009F) in snippet, speaker or meeting id. Tab, newline and CR count. | MET | `CONTROL_RE = re.compile(r"[\x00-\x1f\x7f-\x9f]")` in `src/mnv/search.py`. Checked against every code point to U+10FFFF: it matches exactly the 65 code points of Unicode category Cc. `format_hit` runs `strip_control_chars` on all three fields. `cli._run_search` prints hits only through `print(format_hit(rank, hit))`. End-to-end run, real console script `uv run mnv`: file name `esc\x1b[31m  two\tsp\x9bid.txt`, speaker `Bo\x1b[1m  b\tx\x9b2J\x8f`, text with ESC, BEL, DEL, NUL, U+0080, U+008F, U+009B, U+009F. HEAD output bytes hold 0 Cc characters except the 2 newlines `print` adds. The baseline output on the same input held 0x00, 0x07, 0x09, 0x1b, 0x7f, 0x80, 0x8f, 0x9b, 0x9f. |
| 2 | Normal spaces in those fields are kept. | MET | Same run: meeting id prints `esc [31m  two sp id` and speaker prints `Bo [1m  b x 2J `. The double U+0020 spaces survive. HEAD stdout equals baseline stdout with each Cc character replaced by one space, byte for byte, so no U+0020 is removed. The new test asserts the whole stdout exactly, including `incident retro` and `bell   31m`. Info: the snippet already collapsed runs of whitespace before this phase (`make_snippet` uses `textwrap.shorten`, pinned by `test_snippet_keeps_short_text_and_collapses_whitespace`). Ticket 16 did not change that. |
| 3 | No other SRCH-001 behaviour changes: matching, ranking, output format and stored data are unchanged. Sanitising happens only on printed output. | MET | Diff against origin/main: `search()`, `load_index`, `make_snippet`, `format_time`, `cli.py`, `index.py`, `ingest.py` and `chunking.py` are unchanged. Only `format_hit` changed. The index built by origin/main code and by HEAD code from the same transcript is byte-identical (`cmp`). The saved index still holds the raw control characters. All 157 baseline tests pass unchanged, including hand-computed BM25 scores, Hit values, `SCENARIO_OUTPUT` and the no-match message. |
| 4 | Exactly one new test with an escape sequence in a transcript, and it passes. Existing suite passes. Lint clean. | MET | `git diff origin/main...HEAD -- tests` adds one `def test_`, `test_search_output_has_no_control_characters`, and removes 0 lines. Its transcript holds `\x1b[31m`. `uv run pytest -q tests/test_cli_search.py::test_search_output_has_no_control_characters` gives 1 passed. `uv run pytest -q` gives 158 passed. The full origin/main tree in a scratch folder gives 157 passed, so the count is N+1. `uv run ruff check .` prints `All checks passed!`. No repo-root `index/` exists after the suite. |

## Goal Achievement

### Observable Truths (plan 11-01 must_haves)

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | Gate: ticket 6 search code tracked, cli prints via `format_hit`, suite green | VERIFIED | search.py, cli.py, test_cli_search.py and test_search.py are tracked. The key-link pattern `print(format_hit(rank, hit))` is found. Suite is green. |
| 2 | AC1/CHK1: the new test's file name, speaker and text hold ESC sequences plus DEL, BEL and U+009B. It asserts no Cc. 1 passed. | UNCERTAIN (deviation, human decision) | The test passes. It asserts the exact stdout and checks no Cc via `unicodedata.category`. But since aaecc47 (WR-01 fix) the file name holds U+009B, not ESC. ESC is still in the speaker and text. The verifier's end-to-end run proved ESC is stripped from a meeting id, so the goal holds. The literal plan wording does not. Override suggested below. |
| 3 | AC2: U+0020 spaces kept; exact stdout assert | VERIFIED | See criterion 2. |
| 4 | AC3/CHK2: N+1 tests, ruff clean, no root index/ | VERIFIED | 157 to 158, ruff clean, no `index/`. |
| 5 | Each control character is replaced by exactly one space, same rule for all fields | VERIFIED | `CONTROL_RE.sub(" ", text)`. String length is kept over U+0000-U+01FF. The byte-for-byte baseline transform holds. |
| 6 | Character set is exactly C0, DEL and C1 | VERIFIED | Exhaustive code point check: regex set equals the Cc set, 65 code points. |
| 7 | Printable rest of an escape sequence such as `[31m` may show | VERIFIED | Test expects `[31m` and `[0m`. The end-to-end output shows them. |
| 8 | Output only: index, tokenizing, matching, ranking and Hit values unchanged | VERIFIED | See criterion 3. The index is byte-identical and the ranking tests are unchanged. |
| 9 | openspec/ not edited; new test in tests/test_cli_search.py | VERIFIED | `git diff origin/main...HEAD -- openspec` is empty. The test is in test_cli_search.py. |
| 10 | Adjacent control characters are not merged | VERIFIED | Test pins `bell   31m` (BEL, space, U+009B gives 3 spaces). End-to-end shows `bell  del` and others. |
| 11 | A field without control characters prints byte for byte as before | VERIFIED | `SCENARIO_OUTPUT`, `test_format_hit_prints_citation_then_snippet` and the no-match tests pass unedited. |
| 12 | Unit is the code point; U+00A0 and everything above U+009F untouched | VERIFIED | Exhaustive check. `strip_control_chars('a b')` returns the input unchanged. |
| 13 | Hit count and order unchanged | VERIFIED | `test_search_prints_best_first_with_citations` passes unedited. Sanitising runs per hit after ranking. |
| 14 | Idempotency (backstop) | VERIFIED | Observed directly: `strip(strip(s)) == strip(s)` over U+0000-U+01FF. Repeated `mnv search` runs on one index gave identical bytes. |
| 15 | Concurrency (backstop) | VERIFIED | Observed directly: 4 parallel `mnv search` processes on one index gave byte-identical output and left no extra files. The function is pure and adds no I/O. |

**Score:** 14/15 truths verified (0 present-but-behavior-unverified; 1 uncertain deviation, routed to a human)

### Prohibitions

| Prohibition | Tier | Disposition | Evidence |
|-------------|------|-------------|----------|
| MUST NOT change stored data, tokenizing, matching, ranking or Hit values | test | VERIFIED | Wired by unchanged tests: test_index (statistics, chunk rows), test_search (hand-computed scores, Hit fields). Also observed: the index is byte-identical between baseline and HEAD. |
| MUST NOT remove or alter printable characters in printed fields | test | VERIFIED | Wired by the new test's exact-stdout assert and the existing exact-output tests. The baseline-to-HEAD transform is exactly Cc to space. |
| MUST NOT edit files other than search.py and test_cli_search.py | test | FLAGGED (unverified-prohibition, human review recommended) | No wired test. Observed clean via `git diff --name-only`. |
| MUST NOT edit, skip or weaken an existing test; exactly one new | test | FLAGGED (unverified-prohibition, human review recommended) | No wired test. Observed clean: 0 removed lines, 1 new test. |
| MUST NOT bring ticket 6 code in by merge, cherry-pick or copy | judgment | FLAGGED (non-authoritative verdict: complies) | No merge commits in origin/main..HEAD. Ticket 6 arrived via origin/main 347e67c. |

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `src/mnv/search.py` | `CONTROL_RE`, `strip_control_chars`, sanitising `format_hit` | VERIFIED | `verify.artifacts`: exists, no issues. Imported and used by cli.py. |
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

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| New test passes | `uv run pytest -q tests/test_cli_search.py::test_search_output_has_no_control_characters` | 1 passed | PASS |
| Full suite | `uv run pytest -q` | 158 passed | PASS |
| Baseline suite count | full `git archive origin/main` tree, `PYTHONPATH=<tree>/src python -m pytest -q` (confirmed `mnv.search` loads from the tree and has no `strip_control_chars`) | 157 passed | PASS |
| Lint | `uv run ruff check .` | All checks passed! | PASS |
| End-to-end, console script | `uv run --project <worktree> mnv index data; mnv search outage` in scratch dir | exit 0; 0 Cc bytes except 2 print newlines; equals in-process HEAD output | PASS |
| Baseline vs HEAD output | same index, origin/main vs HEAD `main(["search","outage"])` | HEAD == baseline with each Cc to one space | PASS |
| Stored data unchanged | `cmp` of index built by origin/main and HEAD | identical | PASS |

### Probe Execution

No probes found: no `scripts/*/tests/probe-*.sh`, and none declared in PLAN or SUMMARY. Step 7c is not applicable.

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|-------------|-------------|--------|----------|
| SRCH-001 | 11-01-PLAN.md | Command-line search with citations (openspec/changes/add-search-core/specs/search/spec.md) | SATISFIED | Citation format, snippet, no-match message and the outage scenario all unchanged and tested. Output is now free of terminal control characters. No orphaned requirements: REQUIREMENTS.md maps no other ID to phase 11. |

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| (none) | - | No TBD, FIXME, XXX, TODO or HACK in search.py or test_cli_search.py | - | - |

Info, out of scope and pre-existing: the transcript reader splits lines on VT, FF, U+001C-U+001E and U+0085 (str.splitlines). Text after such a character on a timestamp line can drop out of the chunk. Phase 11 did not change this. It does not affect criterion 1, because those characters never reach the output. A new ticket could track it if wanted.

### Human Verification Required

1. **Plan truth AC1/CHK1 deviation.** The fixture file name now holds U+009B, not ESC (commit aaecc47, Windows portability). Accept it to close. Suggested override:

```yaml
overrides:
  - must_have: "Ticket 16 AC1 / CHK1: test_search_output_has_no_control_characters indexes a tmp_path transcript whose file name, speaker and text hold ESC (U+001B) sequences"
    reason: "WR-01 fix aaecc47 moved the file name to U+009B (C1 CSI) because Windows rejects ESC in file names. ESC stays in speaker and text; verifier end-to-end run proved ESC is stripped from a meeting id."
    accepted_by: "{name}"
    accepted_at: "{ISO timestamp}"
```

2. **Prohibition: only search.py and test_cli_search.py edited.** No test enforces it. Observed clean.
3. **Prohibition: no existing test edited, exactly one new test.** No test enforces it. Observed clean.
4. **Prohibition: ticket 6 code not merged or copied in (judgment tier).** Verifier verdict: complies.

### Gaps Summary

No gaps. All four ticket 16 acceptance criteria are met. The code, the test, the wiring and the end-to-end bytes all agree. Only the four human items above stand between this phase and `passed`.

---

_Verified: 2026-12-06T01:48:35Z_
_Verifier: Claude (gsd-verifier)_
