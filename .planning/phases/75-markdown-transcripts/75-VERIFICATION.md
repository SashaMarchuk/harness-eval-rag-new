---
phase: 75-markdown-transcripts
verified: 2026-12-27T07:24:14Z
status: passed
score: 4/4 must-haves verified
covered_files: [".planning/phases/75-markdown-transcripts/75-01-PLAN.md",".planning/phases/75-markdown-transcripts/75-01-SUMMARY.md","README.md","openspec/changes/first-answer-in-minutes/specs/sources/spec.md","openspec/specs/sources/spec.md","src/mnv/config.py","src/mnv/ingest.py","src/mnv/markdown.py","src/mnv/sources.py","tests/test_cli_add.py","tests/test_cli_ingest.py","tests/test_cli_sync.py","tests/test_config_docs.py","tests/test_gdrive.py","tests/test_ingest_markdown.py"]
covered_digest: "v4:sha256:1f6bf2132becc86c33ded01ab20a5f2498570db00821568533d1315373167cfe"
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: passed
  previous_score: 4/4
  gaps_closed: []
  gaps_remaining: []
  regressions: []
---

# Phase 75 — Markdown transcripts

I reran plan 75-01 checks at `3963c3d` (Markdown review closure after integration). The roadmap and requirements index match the plan. I checked both source IDs against the [source delta](../../../openspec/changes/first-answer-in-minutes/specs/sources/spec.md) and [base specification](../../../openspec/specs/sources/spec.md).

## Observable results

| Plan check | Status | Evidence |
| --- | --- | --- |
| SRC-002, mixed folder | VERIFIED | `test_sync_mixed_markdown_folder` passed both variants. It checked output order, parser reports, manifest rows and byte-identical cache files. |
| SRC-002, direct files and Drive | VERIFIED | `test_add_refuses_unaccepted_or_dot_file` and `test_ingest_refuses_leading_dot_and_unaccepted_file` checked exact stderr and absent output stores. `test_drive_source_exports_doc_and_downloads_vtt` exercised the fake Drive export. |
| SRC-010, speaker fixture | VERIFIED | `test_front_matter_and_speakers` checked the date, title, reader and ordered triples `("Ana", "hello", 6)` and `("Ben", "hi", 7)`. |
| SRC-010, paragraph fixture | VERIFIED | `test_no_front_matter` checked both texts, both null speakers, title and date. `test_independent_fallbacks` covered three combinations of missing keys and SRC-008 metadata. |

## Independent CLI and reader checks

I used `UV_OFFLINE=1 HF_HUB_OFFLINE=1 uv run python -c` with temporary directories inside the worktree. I ran the local `mnv sync` entry point in two fresh projects with a folder source named `team`. Both exited 0 with empty stderr.

| Source | a.txt | notes.md | .DS_Store | notes.pdf |
| --- | --- | --- | --- | --- |
| Default | new | new | skipped | skipped |
| `suffixes: [.txt]` | new | skipped | skipped | skipped |

The default sync printed `reader=speaker-lines utterances=2` for notes.md. I read the fixtures in tests/test_ingest_markdown.py and passed the same inputs to `mnv.ingest.read_transcript`.

- `notes.md` returned `Weekly sync`, `2026-11-03`, `speaker-lines`, `[('Ana', 'hello'), ('Ben', 'hi')]`.
- `Weekly notes.md` returned `weekly-notes`, `None`, `paragraphs`, `[(None, 'First paragraph.'), (None, 'Second paragraph.')]`.

For each of `src/.DS_Store` and `src/notes.pdf`, I ran `mnv add FILE` and `mnv ingest FILE --embedder hash`. All four exited 1 with empty stdout and exactly one stderr line. Add reported `mnv: error: FILE: not an accepted file` followed by the accepted suffix list. Ingest reported `mnv: error: not an accepted transcript type: FILE`. Each line named the supplied file.

## Artifacts and wiring

The GSD artifact check passed 4/4. The literal path matcher reported 0/2 links. I verified both through Python usage and the CLI results above.

- `src/mnv/config.py:34,184,256–257` supplies the default or source override to `source.suffixes`. The folder and Drive paths consume it in `src/mnv/sources.py:412,479–489`. Drive exports use the separate MIME branch.
- `src/mnv/sources.py:74` sends the file bytes and filename to `parse_transcript_bytes`. In `src/mnv/ingest.py:21,876–926` the Markdown branch calls `front_matter` and `separate_headings`. The body reaches `_speaker_line` and the existing SRC-006 reader or `_read_paragraphs`. The common metadata path calls `_title_and_date`. The output includes the parsed utterances and report.
- `src/mnv/markdown.py` uses `yaml.safe_load`. Invalid metadata tests include a Python-specific tag. The active test fixtures use explicit expected values. The changed files had no unresolved debt markers.
- README.md lines 27–41 and 79 match the observed readers, metadata fallbacks and default list. The configuration table test checks the loader. The direct Markdown success cases exercise add and hash ingest.
- `git diff --name-only a8c3eec HEAD` included parallel phases. The Markdown edits cover README, three reader and configuration files and four test modules. The post-integration fix in `d74b246` (speech after headings) changed only the Markdown helper and its tests. The suffix and shared test additions are at the end. The ticket 170 scope restriction passed by diff inspection.

## Test quality

The 30 Markdown cases checked exact metadata, speech, line numbers and invalid input. The two sync cases checked cache bytes and manifest entries. Eight direct rejection cases checked status, stderr and absent output stores. Four more cases covered Google Drive, README, add and ingest. All 44 ran. I found no circular assertions or skipped cases in this selection.

The new `test_heading_before_speech_between_thematic_breaks` cases kept both speakers at lines 5 and 9 for `hello` and `status: ok`.

## Notes

The documented lowercase-key ambiguity remains. With `---\n\n# Notes\n\nana: hello\n\n---\n\nBen: hi\n`, the reader treated the first block as YAML and returned only Ben. Changing `ana` to `Ana` returned both speakers. The named acceptance fixtures passed.

## Automated checks

- `UV_OFFLINE=1 HF_HUB_OFFLINE=1 uv run pytest -q` with the named checks above and the full `tests/test_ingest_markdown.py` module passed 44 cases in 2.07 seconds. These included `test_add_markdown`, `test_ingest_markdown` and `test_readme_configuration_table_matches_loader`.
- `UV_OFFLINE=1 HF_HUB_OFFLINE=1 uv run pytest -q` exited 0 with 2751 passed, 5 model tests deselected and 1 expected failure in 353.04 seconds.
- `UV_OFFLINE=1 uv run ruff check .` passed.
- `OPENSPEC_TELEMETRY=0 openspec validate --all --strict` passed all 25 items.
- `git diff --check a8c3eec HEAD` exited 0.

No phase probes or deferred human checks were declared. No gaps or human decisions remain.

_Verifier: GSD verifier_
