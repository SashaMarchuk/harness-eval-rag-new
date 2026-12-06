---
phase: 07-read-vtt-transcripts-ticket-3-ing-002
verified: 2026-12-05T21:46:30Z
status: gaps_found
score: 20/23 must-haves verified
covered_files:
  - ".planning/phases/07-read-vtt-transcripts-ticket-3-ing-002/07-01-PLAN.md"
  - ".planning/phases/07-read-vtt-transcripts-ticket-3-ing-002/07-01-SUMMARY.md"
  - "data/2026-11-17-incident-retro.vtt"
  - "pyproject.toml"
  - "src/mnv/ingest.py"
  - "tests/test_ingest_txt.py"
  - "tests/test_ingest_vtt.py"
  - "uv.lock"
covered_digest: "v4:sha256:2482cf512317db5d634d723eb9b9ee95dce9e63a31af87eee7636283719b8c00"
behavior_unverified: 0
overrides_applied: 2
overrides:
  - must_have: "MUST NOT invent or carry over a speaker for a cue that has no voice tag: no reuse of the previous cue's speaker and no name guessed from a `Name:` prefix in the cue text; such a cue gets UNKNOWN_SPEAKER and keeps its text, so search citations never attribute words to a person the transcript does not name"
    reason: "Explicit human acceptance (ticket 3, comment 14): tests/test_ingest_vtt.py::test_cue_without_voice_tag_is_unknown is accepted as the enforcing check for this prohibition."
    accepted_by: "SashaMarchuk"
    accepted_at: "2026-12-05"
  - must_have: "MUST NOT send transcript content outside the process or add a third-party parser: parse_vtt and read_vtt use only the standard library (html, os, pathlib, re), make no network call, and pyproject.toml and uv.lock stay unchanged"
    reason: "Explicit human acceptance (ticket 3, comment 14): the import list in src/mnv/ingest.py and the unchanged pyproject.toml and uv.lock, reviewed by hand, are accepted as enough."
    accepted_by: "SashaMarchuk"
    accepted_at: "2026-12-05"
re_verification:
  previous_status: gaps_found
  previous_score: 17/18
  gaps_closed: []
  gaps_remaining:
    - "Old gap C1b ('a .vtt file is ingested through the same entry point as .txt') is replaced by the new brief's criterion 3 (read_transcript dispatcher). Still not met: no code change since the previous run."
  regressions: []
gaps:
  - truth: "Ticket 3 criterion 3: read_transcript(path) exists in src/mnv/ingest.py; it uses read_txt for .txt and read_vtt for .vtt, and raises ValueError for any other suffix"
    status: failed
    reason: "read_transcript does not exist. `grep -rn read_transcript src tests` finds nothing; `uv run python -c \"import mnv.ingest as m; print(hasattr(m,'read_transcript'))\"` prints False. src/mnv/ingest.py has no ValueError and no suffix dispatch (the only `suffix` use is read_txt_dir, line 56, `.txt` only)."
    artifacts:
      - path: "src/mnv/ingest.py"
        issue: "Only separate entry points read_txt (line 51), read_txt_dir (line 55) and read_vtt (line 122); no read_transcript"
    missing:
      - "def read_transcript(path) in src/mnv/ingest.py: suffix .txt -> read_txt(path), suffix .vtt -> read_vtt(path), any other suffix -> raise ValueError"
  - truth: "Ticket 3 criterion 4: an equivalent .txt and .vtt file give the same result shape through read_transcript (a test must exist)"
    status: failed
    reason: "No test calls read_transcript (the function does not exist). test_same_shape_as_txt (tests/test_ingest_vtt.py:140-163) proves equal results through read_vtt and read_txt, not through read_transcript, so it does not satisfy this criterion."
    artifacts:
      - path: "tests/test_ingest_vtt.py"
        issue: "No test exercises read_transcript on equivalent .txt and .vtt files"
    missing:
      - "A test that writes equivalent meeting.txt and meeting.vtt files and asserts read_transcript(txt) == read_transcript(vtt) (Transcript/Utterance shape)"
  - truth: "Ticket 3 criterion 5: a test that read_transcript raises ValueError for an unsupported suffix"
    status: failed
    reason: "No such test. `grep -n ValueError tests/*.py` finds nothing."
    artifacts:
      - path: "tests/test_ingest_vtt.py"
        issue: "No pytest.raises(ValueError) test for read_transcript"
    missing:
      - "A test such as read_transcript(tmp_path / 'meeting.srt') under pytest.raises(ValueError)"
audit_acknowledged:
  milestone: v2.0
  at: 2026-12-06
  status: gaps_found
---

# Phase 7: Read .vtt transcripts (ticket 3, ING-002) Verification Report

**Phase Goal:** ING-002 (Read WebVTT transcripts) holds — see openspec/changes/add-search-core/specs/ingest/spec.md (lines 10-15). Ticket 3 acceptance criteria per the latest working brief (which replaces the earlier "same entry point" criterion).
**Verified:** 2026-12-05T21:46:30Z
**Status:** gaps_found
**Re-verification:** Yes. The previous report was gaps_found (17/18) with one gap (C1b, same entry point). The new brief turns that gap into three concrete criteria (3, 4, 5). The code has not changed since the previous run, so all three fail. All other items were re-checked in full and still hold.

Requirement text is not restated here (project CLAUDE.md). ING-002 clauses are referred to by spec line.

## Commands run by the verifier

| Command | Result |
| ------- | ------ |
| `uv run pytest -q` | `76 passed in 0.05s` |
| `uv run ruff check .` | `All checks passed!` (exit 0) |
| `uv run pytest -q tests/test_ingest_txt.py` | `17 passed in 0.01s` |
| `uv run pytest -v tests/test_ingest_vtt.py::test_cue_without_voice_tag_is_unknown ::test_voice_tag_speaker_and_text ::test_same_shape_as_txt ::test_several_speakers_and_text ::test_incident_retro_scenario` | `5 passed in 0.01s` (each PASSED) |
| `uv run pytest --collect-only -q tests/test_ingest_vtt.py` | `34 tests collected` |
| `grep -rn "read_transcript" src tests` | no output |
| `uv run python -c "import mnv.ingest as m; print(hasattr(m,'read_transcript'))"` | `False` |
| `grep -n "ValueError\|suffix" src/mnv/ingest.py tests/*.py` | only `src/mnv/ingest.py:56` (read_txt_dir, `p.suffix == ".txt"`) |
| `git diff --exit-code main -- pyproject.toml uv.lock` | exit 0 (no diff) |
| `git diff --exit-code main -- tests/test_ingest_txt.py` | exit 0 (no diff) |
| `git diff main -- src/mnv/ingest.py \| grep -E '^-[^-]'` | only `-"""Read plain-text meeting transcripts (ING-001).` (old docstring) |
| `git diff --stat main...HEAD -- . ':!.planning'` | only `src/mnv/ingest.py` (+69/-1) and `tests/test_ingest_vtt.py` (+446) |
| `gsd-tools query verify.artifacts 07-01-PLAN.md` | 2/2 passed, exit 0 |
| `gsd-tools query verify.key-links 07-01-PLAN.md` | 2/2 verified |
| `gsd-tools query roadmap.analyze` | phases 1, 2, 3, 7 only; no phase after 7 |

## Goal Achievement

### Ticket 3 acceptance criteria (latest working brief)

| # | Criterion | Status | Evidence |
| - | --------- | ------ | -------- |
| 1 | `<v Name>text</v>` gives speaker `Name`, text `text`, no tag markup | ✓ VERIFIED | `tests/test_ingest_vtt.py::test_voice_tag_speaker_and_text` (lines 132-137) PASSED: closed and unclosed forms both give `Utterance("Name", 1, "text")`. Code: src/mnv/ingest.py:113-114 (speaker from `VOICE_RE`), :116 (`TAG_RE.sub` removes tags). |
| 2 | Cue with no `<v>` tag gives no speaker (unknown); none invented or carried over | ✓ VERIFIED | `tests/test_ingest_vtt.py::test_cue_without_voice_tag_is_unknown` (lines 115-129) PASSED: untagged cue gives `Utterance("Unknown", 5, ...)`; after a `<v Priya>` cue, `Omar: I think so.` gives `Unknown` (no carry-over, no `Name:` guess). Code: src/mnv/ingest.py:60, :113-119 (speaker only from the same cue's tag, else `UNKNOWN_SPEAKER`). The value `Unknown` is the "unknown speaker" form that ING-002 requires (spec.md:11). |
| 3 | `read_transcript(path)` exists in src/mnv/ingest.py; `.txt` → `read_txt`, `.vtt` → `read_vtt`, other suffix → `ValueError` | ✗ FAILED (BLOCKER) | Function absent: grep finds no `read_transcript`; `hasattr(mnv.ingest, 'read_transcript')` → `False`; no `ValueError` in src/mnv/ingest.py. Only separate entry points exist: `read_txt` (:51), `read_txt_dir` (:55), `read_vtt` (:122). |
| 4 | Equivalent `.txt` and `.vtt` give the same result shape through `read_transcript` (test must exist) | ✗ FAILED (BLOCKER) | No test calls `read_transcript`. `test_same_shape_as_txt` (:140-163) passes, but it goes through `read_vtt` / `read_txt`, not `read_transcript`, so it does not meet this criterion. |
| 5 | Test that `read_transcript` raises `ValueError` for an unsupported suffix | ✗ FAILED (BLOCKER) | No such test: `grep -n ValueError tests/*.py` returns nothing. |
| 6 | `.vtt` reader in-process, no third-party parser; pyproject.toml and uv.lock unchanged vs main | ✓ VERIFIED | Imports at src/mnv/ingest.py:6-10: `html`, `os`, `re`, `dataclasses.dataclass`, `pathlib.Path` (all stdlib); no socket/urllib/http/subprocess. `git diff --exit-code main -- pyproject.toml uv.lock` → exit 0. |
| 7 | `read_txt_dir` unchanged; existing txt tests pass | ✓ VERIFIED | `git diff main -- src/mnv/ingest.py`: the only removed line is the old docstring; `read_txt_dir` (:55-57) is unchanged context. `tests/test_ingest_txt.py` unchanged vs main (exit 0); `uv run pytest -q tests/test_ingest_txt.py` → `17 passed`. |

### ING-002 requirement and scenario (supporting; not counted separately)

| # | ING-002 item | Status | Evidence |
| - | ------------ | ------ | -------- |
| R1 | Scenario (spec.md:13-15) | ✓ VERIFIED | `test_incident_retro_scenario` PASSED (first utterance `Priya`, 4). |
| R2 | Start time per cue (spec.md:11) | ✓ VERIFIED | src/mnv/ingest.py:105-111; `test_start_time_truncates_and_short_form` in the 76 passed. |
| R3 | Speaker from voice tag (spec.md:11) | ✓ VERIFIED | :113-114; `test_voice_tag_speaker_and_text`, `test_several_speakers_and_text` PASSED. |
| R4 | Cue order (spec.md:11) | ✓ VERIFIED | :88-97 appends in block order, no sort; `test_cue_order_kept_and_equal_starts` in the 76 passed. |
| R5 | Untagged cue speaker (spec.md:11) | ✓ VERIFIED | :60, :119; `test_cue_without_voice_tag_is_unknown` PASSED. |

### Plan must-have truths (07-01-PLAN.md)

| # | Truth (short) | Status | Evidence |
| - | ------------- | ------ | -------- |
| P1 | Spec scenario on the real file | ✓ VERIFIED | `test_incident_retro_scenario` PASSED. |
| P2 | Check 1: several speakers, exact speakers/starts/text | ✓ VERIFIED | `test_incident_retro_scenario`, `test_several_speakers_and_text` PASSED. |
| P3 | Check 2: untagged cue gets `Unknown`, no carry-over | ✓ VERIFIED | `test_cue_without_voice_tag_is_unknown` PASSED. |
| P4 | Check 3: equivalent .vtt/.txt equal via parse_*/read_vtt/read_txt | ✓ VERIFIED | `test_same_shape_as_txt` PASSED. (This is the plan's truth; it does not satisfy ticket criterion 4, which names `read_transcript`.) |
| P5 | Check 4: txt tests unchanged, 17 pass; txt functions unchanged | ✓ VERIFIED | diff exit 0; `17 passed`; only the docstring line removed. |
| P6 | Check 5: `<v Name>text</v>` and unclosed form | ✓ VERIFIED | `test_voice_tag_speaker_and_text` PASSED. |
| P7 | Fractional starts truncated to int | ✓ VERIFIED | `test_start_time_truncates_and_short_form` in the 76 passed. |
| P8 | Assumptions A1-A6 pinned by named tests | ✓ VERIFIED | `test_header_is_optional`, `test_whitespace_only_line_separates_cues`, `test_several_voices_in_one_cue_give_one_utterance`, `test_multiline_text_and_settings`, `test_empty_cue_skipped_and_nameless_voice`, `test_timestamp_not_range_checked`; in the 76 passed. |
| P9 | Edge: adjacent cues stay separate | ✓ VERIFIED | `test_adjacent_cues_stay_separate` in the 76 passed. |
| P10 | Edge: empty / header-only input | ✓ VERIFIED | `test_empty_and_header_only_input`, `test_empty_cue_skipped_and_nameless_voice` in the 76 passed. |
| P11 | Edge: ordering kept | ✓ VERIFIED | `test_cue_order_kept_and_equal_starts` in the 76 passed. |
| P12 | Crafted 20k-30k char lines under 1 s | ✓ VERIFIED | `test_adversarial_lines_are_fast` (8 cases), `test_long_timing_lines_are_fast` in the 76 passed. |
| P13 | BOM stripped; invalid UTF-8 raises | ✓ VERIFIED | `test_bom_is_stripped`, `test_invalid_utf8_raises` in the 76 passed. |
| P14 | Suite and lint green; no skip/xfail markers | ✓ VERIFIED | `76 passed` (plan said 74; review fix 96bf738 added 2 tests); ruff clean. The 3 `skip`/`xfail` grep hits in tests/test_ingest_vtt.py (lines 268, 363, 433) are two test names and one comment, not pytest markers (no `pytest.mark.skip`/`xfail`). |

### Prohibitions (07-01-PLAN.md must_haves.prohibitions)

| # | Prohibition | Tier | Status | Evidence |
| - | ----------- | ---- | ------ | -------- |
| X1 | No invented or carried-over speaker for an untagged cue | test | PASSED (override) | Override: test_cue_without_voice_tag_is_unknown accepted as the enforcing check — accepted by SashaMarchuk on 2026-12-05. The test PASSED in this run; code at :113-119 uses only the same cue's tag. |
| X2 | No content leaves the process; no third-party parser | test | PASSED (override) | Override: hand-reviewed import list plus unchanged pyproject.toml/uv.lock accepted — accepted by SashaMarchuk on 2026-12-05. Imports :6-10 stdlib only; deps diff exit 0. |

Transparency note: the deterministic `check prohibition-enforcement` producer still returns `unverified` (no check descriptor located) for both. The owner's recorded acceptance is applied as an override per the current brief, so neither is a human-verification item. This does not affect the status, which is gaps_found on criteria 3-5.

**Score:** 20/23 must-haves verified (0 present, behavior-unverified; 2 by override).
Counting rule: 7 ticket criteria + 14 plan truths + 2 plan prohibitions = 23. ING-002 rows R1-R5 support these and are not counted again. Failed: ticket criteria 3, 4, 5.

### Required Artifacts

| Artifact | Expected | Status | Details |
| -------- | -------- | ------ | ------- |
| `src/mnv/ingest.py` | WebVTT reader next to unchanged txt reader | ✓ VERIFIED (plan scope) | 123 lines; exports `UNKNOWN_SPEAKER`, `CUE_TIMING_RE`, `VOICE_RE`, `TAG_RE`, `parse_vtt`, `read_vtt`. Missing `read_transcript` required by ticket criterion 3. |
| `tests/test_ingest_vtt.py` | ING-002 tests | ✓ VERIFIED (plan scope) | 446 lines; 34 collected; all pass. No `read_transcript` tests (criteria 4, 5). |
| `data/2026-11-17-incident-retro.vtt` | Spec sample | ✓ VERIFIED | Unchanged; read by the scenario test. |

### Key Link Verification

| From | To | Via | Status | Details |
| ---- | -- | --- | ------ | ------- |
| tests/test_ingest_vtt.py | src/mnv/ingest.py | `from mnv.ingest import (...)` | WIRED | verify.key-links: pattern found |
| tests/test_ingest_vtt.py | data/2026-11-17-incident-retro.vtt | `DATA_DIR / "2026-11-17-incident-retro.vtt"` | WIRED | verify.key-links: pattern found |
| `read_transcript` | `read_txt` / `read_vtt` | suffix dispatch | NOT_WIRED | `read_transcript` does not exist (criterion 3). |

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
| -------- | ------------- | ------ | ------------------ | ------ |
| `read_vtt` | `Transcript.utterances` | file → `parse_vtt` → `_cue_to_utterance` | Yes (6 utterances from the real sample) | ✓ FLOWING |
| `read_transcript` | — | — | function absent | ✗ DISCONNECTED |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
| -------- | ------- | ------ | ------ |
| Ticket criteria 1, 2 and plan checks | 5 named tests via `uv run pytest -v` | 5 PASSED | ✓ PASS |
| `read_transcript` exists | `python -c "...hasattr(m,'read_transcript')"` | `False` | ✗ FAIL |
| Deps unchanged | `git diff --exit-code main -- pyproject.toml uv.lock` | exit 0 | ✓ PASS |

### Probe Execution

No probes declared in PLAN or SUMMARY; no `scripts/*/tests/probe-*.sh` in the repo. Skipped.

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
| ----------- | ----------- | ----------- | ------ | -------- |
| ING-002 | 07-01-PLAN.md | Read WebVTT transcripts — openspec/changes/add-search-core/specs/ingest/spec.md | ✓ SATISFIED | Rows R1-R5 |

ING-002 itself is satisfied. The gaps are in the ticket's `read_transcript` criteria, which the spec does not state. Orphaned requirements: none.

### Deferred Items

None. roadmap.analyze lists phases 1, 2, 3, 7 only; no later phase covers `read_transcript`.

### Advisory (New Scope, Unevidenced)

None.

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
| ---- | ---- | ------- | -------- | ------ |
| src/mnv/ingest.py, tests/test_ingest_vtt.py | — | TBD/FIXME/XXX/TODO/HACK | none found | — |
| src/mnv/ingest.py | 51-52 | `read_txt` on a `.vtt` returns an empty transcript with no error | ⚠️ Warning | Silent data loss for a caller who uses the wrong reader; the `read_transcript` dispatcher (criterion 3) is the fix |
| 07-01-SUMMARY.md, 07-01-PLAN.md | — | Stale counts (74 passed / 32 collected; actual 76 / 34) | ℹ️ Info | Documentation only |

### Human Verification Required

None. Both flagged prohibitions are covered by the owner's accepted overrides.

### Gaps Summary

Three gaps, one root cause: `read_transcript` does not exist in src/mnv/ingest.py.

1. **Criterion 3** — add `read_transcript(path)`: `.txt` → `read_txt`, `.vtt` → `read_vtt`, any other suffix → `ValueError`.
2. **Criterion 4** — add a test that equivalent `.txt` and `.vtt` files give equal results through `read_transcript`.
3. **Criterion 5** — add a test that `read_transcript` raises `ValueError` for an unsupported suffix.

Everything else holds. ING-002 and its scenario are verified. Criteria 1, 2, 6 and 7 are verified with passing tests and a clean dependency diff. The suite (76 passed) and ruff are green. The two plan prohibitions pass by the owner's recorded override.

---

_Verified: 2026-12-05T21:46:30Z_
_Verifier: Claude (gsd-verifier)_
