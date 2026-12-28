---
phase: 85-ticket-174-reader-input-limits
verified: 2026-12-28T10:08:15Z
status: passed
score: 6/6 must-haves verified
covered_files: [".planning/phases/85-ticket-174-reader-input-limits/85-01-PLAN.md",".planning/phases/85-ticket-174-reader-input-limits/85-01-SUMMARY.md",".planning/phases/85-ticket-174-reader-input-limits/85-02-PLAN.md",".planning/phases/85-ticket-174-reader-input-limits/85-02-SUMMARY.md",".planning/phases/85-ticket-174-reader-input-limits/85-03-PLAN.md",".planning/phases/85-ticket-174-reader-input-limits/85-03-SUMMARY.md",".planning/phases/85-ticket-174-reader-input-limits/85-04-PLAN.md",".planning/phases/85-ticket-174-reader-input-limits/85-04-SUMMARY.md","README.md","src/mnv/cli.py","src/mnv/ingest.py","tests/test_reader_limits.py"]
covered_digest: "v4:sha256:e1a960526c4fac8c0c53e656e70b4f04b3a59eb30b904e83ec50bfe7801b8667"
behavior_unverified: 0
overrides_applied: 0
---

# Phase 85 reader input limits — ticket 249

Plan 85-04 covers SEC-001 in `openspec/changes/quality-and-security/specs/security/spec.md`. This check follows the earlier phase report and the lead's decision in comment 14.

| Check | Result | Evidence |
| --- | --- | --- |
| Generated transcript | Verified | `tests/test_reader_limits.py:360` builds 720 five-second segments and asserts one line, more than 100000 characters, fewer than 50 MiB and each segment within the limit. |
| JSON commands | Verified | `test_one_line_whisper` checked exit code 0 and 720 utterances for ingest, add and sync. SQLite recorded file.json as new. |
| Routing | Verified | The route command exited 0. Both automatic and explicit Whisper reads matched all 720 texts in order. `src/mnv/routing.py:190` calls `transcript_text` with the configured limits. |
| Index | Verified | `src/mnv/index.py:31,43,178` selects .txt and .vtt and calls `read_transcript`. The identical bytes in file.txt yielded one meeting with Segment 719 in the index. |
| Refusals | Verified | `test_line_limit_after_reader_selection` passed seven cases across both readers. A separate offline Python probe passed eight checks at the default limit. Each reader reported `limits.max_line_chars` for 100001 characters in a segment, plain text, brace-prefixed text and a non-Whisper JSON value. |
| Existing guards | Verified | `src/mnv/ingest.py:957,1032` checks size first. Both paths use `_decode_transcript` at lines 994 and 1038. Lines 654–684 check depth and segment text, then apply the physical line check for fallback input. The existing depth, size and archive tests passed. |

Lead decision (comment 14)

> `mnv index` accepts only `.txt` and `.vtt` files, before and after ticket 174. That is existing behaviour and stays.
>
> For `index` the existing test with the same content in a `.txt` file is enough.

## Checks

- `git diff 9b7bae8 HEAD --numstat -- tests` showed 64 additions and zero deletions in the reader tests.
- GSD `verify.artifacts` and `verify.key-links` passed both artifacts and the shared reader link.
- `uv run --offline pytest -q tests/test_reader_limits.py` passed all 38 tests.
- `uv run --offline ruff check .` passed.
- `OPENSPEC_TELEMETRY=0 openspec validate --all --strict` passed all 26 items.
- No debt markers appeared in the changed reader, tests or README. The README describes the segment checks.
- `uv run --offline pytest -q` finished with 3845 passed, 5 deselected and 1 expected failure. Exit code 0.

All six checks passed. No human review items or gaps remain.
