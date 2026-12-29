---
phase: 96-webvtt-sub-second-times
verified: 2026-12-29T03:29:20Z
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
  - "src/mnv/store.py"
  - "tests/fixtures/exports/teams.vtt"
  - "tests/test_cli_show.py"
covered_digest: "v4:sha256:66ae45c8b69a8ea9b1ee83d7c8d494d64dc33aae8975894dcb206db66e5554d3"
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: passed
  previous_score: 4/4
  gaps_closed: []
  gaps_remaining: []
  regressions: []
---

# Phase 96 verification

**Goal** Complete SRC-011 (whole-second start times).

**Status** Passed. The revised plan treats OpenSpec as input. The three-dot branch diff covers the plan, context and review. The comparison against the planning baseline covers the implementation.

## Evidence

| Check | Status | Observations |
| --- | --- | --- |
| SRC-011 readers | Verified | Caption parsing divides integer milliseconds by 1000 with floor division. Whisper floors the original float before using the millisecond clock for merging. The merge retains the first start. |
| SRC-011 Teams | Verified | The original fixture and a copy at 251 ms both gave zero. The first line from show began with `1 00:00:00 ` in both cases. |
| SRC-011 persistence | Verified | WebVTT, SRT and Whisper JSON each gave [0, 1] at 999 and 1999 ms and [1, 2] at 1000 and 2000 ms. The database returned each pair in position order. |
| SRC-011 documentation | Verified | README.md line 3 and docs/audit/readers.md line 6 match the observations. The generated report matched byte for byte. The fixture and saved results matched the planning baseline. |

The proposal, task group 4 and sources delta agree. The requirements index retains the older title and links to the correct delta. The lead's decision in comment 5 applies. “No store change and no fractional start times.” The configuration table stayed unchanged.

## Behavioral checks

`nice -n 10 uv run --offline pytest -q tests/test_cli_show.py::test_src_011_teams tests/test_cli_show.py::test_src_011_boundaries tests/test_cli_show.py::test_src_011_whisper_sub_millisecond_starts` passed all 11 cases. Each test exercises the real CLI with a temporary store and the hash embedder.

`nice -n 10 uv run --offline pytest -q bench/test_readers.py::test_saved_results` passed. The readers audit in check mode exited zero. Its saved Teams comparison shows 0 against 0.25. `nice -n 10 uv run --offline --frozen ruff check .` passed. Strict OpenSpec validation passed all 27 items.

nice -n 10 uv run --offline --frozen pytest -q: 4163 passed, 5 deselected, 1 expected failure. The focused reader and CLI suite passed all 653 tests.

`git diff --exit-code 0b94114481ff1ee985a5c2056b8df7ee4342933e HEAD -- bench/results/readers tests/fixtures/exports` returned zero. The baseline comparison showed no schema or configuration changes. The README gained one sentence.

## Whisper precision

The lead set the scope in ticket 201, comment 17. “Does not count: digits beyond double precision, and times over 99 hours, as long as the text is kept.” Comment 16 specifies the implementation. “Remove `Decimal` and `parse_float` from the Whisper reader.” The reader uses plain JSON floats and floors the original start.

An offline Python probe called `parse_transcript_bytes` on the same synthetic JSON with the current reader and the reader from main. All 14 inputs retained both texts in order.

| Start in seconds | Observed first start |
| --- | --- |
| 0 and 0.001 | 0 and 0 |
| 0.9995 and 1.0005 | 0 and 1 |
| 1.9995 and 2.0005 | 1 and 2 |
| Closest floats below 1 and 2 | 0 and 1 |
| 356399.999, 356400 and 356400.001 | 356399, 356400 and 356400 |
| 360000 | 360000 |
| 0.99999999999999999999 | 1 |
| 1e999999999999999999999 | Empty. The next segment retained 356510. |

Main gave 1 and 2 for 0.9995 and 1.9995. This reproduced the defect behind the product change. The extreme exponent regression also returned [None, 7] from the store.

## Artifacts and links

GSD verified all four artifacts. Its link scan found the Teams fixture directly. Two indirect links required manual tracing.

| Link | Verified data flow |
| --- | --- |
| Teams fixture to display | tests/test_cli_show.py lines 50–65 pass the fixture to the reader and ingest, then use the stored meeting ID for show. |
| Reader to database | src/mnv/store.py lines 442–451 insert the utterance start. The test queries the same column at lines 32–36 and compares the returned numbers. |
| Generator to report | bench/test_readers.py line 105 compares the report with the output of bench/readers_report.py directly. |

No unresolved markers, stubs, deferred checks or human checks surfaced. No shell probes were declared. No gaps remain.
