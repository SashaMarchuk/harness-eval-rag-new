# Phase 83 research

## User Constraints

Use the lead decision on ticket 208 for the question paragraph of D4. Keep checks offline with fakes and recorded translations. Use the shared planning lock for milestone state edits.

## Project Constraints (from AGENTS.md)

Use GSD for implementation. Read the linked specs and list proposal, design and delta specs in canonical references. Keep requirement text in OpenSpec. Use the repository's OpenSpec process for source changes. Limit work to the ticket. Test every change without skipping or weakening tests. Use the hash embedder, avoid network models and weight downloads. Use uv for tests and Ruff. Keep local paths out of tracked files. Use English for comments and PRs. Include page media in the PR description under PRC-001.

## Summary

Reuse the existing detector and translation adapter. Plan a request-scoped preparation step after store checks. Keep the original input available to the answer role. [VERIFIED: src/mnv/translation.py:24-72; src/mnv/find.py:417-458; src/mnv/answer.py:111-116]

## Architectural Responsibility Map

| Concern | Owner | Integration point |
|---|---|---|
| Question preparation | Backend | CLI, answer and MCP callers [VERIFIED: src/mnv/cli.py:885-970; src/mnv/mcp_search.py:185-188] |
| Evidence | Storage and backend | Utterance rows and candidate loading [VERIFIED: src/mnv/store.py:151-151; src/mnv/find.py:338-363] |
| Display | Server rendering | Result and form templates [VERIFIED: src/mnv/web.py:134-165] |

<phase_requirements>
## Phase Requirements

| ID | Research support |
|---|---|
| TRN-004 | Query preparation and entry point tests |
| TRN-008 | Evidence projection and serializer tests |

</phase_requirements>

## Standard Stack

Use the existing project dependencies. The manifest declares `"py3langid>=0.4.0"` and `"pytest>=8"`. [VERIFIED: pyproject.toml:18-18; pyproject.toml:45-45]

## Architecture Patterns

CLI or service → resolve stores → check modes and identities → prepare query per mode → retrieve → render or answer. Place retrieval metadata alongside results. [VERIFIED: src/mnv/find.py:417-458; src/mnv/answer.py:111-127]

## Don't Hand-Roll

Reuse `translate` and the reply validation helper. Check local support using the existing ingest branch. Keep the meeting classifier separate. [VERIFIED: src/mnv/translation.py:32-72; src/mnv/translation.py:91-92; src/mnv/translation.py:166-184]

## Common Pitfalls

- Move keyword tokenization into the per-query path alongside embedding. The existing function tokenizes before opening stores. Preserve preflight validation before any provider call. [VERIFIED: src/mnv/find.py:417-458]
- Inspect the separate web index route and the HTTP answer route. The former calls index search directly, while the latter delegates to the answer builder. [VERIFIED: src/mnv/api.py:149-154; src/mnv/http_server.py:85-85]
- Check both MCP search serializers and the get projection. Preserve existing response limits and cursor behavior. [VERIFIED: src/mnv/mcp_search.py:25-54; src/mnv/mcp_search.py:99-111; src/mnv/mcp_search.py:181-207; src/mnv/mcp_fetch.py:175-203]
- Trace window and segment evidence to constituent utterances. Reuse the original column lookup in show and inspect quote matching within cited ranges. [VERIFIED: src/mnv/find.py:59-69; src/mnv/show.py:43-51; src/mnv/enrich_items.py:93-122]

## Code Examples

Detector ranking call `_detector().rank(text)`. [VERIFIED: src/mnv/translation.py:32-33]

## Validation Architecture

Use the two benchmark files under tests/eval/bench. The line counts are 60 and 240 respectively. [VERIFIED: wc -l tests/eval/bench/retrieval-gold*.jsonl]

| ID | Proposed test command |
|---|---|
| TRN-004 | `HF_HUB_OFFLINE=1 uv run --offline pytest tests/test_question_translation.py` |
| TRN-008 | `HF_HUB_OFFLINE=1 uv run --offline pytest tests/test_bilingual_results.py` |

Create the proposed tests with the implementation. Run focused checks per task and the full offline suite before verification.

## Security Domain

Apply input and output checks to both forms. Reuse HTML escaping and fixed failure messages. Keep provider diagnostics out of public responses. [VERIFIED: src/mnv/web.py:134-165; src/mnv/mcp_search.py:190-203]

## Sources

High confidence for repository integration points from direct source inspection. Use the translation delta spec and design D2, D4 and D6 for planning. No new dependencies proposed.
