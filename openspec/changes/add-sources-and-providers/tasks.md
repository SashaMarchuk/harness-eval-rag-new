# Tasks

Built through GSD; see `.planning/`. Needs `add-mcp-retrieval` (milestone 5) merged and archived first. One ticket per group below, in this order.

## 1. Model providers
- [ ] Dependencies `pyyaml`, `httpx` (runtime; the dev group already has a test client)
- [ ] CFG-001 to CFG-009
- [ ] EMB-001 (modified: `openai` embedder, dimension per embedder)
- [ ] README: configuration reference; examples for a local OpenAI-compatible server (Ollama or text-embeddings-inference serving a multilingual embedder) and for the `command` provider with `codex exec` and `claude -p`
- [ ] `openspec/config.yaml` context and `AGENTS.md` rules: providers are optional; the core runs offline with local embedders; tests and CI never call a network model or download one

## 2. Sources and readers
- [ ] Optional extra `gdrive` (`google-api-python-client`, `google-auth`); dependency `python-docx`
- [ ] SRC-001 to SRC-006
- [ ] ING-001, ING-002 (modified)
- [ ] Synthetic fixtures under `tests/fixtures/formats/`, one per reader, with expected values next to them; no real meeting content

## 3. Collections, routing and duplicates
- [ ] COL-001 to COL-006
- [ ] README: a worked routing example with two collections

## 4. Windows, segments and hybrid search
- [ ] STO-001 (modified: store format 2)
- [ ] LAY-004, LAY-005, LAY-006 (LAY-002 removed)
- [ ] SEM-002, SEM-003, SEM-004
- [ ] Fixtures `tests/fixtures/topics.txt` and a synthetic Ukrainian meeting
- [ ] Check that milestone 5's `mnv eval` thresholds still pass on the new store; report the numbers in the PR
