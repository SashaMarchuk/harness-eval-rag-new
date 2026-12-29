---
phase: 96-webvtt-sub-second-times
verified: 2026-12-29T01:27:00Z
status: passed
score: 4/4 must-haves verified
covered_files:
  - ".planning/phases/96-webvtt-sub-second-times/96-01-PLAN.md"
  - ".planning/phases/96-webvtt-sub-second-times/96-01-SUMMARY.md"
  - "README.md"
  - "bench/readers_report.py"
  - "docs/audit/readers.md"
  - "openspec/changes/ranking-for-every-language/proposal.md"
  - "openspec/changes/ranking-for-every-language/specs/sources/spec.md"
  - "openspec/changes/ranking-for-every-language/tasks.md"
  - "src/mnv/ingest.py"
  - "tests/test_cli_show.py"
covered_digest: "v4:sha256:0c03c46bf0d572e902a81334abcbe16c2090615e64edd6eecb47017c07327494"
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: gaps_found
  previous_score: 3/4
  gaps_closed:
    - "Whisper reader and store at the half-millisecond boundary"
  gaps_remaining: []
  regressions: []
---

# Phase 96 verification

The phase covers SRC-011 in the sources delta. Ticket 201 comment 5 supersedes the historical roadmap title and context. The lead said “No store change and no fractional start times.”

## Observable truths

| Check | Verdict | Evidence |
| --- | --- | --- |
| SRC-011 across readers | VERIFIED | The half-millisecond probe now gives 0 and 1. The new regression checks the reader and store at 2.9998 and 4.99999999999999999 seconds and observes [2, 4]. |
| SRC-011 Teams | VERIFIED | The original fixture at 250 ms and a temporary copy at 251 ms both yielded 0. The first utterance line started with `1 00:00:00 ` in both cases. |
| SRC-011 scenario 2 | VERIFIED | WebVTT, SRT and Whisper JSON each yielded [0, 1] at [0.999, 1.999] and [1, 2] one millisecond later. For each input the test checked the detected reader and the ordered values after CLI ingest. |
| SRC-011 documentation and audit | VERIFIED | README paragraph one and audit line six match the measured behavior. The generator reproduced the checked-in report. The saved results and fixtures match the baseline byte for byte. |

## Artifacts and links

GSD verified all four artifacts. The sources delta contains both scenarios. The proposal and task group 4 cite the updated rule. The README and audit each gained one sentence. The earlier failed probe justified the reader change. The store, configuration and configuration table have no diff.

| From | To | Evidence |
| --- | --- | --- |
| tests/test_cli_show.py | tests/fixtures/exports/teams.vtt | The test reads the original export and sends that path to ingest. |
| tests/test_cli_show.py | src/mnv/store.py | The test imports STORE_FILE and queries utterances.start_seconds in position order from the temporary DuckDB file. |
| bench/readers_report.py | docs/audit/readers.md | The verification command compares the render output with the checked-in report. |

The literal link scanner found one of three paths. The import and shell comparison establish the two indirect links.

## Data flow

Caption readers compute the start from integer milliseconds at src/mnv/ingest.py:631. Whisper parses decimal tokens at line 708 and converts the original start at line 796. The cue merge keeps the first start at line 657. Speaker time marks use integer clock parts at line 254. The ingest tests query persisted values directly. The show command reads the meeting and formats each stored start at src/mnv/cli.py:1026.

## Behavioral checks

Each command used `nice -n 10 uv run --offline pytest -q` with a single test selector.

| Selector | Result |
| --- | --- |
| tests/test_cli_show.py::test_src_011_teams | 2 passed |
| tests/test_cli_show.py::test_src_011_boundaries | 6 passed |
| tests/test_cli_show.py::test_src_011_whisper_sub_millisecond_starts | 1 passed |

An independent `nice -n 10 uv run --offline python -c` probe passed raw JSON numeric tokens to `parse_txt` with an end of 3 seconds. The original failing inputs now pass.

| Input seconds | 0.999 | 0.9994 | 0.9995 | 0.9999 | 0.99999999999999999 | 1.000 | 1.999 | 1.9994 | 1.9995 | 1.9999 | 1.99999999999999999 | 2.000 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Observed | 0 | 0 | 0 | 0 | 0 | 1 | 1 | 1 | 1 | 1 | 1 | 2 |

Two consecutive Whisper cues from one speaker at 0.9995 and 1.9995 merged into one utterance with start 0 and end 2.5.

## Probe execution

- The independent CLI ingest probe at 0.9995 and 1.9995 seconds returned [0, 1] in the reader. The query `SELECT start_seconds FROM utterances ORDER BY position` returned [(0,), (1,)].
- `nice -n 10 uv run --offline pytest tests/test_cli_show.py tests/test_cli_ingest.py tests/test_ingest*.py tests/test_reader*.py -q` passed 651 tests.
- `nice -n 10 uv run --offline pytest -q` finished with 4,161 passed, five deselected and one expected failure.
- The parent worker ran `parse_transcript_bytes` on 10,000 cues per format. All 30,000 starts matched. The generated starts were 3i + 0.999 for captions and 3i + 0.99999999999999999 for JSON.
- `nice -n 10 uv run --offline --with webvtt-py==0.5.1 --with pysrt==1.1.2 --with srt==3.5.3 python bench/readers.py --check` matched the saved comparison byte for byte.
- `nice -n 10 uv run --offline python bench/readers_report.py | diff -u docs/audit/readers.md -` produced no differences.
- `git diff --exit-code 89911372 HEAD -- bench/results/readers tests/fixtures/exports src/mnv/store.py` returned zero.
- `nice -n 10 uv run --offline ruff check .` passed. `nice -n 10 openspec validate --all --strict` passed all 27 items.

## Requirements coverage

Plan 96-01 covers SRC-011, the sole phase requirement. Both scenarios passed. Manual review of the context confirmed that comment 5 supersedes the earlier decisions on precision and configuration.

## Test quality and anti-patterns

All nine active cases assert literal outcomes. The tests use real reader selection, CLI calls and a temporary store. No disabled regressions, stubs or unresolved debt markers appeared in the changed code.

## Advisory

None.

## Human verification and gaps

None. The previous Whisper gap is closed.
