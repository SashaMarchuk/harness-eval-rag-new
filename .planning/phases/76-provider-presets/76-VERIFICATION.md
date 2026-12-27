---
phase: 76-provider-presets
verified: 2026-12-27T07:54:51Z
status: passed
score: 4/4 must-haves verified
behavior_unverified: 0
overrides_applied: 0
covered_files: [
    ".planning/phases/76-provider-presets/76-01-PLAN.md",
    ".planning/phases/76-provider-presets/76-01-SUMMARY.md",
    "README.md",
    "openspec/changes/first-answer-in-minutes/specs/providers/spec.md",
    "src/mnv/config.py",
    "src/mnv/openai_embeddings.py",
    "src/mnv/provider_presets.py",
    "src/mnv/providers.py",
    "tests/fixtures/provider_presets.json",
    "tests/test_provider_presets.py"
  ]
covered_digest: "v4:sha256:c653125d3e0a841c6484e9b1b386a4a942420b2f3c7fe8e9a902c1b7cdc71e04"
re_verification:
  previous_status: passed
  previous_score: 4/4
  gaps_closed: []
  gaps_remaining: []
  regressions: []
---

# Phase 76 — Provider presets

The roadmap maps plan 76-01 to [CFG-010](../../../openspec/changes/first-answer-in-minutes/specs/providers/spec.md) alone. I checked the four scenarios again after the fixture and configuration changes.

| Scenario | Verdict | Evidence |
| --- | --- | --- |
| Defaults | Verified | `test_ollama_defaults` loads only the two fields with an empty environment. The provider resolved to OpenAI at http://localhost:11434/v1 with no credential names or missing variables. |
| README table | Verified | `test_readme_and_defaults` matched seven unique rows to the loaded URL, key name, embedding flag and source host. README lines 217–223 show seven No entries, three Rule 1 entries and both response shape labels. |
| Embed role refused | Verified | `test_openai_options` matched the exact exception. `test_chat_only_embed_cli` returned exit 1 and exactly one stderr line for each chat-only preset. The Anthropic line was `mnv: error: models.embed does not accept anthropic`. |
| Recorded contract | Verified | `test_contract` passed seven chat cases, five embedding cases and two refusal cases. The server recorded requests on loopback. |

## Fixture evidence

| Preset | Chat | Embed | Source lines in tests/fixtures/provider_presets.json |
| --- | --- | --- | --- |
| Ollama | Passed | Passed | 4–5 and 43–44 cite Ollama OpenAPI. The embedding path is /v1/embeddings. |
| LM Studio | Passed | Passed | 77–78, 133 and 136–137 link LM Studio, the OpenAI chat exchange and the OpenAI embedding reply. |
| vLLM | Passed | Passed | 172–173 and 232–233, 265 link the vLLM chat example, the embedding endpoint and the OpenAI embedding exchange. |
| llama.cpp | Passed | Passed | 270–271 and 328–329 link the server documentation and both OpenAI replies. |
| OpenRouter | Passed | Refused | 364–365 link the provider chat example. The fixture contains only chat. |
| Gemini | Passed | Passed | 413–415 and 468–470 link Google examples and explain the OpenAI replies. |
| Anthropic | Passed | Refused | 504–506 link the Anthropic example and explain the OpenAI reply. |

I checked the recorded source links against the lead's decisions in ticket 171 (provider presets), comments 7, 11, 13 and 20. Both fallback requests cite the same OpenAI page as their replies. All eight OpenAI replies matched the corresponding endpoint object in the llama.cpp entries. This comparison used local files. The README explains the OpenRouter refusal and labels all three Rule 1 presets. Gemini and Anthropic carry the response shape label and the three fixture notes.

## Wiring

The GSD artifact query passed all four entries. The link query found the fixture path. Its path matcher missed the two dotted Python imports. I traced both imports to their calls and exercised them in the tests.

- `config.py:23,1136–1140,1196–1197` links overrides to preset expansion. The declaration takes precedence over defaults. `test_openai_options` compared file and environment settings against explicit OpenAI roles across five roles.
- `tests/test_provider_presets.py:15–21,248–293` connects the fixtures to `OpenAIProvider` and `OpenAIEmbedder`. Chat and embeddings reach the same transport at `providers.py:256` and `openai_embeddings.py:87`.
- The loopback guard checks the origin before sending. `check_request` compares method, path, application headers and full JSON. It normalizes the test key and excludes transport headers. The tests check assistant content, embedding data counts and normalized vectors. The embedder probe and batch each have separate request checks.

## Checks

No debt markers, separate probes, human checks or deferred items surfaced. This phase has no rendered data.

- `UV_OFFLINE=1 HF_HUB_OFFLINE=1 uv run pytest -q tests/test_provider_presets.py` passed 67 cases in 0.61 seconds.
- `UV_OFFLINE=1 HF_HUB_OFFLINE=1 uv run pytest -q` exited 0 with 2,783 passed, 5 deselected and 1 expected failure in 349.65 seconds.
- `UV_OFFLINE=1 uv run ruff check .` passed.
- `OPENSPEC_TELEMETRY=0 openspec validate --all --strict` passed all 25 items.
