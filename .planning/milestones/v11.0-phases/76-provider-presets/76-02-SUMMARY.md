---
phase: 76-provider-presets
plan: "02"
requirements-completed: [CFG-010]
---

# Provider preset execution for ticket 224

Restored the six provider files from the clean handoff b7fce69. Commit 2a6c25f carries the provider implementation and corrected fixture. The prior plan, review and verification records remain intact. The three independent failures for ticket 171 are preserved in the run verdict history. The latest validator identified the LM Studio chat request mismatch. This summary records worker checks.

## Source review

12 routes checked against the provider documentation. The README links each side and lists all seven services as untested live.

| Route | Request | Reply |
| --- | --- | --- |
| ollama `/v1/chat/completions` | [ollama](https://github.com/ollama/ollama/blob/main/docs/openapi.yaml#L2568-L2793) | [ollama](https://github.com/ollama/ollama/blob/main/docs/openapi.yaml#L2568-L2793) |
| ollama `/v1/embeddings` | [ollama](https://github.com/ollama/ollama/blob/main/docs/openapi.yaml#L3720-L3770) | [ollama](https://github.com/ollama/ollama/blob/main/docs/openapi.yaml#L3720-L3770) |
| lmstudio `/v1/chat/completions` | [lmstudio](https://lmstudio.ai/docs/developer/openai-compat/chat-completions) | [OpenAI](https://developers.openai.com/api/reference/resources/chat/subresources/completions/methods/create) |
| lmstudio `/v1/embeddings` | [lmstudio](https://lmstudio.ai/docs/developer/openai-compat/embeddings) | [OpenAI](https://developers.openai.com/api/reference/resources/embeddings/methods/create) |
| vllm `/v1/chat/completions` | [vllm](https://docs.vllm.ai/projects/ascend/en/main/tutorials/models/Step-5-Preview.html) | [vllm](https://docs.vllm.ai/projects/ascend/en/main/tutorials/models/Step-5-Preview.html) |
| vllm `/v1/embeddings` | [OpenAI, rule 1](https://developers.openai.com/api/reference/resources/embeddings/methods/create) | [OpenAI](https://developers.openai.com/api/reference/resources/embeddings/methods/create) |
| llamacpp `/v1/chat/completions` | [llamacpp](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md) | [OpenAI](https://developers.openai.com/api/reference/resources/chat/subresources/completions/methods/create) |
| llamacpp `/v1/embeddings` | [llamacpp](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md) | [OpenAI](https://developers.openai.com/api/reference/resources/embeddings/methods/create) |
| openrouter `/api/v1/chat/completions` | [openrouter](https://openrouter.ai/docs/api/api-reference/chat/create-a-chat-completion) | [openrouter](https://openrouter.ai/docs/api/api-reference/chat/create-a-chat-completion) |
| gemini `/v1beta/openai/chat/completions` | [gemini](https://ai.google.dev/gemini-api/docs/openai) | [OpenAI](https://developers.openai.com/api/reference/resources/chat/subresources/completions/methods/create) |
| gemini `/v1beta/openai/embeddings` | [gemini](https://ai.google.dev/gemini-api/docs/openai) | [OpenAI](https://developers.openai.com/api/reference/resources/embeddings/methods/create) |
| anthropic `/v1/chat/completions` | [anthropic](https://platform.claude.com/docs/en/api/openai-sdk) | [OpenAI](https://developers.openai.com/api/reference/resources/chat/subresources/completions/methods/create) |

LM Studio's Python example sends model-identifier, a system instruction to rhyme, a user introduction prompt and temperature 0.7. The compatibility page gives no reply object. I compared the entire stored reply with the OpenAI reference JSON independently. The objects matched. The embedding example uses a list of one input and prints the result. The OpenAI embedding reference supplied the reply.

Ollama publishes both objects for both routes in its OpenAPI schema. The embedding example uses /v1/embeddings. The vLLM Ascend tutorial gives a chat pair. The [vLLM compatibility list](https://docs.vllm.ai/en/latest/serving/online_serving/openai_compatible_server/#embeddings-api) lists the embeddings route without a pair. The OpenAI request and reply matched the recorded embedding example. The llama.cpp examples give both requests. Gemini gives two requests and Anthropic gives one. These pages lack sample reply objects for those routes.

OpenRouter publishes a chat pair. Its [embedding example](https://openrouter.ai/docs/api/api-reference/embeddings/create-embeddings) requests 1536 dimensions and shows three values. Both OpenRouter and Anthropic produced one load error naming the preset and embed role.

## Checks

The local server replayed seven chats and five embedding routes with synthetic keys. The tests compared paths, methods, headers, full bodies, parsed text and vectors, including probes and batches. The empty environment Ollama example resolved to http://localhost:11434/v1. A separate check passed 198 combinations of preset, role, file or environment override, and URL or key name alone or together.

- Ollama selection passed 10 tests.
- Provider suite passed 67 tests.
- Provider and configuration suites passed 253 tests including Codex and Claude examples.
- Ruff passed. Strict OpenSpec validation passed all 25 items.
- Full offline pytest passed 2819 tests. Five model tests were deselected. The existing cross-language ranking test failed as expected.

## Scope

The main comparison includes the Markdown reader, suffix default, documentation and tests inherited from integration baseline 3fb8809. The baseline comparison isolates the provider and planning files. The shared README and config hunks add only provider changes. The operator owns the inherited Markdown integration. The branch remains the assigned ticket branch.
