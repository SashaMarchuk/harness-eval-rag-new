# Phase 8: BM25 index and mnv index command (ticket #5, IDX-001) - Context

**Gathered:** 2026-12-06
**Status:** Ready for planning (execution has a hard precondition, see D-01)

<domain>
## Phase Boundary

This phase delivers IDX-001 (Build and save a BM25 index). The requirement text is in `openspec/changes/add-search-core/specs/index/spec.md`; read it there. It is not restated here.

Out of scope: searching the index (SRCH-001, ticket #6), reading `.vtt` files (ING-002, ticket #3), remote storage, and changes to the transcripts.

</domain>

<decisions>
## Implementation Decisions

### Dependency on the WebVTT reader (classify Q1)
- **D-01:** IDX-001 needs both `.txt` and `.vtt` transcripts. The `.vtt` reader comes from ING-002 (ticket #3, phase 7, lane t3). Phase 8 uses that reader. **Hard precondition for execution:** the ING-002 reader must be on this branch. If it is absent, the execute step reports `blocked`. Do not add a stub. Do not skip `.vtt` files. Do not write a separate `.vtt` reader in this phase. Do not assume the reader's name or signature before it lands; read it from the code once it is on the branch. Sources: IDX-001 (both formats); `.planning/REQUIREMENTS.md` (ING-002 is its own requirement); CLAUDE.md "Do only what the ticket asks."
  - State on 2026-12-06: the reader is not on this branch or on the run base `ho/20261205-204632-bb49e2` (ce8940a). Lane t3 is in its plan step.

### Which files are read (classify Q2)
- **D-02:** Only the top level of `<folder>` is read; subfolders are not searched. Sources: IDX-001 says "in the folder"; CLAUDE.md says requirement text lives only in `openspec/`; the ING-001 reader `read_txt_dir` reads the top level only (`src/mnv/ingest.py:54`, STATE.md Phase 02 decision). The working brief (ticket comment 7) says "recursively"; it is not a requirement source and loses where it conflicts with the spec. A person can overrule this in the ticket thread.
- **D-03:** Files are processed in sorted path order, so the input listing order does not change the output. Source: ticket comment 7 (brief), and `read_txt_dir` already sorts.

### Index contents and output
- **D-04:** BM25 documents are chunks from ING-003 `chunk_utterances` (`src/mnv/chunking.py`), one chunk list per meeting, meeting id = file name without extension. Sources: IDX-001 ("over the chunks"), ING-003.
- **D-05:** The default output folder is `index/` (IDX-001). `.gitignore` already ignores `/index/`.
- **D-06:** After a build the command prints the number of meetings and chunks. Source: IDX-001 scenario.
- **D-07:** Determinism means byte-identical saved files for the same input, including a rebuild over an existing index. This is stricter than and compatible with IDX-001 "same ranking". No timestamps or random values in saved files; stable ordering of terms and documents. Source: ticket comments 6 and 7.
- **D-08:** BM25 settings: Okapi BM25, k1=1.5, b=0.75; tokenizer lowercases and splits on non-alphanumeric characters. These are ticket-thread decisions (comments 6 and 7), not OpenSpec requirements.

### Command entry point
- **D-09:** `mnv` is a console command with an `index` subcommand. A console command needs a `[project.scripts]` entry in `pyproject.toml`. `pyproject.toml` is on `autonomy.always_human_paths` in `.harness/config.sashko.json`. Use only the standard library (CLAUDE.md: no network, no new dependencies needed).

### Claude's Discretion
- On-disk file format and file names inside `index/` (must satisfy D-07).
- Module layout (for example `src/mnv/index.py` and `src/mnv/cli.py`) and the CLI parser (argparse).
- Behaviour on an empty folder or a missing folder: not specified by the sources. Keep it simple and test it; no traceback for a missing folder.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Requirements (OpenSpec change `add-search-core`)
- `openspec/changes/add-search-core/proposal.md` — why and non-goals of milestone 1 (no embeddings, no external services)
- `openspec/changes/add-search-core/specs/index/spec.md` — IDX-001, the requirement of this phase
- `openspec/changes/add-search-core/specs/ingest/spec.md` — ING-001, ING-002, ING-003 (readers and chunks this phase consumes)
- `openspec/changes/add-search-core/specs/search/spec.md` — SRCH-001 (next consumer of the saved index; out of scope here)
- `openspec/changes/add-search-core/specs/ci/spec.md` — CI-001 (lint and tests must stay green)
- `openspec/changes/add-search-core/design.md` — does not exist for this change.

### Project rules
- `CLAUDE.md` — small, deterministic, no network; tests with every change; do only what the ticket asks
- `.planning/REQUIREMENTS.md` — requirement IDs and status

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `src/mnv/ingest.py`: `read_txt`, `read_txt_dir` (sorted, top level), `Transcript`, `Utterance` — ING-001.
- `src/mnv/chunking.py`: `chunk_utterances(utterances, meeting_id)` and `Chunk` — ING-003.
- ING-002 `.vtt` reader: not yet on this branch (see D-01).

### Established Patterns
- Frozen dataclasses; module docstring names the requirement ID and spec path.
- Tests in `tests/` with pytest; sample data in `data/` (two `.txt`, one `.vtt`).

### Integration Points
- New `mnv` console entry point (D-09); saved index is later loaded by SRCH-001.

</code_context>

<specifics>
## Specific Ideas

No specific requirements beyond the decisions above — open to standard approaches.

</specifics>

<deferred>
## Deferred Ideas

- A flag to choose the output folder (assumption in comment 6 mentions a configurable path; IDX-001 only fixes the default `index/`). Not needed by any acceptance check.
- Recursive folder search (brief, comment 7) — see D-02; a new ticket if wanted.

</deferred>

---

*Phase: 08-bm25-index-and-mnv-index-command-ticket-5-idx-001*
