---
phase: 75-markdown-transcripts
verified: 2026-12-27T10:17:01Z
status: passed
score: 6/6 must-haves verified
covered_files: [".planning/phases/75-markdown-transcripts/75-01-PLAN.md",".planning/phases/75-markdown-transcripts/75-01-SUMMARY.md",".planning/phases/75-markdown-transcripts/75-02-PLAN.md",".planning/phases/75-markdown-transcripts/75-02-SUMMARY.md","README.md","openspec/changes/first-answer-in-minutes/design.md","openspec/changes/first-answer-in-minutes/proposal.md","openspec/changes/first-answer-in-minutes/specs/sources/spec.md","openspec/specs/sources/spec.md","pyproject.toml","src/mnv/cli.py","src/mnv/config.py","src/mnv/demo.py","src/mnv/doctor.py","src/mnv/index.py","src/mnv/ingest.py","src/mnv/markdown.py","src/mnv/mcp_config.py","src/mnv/sources.py","src/mnv/store.py","src/mnv/upload.py","tests/test_cli_add.py","tests/test_cli_ingest.py","tests/test_cli_sync.py","tests/test_config_docs.py","tests/test_console_script.py","tests/test_demo.py","tests/test_doctor.py","tests/test_gdrive.py","tests/test_ingest_markdown.py","tests/test_mcp_config.py","uv.lock"]
covered_digest: "v4:sha256:1cdea9a5dc23dec1c4d1acdbdcb48cb6ac594c0e202da00c20bc8f1c072de50d"
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: passed
  previous_score: 4/4
  gaps_closed: []
  gaps_remaining: []
  regressions: []
---

# Phase 75 Markdown transcripts

I checked the reader and source policy at `322a259` (review closure). The [source delta](../../../openspec/changes/first-answer-in-minutes/specs/sources/spec.md) and [base spec](../../../openspec/specs/sources/spec.md) cover the three roadmap IDs. Plan 02 supersedes the default in plan 01. The earlier report remains in place.

## Observable results

| Plan check | Result | Evidence |
| --- | --- | --- |
| 01, SRC-002 mixed folder | Verified | Both cases in `test_sync_mixed_markdown_folder` passed. The default cached only a.txt. Explicit opt-in also cached notes.md. Both skipped .DS_Store and notes.pdf. The tests checked ordered output, manifest rows and cached bytes. |
| 01, SRC-002 direct files and Drive | Verified | `test_add_refuses_unaccepted_or_dot_file` and `test_ingest_refuses_leading_dot_and_unaccepted_file` cover notes.md, notes.pdf, README.rst, .hidden.txt and .DS_Store. Each checks exit 1, one exact error and no store. The Drive export path retains its MIME branch and fake export fixture. |
| 01, SRC-010 speakers | Verified | `test_front_matter_and_speakers` checks Weekly sync, 2026-11-03, Ana saying hello at 6 and Ben saying hi at 7. The explicit suffix sync fixture checks two speaker utterances. |
| 01, SRC-010 paragraphs | Verified | `test_no_front_matter` checks two paragraphs and the filename title. `test_independent_fallbacks` checks missing overrides against filename and Drive dates. |
| 02, SRC-010 and SRC-006 through SRC-008 | Verified | The reader returned the four blocks below. Both paired fence cases passed. The fixtures exercise bracketed labels, speech after headings, indented code, literal speaker text, scalar replies, colons and YAML comments. |
| 02, SRC-002 and SRC-012 | Verified | The doctor check passed with two unread files and exactly one line, `info: team: add .md to suffixes to read Markdown files`. The enabled, hidden-only and Drive sources gave no notice. The demo passes DEMO_SUFFIXES to index_folder. The demo fixture checks both search paths. The routing example fixture loads the README source. |

## Independent reader results

I passed the fixtures to `separate_headings` and `parse_transcript_bytes` with filename notes.md using `uv run --offline --no-sync python -c`. Each input began with # Notes on line 1.

| Input | Physical lines returned | Utterances |
| --- | --- | --- |
| Bullets | 2 Approved launch, 3 Set budget, 6 follow-up | 2 `- Approved launch - Set budget`, 6 `Follow up next week` |
| Numbered list | 2, 3, 6 | 2 `1. Approved launch 2. Set budget`, 6 `Follow up next week` |
| Quote | 2, 3, 6 | 2 `> Approved launch > Set budget`, 6 `Follow up next week` |
| PR 221 fenced review 5065248530 | 4 Approved launch, 5 Set budget, 6 literal separator, 9 follow-up | 4 `Approved launch Set budget ---`, 9 `Follow up next week` |

The paired backtick and tilde fixtures retained `# Inside Decision ---` at line 9 and `Follow up` at 14. The outside headings produced no speech. The indented fixture checks `# Inside Decision ===` at 3 and the next step at 7. The speaker fixture checks appended code at 4 and 5 and the next speaker at 8.

## Artifacts and wiring

GSD artifact checks passed 4/4 and 2/2. The literal path matcher returned 0/2 for each plan. I traced the Python calls and checked the resulting data.

- `src/mnv/ingest.py:21,879–905` imports markdown and passes decoded bytes through front matter and block maps. `src/mnv/markdown.py:12–13,91–132` uses CommonMark with reference definitions disabled for bracketed labels. The body uses original source slices. The reader adds the front matter offset and routes code separately from speaker detection.
- `src/mnv/config.py:34,184,256–257` supplies the five defaults or source override. `src/mnv/sources.py:53–55,412,489` checks names and suffixes. Direct file checks use the defaults in upload.py and store.py. The CLI calls markdown_notices at lines 470–472. The real directory listing drives doctor.py lines 10–20.
- `tests/test_ingest_markdown.py` and `tests/test_cli_sync.py` use independent expected results. The README example and default table have loader tests. I found no disabled target tests or unresolved debt markers. The diff against the original handoff shows no change to search, chunking, embedding or storage logic. The launcher changes belong to the integrated fix.
- The lead approved the two dependency files in ticket comment 8. The lock pins markdown-it-py 4.4.0 and mdurl 0.1.2. The parent verification checked PyPI and the integrated launcher separately.

## Spot checks

I ran `uv run --offline --no-sync pytest -q` separately for each node.

| Node | Result |
| --- | --- |
| tests/test_ingest_markdown.py::test_fenced_decisions_before_literal_separator | 1 passed |
| tests/test_ingest_markdown.py::test_literal_headings_with_front_matter | 2 passed |
| tests/test_cli_sync.py::test_sync_mixed_markdown_folder | 2 passed |
| tests/test_doctor.py::test_doctor_reports_unread_markdown_once_per_folder | 1 passed |

`git diff --check 03046d7 HEAD` passed. No phase probes, context decisions or deferred human checks were declared. The parent records the full offline suite, launcher, Ruff and strict validation separately.

## Integrated checks

I read the proposal, design, source delta and base source spec. I checked the new report directly because GSD's status command selected the historical report and returned stale. The verifier recomputed the new report's fingerprint successfully.

- `uv run --offline --frozen pytest -q` — 2780 passed, 5 model tests deselected, 1 expected failure in cross-language ranking.
- `uv run --offline --frozen pytest -q bench` — 87 passed.
- `uv run --offline --frozen ruff check .` — passed.
- `OPENSPEC_TELEMETRY=0 openspec validate --all --strict` — 25 passed.
- `git merge-base --is-ancestor 82c256d HEAD` — exit 0 for the launcher fix. The launcher and its test have no diff from that fix. The external launcher test passed in the 61-case run with the Markdown reader, mixed sync, speaker sync, doctor, demo and routing example.
- The two direct refusal tests passed all 10 cases. The handoff tests came from the list and quote cherry-pick (44f8db3). `git diff --check 44f8db3 HEAD` passed.
- The PyPI JSON endpoint for markdown-it-py reported 4.4.0 and the MIT classifier. The lock matches the version. The operator approved the dependency change in comment 8.

## Notes

The existing YAML precedence still consumes lowercase `ana: hello` between opening rules. A list between opening rules without an intervening blank raised invalid front matter. With a heading, list or quote, then Ben speaking at 6, the list or quote remained in the header under SRC-008. The four decision fixtures above returned the expected utterances.

No gaps in the named fixtures or human decisions remain.

_Verifier: GSD verifier_
