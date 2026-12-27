---
phase: 76-provider-presets
verified: 2026-12-27T09:58:15Z
status: gaps_found
score: 4/4 must-haves verified
behavior_unverified: 0
overrides_applied: 0
covered_files: [
    ".planning/phases/76-provider-presets/76-01-PLAN.md",
    ".planning/phases/76-provider-presets/76-01-SUMMARY.md",
    ".planning/phases/76-provider-presets/76-02-PLAN.md",
    ".planning/phases/76-provider-presets/76-02-SUMMARY.md",
    "README.md",
    "openspec/changes/first-answer-in-minutes/specs/providers/spec.md",
    "src/mnv/config.py",
    "src/mnv/openai_embeddings.py",
    "src/mnv/provider_presets.py",
    "src/mnv/providers.py",
    "tests/fixtures/provider_presets.json",
    "tests/test_config_docs.py",
    "tests/test_provider_presets.py"
  ]
covered_digest: "v4:sha256:504715830f559807e5c7ac46b7b2824fcde41a57ccef520ac29b6d1470473079"
re_verification:
  previous_status: passed
  previous_score: 4/4
  gaps_closed: []
  gaps_remaining: []
  regressions: []
gaps:
  - truth: "Ticket 224 final diff against main"
    status: failed
    reason: "Both comparisons include phase 75 Markdown transcript changes."
    artifacts:
      - path: src/mnv/markdown.py
        issue: "104 added lines for the Markdown reader."
      - path: tests/test_ingest_markdown.py
        issue: "204 added lines for Markdown tests."
      - path: README.md
        issue: "Markdown ingestion instructions appear alongside the preset table."
    missing:
      - "A provider-only diff against main."
---

# Phase 76 — Provider presets

Ticket 224 (provider fixture verification) fails the branch scope check. Both `git diff --name-only main HEAD` and `git diff --name-only main...HEAD` include phase 75 (Markdown transcripts), `src/mnv/ingest.py`, the Markdown reader, its tests and related CLI tests. `git diff main HEAD -- README.md` adds Markdown ingestion examples. The narrower comparison with the classification commit `3fb8809` excludes those changes. `git diff --check main HEAD` passed whitespace checks.

## Goal achievement

Both phase plans map to [CFG-010 (provider presets)](../../../openspec/changes/first-answer-in-minutes/specs/providers/spec.md). The four scenario checks passed.

| Scenario | Verdict | Evidence |
| --- | --- | --- |
| Defaults | Verified | `test_ollama_defaults` loaded the two-field summarize example with an empty environment. The URL was http://localhost:11434/v1 and no key was required. |
| README table | Verified | `test_readme_and_defaults` checked seven rows, URLs, key names, embedding flags, sources and seven No entries. `test_openai_options` compared preset and explicit OpenAI settings across five roles, including file and environment overrides for both defaults. |
| Embed role refused | Verified | `test_contract`, `test_openai_options` and `test_chat_only_embed_cli` exercised both refusals at load. Each CLI check returned exit 1 with one line. Anthropic produced `mnv: error: models.embed does not accept anthropic`. |
| Recorded contract | Verified | `test_contract` replayed seven chats and five embeddings. `check_request` compared method, path, application headers and full JSON with a test key. The tests checked assistant content, embedding counts, dimension probes and normalized vectors. |

## Source review

I checked the public examples against the fixture and README rows using ticket 224 comment 1 (provider source decision). Comparing JSON with `git show b7fce69:tests/fixtures/provider_presets.json` confirmed eleven identical fixtures and all twelve original replies. Only the LM Studio chat request and its source metadata changed. Eight fallback replies match the corresponding OpenAI examples.

| Preset | Request and reply evidence |
| --- | --- |
| Ollama | The OpenAPI chat and embedding examples at lines 2568–2793 and 3720–3770 show both sides. The chat uses gemma4:31b and the embedding uses embeddinggemma. |
| LM Studio | The [chat SDK example](https://lmstudio.ai/docs/developer/openai-compat/chat-completions) uses model-identifier, a system instruction to rhyme, a user introduction prompt and temperature 0.7. The [embedding example](https://lmstudio.ai/docs/developer/openai-compat/embeddings) passes the cat sentence as a list. Neither page gives a sample reply. Both fixtures use the OpenAI response. |
| vLLM | The Step-5-Preview tutorial section 6.1 shows the step request and matching reply. The compatibility page lists embeddings without a request or reply example. Both embedding fixtures use OpenAI under Rule 1. |
| llama.cpp | The server README shows chat and embedding curl requests at lines 1456 and 1680. The timing illustration has empty choices. Both usable replies come from OpenAI. |
| OpenRouter | The chat reference shows the capital-of-France request and the Paris answer. The embedding example requests 1,536 dimensions and shows three values. The embedding refusal remains in place. |
| Gemini | Google's compatibility examples show gemini-helium chat and gemini-embedding-2 input. Both replies use OpenAI. |
| Anthropic | The compatibility SDK shows claude-opus-5-6 with system and user messages. The reply uses OpenAI. |

The [OpenAI chat reference](https://developers.openai.com/api/reference/resources/chat/subresources/completions/methods/create) shows the gpt-6.2-sol response. The [embedding reference](https://developers.openai.com/api/reference/resources/embeddings/methods/create) shows the three-dimensional text-embedding-3-small request and response. README lines 233–239 link each source.

## Wiring and checks

GSD artifact checks passed 4/4 and 3/3. The link matcher found the fixture in both plans. It missed Python imports. Manual tracing confirmed `config.py:23,1137–1140,1197` calls `expand_preset` after applying overrides. The preset registry supplies defaults and the declaration takes precedence. `tests/test_provider_presets.py:15–18,285–314` exercises the imported chat and embedding clients against the loopback server. No rendered data, deferred checks, debt markers, human checks or separate probes surfaced.

- `UV_OFFLINE=1 HF_HUB_OFFLINE=1 uv run pytest -q tests/test_provider_presets.py tests/test_config_docs.py -k "provider_presets or command_readme_example"` passed 69 cases. Both README command examples loaded with the expected arguments and Claude output field.
- `UV_OFFLINE=1 HF_HUB_OFFLINE=1 uv run pytest -q` passed 2,819 cases with 5 deselected and 1 expected failure in 365.79 seconds.
- `UV_OFFLINE=1 uv run ruff check .` passed.
- `OPENSPEC_TELEMETRY=0 openspec validate --all --strict` passed 25 items.

## Prior worker record

The following record preserves the earlier worker checks for ticket 171 (provider review). The independent failures remain separate. The latest finding concerned the LM Studio chat request.

### Phase 76 — Previous verification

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
