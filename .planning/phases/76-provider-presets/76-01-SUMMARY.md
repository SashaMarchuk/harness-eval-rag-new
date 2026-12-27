---
phase: 76-provider-presets
plan: "01"
requirements-completed: [CFG-010]
status: complete
---

# Provider presets

The loader expands the seven presets after overrides. The README lists defaults, documentation and replay sources. The tests use loopback only.

Ollama uses both OpenAPI examples, including the shortened vector. LM Studio embeddings and both llama.cpp replies use rule 1. Gemini and Anthropic use their compatibility examples with shared OpenAI replies. The provider references lack those response examples. No real service was tested.

The lead's final fixture decision supersedes the earlier review. vLLM uses the OpenAI embedding request and reply under rule 1. The replay sets a local test key for the documented authorization header. The embedder separately checks the probe and batched float requests. OpenRouter publishes three values for a 1536-dimensional request. Its preset now rejects the embed role.

## Checks

- Preset suite, 65 passed.
- Full offline pytest, 2762 passed, 5 deselected, 1 expected cross-language failure.
- Ruff and strict OpenSpec validation passed. All 25 OpenSpec items passed.
- Git whitespace check passed.
