# Tasks

Built through GSD; see `.planning/`. Needs `add-mcp-retrieval` (milestone 5) merged and archived first. One ticket per group below, in this order.

## 1. Configuration and roles
- [ ] Dependency `pyyaml`
- [ ] CFG-001, CFG-002, CFG-003 and `mnv config check`
- [ ] README: the configuration reference table (CFG-001)
- [ ] `openspec/config.yaml` context and `AGENTS.md` rules: providers are optional; the core runs offline with local embedders; tests and CI never call a network model or download one

## 2. OpenAI-compatible provider
- [ ] Dependency `httpx` (runtime); tests use a fake server started by the test
- [ ] CFG-004, CFG-005, CFG-006
- [ ] EMB-001 (modified: `openai` embedder, dimension per embedder)
- [ ] README: examples for a local OpenAI-compatible server (Ollama or text-embeddings-inference serving a multilingual embedder) and for a hosted one

## 3. Command provider, classify and judge
- [ ] CFG-007, CFG-008, CFG-009
- [ ] README: `codex exec` and `claude -p` examples; a note that every role receives the text of the meetings it works on, so a team that must keep text local points each role at a local server

## 4. Readers
- [ ] Dependency `python-docx`
- [ ] SRC-005 to SRC-009; ING-001, ING-002 (modified)
- [ ] Synthetic fixtures under `tests/fixtures/formats/`, one per reader, with expected values next to them; a 300-word unpunctuated Ukrainian fixture; no real meeting content

## 5. Sources and the manifest
- [ ] Optional extra `gdrive` (`google-api-python-client`, `google-auth`)
- [ ] SRC-001 to SRC-004, `mnv sync`, `mnv add`
