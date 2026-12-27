---
phase: 76-provider-presets
verified: 2026-12-27T18:09:09Z
status: passed
score: 4/4 must-haves verified
behavior_unverified: 0
overrides_applied: 0
covered_files: [".planning/phases/76-provider-presets/76-01-PLAN.md",".planning/phases/76-provider-presets/76-01-SUMMARY.md",".planning/phases/76-provider-presets/76-02-PLAN.md",".planning/phases/76-provider-presets/76-02-SUMMARY.md","README.md","openspec/changes/first-answer-in-minutes/specs/onboarding/spec.md","openspec/changes/first-answer-in-minutes/specs/providers/spec.md","src/mnv/config.py","src/mnv/openai_embeddings.py","src/mnv/provider_presets.py","src/mnv/providers.py","tests/fixtures/provider_presets.json","tests/test_config_docs.py","tests/test_provider_presets.py"]
covered_digest: "v4:sha256:97c96f3b8409e642a347d3fde5c6a8ace95649fedc828a851333f0d6815a8062"
re_verification:
  previous_status: gaps_found
  previous_score: 4/4
  gaps_closed:
    - "Ticket 224 final diff against main"
  gaps_remaining: []
  regressions: []
---

# Phase 76 — Provider presets

The scope check now passes at `85e54af` (Doctor specification alignment). Both plans map to [CFG-010 (provider presets)](../../../openspec/changes/first-answer-in-minutes/specs/providers/spec.md). The four scenarios passed again.

## Branch scope

`git diff --name-status main HEAD` against `d66f47d` (Doctor output merge) shows six provider files, phase 76 records, two roadmap entries and plan counts. The README and Python hunks cover preset guidance, config expansion, the JSON Accept header and optional chat fields. The onboarding specification, Markdown reader, tests, phase 75 records and one-store files match main. The comparisons with `3fb8809` (classification baseline) show the same integration changes on both sides. Both `git diff --check main HEAD` and `git diff --check 3fb8809 HEAD` passed.

## Current evidence

| Scenario | Result | Evidence |
| --- | --- | --- |
| Defaults | Verified | `test_ollama_defaults` loaded llama3.2 with an empty environment, resolved http://localhost:11434/v1 and found no required key. |
| README table | Verified | `test_readme_and_defaults` matched seven rows, default URLs, key names, embedding flags, documentation hosts, request and reply links and seven No entries for live testing. `test_openai_options` compared every field in `config.py:126–141` with explicit OpenAI roles. A separate Python check passed 198 combinations across 33 supported preset and role pairs with URL, key or both overrides in YAML and the environment. |
| Embed role refused | Verified | `test_openai_options`, `test_contract` and `test_chat_only_embed_cli` checked both refusals during loading. The CLI returned 1 with a single diagnostic for each. Anthropic produced `mnv: error: models.embed does not accept anthropic`. |
| Recorded contract | Verified | `test_contract` exercised seven chats and five embedding routes. The guarded loopback handler recorded each POST. `check_request` compared paths, application headers with a normalized key and complete JSON bodies. The clients parsed assistant text and normalized vectors. The embedding checks covered the original request, dimension probe and batch separately. |

`UV_OFFLINE=1 HF_HUB_OFFLINE=1 uv run pytest -q tests/test_provider_presets.py tests/test_config_docs.py -k "provider_presets or command_readme_example"` passed 69 cases with 13 deselected in 3.29 seconds. The Codex and Claude examples loaded with their documented arguments. Claude used `structured_output`.

## Sources and history

The source comparison below records the twelve public examples. The fixture and README still agree on all twelve request links and reply links. Comparing the JSON with `b7fce69` (clean provider handoff) showed ten unchanged exchanges. LM Studio changed its chat request, request link and response note. The reply stayed intact. vLLM changed both embedding examples and their source details. The seven OpenAI replies cover LM Studio, llama.cpp, Gemini and Anthropic. The other five replies use provider examples.

The earlier phase plans, reviews, summaries and verification records remain available. The independent verdicts for ticket 171 (original provider review) remain separate. The previous report retains its original scope finding and gate results.

## Wiring and quality

GSD `verify.artifacts` passed 4/4 and 3/3. Both `verify.key-links` checks found the fixture path. The matcher missed dotted Python imports. Manual tracing confirmed that `config.py:23,1137–1140,1197` expands the effective declaration after overrides. The registry applies explicit values over defaults. The replay connects the fixture to the imported clients in `tests/test_provider_presets.py:15–21,285–314`. The clients send the recorded requests and parse the server replies. No unresolved debt markers, separate probes, deferred items or human checks surfaced.

## Public reference checks

I checked the linked examples for all twelve exchanges against the fixture and README. The [LM Studio chat SDK example](https://lmstudio.ai/docs/developer/openai-compat/chat-completions) matches the model, ordered messages and temperature. The [embedding example](https://lmstudio.ai/docs/developer/openai-compat/embeddings) matches the single input and model. Neither page supplies a reply object. Both fallback objects match the OpenAI reference examples field for field.

The Ollama OpenAPI examples, OpenRouter chat example and vLLM tutorials supply both sides of their exchanges. I compared the raw vLLM chat JSON with the stored object to preserve whitespace. The embedding reply matched all 32 values. The llama.cpp server guide, Gemini compatibility guide and Anthropic SDK guide supply the requests. Their corresponding OpenAI replies match the same reference objects used for LM Studio.

## Full checks

- `uv run --offline pytest -q` passed with 2,847 passed, 5 deselected and 1 expected failure.
- `uv run --offline ruff check .` passed.
- `openspec validate --all --strict` passed all 26 items.

### Advisory

None.

## Previous verification record

```yaml
---
phase: 76-provider-presets
verified: 2026-12-27T17:53:48Z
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
    "openspec/changes/first-answer-in-minutes/specs/onboarding/spec.md",
    "openspec/changes/first-answer-in-minutes/specs/providers/spec.md",
    "src/mnv/config.py",
    "src/mnv/openai_embeddings.py",
    "src/mnv/provider_presets.py",
    "src/mnv/providers.py",
    "tests/fixtures/provider_presets.json",
    "tests/test_config_docs.py",
    "tests/test_provider_presets.py"
]
covered_digest: "v4:sha256:0c426c75d16cd22b3aaa47229fc3ca13a28aaeea333937f539da5461c7268471"
re_verification:
  previous_status: passed
  previous_score: 4/4
  gaps_closed: []
  gaps_remaining: []
  regressions:
    - "Unrelated onboarding change against current main"
gaps:
  - truth: "Ticket 224 final diff against main"
    status: failed
    reason: "The branch reverses the Healthy setup scenario update from main."
    artifacts:
      - path: openspec/changes/first-answer-in-minutes/specs/onboarding/spec.md
        issue: "Line 36 removes the allowance for fix and info lines."
    missing:
      - "Restore the onboarding specification from main."
---
```

# Phase 76 — Provider presets

Ticket 224 (provider fixture verification) fails the scope check. The four [CFG-010 (provider presets)](../../../openspec/changes/first-answer-in-minutes/specs/providers/spec.md) scenarios passed at `baeb2b0` (provider review). The current main tip `d66f47d` (Doctor output merge) includes a change missing from this branch.

## Branch scope

`git diff --name-only main HEAD` lists six provider files, phase 76 records, roadmap and progress counts, and the unrelated onboarding specification. `git diff main HEAD -- openspec/changes/first-answer-in-minutes/specs/onboarding/spec.md` shows a single reversal of the Healthy setup change from `2d01932` (Doctor output rules). The Markdown reader, its tests and phase 75 records match main. The README and configuration hunks concern presets. `git diff --check main HEAD` passed.

The merge-base comparison (`git diff --name-only main...HEAD`) lists eight one-store files already present on main. The direct comparison confirms identical contents. The Doctor update landed on main after the shared base.

## Current evidence

| Scenario | Result | Evidence |
| --- | --- | --- |
| Defaults | Verified | `test_ollama_defaults` loaded a two-field llama3.2 summarize role with an empty environment. The effective URL was http://localhost:11434/v1. No key or missing environment variable appeared. |
| README table | Verified | `test_readme_and_defaults` matched seven unique rows to effective defaults, documentation hosts, embedding flags, source links and seven No entries for live testing. `test_openai_options` matched explicit OpenAI configurations for each supported role with file and environment overrides. The options cover every field in `config.py:126–141`. A separate `uv run python` check passed 198 combinations of role, preset, file or environment and URL or key overrides alone or together. |
| Embed role refused | Verified | `test_openai_options`, `test_contract` and `test_chat_only_embed_cli` rejected Anthropic and OpenRouter during loading. Both commands returned 1 with one error line each. Anthropic produced `mnv: error: models.embed does not accept anthropic`. |
| Recorded contract | Verified | `test_contract` replayed seven chats and five embeddings on loopback. `check_request` matched POST paths, application headers with the key normalized and full JSON bodies. The clients returned the recorded assistant messages and normalized vectors. The embedding cases checked the original payloads, probes and batches separately. |

## Source checks

I compared the public examples with `tests/fixtures/provider_presets.json` and the links in README lines 233–239. Ticket 224 comment 1 (source decision) gives priority to provider examples. `git diff b7fce69 HEAD -- tests/fixtures/provider_presets.json` shows ten unchanged exchanges. The LM Studio chat request and source note changed. Both sides of the vLLM embedding exchange changed.

| Preset | Request evidence | Reply evidence |
| --- | --- | --- |
| Ollama | The linked OpenAPI schema contains the gemma4:31b chat and embeddinggemma input. | Both objects equal the YAML examples under the corresponding POST routes. |
| LM Studio | The [chat SDK](https://lmstudio.ai/docs/developer/openai-compat/chat-completions) uses model-identifier, the rhyme instruction, the introduction prompt and temperature 0.7. The [embedding SDK](https://lmstudio.ai/docs/developer/openai-compat/embeddings) wraps the cat sentence in a list. | Both pages print results without showing a response object. Both replies match OpenAI. |
| vLLM | The Step-5-Preview tutorial shows the step chat call with temperature zero. The [embedding example](https://docs.vllm.ai/en/latest/models/pooling_models/embed/#openai-compatible-embeddings-api) shows both JSON headers and the scalar input for jinaai/jina-embeddings-v3 with 32 dimensions. | Both JSON objects match, including all 32 values and usage fields. The raw tutorial Markdown confirms the chat whitespace. |
| llama.cpp | The server README shows the limerick chat and the GPT-4 string embedding requests. | The timings illustration has empty choices. Both usable replies come from OpenAI. |
| OpenRouter | The chat request uses openai/gpt-4, a question about France, 150 tokens and temperature 0.7. | The Paris response matches. The published embedding example requests 1536 dimensions and shows three values. |
| Gemini | The compatibility page shows gemini-helium chat and gemini-embedding-2 input. | Both examples read results without providing sample objects. Both replies match OpenAI. |
| Anthropic | The compatibility SDK uses claude-opus-5-6 with system and user messages. | The example prints the message. The reply matches OpenAI. |

All seven fallback replies match the [OpenAI chat](https://developers.openai.com/api/reference/resources/chat/subresources/completions/methods/create) and [embedding](https://developers.openai.com/api/reference/resources/embeddings/methods/create) objects. The earlier phase records describe the historical vLLM fallback. The current fixture and README both cite the provider example.

## Wiring and checks

- GSD `verify.artifacts` passed 4/4 and 3/3. The key-link matcher found both fixture links. Manual tracing confirmed the dotted imports. `config.py:23,1137–1140,1197` calls `expand_preset` after overrides. The registry merges declared options over defaults. The tests import the clients and exercise `providers.py:257` and `openai_embeddings.py:87` through the guarded loopback transport.
- `uv run pytest -q tests/test_provider_presets.py tests/test_config_docs.py -k "provider_presets or command_readme_example"` passed 69 cases with 13 deselected. Both command examples loaded with the documented arguments and Claude output field.
- `uv run pytest -q` passed 2,847 tests in 399.08 seconds. Five model tests were deselected and one test failed as expected.
- `uv run ruff check .` passed.
- `openspec validate --all --strict` exited 0. The JSON summary confirmed 26/26 items.

The clean handoff `b7fce69` supplied the comparison baseline. The branch restored its files separately. The phase 76 plans, summaries, reviews and prior verification records remain available. The separate independent verdicts for ticket 171 (original provider review) retain their original status. No unresolved debt markers, disabled provider tests, separate probes, deferred checks or human checks surfaced. The phase has no rendered data.

### Advisory

None.

## Earlier verification records

### Previous metadata

```yaml
---
phase: 76-provider-presets
verified: 2026-12-27T16:45:34Z
status: passed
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
covered_digest: "v4:sha256:2c04f9faf191f7dfdabb7e819434b7101d4b884918a1ea8cafbdc2929b2c8745"
re_verification:
  previous_status: gaps_found
  previous_score: 4/4
  gaps_closed:
    - "Ticket 224 final diff against main"
  gaps_remaining: []
  regressions: []
---
```

# Phase 76 — Provider presets

Ticket 224 (provider fixture verification) at `3e758ea` (integration reconciliation). Both plans map to [CFG-010 (provider presets)](../../../openspec/changes/first-answer-in-minutes/specs/providers/spec.md). All four scenarios passed. The earlier worker records follow this report. Ticket 171 (initial provider review) retains its separate independent verdicts.

## Current evidence

| Scenario | Result | Evidence |
| --- | --- | --- |
| Defaults | Verified | `test_ollama_defaults` loaded the two-field llama3.2 role with an empty environment. It resolved to `http://localhost:11434/v1` with no key or missing variable. |
| README table | Verified | `test_readme_and_defaults` checked all seven rows and the seven No entries for live testing. README lines 233–239 link the provider pages and both fixture sources. `test_openai_options` compared the complete option sets in `config.py:126–141` against explicit OpenAI configurations. File and environment values replaced both defaults across all supported roles. |
| Embed role refused | Verified | `test_openai_options`, `test_contract` and `test_chat_only_embed_cli` rejected OpenRouter and Anthropic during loading. Both commands exited 1 with one error line each. Anthropic produced `mnv: error: models.embed does not accept anthropic`. |
| Recorded contract | Verified | `test_contract` replayed seven chat and five embedding examples on loopback. `check_request` matched the POST paths, application headers with a normalized key and complete JSON bodies. The chat clients returned the recorded content. Each embedding client parsed the recorded data, probed dimensions and returned the expected normalized vectors. |

## Source checks

I compared the examples linked in `tests/fixtures/provider_presets.json` with the README and ticket 224 comment 1 (source decision). A JSON comparison with `git show b7fce69:tests/fixtures/provider_presets.json` found eleven identical exchanges and twelve unchanged replies. The only changes were the LM Studio chat body, request link and response note.

| Preset | Request evidence | Reply evidence |
| --- | --- | --- |
| Ollama | OpenAPI lines 2594–2604 and 3736–3738 show local chat and embedding calls. | Lines 2778–2787 and 3755–3764 show both replies. |
| LM Studio | The [chat SDK](https://lmstudio.ai/docs/developer/openai-compat/chat-completions) uses model-identifier, the rhyme instruction, the introduction prompt and temperature 0.7. The embedding SDK wraps the cat sentence in a list. | Both pages show how to access results. Neither supplies a response object. Both recorded replies match OpenAI. |
| vLLM | Step-5-Preview section 6.1 shows the step chat call. The compatibility page lists embeddings without an example. The embedding request matches OpenAI. | The chat reply matches the raw tutorial JSON. The embedding reply matches OpenAI. |
| llama.cpp | The server README curl examples at lines 1456–1472 and 1681–1688 match both bodies. | The timing illustration has empty choices. Both recorded replies match OpenAI. |
| OpenRouter | The chat example asks for France's capital and sets 150 tokens and temperature 0.7. | The Paris response matches. The embedding example requests 1536 dimensions and shows three values. |
| Gemini | The Google compatibility page shows gemini-helium and gemini-embedding-2. | Both examples show code to read results. Both recorded replies match OpenAI. |
| Anthropic | The compatibility SDK uses claude-opus-5-6 with system and user messages. | The example prints a message. The recorded reply matches OpenAI. |

I compared the eight fallback JSON objects with the [chat reference](https://developers.openai.com/api/reference/resources/chat/subresources/completions/methods/create) and [embedding reference](https://developers.openai.com/api/reference/resources/embeddings/methods/create). All eight matched. Only vLLM embeddings used the OpenAI request example.

## Branch scope

`git rev-parse main^{tree} 496eba1^{tree}` returned the same tree for main at `17f0fd8` (approved Markdown merge) and the integration baseline. `git diff --name-only main HEAD` lists the six provider files, phase 76 records, roadmap and plan counts. I inspected the README and configuration hunks. The Markdown reader, tests and phase 75 records match main. `git diff --check main HEAD` passed.

`git merge-base --all main HEAD` returned two older bases. `git diff --name-only main...HEAD` selected `77666e9` and included the already approved Markdown changes. The direct tree comparison above resolves the earlier scope finding against the baseline approved in ticket 224 comment 10.

## Checks

- GSD `verify.artifacts` passed 4/4 and 3/3. The `verify.key-links` path matcher found both fixture references. I verified the dotted imports manually. `config.py:23,1137–1140` calls `expand_preset`. The declaration overrides defaults in `provider_presets.py`. `tests/test_provider_presets.py:15–18,285–314` uses the imported clients and fixture data. The replay exercised both paths.
- `UV_OFFLINE=1 HF_HUB_OFFLINE=1 uv run pytest -q tests/test_provider_presets.py tests/test_config_docs.py -k "provider_presets or command_readme_example"` passed 69 cases. Both CLI examples loaded with the documented arguments and Claude output field.
- `UV_OFFLINE=1 HF_HUB_OFFLINE=1 uv run pytest -q` passed 2,847 cases with 5 deselected and 1 expected failure in 497.01 seconds.
- `UV_OFFLINE=1 uv run ruff check .` passed.
- `OPENSPEC_TELEMETRY=0 openspec validate --all --strict` passed 25/25.

No unresolved debt markers, deferred items, separate probes or human checks surfaced. The phase has no rendered data.

### Advisory

None.

## Previous worker records

The remaining text records earlier results. The previous metadata and report follow.

### Prior verification metadata

```yaml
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
```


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
