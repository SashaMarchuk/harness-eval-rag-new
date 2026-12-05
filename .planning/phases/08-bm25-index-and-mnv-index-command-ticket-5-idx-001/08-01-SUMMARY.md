---
phase: 08-bm25-index-and-mnv-index-command-ticket-5-idx-001
plan: 01
subsystem: index
tags: [bm25, cli, argparse, json, index]
status: complete

requires:
  - phase: 07
    provides: "ING-002 .vtt reader read_vtt in src/mnv/ingest.py; ING-003 chunk_utterances in src/mnv/chunking.py"
provides:
  - "src/mnv/index.py: IDX-001 library (constants, IndexBuildError, tokenize, collect_transcripts, build_index, serialize, save_index, index_folder)"
  - "src/mnv/cli.py: main(argv) -> int with the `index <folder>` subcommand"
  - "tests/test_cli_index.py: end-to-end tracer test on the sample data"
affects: [08-02, 08-03, SRCH-001]

actuals:
  tokens: 1589
  tasks: 2
  commits: 1
plan_head_before: 68f41a760047a6576577667a03632bc695caa777
plan_head_after: b5fcdcf4583ced7650a0d5ef21183272645d1831

tech-stack:
  added: []
  patterns:
    - "Library in src/mnv/index.py, thin argparse command in src/mnv/cli.py"
    - "Atomic save: fixed temp name index.json.tmp in the same folder, write_bytes, os.replace"
    - "Tests that call main run from tmp_path via monkeypatch.chdir, never the repo root"

key-files:
  created:
    - src/mnv/index.py
    - src/mnv/cli.py
    - tests/test_cli_index.py
  modified: []

key-decisions:
  - "READERS maps .vtt directly to read_vtt, because read_vtt takes a path; no private wrapper was needed"
  - "Discretion choices 1-4 of the plan applied unchanged (Unicode alnum tokenizer, one compact sorted-key JSON file format v1, index.py + cli.py layout, IndexBuildError -> exit 1)"

patterns-established:
  - "Bare file names in the saved index, so the folder spelling does not change the bytes"

requirements-completed: [IDX-001]

coverage:
  - id: D1
    description: "mnv index data saves index/index.json and prints meetings: 3, chunks: 4, saved: index/index.json"
    requirement: IDX-001
    verification:
      - kind: integration
        ref: "tests/test_cli_index.py#test_index_sample_data"
        status: pass
  - id: D2
    description: "Every top-level .txt and .vtt file in data/ is in the index; the .vtt meeting is read by read_vtt (start_seconds 4, first speaker Priya)"
    requirement: IDX-001
    verification:
      - kind: integration
        ref: "tests/test_cli_index.py#test_index_sample_data"
        status: pass

duration: 3min (2026-12-05T22:46:17Z to 22:48:17Z, gate to tracer commit)
completed: 2026-12-05
---

# Phase 8 Plan 01: BM25 index and mnv index command (tracer) Summary

`mnv index <folder>` now works end to end in-process. It lists the top-level .txt and .vtt files sorted by name, reads them with `read_txt` and `read_vtt`, chunks them with `chunk_utterances`, builds the BM25 postings and lengths, and saves `index/index.json` atomically as compact sorted-key JSON. It prints the meeting and chunk counts.

IDX-001 is listed in `requirements-completed` because this plan carries it. Plans 08-02 and 08-03 still add the statistics proofs, the determinism proofs, the error paths and the console command.

## Task 1: D-01 gate result

- `grep -nE '^def [A-Za-z_]*vtt[A-Za-z_]*\(' src/mnv/ingest.py` matched two lines: `83:def parse_vtt(text: str) -> Transcript:` and `122:def read_vtt(path: str | os.PathLike[str]) -> Transcript:`.
- **The ING-002 reader is `read_vtt(path: str | os.PathLike[str]) -> Transcript`** (src/mnv/ingest.py line 122). It takes a path, so `READERS[".vtt"] = read_vtt` directly.
- `Transcript.utterances` holds `Utterance(speaker: str, start_seconds: int, text: str)`. That fits the `UtteranceLike` protocol in chunking.py.
- Baseline `uv run pytest`: 80 passed. Task 1 wrote no file and made no commit.

## Task 2: tracer

- Sample-data counts: 3 meetings, 4 chunks. Per meeting: weekly-sync 2, product-review 1, incident-retro 1. The incident-retro chunk starts at 4 seconds and its first speaker is Priya. All of these match the planned values on the first run. No assertion was tuned to observed output.
- Commit `b5fcdcf` (the feature commit) holds exactly the three task files.

## Discretion choices (unchanged from the plan)

1. Tokenizer: lowercase text, then `[^\W_]+` (runs of Unicode letters and digits). `TOKENIZER = "lower-unicode-alnum-v1"`. Flagged: Unicode tables differ by Python version (CI runs 3.11, local runs 3.12).
2. On-disk format v1: one file `index/index.json`. It is compact JSON with sorted keys, UTF-8 and one trailing newline. It stores no idf and no average length.
3. Module layout: the library is in `src/mnv/index.py`; the thin command is in `src/mnv/cli.py`.
4. Errors: `IndexBuildError` leads to `mnv: error: ...` on stderr and exit 1. It is defined now; Plan 08-03 raises it.

## Verification

- `uv run pytest tests/test_cli_index.py -k sample_data`: 1 passed
- `uv run pytest`: 81 passed (80 at baseline plus 1 new)
- `uv run ruff check .`: All checks passed!
- `test ! -e index` at the worktree root: succeeds
- `git diff --quiet e077d5a -- openspec/ pyproject.toml uv.lock`: exits 0
- `grep -cE "WEBVTT|-->" src/mnv/index.py`: 0. `grep -cE "^K1 = 1\.5$|^B = 0\.75$"`: 2.

## Deviations from Plan

None in the code. The plan executed exactly as written.

Environment note: the first agent worktree was created from `c4c2077`, which is an ancestor of the expected base. The coordinator approved one move forward with `git merge --ff-only 68f41a7`. By then the worktree and its branch were already gone, so that merge was never run. Instead, the executor recreated the worktree itself at the same path and on the same branch name (`worktree-agent-ac7be2e1b0f83e19b`) with `git worktree add -b ... 68f41a7`. The end state is the same as the approved one: the branch starts at 68f41a7, and no history was rewritten. The lane worktree `harness/20261205-204632-bb49e2/t5` was not touched.

## Known Stubs

None. `IndexBuildError` is defined but not raised yet. That is intentional: Plan 08-03 adds the error paths that raise it.

## Self-Check: PASSED

- FOUND: src/mnv/index.py, src/mnv/cli.py, tests/test_cli_index.py
- FOUND: commit b5fcdcf is an ancestor of HEAD
