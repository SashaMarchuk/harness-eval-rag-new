# First useful answer within minutes (milestone 11)

## Why
Install friction and unclear errors are the most common complaints about comparable local tools. Today a new user meets 22 commands, no sample data, no single health check and provider settings that must be typed by hand. This milestone makes the first minutes easy without changing any component that the milestone 10 audit decides.

## What changes
- `mnv demo`: bundled synthetic meetings, a first search result with meeting, speaker and time, no configuration (ONB-001).
- `mnv doctor`: one health check with one fix line per problem (ONB-002).
- One error contract for every command, checked by a table of bad inputs (ONB-003).
- Short top-level help with the everyday commands; the others stay and still work (ONB-004).
- `mnv mcp config --client NAME`: a ready snippet for common agent clients (MCP-012).
- Markdown transcripts are read when a source lists `.md`; the demo and the example configuration list it, and doctor points at unread Markdown (SRC-002 modified, SRC-010, SRC-012).
- Provider presets: `type: ollama`, `lmstudio`, `vllm`, `llamacpp`, `openrouter`, `gemini` and `anthropic` expand to the OpenAI-compatible provider with the right defaults (CFG-010).

## Impact
- `src/mnv/cli.py`, the README configuration table and new tests. Bundled demo meetings ship inside the package.
- No change to chunking, embeddings, stores, keyword search, fusion or reranking; milestone 10 decides those.

## Non-goals
- No new store layout, default data folder or command renames (milestone 12, after the audit).
- No native provider clients and no real-service calls in tests.
