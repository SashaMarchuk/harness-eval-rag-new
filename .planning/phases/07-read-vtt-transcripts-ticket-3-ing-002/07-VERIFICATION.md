---
phase: 07-read-vtt-transcripts-ticket-3-ing-002
verified: 2026-12-05T21:38:18Z
status: gaps_found
score: 17/18 must-haves verified
covered_files:
  - ".planning/phases/07-read-vtt-transcripts-ticket-3-ing-002/07-01-PLAN.md"
  - ".planning/phases/07-read-vtt-transcripts-ticket-3-ing-002/07-01-SUMMARY.md"
  - "data/2026-11-17-incident-retro.vtt"
  - "pyproject.toml"
  - "src/mnv/ingest.py"
  - "tests/test_ingest_vtt.py"
  - "uv.lock"
covered_digest: "v4:sha256:2ba16e85aee8cb38390038591a45737eaf30c5066387c2bb4ce1bf0dd5d98818"
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: human_needed
  previous_score: 18/18
  gaps_closed: []
  gaps_remaining: []
  regressions:
    - "Ticket 3 criterion 1 (entry point half): the earlier run marked it verified as 'same entry point style'; read against the criterion wording it is not met (no code change since)"
overrides:
  - must_have: "MUST NOT invent or carry over a speaker for a cue that has no voice tag: no reuse of the previous cue's speaker and no name guessed from a `Name:` prefix in the cue text; such a cue gets UNKNOWN_SPEAKER and keeps its text, so search citations never attribute words to a person the transcript does not name"
    reason: "Explicit human acceptance (ticket 3, comment 14): tests/test_ingest_vtt.py::test_cue_without_voice_tag_is_unknown is accepted as the enforcing check for this prohibition."
    accepted_by: "SashaMarchuk"
    accepted_at: "2026-12-05"
  - must_have: "MUST NOT send transcript content outside the process or add a third-party parser: parse_vtt and read_vtt use only the standard library (html, os, pathlib, re), make no network call, and pyproject.toml and uv.lock stay unchanged"
    reason: "Explicit human acceptance (ticket 3, comment 14): the import list in src/mnv/ingest.py and the unchanged pyproject.toml and uv.lock, reviewed by hand, are accepted as enough."
    accepted_by: "SashaMarchuk"
    accepted_at: "2026-12-05"
gaps:
  - truth: "Ticket 3 criterion 1 (entry point half): a .vtt file is ingested through the same entry point as .txt"
    status: failed
    reason: "There is no shared entry point. .txt goes through read_txt(path) / read_txt_dir(folder); .vtt goes through a separate read_vtt(path). Passing the .vtt sample to read_txt returns Transcript(title=None, utterances=[]) with no error, and read_txt_dir('data') skips the .vtt file. The result-structure half of the criterion is met (see C1a)."
    artifacts:
      - path: "src/mnv/ingest.py"
        issue: "read_txt (line 51) and read_txt_dir (lines 55-57, suffix == '.txt' only) do not accept .vtt; read_vtt (line 122) is a second, separate entry point"
    missing:
      - "One entry point that takes both a .txt and a .vtt path and returns Transcript (for example a reader that picks parse_txt or parse_vtt by file suffix), plus a test that the .vtt sample goes through it and gives the same structure as .txt"
      - "OR, if the separate read_vtt is the intended design (plan decision S4 moves folder reading to IDX-001), record an owner override for this criterion in this frontmatter"
human_verification:
  - test: "Flagged prohibition X1 (test tier, no check descriptor): confirm that a cue without a voice tag never gets an invented or carried-over speaker."
    expected: "tests/test_ingest_vtt.py::test_cue_without_voice_tag_is_unknown passes (it did in this run). src/mnv/ingest.py:113-119 takes the speaker only from VOICE_RE on the same cue and falls back to UNKNOWN_SPEAKER."
    why_human: "unverified-prohibition — human review recommended. `check prohibition-enforcement` returned status unverified, flagged, located false (no check descriptor). An override does not turn a test-tier prohibition green; the recorded owner acceptance is noted as context only. The verifier verdict (holds) is non-authoritative."
  - test: "Flagged prohibition X2 (test tier, no check descriptor): confirm the reader stays in-process and adds no third-party parser."
    expected: "src/mnv/ingest.py:6-10 imports only html, os, re, dataclasses, pathlib; no socket/urllib/http/subprocess use; `git diff --exit-code main -- pyproject.toml uv.lock` exits 0 (it did in this run)."
    why_human: "unverified-prohibition — human review recommended. `check prohibition-enforcement` returned status unverified, flagged, located false. No suite test enforces it. The verifier verdict (holds) is non-authoritative."
---

# Phase 7: Read .vtt transcripts (ticket 3, ING-002) Verification Report

**Phase Goal:** ING-002 (Read WebVTT transcripts) holds — see openspec/changes/add-search-core/specs/ingest/spec.md (lines 10-15)
**Verified:** 2026-12-05T21:38:18Z
**Status:** gaps_found
**Re-verification:** Yes, of an earlier report (status human_needed, 18/18) that had no `gaps:` section, so all must-haves were checked in full. Its `overrides:` block is carried forward unchanged. The entry-point criterion changed from verified to failed; the code did not change.

Requirement text is not restated here (project CLAUDE.md). ING-002 clauses are referred to by short label; the authoritative text is in the spec file.

## Commands run by the verifier

| Command | Result |
| ------- | ------ |
| `uv run pytest` | `76 passed in 0.05s` |
| `uv run ruff check .` | `All checks passed!` (exit 0) |
| `uv run pytest -q tests/test_ingest_txt.py` | `17 passed in 0.01s` |
| `uv run pytest -v tests/test_ingest_vtt.py::test_cue_without_voice_tag_is_unknown ::test_several_speakers_and_text ::test_incident_retro_scenario ::test_same_shape_as_txt ::test_voice_tag_speaker_and_text` | `5 passed` |
| `uv run pytest --collect-only -q tests/test_ingest_vtt.py` | `34 tests collected` |
| `git diff --stat main...HEAD -- . ':!.planning'` | only `src/mnv/ingest.py` (+69/-1) and `tests/test_ingest_vtt.py` (+446) |
| `git diff main -- src/ \| grep '^-'` | only removed line is the old module docstring |
| `git diff --exit-code main -- pyproject.toml uv.lock` | exit 0 |
| `git diff --exit-code main -- openspec tests/test_ingest_txt.py` | exit 0 |
| `uv run python -c "...read_txt('data/2026-11-17-incident-retro.vtt'); read_txt_dir('data'); read_vtt(...)"` | `read_txt(vtt): Transcript(title=None, utterances=[])`; `read_txt_dir(data): ['2026-11-03-weekly-sync.txt', '2026-11-10-product-review.txt']`; `read_vtt`: `Transcript None 6 Utterance(speaker='Priya', start_seconds=4, ...)` |
| `gsd_run query verify.artifacts 07-01-PLAN.md` | 2/2 passed, exit 0 |
| `gsd_run query verify.key-links 07-01-PLAN.md` | 2/2 verified, exit 0 |
| `gsd_run query verify.commits 99f911d 897271e c674877 8ebb537 96bf738 e71342f` | exit 0 |
| `gsd_run check prohibition-enforcement --json '{"prohibition":{...X1...}}'` | `status: unverified, flagged: true, located: false` |
| `gsd_run check prohibition-enforcement --json '{"prohibition":{...X2...}}'` | `status: unverified, flagged: true, located: false` |
| `gsd_run query roadmap.analyze` | phases 1, 2, 3, 7 only; no phase after 7 |

## Goal Achievement

### ING-002 requirement and scenario

| # | ING-002 item (spec.md:10-15) | Status | Evidence |
| - | ---------------------------- | ------ | -------- |
| R1 | Scenario (spec.md:13-15) | ✓ VERIFIED | `test_incident_retro_scenario` passed; direct `read_vtt` run printed `speaker='Priya', start_seconds=4`. |
| R2 | Start-time clause (spec.md:11) | ✓ VERIFIED | src/mnv/ingest.py:105-111; `test_start_time_truncates_and_short_form` in the 76 passed. |
| R3 | Voice-tag speaker clause (spec.md:11) | ✓ VERIFIED | src/mnv/ingest.py:113-114; `test_voice_tag_speaker_and_text`, `test_several_speakers_and_text` passed. |
| R4 | Ordering clause (spec.md:11) | ✓ VERIFIED | src/mnv/ingest.py:88-97 appends in block order, no sort; `test_cue_order_kept_and_equal_starts` in the 76 passed. |
| R5 | Untagged-cue clause (spec.md:11) | ✓ VERIFIED | src/mnv/ingest.py:60, :119; `test_cue_without_voice_tag_is_unknown` passed. |

### Ticket 3 acceptance criteria (current working brief)

| # | Criterion | Status | Evidence |
| - | --------- | ------ | -------- |
| C1a | `.vtt` yields the same result structure as `.txt` | ✓ MET | `test_same_shape_as_txt` passed: `parse_vtt(vtt) == parse_txt(txt) == expected` and `read_vtt(meeting.vtt) == read_txt(meeting.txt)`; every utterance has int start, non-empty str speaker and text. |
| C1b | `.vtt` is ingested through the **same entry point** as `.txt` | ✗ NOT MET (BLOCKER) | No shared entry point exists. `read_txt` on the .vtt sample silently returns `Transcript(title=None, utterances=[])`; `read_txt_dir('data')` lists only the two .txt files (src/mnv/ingest.py:56, `p.suffix == ".txt"`). The .vtt goes through a separate function, `read_vtt` (:122). The earlier report softened this to "same entry point style"; the criterion says "same entry point". No later roadmap phase covers it (only phases 1, 2, 3, 7 exist; IDX-001 has no phase), so it is not deferred. |
| C2 | `<v Name>text</v>` gives speaker `Name`, text `text`, no markup | ✓ MET | `test_voice_tag_speaker_and_text` passed (closed and unclosed forms give `Utterance("Name", 1, "text")`); tags removed by `TAG_RE.sub` (:116). |
| C3 | Cue with no `<v>` tag: no invented or carried-over speaker; speaker as ING-002 defines | ✓ MET | `tests/test_ingest_vtt.py::test_cue_without_voice_tag_is_unknown` passed: untagged cue gives `Utterance("Unknown", 5, "No voice here")`; after a `<v Priya>` cue, a cue `Omar: I think so.` gives `Unknown` (no carry-over, no `Name:` guess). Spec ING-002 wins over the ticket's "like txt" wording. |
| C4 | Reader stays in-process; no third-party parser; pyproject.toml and uv.lock unchanged | ✓ MET | Imports at src/mnv/ingest.py:6-10: `html`, `os`, `re`, `dataclasses`, `pathlib` (all stdlib). No socket/urllib/http/subprocess in the file. `git diff --exit-code main -- pyproject.toml uv.lock` exit 0; `dependencies = []`. |
| C5 | Check: test with several speakers | ✓ MET | `test_several_speakers_and_text` (Anna, Marco, Lena) and `test_incident_retro_scenario` (Priya, Omar, Priya, Omar, Anna, Priya) passed. |
| C6 | Check: existing txt tests pass | ✓ MET | `uv run pytest -q tests/test_ingest_txt.py` → 17 passed; tests/test_ingest_txt.py unchanged vs main (exit 0); txt functions unchanged (only the docstring line removed). |

C3 and C4 are met on deterministic evidence I ran. The matching plan prohibitions X1 and X2 are a separate check with a stricter rule and stay flagged (see Prohibitions). One result does not change the other.

### Plan must-have truths (07-01-PLAN.md, beyond the rows above)

| # | Truth | Status | Evidence |
| - | ----- | ------ | -------- |
| P1 | Fractional cue starts truncated to int | ✓ VERIFIED | `test_start_time_truncates_and_short_form`; in 76 passed. |
| P2 | Research assumptions A1-A6 pinned by named tests | ✓ VERIFIED | `test_header_is_optional`, `test_whitespace_only_line_separates_cues`, `test_several_voices_in_one_cue_give_one_utterance`, `test_multiline_text_and_settings`, `test_empty_cue_skipped_and_nameless_voice`, `test_timestamp_not_range_checked`; in 76 passed. |
| P3 | Edges: adjacency, empty input, ordering | ✓ VERIFIED | `test_adjacent_cues_stay_separate`, `test_empty_and_header_only_input`, `test_cue_order_kept_and_equal_starts`; in 76 passed. |
| P4 | Crafted 20k-30k char lines parse in under 1 s | ✓ VERIFIED | `test_adversarial_lines_are_fast` (8 cases), `test_long_timing_lines_are_fast`; in 76 passed. |
| P5 | BOM stripped; invalid UTF-8 raises | ✓ VERIFIED | `test_bom_is_stripped`, `test_invalid_utf8_raises`; in 76 passed. |
| P6 | Suite and lint green; no skip/xfail markers | ✓ VERIFIED | 76 passed (plan said 74; review fix 96bf738 added 2 tests). Ruff clean. The only `skip` grep hit (line 433) is a comment word, not a marker. |

**Score:** 17/18 truths verified (0 present, behavior-unverified). Failed: C1b.

### Prohibitions (07-01-PLAN.md must_haves.prohibitions)

| # | Prohibition | Tier | Disposition | Non-authoritative verifier evidence |
| - | ----------- | ---- | ----------- | ----------------------------------- |
| X1 | No invented or carried-over speaker for an untagged cue | test | unverified, flagged (fail-closed) | `check prohibition-enforcement`: `located: false`, no check descriptor. Named test passes; code at :113-119 uses only the same cue's tag. Verdict: holds. |
| X2 | No content leaves the process; no third-party parser | test | unverified, flagged (fail-closed) | `check prohibition-enforcement`: `located: false`. Stdlib-only imports; deps unchanged vs main. Verdict: holds. |

### Overrides: why none were applied

The frontmatter `overrides:` block names X1 and X2. I did not apply either one, and `overrides_applied` is 0.

- Overrides apply to a truth, artifact or key link that would be FAILED or UNCERTAIN. X1 and X2 are prohibitions, not truths. Neither is FAILED; both are flagged-unverified.
- A test-tier prohibition with no wired, fail-first-proven check is "never green". The deterministic producer returned `unverified, flagged` for both.
- The override reference states that overrides do not suppress `human_needed` items. A flagged prohibition is a human-verification item.
- The owner acceptance is kept in the frontmatter as a record and cited as context in the human items. The flags stay until the prohibition-enforcement producer can locate a wired check and prove it fail-first. Its supported check kinds today are `node-test` and `lint-rule` (eslint); neither fits this pytest repository, so there is no ready route to clear them here.

### Required Artifacts

| Artifact | Expected | Status | Details |
| -------- | -------- | ------ | ------- |
| `src/mnv/ingest.py` | WebVTT reader next to unchanged txt reader | ✓ VERIFIED | 123 lines; exports `UNKNOWN_SPEAKER`, `CUE_TIMING_RE`, `VOICE_RE`, `TAG_RE`, `parse_vtt`, `read_vtt`; imported by tests. |
| `tests/test_ingest_vtt.py` | ING-002 tests | ✓ VERIFIED | 446 lines; 34 collected; all pass. |
| `data/2026-11-17-incident-retro.vtt` | Spec sample | ✓ VERIFIED | Unchanged; read by the scenario test. |

### Key Link Verification

| From | To | Via | Status | Details |
| ---- | -- | --- | ------ | ------- |
| tests/test_ingest_vtt.py | src/mnv/ingest.py | `from mnv.ingest import (...)` | WIRED | verify.key-links: pattern found |
| tests/test_ingest_vtt.py | data/2026-11-17-incident-retro.vtt | `DATA_DIR / "2026-11-17-incident-retro.vtt"` | WIRED | verify.key-links: pattern found |
| txt entry point (`read_txt` / `read_txt_dir`) | `parse_vtt` | — | NOT_WIRED | No caller dispatches .vtt; see C1b. |

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
| -------- | ------------- | ------ | ------------------ | ------ |
| `read_vtt` | `Transcript.utterances` | file → `parse_vtt` → `_cue_to_utterance` | Yes (6 utterances from the real sample) | ✓ FLOWING |
| `read_txt` given a .vtt path | `Transcript.utterances` | `parse_txt` on WebVTT text | No (empty list, no error) | ✗ DISCONNECTED for .vtt |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
| -------- | ------- | ------ | ------ |
| Spec scenario on the real file | `read_vtt('data/2026-11-17-incident-retro.vtt')` | 6 utterances, first `Priya`, 4 | ✓ PASS |
| .vtt through the txt single-file entry point | `read_txt('data/2026-11-17-incident-retro.vtt')` | `Transcript(title=None, utterances=[])` | ✗ FAIL |
| .vtt through the txt folder entry point | `read_txt_dir('data')` | only the 2 .txt files | ✗ FAIL |
| Ticket tests | 5 named tests | 5 passed | ✓ PASS |

### Probe Execution

No probes declared in PLAN or SUMMARY; no `scripts/*/tests/probe-*.sh` in the repo. Skipped.

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
| ----------- | ----------- | ----------- | ------ | -------- |
| ING-002 | 07-01-PLAN.md | Read WebVTT transcripts — openspec/changes/add-search-core/specs/ingest/spec.md | ✓ SATISFIED | Rows R1-R5 |

ING-002 itself is satisfied. The gap is in the ticket's entry-point criterion, which the spec does not state. Orphaned requirements: none.

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
| ---- | ---- | ------- | -------- | ------ |
| src/mnv/ingest.py, tests/test_ingest_vtt.py | — | TBD/FIXME/XXX/TODO/HACK | none found | — |
| src/mnv/ingest.py | 51-52 | `read_txt` on a .vtt returns an empty transcript with no error | ⚠️ Warning | A caller who uses the txt entry point for a .vtt gets silent data loss; part of gap C1b |
| 07-01-SUMMARY.md, 07-01-PLAN.md | — | Stale counts (74 passed / 32 collected; actual 76 / 34) | ℹ️ Info | Documentation only |

### Human Verification Required

### 1. Flagged prohibition X1 — no invented speaker

**Test:** Review `test_cue_without_voice_tag_is_unknown` and src/mnv/ingest.py:113-119, or add a check descriptor to the plan prohibition.
**Expected:** An untagged cue gets `Unknown`, never the previous speaker or a `Name:` guess. The test passed in this run.
**Why human:** unverified-prohibition — human review recommended. Test tier, no check descriptor, producer returned `located: false`.

### 2. Flagged prohibition X2 — stdlib only, no network

**Test:** Review src/mnv/ingest.py:6-10 and `git diff --exit-code main -- pyproject.toml uv.lock`.
**Expected:** Only stdlib imports; dependency files unchanged. Both hold in this run.
**Why human:** unverified-prohibition — human review recommended. No suite test enforces it.

### Gaps Summary

One blocker. Ticket criterion 1 asks that a `.vtt` file be ingested through the same entry point as `.txt`. The code has two separate entry points, `read_txt` and `read_vtt`. The txt entry points do not accept a `.vtt`: `read_txt` silently returns an empty transcript and `read_txt_dir` skips the file. The result structure is the same, so half of the criterion is met.

**This looks intentional.** Plan decision S4 put folder reading of `.vtt` into IDX-001, and the plan's own copy of the ticket did not mention a shared entry point. If the owner accepts separate `read_txt` / `read_vtt` functions, add this to the frontmatter and re-run verification:

```yaml
overrides:
  - must_have: "Ticket 3 criterion 1 (entry point half): a .vtt file is ingested through the same entry point as .txt"
    reason: "{why separate read_txt / read_vtt is acceptable, e.g. the shared dispatch lands with IDX-001}"
    accepted_by: "{name}"
    accepted_at: "{ISO timestamp}"
```

Everything else holds. ING-002 and its scenario are verified. Criteria 2-4 and the check list are met with passing tests and a clean dependency diff. The suite (76) and ruff are green. The two plan prohibitions stay flagged-unverified under the fail-closed rule. The recorded owner overrides do not clear them, because overrides do not apply to flagged prohibitions.

---

_Verified: 2026-12-05T21:38:18Z_
_Verifier: Claude (gsd-verifier)_
