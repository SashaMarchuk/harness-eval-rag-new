---
phase: 96-webvtt-sub-second-times
verified: 2026-12-29T01:02:31Z
status: gaps_found
score: 3/4 must-haves verified
covered_files:
  - ".planning/phases/96-webvtt-sub-second-times/96-01-PLAN.md"
  - ".planning/phases/96-webvtt-sub-second-times/96-01-SUMMARY.md"
  - "README.md"
  - "bench/readers_report.py"
  - "docs/audit/readers.md"
  - "openspec/changes/ranking-for-every-language/proposal.md"
  - "openspec/changes/ranking-for-every-language/specs/sources/spec.md"
  - "openspec/changes/ranking-for-every-language/tasks.md"
  - "tests/test_cli_show.py"
covered_digest: "v4:sha256:2647b8aa4c19a5d01be93276c83d48231541977d21f2e8b54fa98c8de92b18e1"
behavior_unverified: 0
overrides_applied: 0
gaps:
  - truth: "SRC-011 across all readers"
    status: failed
    reason: "Whisper starts at 0.9995 and 1.9995 yielded 1 and 2 in both the reader and the store."
    artifacts:
      - path: src/mnv/ingest.py
        issue: "_json_ms rounds to the nearest millisecond before _merge_cues floors the result."
    missing:
      - "Use the original start for whole-second conversion and test the half-millisecond boundary."
---

# Phase 96 verification

**Phase goal** SRC-011 in the sources delta. Ticket 201 comment 5 supersedes the roadmap title and historical decisions. The lead said “No store change and no fractional start times.”

**Status** gaps_found. Initial verification.

## Observable truths

| Check | Verdict | Evidence |
| --- | --- | --- |
| SRC-011 across readers | FAILED | Whisper input 1.9995 became 2. The stored start was 2. |
| SRC-011 Teams | VERIFIED | The original fixture at 250 ms and a temporary copy at 251 ms both produced 0 and the first show line began with `1 00:00:00 `. |
| SRC-011 scenario 2 | VERIFIED | WebVTT, SRT and Whisper each yielded [0, 1] at [0.999, 1.999] and [1, 2] one millisecond later. Each ordered database query matched. |
| SRC-011 documentation and audit | VERIFIED | README paragraph one and audit line six match the decision. The generated report matched byte for byte. Saved results and fixtures matched the baseline. |

## Artifacts and links

GSD verified all four artifacts. The sources delta has both scenarios. Proposal and task group 4 cite the corrected rule. The test file has active CLI and SQL checks. README and the audit each gained one sentence. The configuration table and product code stayed unchanged.

| From | To | Evidence |
| --- | --- | --- |
| tests/test_cli_show.py | tests/fixtures/exports/teams.vtt | The test reads the original export and sends that path to ingest. |
| tests/test_cli_show.py | src/mnv/store.py | The test imports STORE_FILE. The helper queries utterances.start_seconds in position order from the temporary DuckDB file. |
| bench/readers_report.py | docs/audit/readers.md | The verification command compares the render output with the checked-in report. |

The literal link scanner found one of three paths. The import and the shell comparison establish the two indirect links. The database query and the CLI output confirm the data flow.

## Behavioral checks

`nice -n 10 uv run --offline pytest tests/test_cli_show.py::test_src_011_teams tests/test_cli_show.py::test_src_011_boundaries -v` passed all eight cases.

An independent probe used `nice -n 10 uv run --offline python -c` with `parse_txt(json.dumps({"segments":[{"start":x,"end":3,"text":"Hi"}]}))`. Each input selected Whisper.

| Input seconds | 0.999 | 0.9994 | 0.9995 | 0.9999 | 1.000 | 1.999 | 1.9994 | 1.9995 | 1.9999 | 2.000 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Observed | 0 | 0 | 1 | 1 | 1 | 1 | 1 | 2 | 2 | 2 |

A separate temporary JSON file used two distinct speakers with starts of 0.9995 and 1.9995. The reader returned [1, 2]. CLI ingest with the hash embedder succeeded. `SELECT start_seconds FROM utterances ORDER BY position` returned [(1,), (2,)].

The input passes the numeric checks at src/mnv/ingest.py:746–761. The conversion at line 761 rounds before the division at line 667. SRC-005 accepts JSON segments. The sources and ingest specs give no three-decimal restriction. SRC-007 uses cue times for merging. The probe used separate speakers to isolate start conversion.

## Probe execution

- `nice -n 10 uv run --offline pytest tests/test_cli_show.py tests/test_cli_ingest.py tests/test_ingest*.py tests/test_reader*.py -q` passed 650 tests.
- `nice -n 10 uv run --offline pytest -q` finished with 4,160 passed, five deselected and one expected failure.
- `nice -n 10 uv run --offline --with webvtt-py==0.5.1 --with pysrt==1.1.2 --with srt==3.5.3 python bench/readers.py --check` passed. The historical Teams comparison still records 0 against 0.25.
- `nice -n 10 uv run --offline python bench/readers_report.py | diff -u docs/audit/readers.md -` produced no differences.
- `git diff --exit-code 89911372 HEAD -- bench/results/readers tests/fixtures/exports src` returned zero.
- `nice -n 10 uv run --offline ruff check .` passed. `nice -n 10 openspec validate --all --strict` passed all 27 items.

## Requirements coverage

Plan 96-01 covers SRC-011, the sole phase requirement. Both named scenarios pass. The general rule fails for valid Whisper starts just before a whole second.

### Decision Coverage

Decision coverage verify (warning): could not parse decisions — possible format mismatch. Check the formatting of the CONTEXT.md decisions block (accepted forms: `- **D-NN:** text`, `- **D4-NN:** text` (phase-prefixed), `- **D-NN — title** body`).

Manual review confirmed that comment 5 replaces the historical entries.

### Test Quality Audit

| Test file | Linked requirement | Active | Skipped | Circular | Assertion level | Verdict |
| --- | --- | --- | --- | --- | --- | --- |
| tests/test_cli_show.py | SRC-011 | 8 | 0 | 0 | Behavioral | Both scenarios covered |

The assertions use literal expected values. The new tests stop at millisecond precision. The independent probe exposes the missing case.

### Anti-patterns

No debt markers, disabled regressions or stubs in the changed files.

### Human verification

None. The gap is reproducible locally.

### Gaps summary

Whisper rounds starts up at the half-millisecond boundary. The reader and store both retain the later second. No later phase covers this gap.
