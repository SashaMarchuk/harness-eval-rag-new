# Phase 8: BM25 index and mnv index command (ticket #5, IDX-001) - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-12-06
**Phase:** 08-bm25-index-and-mnv-index-command-ticket-5-idx-001
**Areas discussed:** WebVTT reader dependency, folder depth
**Mode:** `/gsd-discuss-phase 8 --auto` run by an unattended harness grill step; answers come from the repository and the ticket thread, not from a person.

---

## WebVTT reader dependency (classify Q1)

| Option | Description | Selected |
|--------|-------------|----------|
| Wait for ING-002 (ticket #3) | Build on the reader from phase 7; execution is blocked until it is on the branch | ✓ |
| Index `.txt` only now | Contradicts IDX-001 (every `.txt` and `.vtt`) | |
| Write a `.vtt` reader here | Duplicates ticket #3; breaks CLAUDE.md "Do only what the ticket asks" | |

**Choice:** Wait for ING-002. Sources: IDX-001, REQUIREMENTS.md, CLAUDE.md.

---

## Folder depth (classify Q2)

| Option | Description | Selected |
|--------|-------------|----------|
| Top level only | IDX-001 "in the folder"; matches `read_txt_dir` | ✓ |
| Recursive | Working brief (comment 7); not a requirement source | |

**Choice:** Top level only. Conflict with the brief recorded; a person can overrule it.

---

## Claude's Discretion

File format, file names, module layout, CLI parser, empty/missing-folder handling.

## Deferred Ideas

Output-folder flag; recursive search.
