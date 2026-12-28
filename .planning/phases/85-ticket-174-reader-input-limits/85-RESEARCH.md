# Phase 85 — Reader research

## User Constraints

Ticket 174, task group 1, milestone v12.0. Use the lead's allocation and the working brief. Keep ranking, translation and other groups outside this phase.

## Summary

Start at the shared parser and trace both paths into it. Sync parses before caching. Routing later parses cached bytes and extracts text separately. [VERIFIED: src/mnv/sources.py:425-455] [VERIFIED: src/mnv/routing.py:162-189]

## Architectural Responsibility Map

| Capability | Primary tier | Secondary tier | Rationale |
|---|---|---|---|
| Settings | Python configuration | CLI | Extend the existing field schema. |
| Input checks | Python readers | File and Drive adapters | Guard materialization and dispatch. |
| Refusal handling | Source loop | CLI | Keep recoverable outcomes distinct from failures. |

## Project Constraints (from AGENTS.md)

Use GSD and cite OpenSpec only. Keep tests offline with the hash embedder. Add tests without skips or weakened checks. Use English comments and portable paths. Scope changes to this ticket. PRC-001 applies to page changes.

<phase_requirements>

## Phase Requirements

| ID | Reference | Research support |
|---|---|---|
| SEC-001 | openspec/changes/quality-and-security/specs/security/spec.md | Reader and sync paths |
| CFG-001 | openspec/specs/providers/spec.md | Configuration schema |
| ONB-003 | openspec/specs/onboarding/spec.md | Diagnostic formatting |

</phase_requirements>

## Standard Stack

Use the existing Python runtime and test framework. [VERIFIED: pyproject.toml] `requires-python = ">=3.11"`, `"python-docx==1.2.0"`, `"pytest>=8"`. No new packages proposed.

## Architecture Patterns

File or export → bounded acquisition → byte dispatch → format-specific checks → parse summary → cache or source outcome → CLI.

- Extend `Limits` and the `"limits"` schema together. Follow `"max_results": Field(_positive_int)` and `limits=Limits(**settings["limits"])`. [VERIFIED: src/mnv/config.py:341-346,387-392,1241]
- Thread settings through `parse_summary` and `parse_transcript_bytes`. Audit `read_transcript`, `parse_txt`, `parse_vtt`, Markdown dispatch and `transcript_text` for the same checks. [VERIFIED: src/mnv/ingest.py:58-106,864-965] [VERIFIED: src/mnv/sources.py:73-80]
- Replace unbounded local reads at the reader boundary. Trace `content = path.read_bytes()` in sync and add, `raw = source.read_bytes()` in store ingestion, and cache reads in routing. Include index callers of `read_transcript`. [VERIFIED: src/mnv/sources.py:425-437] [VERIFIED: src/mnv/upload.py:66-73] [VERIFIED: src/mnv/store.py:482-493] [VERIFIED: src/mnv/routing.py:161-177] [VERIFIED: src/mnv/index.py:172-180]
- Inspect both Drive media paths for bounded acquisition. The current calls end in `.execute()`. [VERIFIED: src/mnv/gdrive.py:185-193]

## Don't Hand-Roll

Keep the existing JSON and document parsers. Use a lexical depth guard before decoding and a ZIP metadata check before opening the document. Reuse the structured diagnostic and redaction path.

## Common Pitfalls

- `except (ValueError, RecursionError):` in `_whisper_segments` can hide a limit exception. Check depth outside this handler and distinguish escaped quotes from structural delimiters. [VERIFIED: src/mnv/ingest.py:592-609]
- `document = docx.Document(io.BytesIO(raw))` precedes paragraph extraction. Check the aggregate size of all archive entries before this call. Keep limit diagnostics outside the generic document exception handler. [VERIFIED: src/mnv/docx_text.py:27-44]
- Both source loops catch `ValueError`. Handle refusals first and keep present keys for removal tracking. Sync's failure predicate checks `line.startswith("error\t")` and the separate errors list. Extend CLI reporting without adding a failure. [VERIFIED: src/mnv/sources.py:47-51,418-445,485-528] [VERIFIED: src/mnv/cli.py:733-755]

## Code Examples

Use the existing `_command_error(message, secrets, "Check the source file and retry.")` call as the reporting pattern. [VERIFIED: src/mnv/cli.py:745-752]

## Validation Architecture

| ID | Test focus | Proposed command |
|---|---|---|
| SEC-001, ONB-003 | Folder CLI, Drive, archive accounting, depth, line boundaries and all dispatch paths | `uv run --offline pytest tests/test_reader_limits.py` |
| CFG-001 | Defaults, precedence and table parity | `uv run --offline pytest tests/test_config.py tests/test_config_docs.py` |

Create synthetic cases alongside the implementation. Run the focused checks per task and the full offline suite at the phase gate. Instrument archive reads and check elapsed time separately.

## Security Domain

V5 input validation applies to the reader boundary. Authentication, session management, access control and cryptography remain outside scope. Cover resource exhaustion with early limits and output injection with the existing field normalization. [VERIFIED: src/mnv/sources.py:59-70]

## Sources and confidence

High confidence in local call sites from direct source reads. Proposed controls need execution checks. No dependency installation or remote research.
