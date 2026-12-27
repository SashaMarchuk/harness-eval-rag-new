---
phase: 76-provider-presets
reviewed: 2026-12-27T17:35:28Z
depth: standard
files_reviewed: 6
files_reviewed_list:
  - README.md
  - src/mnv/config.py
  - src/mnv/provider_presets.py
  - src/mnv/providers.py
  - tests/fixtures/provider_presets.json
  - tests/test_provider_presets.py
findings:
  critical: 0
  warning: 0
  info: 0
  total: 0
  necessity: 0
status: clean
---

# Phase 76 provider preset review

## Summary

The review of the vLLM embeddings correction found no open issues. I compared all twelve exchanges with their linked sources, checked the README and traced the config and replay paths for CFG-010 (provider presets).

### Earlier local review (2026-12-27T07:39:56Z)

The review covered the seven presets, role validation, credential discovery and local replay for CFG-010. I checked the recorded source links and the README against the lead's decisions. The review used local files only.

## Narrative Findings (AI reviewer)

No open findings.

The prior warning about invalid keys is resolved. The loader now selects the OpenAI schema for preset declarations before applying overrides in `src/mnv/config.py:581`. The regression test checks both Ollama and OpenAI.

The LM Studio chat fixture links the compatibility page and the shared OpenAI example. The replay checks the source pair, sends the documented headers with a test key and parses the assistant message. The README records this fallback.

_Reviewer: gsd-code-reviewer_

### Follow-up review (2026-12-27T17:35:28Z)

The [LM Studio overview](https://lmstudio.ai/docs/developer/openai-compat) shows a curl request. The [chat endpoint](https://lmstudio.ai/docs/developer/openai-compat/chat-completions) shows the Python request recorded at `tests/fixtures/provider_presets.json:75`. The [embedding endpoint](https://lmstudio.ai/docs/developer/openai-compat/embeddings) uses the recorded single-item list. Both examples print results without showing a response object. The replies match the OpenAI reference examples.

The [vLLM embedding example](https://docs.vllm.ai/en/latest/models/pooling_models/embed/#openai-compatible-embeddings-api) matches the request headers and body at `tests/fixtures/provider_presets.json:234`. The full response matches the published JSON, including all 32 values. The replay checks the scalar request separately from the dimension probe and batch. The client sends the documented Accept header.

The Ollama, vLLM chat and OpenRouter examples have provider replies. The llama.cpp, Gemini and Anthropic requests match their linked examples and the response fixtures match the OpenAI references. The diff against main contains only provider work and its planning records.

_Reviewer: gsd-code-reviewer_
