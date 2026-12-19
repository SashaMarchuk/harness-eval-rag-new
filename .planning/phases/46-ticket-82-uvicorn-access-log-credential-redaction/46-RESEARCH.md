# Phase 46 research — Uvicorn access logging

## User Constraints

Scope the implementation to ticket 82. Use synthetic configuration and ordinary loopback requests for post-fix verification. [CITED: phase assignment]

<phase_requirements>

| ID | Canonical text | Implementation boundary |
|---|---|---|
| CFG-003 | [Secrets](../../../openspec/specs/providers/spec.md#requirement-cfg-003-secrets) | CLI logging configuration and terminal output |

</phase_requirements>

## Summary

Configure the access formatter alongside the existing diagnostic formatter. The serve command already uses a private copy of the Uvicorn configuration when credentials are configured: `log_config = deepcopy(uvicorn.config.LOGGING_CONFIG)`. Preserve its normal startup and error output. [VERIFIED: src/mnv/cli.py:670-689]

## Architectural Responsibility Map

| Responsibility | Owner | Evidence |
|---|---|---|
| Select formatters for this server invocation | CLI | `options["log_config"] = log_config` [VERIFIED: src/mnv/cli.py:680-689] |
| Render the native access line | Uvicorn | `class AccessFormatter(ColourizedFormatter)` [VERIFIED: Uvicorn 0.55.0 logging.py:73-117] |
| Decide whether rendered text can be emitted | Existing config redaction helper | `def redact_diagnostic(text: str, secrets: Collection[str]) -> str:` [VERIFIED: src/mnv/config.py:419-428] |

## Standard Stack

Use the locked Uvicorn `version = "0.55.0"` and pytest `version = "9.2.0"`. No package installation beyond project sync is proposed. [VERIFIED: uv.lock:2044-2045] [VERIFIED: uv.lock:1578-1579]

## Architecture Patterns and Code Examples

Delegate rendering to Uvicorn’s access formatter, then pass the complete result through the existing redaction helper. Its return path for safe text is `return text`. Return only the checked result. This preserves standard access fields and avoids assembling extra unchecked output after redaction. [VERIFIED: src/mnv/config.py:419-428] [VERIFIED: Uvicorn 0.55.0 logging.py:97-117]

The existing configuration pattern is `log_config["formatters"]["default"].update(` and Uvicorn separately declares `"()": "uvicorn.logging.AccessFormatter"`. Configure the access entry on the same private copy. [VERIFIED: src/mnv/cli.py:680-689] [VERIFIED: Uvicorn 0.55.0 config.py:83-96]

## Don't Hand-Roll

Reuse the credential-aware marker selector (`return next(redaction_markers(secrets), "")`) and Uvicorn’s access-line rendering. [VERIFIED: src/mnv/config.py:409-427] [VERIFIED: Uvicorn 0.55.0 logging.py:97-117]

## Common Pitfalls and Validation Architecture

- A mocked runner checks arguments only. Keep the existing argument assertions, including `assert kwargs == {"host": host, "port": port, "workers": 1}`. [VERIFIED: tests/test_cli_serve.py:30-66]
- Use a subprocess for post-fix verification. The bind-error test demonstrates temporary configuration, a minimal child environment, captured streams, and a bounded timeout (`check=False, timeout=10,`). [VERIFIED: tests/test_cli_serve.py:70-94]
- For successful serving, let the server bind an ephemeral loopback port, wait with a deadline, and always terminate and reap the child. Make ordinary harmless requests and assert response status, expected access output, and absence of the synthetic value from both captured streams. Include a control that proves safe requests still produce standard access lines. Keep existing bind-error coverage. These are proposed verification steps.
- Focused gate: `uv run pytest tests/test_cli_serve.py`. Project gates: `uv run pytest` and `uv run ruff check .`. [VERIFIED: AGENTS.md:7-10]

## Security Domain

Scope review to disclosure through terminal logs. Check the final formatted string and retain each handler’s existing destination. Verify with a disposable test environment and inspect both streams. No live provider credentials are needed for the proposed checks.

## Project Constraints (from AGENTS.md)

Use the prescribed install, test and lint commands. Keep models optional, respect the pinned local model and offline test defaults, add tests, preserve all existing tests, and limit changes to the ticket. Use portable tracked paths and English PRs and comments. Follow the PR media rule for visible-page changes. [VERIFIED: AGENTS.md:7-19]

Keep requirements in OpenSpec, follow its ID/source mapping for milestones, consult linked specs, record proposal/design/delta references for applicable changes, implement through GSD, and archive the change after PR merge. [VERIFIED: AGENTS.md:21-26]

## Environment and Confidence

Local tool probe returned `uv 0.13.8`. The locked Uvicorn formatter source was available in the local package cache. Confidence is high for the configuration and formatter boundaries. This research used static inspection only; runtime verification belongs to the implementation phase. [VERIFIED: uv --version; cached Uvicorn 0.55.0 config.py:83-103 and logging.py:73-117]
