# Phase 76 research

## User Constraints

Ticket 171, group 7. See CFG-010 and design D2, D4. Use public documentation and synthetic loopback tests.

## Project Constraints (from AGENTS.md)

Use GSD, keep requirement text in OpenSpec, test every change offline and retain existing tests. Use English, avoid local home paths and limit changes to this ticket.

## Summary

Normalize at the role boundary. Check credential discovery separately because it runs before role construction. Validate against independent wire examples.

## Architectural Responsibility Map

| Capability | Primary tier | Secondary tier | Rationale |
|---|---|---|---|
| Preset resolution | Configuration | CLI | Shared loader |
| Request and response handling | Provider | Test server | Existing protocol |
| Reference table | Documentation | Tests | Compare against loaded values |

## Phase Requirements

CFG-010 → openspec/changes/first-answer-in-minutes/specs/providers/spec.md

## Standard Stack

Reuse the existing dependencies. [VERIFIED: pyproject.toml:7-39] `"httpx==0.29.0"`, `"pytest>=8"`, `"ruff>=0.6"`. No installations planned.

## Architecture Patterns

[VERIFIED: src/mnv/config.py:1176-1191] `_apply_overrides(models, settings, overrides, environ, credentials, secrets)` precedes `_build_role(role, models.get(role, "off"), secrets)`. Apply defaults to a fresh mapping at this boundary. Guard against unhashable malformed type values before registry lookup.

[VERIFIED: src/mnv/config.py:208-213] `return _OPENAI_FIELDS | specific`. Reuse role-specific schema resolution. Keep preset metadata in a small standalone module.

## Don't Hand-Roll

[VERIFIED: src/mnv/providers.py:165-180] `body = {**payload, "model": self.model}`. Reuse the existing request builder. [VERIFIED: src/mnv/providers.py:242-256] `content = data["choices"][0]["message"]["content"]`. Select a compatible non-streaming example.

## Common Pitfalls

[VERIFIED: src/mnv/openai_embeddings.py:28-44] `probe = self._request(["dimension probe"], self._dimensions)`. Account for this extra call separately from the recorded example. Keep the fixture intact and test the parsed vector.

## Code Examples

[VERIFIED: src/mnv/config.py:1127-1154] `return RoleConfig(provider, options)`. Assert the effective provider and options through the public loader.

## Security Domain

Apply ASVS V2 to credential references and V5 to input validation. V3, V4 and V6 introduce no new mechanisms here. Test redaction and override precedence with fake values. Check both effective and superseded names in credential discovery. [VERIFIED: src/mnv/config.py:1176-1183] `secrets = credential_values(diagnostic_names, environ)`.

## Validation Architecture

Use `uv run --offline pytest tests/test_provider_presets.py` for CFG-010. Add the test module and independent fixtures during execution. Run `uv run --offline pytest`, `uv run --offline ruff check .` and `openspec validate --all --strict` at the phase gate.

## Sources

Public documentation reviewed for route discovery. Verify the exact example and record its direct URL during execution.

- Ollama local examples use port 11434 and ignore the SDK key. [CITED: https://docs.ollama.com/api/openai-compatibility]
- LM Studio examples use port 1234. [CITED: https://lmstudio.ai/docs/developer/openai-compat]
- vLLM examples use port 8000. Check the serving model task. [CITED: https://docs.vllm.ai/en/latest/serving/online_serving/openai_compatible_server/]
- llama.cpp server examples use port 8080. Check embedding startup options and the /v1 route. [CITED: https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md]
- OpenRouter lists /api/v1/embeddings. [CITED: https://openrouter.ai/docs/api/reference/overview]
- Gemini uses /v1beta/openai/ and GEMINI_API_KEY. [CITED: https://ai.google.dev/gemini-api/docs/openai]
- Anthropic uses /v1/ and ANTHROPIC_API_KEY. [CITED: https://platform.claude.com/docs/en/api/openai-sdk]
- OpenRouter quickstart shows OPENROUTER_API_KEY and https://openrouter.ai/api/v1. [CITED: https://openrouter.ai/docs/quickstart]

## Assumptions Log

Use the ticket's recorded assumptions. Confirm each wire example against its primary reference before copying.
