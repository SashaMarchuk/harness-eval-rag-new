# Phase 96 research

## User Constraints

Ticket 201 comment 5 supersedes the earlier discussion. Use its decision for SRC-011. The project rules reserve requirement wording for OpenSpec.

## Summary

Use the existing CLI test harness for both scenarios. Keep the audit comparison as a historical record.

## Architectural Responsibility Map

| Capability | Primary tier | Evidence |
|---|---|---|
| Cue conversion | Backend | [VERIFIED: src/mnv/ingest.py:665-669] `cue.start_ms // 1000` and `cue.end_ms / 1000` |
| Persistence | Storage | [VERIFIED: src/mnv/store.py:193-200] `CREATE TABLE utterances (` includes `start_seconds BIGINT,` |
| Presentation | CLI | [VERIFIED: tests/test_cli_show.py:55-57] `assert lines[i] == f"{i} {format_time(start)} {display_speaker(speaker)}: {text}"` |

## Standard Stack

Reuse the installed test environment. [VERIFIED: pyproject.toml:45-46,56-59] `"pytest>=8",`, `"ruff>=0.6",` and `addopts = "-m 'not model'"`. No new dependencies.

## Architecture Patterns

Use one isolated input per case. Follow [VERIFIED: tests/test_cli_show.py:40-52] `monkeypatch.chdir(tmp_path)`, `monkeypatch.setenv("MNV_LANGUAGE__MODE", "multilingual")`, `assert main(["ingest", str(DATA), "--embedder", "hash"]) == 0` and `capsys.readouterr()`. Resolve fixture paths before changing directory.

## Don't Hand-Roll

Reuse the read-only query helper. [VERIFIED: tests/test_cli_show.py:24-35] `SELECT position, start_seconds, speaker, text FROM utterances ` and `WHERE meeting_id = ? ORDER BY position`. Close the connection before invoking the CLI again.

## Common Pitfalls

- Use distinct speakers in the paired examples. [VERIFIED: src/mnv/ingest.py:646-655] `and cue.speaker == previous.speaker` can trigger merging. Keep valid end times. [VERIFIED: src/mnv/ingest.py:788-790] `if start_ms is None or end_ms is None:` leads to `start_ms = end_ms = None`.
- Check JSON conversion separately if a test fails. [VERIFIED: src/mnv/ingest.py:751-761] `return round(milliseconds)` precedes the shared cue conversion.
- Insert the audit note in the generator and compare its stdout against the document. [VERIFIED: bench/readers_report.py:23-28] Anchor after `their supported files. Each file contains two cues with millisecond timestamps.` Use the audit check mode. [VERIFIED: bench/readers.py:80-90] `if args.measure:` writes `(RESULTS / "comparison.json").write_text(output)`.

## Code Examples

Use the fixture directly and check the first displayed row against a literal. [VERIFIED: tests/fixtures/exports/teams.vtt:1-4] `<v Mira Chen>The shelf is ready.</v>`. Avoid using the formatter under test as the expected value.

## Project Constraints (from AGENTS.md)

Use synthetic data and offline hash embeddings. Preserve existing tests. Keep changes within the ticket and use English. Exclude local paths and credentials. Follow GSD for implementation and the repository's OpenSpec boundary.

## Phase Requirements

| ID | Source | Research support |
|---|---|---|
| SRC-011 | openspec/changes/ranking-for-every-language/specs/sources/spec.md | CLI and reader hooks above |

## Validation Architecture

See 96-VALIDATION.md for the test map. Use focused checks before the full suite.

## Security Domain

Input validation applies to synthetic exports. Use temporary directories and the existing parser. This phase introduces no authentication, authorization, cryptography or service interfaces.

## Sources

Local sources cited above and the ticket decision. No external packages or services required.
