# Add model providers and transcript readers (milestone 6)

## Why
Milestones 4 and 5 index two clean transcript formats from one local folder with a fixed local embedder. A self-hosted service for a small team must take transcripts from where they already live, in the formats real tools export, without silently losing text, and must let the team choose its own models per task through the de-facto standard interface: an OpenAI-compatible endpoint, with a command-line escape hatch.

## What changes
- One YAML configuration with environment overrides and strict key checks (CFG-001).
- Model roles `embed`, `summarize`, `answer`, `judge`, `classify`, each off or bound to one provider (CFG-002). Secrets only from named environment variables (CFG-003).
- Provider `openai` for any OpenAI-compatible server: chat with retries, embeddings with batching, prefixes, input cut and dimension probe, JSON replies with fallback and local validation (CFG-004 to CFG-006).
- Provider `command` for a local program such as a CLI agent (CFG-007). Contracts for `classify` (a yes-probability) and `judge` (a verdict and reason) (CFG-008, CFG-009).
- The `openai` embedder; the dimension is no longer fixed at 256 (EMB-001 modified).
- Sources: local folder, Google Drive folder (read-only) and single-file upload, with a manifest, stable meeting ids unique across the service, and accepted file types (SRC-001 to SRC-004).
- Readers for WhisperX/Whisper JSON, WebVTT, SRT, speaker lines, DOCX and plain paragraphs; no lost text; header, title and date; a parse report (SRC-005 to SRC-009; ING-001 and ING-002 modified).

## Impact
- New modules under `src/mnv/` and new tests. New runtime dependencies: `pyyaml`, `httpx`, `python-docx`; the Google API client (`google-api-python-client`, `google-auth`) as an optional extra `gdrive`.
- `mnv config check`, `mnv sync` and `mnv add` are new commands. Existing commands keep working; a null speaker is shown as `Unknown`.
- `openspec/config.yaml`, `AGENTS.md` and `README.md`: providers are optional; the core runs offline with local embedders; tests and CI never call a network model.

## Non-goals
- No collections, routing or new store format (milestone 7). No LLM summaries, users, keys or network server (milestone 8). No answer mode or per-stage evals (milestone 9).
- No audio transcription: input is text transcripts.
- No automatic scheduled sync: `mnv sync` is run by a person or by the host's scheduler.
- No reranking role: reranking, when wanted, uses the `classify` contract (milestone 9).
