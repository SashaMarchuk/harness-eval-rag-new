---
phase: 96-webvtt-sub-second-times
verified: 2026-12-29T02:21:34Z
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
covered_digest: "v4:sha256:568f5b9c94ab66d75a7cfa4a398eeeb6e67e4b918ecb41ec1d5aec7bb27323e9"
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: passed
  previous_score: 4/4
  gaps_closed:
    - "Whisper segment loss on an extreme exponent"
  gaps_remaining: []
  regressions: []
---

# Phase 96 verification

The phase covers SRC-011 in the sources delta. Ticket 201 comment 5 supersedes the historical roadmap title and context. The lead said “No store change and no fractional start times.”

## Observable truths

| Check | Verdict | Evidence |
| --- | --- | --- |
| SRC-011 across readers | VERIFIED | The half-millisecond probe now gives 0 and 1. The new regression checks the reader and store at 2.9998 and 4.99999999999999999 seconds and observes [2, 5]. The lead said “A value that a float cannot tell from the next whole second (for example 0.99999999999999999999) counts as that second”. The first segment with `1e999999999999999999999` kept `Hello` and an empty time. The second retained `Hi` at 7. The store returned [None, 7]. |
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

Caption readers compute the start from integer milliseconds at src/mnv/ingest.py:630. Whisper uses `json.loads` at line 707 and `math.floor(float(start))` at line 795. The cue merge keeps the first start at line 664. Speaker time marks use integer clock parts at line 254. The ingest tests query persisted values directly. The show command reads the meeting and formats each stored start at src/mnv/cli.py:1026.

## Behavioral checks

Each command used `nice -n 10 uv run --offline pytest -q` with a single test selector.

| Selector | Result |
| --- | --- |
| tests/test_cli_show.py::test_src_011_teams | 2 passed |
| tests/test_cli_show.py::test_src_011_boundaries | 6 passed |
| tests/test_cli_show.py::test_src_011_whisper_sub_millisecond_starts | 3 passed |

An independent `nice -n 10 uv run --offline python -c` probe passed raw JSON numeric tokens to `parse_transcript_bytes` with an end of 356402 seconds. Each segment retained its text.

| Input seconds | 0 | 0.001 | 0.9995 | 0.9996 | 1.9995 | 1.9996 | 356400 | 356401 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Observed | 0 | 0 | 0 | 0 | 1 | 1 | 356400 | 356401 |

## Probe execution

- `nice -n 10 uv run --offline pytest tests/test_cli_show.py tests/test_cli_ingest.py tests/test_ingest*.py tests/test_reader*.py -q` passed 653 tests.
- `nice -n 10 uv run --offline pytest -q` finished with 4,163 passed, five deselected and one expected failure.
- The parent worker ran `nice -n 10 uv run --offline --with webvtt-py==0.5.1 --with pysrt==1.1.2 --with srt==3.5.3 python bench/readers.py --check` and matched the saved comparison byte for byte.
- The parent worker compared the output of `bench/readers_report.py` with `docs/audit/readers.md` and found no differences.
- `git diff --exit-code 89911372 HEAD -- bench/results/readers tests/fixtures/exports src/mnv/store.py` returned zero.
- The parent worker confirmed Ruff and strict OpenSpec validation passed.

## Requirements coverage

Plan 96-01 covers SRC-011, the sole phase requirement. Both scenarios passed. Manual review of the context confirmed that comment 5 supersedes the earlier decisions on precision and configuration.

## Test quality and anti-patterns

All eleven active cases assert literal outcomes. The tests use real reader selection, CLI calls and a temporary store. No disabled regressions, stubs or unresolved debt markers appeared in the changed code.

## Advisory

None.

## Human verification and gaps

None. The previous Whisper gap is closed.
