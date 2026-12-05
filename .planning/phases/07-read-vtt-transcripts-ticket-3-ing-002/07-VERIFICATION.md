---
phase: 07-read-vtt-transcripts-ticket-3-ing-002
verified: 2026-12-05T21:27:23Z
status: human_needed
score: 18/18 must-haves verified
covered_files:
  - ".planning/phases/07-read-vtt-transcripts-ticket-3-ing-002/07-01-PLAN.md"
  - ".planning/phases/07-read-vtt-transcripts-ticket-3-ing-002/07-01-SUMMARY.md"
  - "data/2026-11-17-incident-retro.vtt"
  - "src/mnv/ingest.py"
  - "tests/test_ingest_vtt.py"
covered_digest: "v4:sha256:242be5589ef1d96e7b18f8b3ee27acc030264586852b682ce71a26f75c6b311a"
behavior_unverified: 0
overrides_applied: 0
overrides:
  - must_have: "MUST NOT invent or carry over a speaker for a cue that has no voice tag: no reuse of the previous cue's speaker and no name guessed from a `Name:` prefix in the cue text; such a cue gets UNKNOWN_SPEAKER and keeps its text, so search citations never attribute words to a person the transcript does not name"
    reason: "Explicit human acceptance (ticket 3, comment 14): tests/test_ingest_vtt.py::test_cue_without_voice_tag_is_unknown is accepted as the enforcing check for this prohibition."
    accepted_by: "SashaMarchuk"
    accepted_at: "2026-12-05"
  - must_have: "MUST NOT send transcript content outside the process or add a third-party parser: parse_vtt and read_vtt use only the standard library (html, os, pathlib, re), make no network call, and pyproject.toml and uv.lock stay unchanged"
    reason: "Explicit human acceptance (ticket 3, comment 14): the import list in src/mnv/ingest.py and the unchanged pyproject.toml and uv.lock, reviewed by hand, are accepted as enough."
    accepted_by: "SashaMarchuk"
    accepted_at: "2026-12-05"
human_verification:
  - test: "Flagged prohibition 1 (test tier, no check descriptor): confirm that a cue without a voice tag never gets an invented or carried-over speaker."
    expected: "tests/test_ingest_vtt.py::test_cue_without_voice_tag_is_unknown passes (it did in this run) and you accept it as the enforcing check. Code: src/mnv/ingest.py:119 returns `speaker or UNKNOWN_SPEAKER`; the speaker comes only from VOICE_RE on the same cue (line 113)."
    why_human: "unverified-prohibition — human review recommended. The plan wrote this prohibition without a check descriptor (07-01-PLAN.md:345), so the prohibition-enforcement producer has no wired check to prove fail-first. The verifier verdict (holds) is non-authoritative."
  - test: "Flagged prohibition 2 (test tier, no check descriptor): confirm the reader stays in-process and adds no third-party parser."
    expected: "src/mnv/ingest.py:6-10 imports only html, os, re, dataclasses, pathlib; `git diff --exit-code 1be9fa5 -- tests/test_ingest_txt.py src/mnv/chunking.py src/mnv/__init__.py pyproject.toml uv.lock openspec` exits 0 (it did in this run)."
    why_human: "unverified-prohibition — human review recommended. No test in the suite enforces it; the evidence is a plan gate command and an import listing, not a wired fail-first check. The verifier verdict (holds) is non-authoritative."
---

# Phase 7: Read .vtt transcripts (ticket 3, ING-002) Verification Report

**Phase Goal:** ING-002 (Read WebVTT transcripts) holds — see openspec/changes/add-search-core/specs/ingest/spec.md (lines 10-15)
**Verified:** 2026-12-05T21:27:23Z
**Status:** human_needed
**Re-verification:** No — initial verification

Requirement text is not restated here (project CLAUDE.md). ING-002 clauses below are referred to by short label; the authoritative text is in the spec file.

## Commands run by the verifier

| Command | Result |
| ------- | ------ |
| `uv run pytest` | `76 passed in 0.04s` |
| `uv run ruff check .` | `All checks passed!` (exit 0) |
| `uv run pytest -q tests/test_ingest_txt.py` | `17 passed in 0.01s` |
| `uv run pytest -v tests/test_ingest_vtt.py -k "incident_retro or several_speakers or without_voice or voice_tag_speaker or same_shape"` | `5 passed, 29 deselected` |
| `uv run pytest --collect-only -q tests/test_ingest_vtt.py` | `34 tests collected` |
| `git diff main...HEAD -- src/` | only removed line: old module docstring (`-"""Read plain-text meeting transcripts (ING-001).`); all other lines are additions after `read_txt_dir` |
| `git diff --exit-code 1be9fa5 -- tests/test_ingest_txt.py src/mnv/chunking.py src/mnv/__init__.py pyproject.toml uv.lock openspec` | exit 0 |
| `git diff --exit-code main...HEAD -- openspec` | exit 0 (GSD did not edit openspec) |
| `gsd_run query verify.artifacts 07-01-PLAN.md` | 2/2 passed, exit 0 |
| `gsd_run query verify.key-links 07-01-PLAN.md` | 2/2 verified, exit 0 |
| `gsd_run query verify.commits 99f911d 897271e c674877 8ebb537 96bf738 e71342f` | all valid, exit 0 |
| `uv run python -c "...read_vtt('data/2026-11-17-incident-retro.vtt')..."` | `Transcript None 6 Utterance(speaker='Priya', start_seconds=4, text='This is the retro ...')` |

## Goal Achievement

### ING-002 requirement and scenario

| # | ING-002 item (spec.md:10-15) | Status | Evidence |
| - | ---------------------------- | ------ | -------- |
| R1 | Scenario "A WebVTT transcript is read" (data/2026-11-17-incident-retro.vtt, spec.md:13-15) | ✓ VERIFIED | `test_incident_retro_scenario` (tests/test_ingest_vtt.py:58) asserts first utterance speaker `Priya`, start 4, plus all 6 exact utterances; PASSED. Direct run of `read_vtt` printed `speaker='Priya', start_seconds=4`. |
| R2 | Start time taken from each cue | ✓ VERIFIED | src/mnv/ingest.py:105 (`CUE_TIMING_RE.fullmatch`), :111 (start seconds from h/m/s, fraction truncated). `test_start_time_truncates_and_short_form` (:166) gives `[4, 62, 3600, 24, 360001]`; PASSED. |
| R3 | Speaker from the `<v Speaker>` voice tag | ✓ VERIFIED | src/mnv/ingest.py:113-114 (`VOICE_RE.search`, unescaped and whitespace-collapsed). `test_voice_tag_speaker_and_text` (:132), `test_several_speakers_and_text` (:100), `test_classes_and_inline_tags` (:296); PASSED. |
| R4 | Utterances returned in cue order | ✓ VERIFIED | src/mnv/ingest.py:83-97 appends in block order, no sort. `test_cue_order_kept_and_equal_starts` (:319): out-of-order starts 10, 2, 2 stay in file order; PASSED. |
| R5 | Cue without a voice tag gets speaker `Unknown` | ✓ VERIFIED | src/mnv/ingest.py:60 (`UNKNOWN_SPEAKER = "Unknown"`), :119 (`speaker or UNKNOWN_SPEAKER`). `test_cue_without_voice_tag_is_unknown` (:115); PASSED. |

### Ticket 3 acceptance checks

| # | Ticket check | Status | Evidence |
| - | ------------ | ------ | -------- |
| C1 | `.vtt` ingested through the same entry point style and gives the same result structure as `.txt` | ✓ VERIFIED | `read_vtt(path)` (src/mnv/ingest.py:122-123) mirrors `read_txt(path)` (:51-52): same signature, same `utf-8-sig` decoding, same `parse_*` split. Both return `Transcript(title, list[Utterance])`. `test_same_shape_as_txt` (tests/test_ingest_vtt.py:140); PASSED. No extension-based dispatcher or `.vtt` folder reader: by plan decision S4 this belongs to IDX-001 (`mnv index <folder>` reads `.txt` and `.vtt`). The ticket check does not ask for one. |
| C2 | `<v Name>text</v>` gives speaker `Name`, text `text` without markup | ✓ VERIFIED | `test_voice_tag_speaker_and_text` (:132) asserts `Utterance("Name", 1, "text")` for closed and unclosed forms; PASSED. Tags stripped by `TAG_RE.sub` (src/mnv/ingest.py:116). |
| C3 | Cue without `<v>` handled per the requirement | ✓ VERIFIED | The spec (ING-002) says `Unknown`; the ticket assumed "no speaker like txt". The spec wins; code follows the spec (src/mnv/ingest.py:119). Consistency with txt: the txt reader skips a line with no speaker or empty speaker (src/mnv/ingest.py:44, `if not speaker or not body: continue`; `test_empty_speaker_or_text_skipped`, tests/test_ingest_txt.py:125). The two readers differ on purpose. Each follows its own requirement (ING-001 skips non-matching lines, ING-002 keeps the cue as `Unknown`). This is spec-conformant, not a gap. |
| C4 | Test: sample `.vtt` with several speakers gives expected speakers and text | ✓ VERIFIED | `test_incident_retro_scenario` (:58, real file: Priya, Omar, Priya, Omar, Anna, Priya with full text) and `test_several_speakers_and_text` (:100, Anna, Marco, Lena); PASSED. |
| C5 | Test: cue without `<v>` gives the spec-defined speaker | ✓ VERIFIED | `test_cue_without_voice_tag_is_unknown` (:115) asserts `Utterance("Unknown", 5, "No voice here")` and no carry-over or `Name:` guessing; PASSED. Also `test_full_sample_gives_expected_utterances` (:182), `test_empty_cue_skipped_and_nameless_voice` (:268). |
| C6 | Test: `.vtt` and equivalent `.txt` give the same result shape | ✓ VERIFIED | `test_same_shape_as_txt` (:140): `parse_vtt(vtt) == parse_txt(txt) == expected` and `read_vtt(tmp/meeting.vtt) == read_txt(tmp/meeting.txt)`; int start, non-empty str speaker and text; PASSED. |
| C7 | Existing txt tests pass; txt behaviour unchanged | ✓ VERIFIED | `uv run pytest -q tests/test_ingest_txt.py` → 17 passed. `git diff main...HEAD -- src/`: `parse_txt`, `read_txt`, `read_txt_dir`, `UTTERANCE_RE` untouched; only the docstring line changed. tests/test_ingest_txt.py unchanged vs main and vs 1be9fa5 (exit 0). |

### Plan must-have truths (07-01-PLAN.md frontmatter, beyond the rows above)

| # | Truth | Status | Evidence |
| - | ----- | ------ | -------- |
| P1 | Fractional cue starts truncated to int | ✓ VERIFIED | `test_start_time_truncates_and_short_form` (:166); PASSED. |
| P2 | Research assumptions A1-A6 each pinned by a named test | ✓ VERIFIED | `test_header_is_optional` (:189), `test_whitespace_only_line_separates_cues` (:228), `test_several_voices_in_one_cue_give_one_utterance` (:251), `test_multiline_text_and_settings` (:257), `test_empty_cue_skipped_and_nameless_voice` (:268), `test_timestamp_not_range_checked` (:290); all in the 76 passed. |
| P3 | Edges: adjacency, empty input, ordering | ✓ VERIFIED | `test_adjacent_cues_stay_separate` (:345), `test_empty_and_header_only_input` (:355), `test_cue_order_kept_and_equal_starts` (:319); passed. |
| P4 | Crafted 20k-30k char lines parse in under 1 s | ✓ VERIFIED | `test_adversarial_lines_are_fast` (:403, 8 cases), `test_long_timing_lines_are_fast` (:414); passed. |
| P5 | BOM stripped, invalid UTF-8 raises | ✓ VERIFIED | `test_bom_is_stripped` (:432), `test_invalid_utf8_raises` (:441); passed. |
| P6 | Full suite and lint green, no skip/xfail markers | ✓ VERIFIED | 76 passed (plan said 74; the 2 extra tests came from review-fix commit 96bf738, which added 20 lines to tests/test_ingest_vtt.py, `test_cue_identifiers_can_start_with_style_or_region` and `test_unicode_separators_do_not_end_cue` (confirmed with `git show 96bf738`)). Ruff clean. `grep skip/xfail` matches only test names, no markers. |

**Score:** 18/18 truths verified (0 present, behavior-unverified)

### Prohibitions (07-01-PLAN.md must_haves.prohibitions)

| # | Prohibition | Tier | Disposition | Non-authoritative verifier evidence |
| - | ----------- | ---- | ----------- | ----------------------------------- |
| X1 | No invented or carried-over speaker for an untagged cue | test | unverified, flagged (no check descriptor; fail-closed) | `test_cue_without_voice_tag_is_unknown` passes; code at src/mnv/ingest.py:113-119 uses only the same cue's voice tag. Verdict: holds. |
| X2 | No transcript content leaves the process; no third-party parser | test | unverified, flagged (no check descriptor; fail-closed) | Imports at src/mnv/ingest.py:6-10 are stdlib only; pyproject.toml and uv.lock unchanged (gate exit 0); no socket/subprocess use. Verdict: holds. |

The plan itself notes these were written without check descriptors and "count as flagged-unverified" (07-01-PLAN.md:345). They are the only reason the status is not `passed`.

### Required Artifacts

| Artifact | Expected | Status | Details |
| -------- | -------- | ------ | ------- |
| `src/mnv/ingest.py` | WebVTT reader next to unchanged txt reader | ✓ VERIFIED | Exists, 123 lines, exports `UNKNOWN_SPEAKER`, `CUE_TIMING_RE`, `VOICE_RE`, `TAG_RE`, `parse_vtt`, `read_vtt`; imported by tests. |
| `tests/test_ingest_vtt.py` | ING-002 tests | ✓ VERIFIED | Exists, 446 lines, 34 collected tests, all pass. |
| `data/2026-11-17-incident-retro.vtt` | Spec sample | ✓ VERIFIED | Present on main already; unchanged in this phase; read by the scenario test. |

### Key Link Verification

| From | To | Via | Status | Details |
| ---- | -- | --- | ------ | ------- |
| tests/test_ingest_vtt.py | src/mnv/ingest.py | `from mnv.ingest import (...)` (:11-19) | WIRED | verify.key-links: pattern found |
| tests/test_ingest_vtt.py | data/2026-11-17-incident-retro.vtt | `DATA_DIR / "2026-11-17-incident-retro.vtt"` (:21, :59) | WIRED | verify.key-links: pattern found |

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
| -------- | ------------- | ------ | ------------------ | ------ |
| `read_vtt` | `Transcript.utterances` | file text → `parse_vtt` → `_cue_to_utterance` | Yes (6 utterances from the real sample) | ✓ FLOWING |

No production consumer yet. IDX-001 (index build) is the planned consumer.

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
| -------- | ------- | ------ | ------ |
| Spec scenario on the real file | `uv run python -c "from mnv.ingest import read_vtt; ..."` | `Transcript None 6 Utterance(speaker='Priya', start_seconds=4, ...)` | ✓ PASS |
| Same shape as txt | same command with `read_txt('data/2026-11-03-weekly-sync.txt')` | `Transcript Utterance ...` | ✓ PASS |
| Ticket tests | named `pytest -k` run (5 tests) | 5 passed | ✓ PASS |

### Probe Execution

No probes declared in the PLAN or SUMMARY, and `find scripts -path '*/tests/probe-*.sh'` finds none. Step skipped.

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
| ----------- | ----------- | ----------- | ------ | -------- |
| ING-002 | 07-01-PLAN.md | Read WebVTT transcripts — openspec/changes/add-search-core/specs/ingest/spec.md | ✓ SATISFIED | Rows R1-R5 above |

Orphaned requirements: none. REQUIREMENTS.md carries no phase mapping (line 7 is the ING-002 entry). The ROADMAP entry for Phase 7 lists only ING-002, and the plan claims it.

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
| ---- | ---- | ------- | -------- | ------ |
| src/mnv/ingest.py, tests/test_ingest_vtt.py | — | TBD/FIXME/XXX/TODO | none found | — |
| 07-01-SUMMARY.md, 07-01-PLAN.md | — | Stale counts: "25 functions / 32 collected" and "74 passed"; actual 34 collected and 76 passed after review fix 96bf738 | ℹ️ Info | Documentation only |
| 07-VALIDATION.md | 64-71 | Sign-off boxes unchecked, `Approval: pending` | ℹ️ Info | Process record only; does not affect behavior |

### Human Verification Required

### 1. Flagged prohibition X1 — no invented speaker

**Test:** Review `test_cue_without_voice_tag_is_unknown` (tests/test_ingest_vtt.py:115) and src/mnv/ingest.py:113-119. Decide whether this test is an adequate enforcing check, or add a check descriptor.
**Expected:** An untagged cue gets `Unknown`, never the previous speaker or a `Name:` prefix guess. The test passed in this run.
**Why human:** unverified-prohibition — human review recommended. Test tier with no check descriptor, so the fail-first producer cannot green it.

### 2. Flagged prohibition X2 — stdlib only, no network

**Test:** Review src/mnv/ingest.py:6-10 imports and the gate `git diff --exit-code 1be9fa5 -- pyproject.toml uv.lock`.
**Expected:** Only html, os, re, dataclasses, pathlib; dependency files unchanged. Both hold in this run.
**Why human:** unverified-prohibition — human review recommended. No suite test enforces it.

### Gaps Summary

No gaps. ING-002, its scenario, and all seven ticket checks are verified with passing tests and code evidence. The txt reader is unchanged and its 17 tests pass. The full suite (76) and ruff are green. The ticket's "no speaker" wording for untagged cues is correctly overridden by the spec (`Unknown`). Status is `human_needed` only because both plan prohibitions are test tier without check descriptors, so they are flagged unverified by the fail-closed rule. Phase completes with 2 flagged prohibitions.

---

_Verified: 2026-12-05T21:27:23Z_
_Verifier: Claude (gsd-verifier)_
