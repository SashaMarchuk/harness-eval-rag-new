---
phase: 85-ticket-174-reader-input-limits
verified: 2026-12-28T08:23:37Z
status: passed
score: 10/10 must-haves verified
covered_files: [
    ".planning/phases/85-ticket-174-reader-input-limits/85-01-PLAN.md",
    ".planning/phases/85-ticket-174-reader-input-limits/85-01-SUMMARY.md",
    ".planning/phases/85-ticket-174-reader-input-limits/85-02-PLAN.md",
    ".planning/phases/85-ticket-174-reader-input-limits/85-02-SUMMARY.md",
    ".planning/phases/85-ticket-174-reader-input-limits/85-03-PLAN.md",
    ".planning/phases/85-ticket-174-reader-input-limits/85-03-SUMMARY.md",
    ".planning/phases/85-ticket-174-reader-input-limits/85-04-PLAN.md",
    ".planning/phases/85-ticket-174-reader-input-limits/85-04-SUMMARY.md",
    "README.md",
    "src/mnv/cli.py",
    "src/mnv/config.py",
    "src/mnv/demo.py",
    "src/mnv/docx_text.py",
    "src/mnv/gdrive.py",
    "src/mnv/index.py",
    "src/mnv/ingest.py",
    "src/mnv/limits.py",
    "src/mnv/manifest.py",
    "src/mnv/routing.py",
    "src/mnv/sources.py",
    "src/mnv/store.py",
    "src/mnv/upload.py",
    "tests/test_build_lifecycle.py",
    "tests/test_cli_errors.py",
    "tests/test_cli_index.py",
    "tests/test_cli_sync.py",
    "tests/test_config_docs.py",
    "tests/test_gdrive.py",
    "tests/test_ingest_captions.py",
    "tests/test_ingest_header.py",
    "tests/test_ingest_segments.py",
    "tests/test_reader_limits.py"
  ]
covered_digest: "v4:sha256:b2e7290c5e2b0c2b20d737edd80d157de84b6808dc1bb98ac6b6233cc9ea9d27"
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: passed
  previous_score: 7/7
  gaps_closed: []
  gaps_remaining: []
  regressions: []
---

# Phase 85 verification

The roadmap lists SEC-001 (reader input limits) and four plans. I checked the three additional items in plan 85-04 for ticket 249 (one-line Whisper JSON) and reran the earlier cases. The earlier plans cover seven checks. The shared scope check appears in the ticket evidence.

## Ticket 249 evidence

| Check | Status | Evidence |
| --- | --- | --- |
| SEC-001 / Generated input | Verified | `tests/test_reader_limits.py:360-403` generated 720 segments with five-second intervals and one physical line. The fixture checked the bounds. Repeating its generator with `uv run --offline python -c` gave 148503 characters, 148503 bytes and a maximum segment length of 165 characters. The configuration supplied no limit overrides. |
| SEC-001 / Command results | Verified | `test_one_line_whisper` observed exit 0 for each command. Ingest used the offline hash embedder. Ingest, add and sync each reported 720 utterances. Sync printed `new` and SQLite confirmed that status for `file.json`. Index read identical bytes under `file.txt`, reported one meeting and stored `Segment 719` in the index. |
| SEC-001 / Routing | Verified | Route exited 0. Automatic and explicit Whisper selection returned the exact 720 strings joined by newlines. `routing.py:239-250` reads the cached file. Lines 162–190 pass its bytes and active limits to both readers. Line 190 takes the text prefix used for keyword matching at line 207. |
| SEC-001 / Reader selection | Verified | Seven cases at `tests/test_reader_limits.py:406-422` raised `limits.max_line_chars` from both readers at a limit of four. Cases covered five-character segment text, plain text, malformed brace-prefixed text, unrelated JSON and explicit format selection. |
| SEC-001 / Default boundary | Verified | An offline Python probe called `parse_transcript_bytes` and `transcript_text` with defaults. Each accepted a 100000-character segment and raised `ReaderRefusal` naming `limits.max_line_chars` for 100001 characters in a segment, plain text or malformed brace-prefixed text. Both refused unrelated JSON with a 100000-character value. |
| SEC-001 / Size and depth | Verified | `ingest.py:957,1032` called `check_size` before dispatch. `test_file_boundary` accepted 1 MiB and rejected one extra byte. Both `test_deep_json` cases passed. Lines 667 and 669 retained the depth checks. |
| SEC-001 / Regression coverage | Verified | `git diff --numstat 9b7bae8^ HEAD -- tests` showed 64 additions and zero deletions in one test file. All 30 existing cases and eight additions passed. |
| SEC-001 / Scope | Verified | The ticket diff touched only planning records, the README, the reader and its tests. The README explanation at line 121 matches the observed dispatch. The lead owns the specification edit. |

## Artifact and wiring checks

GSD verified both plan 85-04 artifacts and its one declared link. In `src/mnv/ingest.py`, lines 994 and 1038 call `_decode_transcript`. Line 682 invokes `_whisper_segments`. Line 673 checks decoded segment text. Line 684 checks the original text on fallback. Pytest exercised both paths. The scan found no unresolved debt markers or stubs. No declared probes, deferred checks or orphaned requirements appeared.

## Earlier plan results

| Check | Status | Evidence |
| --- | --- | --- |
| SEC-001 / Oversized file | Verified | `tests/test_reader_limits.py:23` exercised `main(["sync"])` twice. The 2 MiB VTT produced `refused` at 1 MiB. SQLite stored `("refused", None)`. The neighbor showed `new` then `unchanged`. Both exits were 0. |
| SEC-001 / Compressed bomb | Verified | `test_bomb` built two 101 MiB members in a file below 1 MiB. The reader raised `limits.max_unpacked_mb` in under five seconds with zero bytes unpacked. `docx_text.py:88` checks the aggregate before opening members. |
| SEC-001 / Deep JSON | Verified | `test_deep_json` passed for automatic and explicit Whisper handling. An object around 999 arrays raised `limits.max_json_depth` in both parser and routing text paths. `ingest.py:654` checks depth after decoding and on recursion or integer conversion failure. `test_non_json_heading_preserves_speaker_lines` retained speech after an invalid JSON heading. |
| SEC-001 / Boundaries | Verified | `test_line_length` covered seven format choices with four decoded characters at limits 3 and 4. The refusal named `limits.max_line_chars`. File, archive and JSON boundary tests passed. The forged archive test counted decoder output and confirmed the 200 MiB ceiling. The exact-budget test accepted an archive with 14,000 empty deflate blocks before the end marker. |
| SEC-001 / Direct and cached paths | Verified | `test_direct_commands`, `test_cached_route` and `test_wrappers` passed. Drive tests covered streamed bytes and document identifiers. `store.py:497`, `index.py:178`, `upload.py:68` and `routing.py:162` forward the active limits. |
| ONB-003 (error contract) | Verified | `test_oversized` checked one stderr line starting with `mnv: error:` and one occurrence of `limits.max_file_mb`. Direct commands and cached routing checked the same structure for `limits.max_line_chars` with exit 1. `test_mixed_batch` observed two distinct keys on two lines and a new neighbor. `cli.py:733-760` supplies retry guidance. |
| CFG-001 (configuration lookup) | Verified | `test_config` checked all four defaults and file value 2 followed by environment value 3. `test_readme_configuration_table_matches_loader` checked uniqueness and exact agreement. README lines 112–115 show 50, 200, 64 and 100000 in order. Line 121 describes the observed refusal behavior. |

## Commands and results

- `HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 uv run --offline pytest -q tests/test_reader_limits.py::test_one_line_whisper` passed one case.
- `HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 uv run --offline pytest -q tests/test_reader_limits.py::test_line_limit_after_reader_selection` passed seven cases.
- `HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 uv run --offline pytest -q tests/test_reader_limits.py` passed 38 cases in 6.51 seconds.
- `HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 uv run --offline python -c` ran the default boundary probe above. Both readers returned one acceptance and four refusals.
- `uv run --offline ruff check .` passed.
- `OPENSPEC_TELEMETRY=0 openspec validate --all --strict` passed all 26 items.
- `git diff --check 9b7bae8^ HEAD` exited 0.
- `HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 uv run --offline pytest -q` completed with 3845 passed, 5 deselected and 1 expected failure in 826.75 seconds.

No gaps or human checks remain.
