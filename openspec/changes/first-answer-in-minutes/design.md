# Design: first answer in minutes

## D1. Demo without network
`mnv demo` must work on a fresh machine and in CI. It indexes the bundled meetings into a temporary folder. It uses the default embedder when its weights are cached; otherwise it runs keyword search only and says so in one line. It never downloads weights unless `--download` is given.

## D2. Presets, not new clients
Ollama, LM Studio, vLLM, llama.cpp server, OpenRouter, Gemini and Anthropic all offer OpenAI-compatible endpoints. A preset only fills `base_url`, a default `api_key_env` and known quirks; the existing `openai` provider does the work. Contract tests use request and response fixtures copied from each provider's public reference, not a server written by the same agent.

## D3. Errors as a table
A test table lists bad inputs per command and the expected exit code and single stderr line. No stderr may contain `Traceback` unless `--debug` is given. New commands add rows.

## D4. Lanes
Every group edits `cli.py` and possibly the README table. Each ticket keeps its change to its own command module and adds its rows to the shared tables at the end, so merges stay small.
