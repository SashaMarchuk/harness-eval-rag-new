# Meeting Notes Vectorization

Rules for every coding agent (Codex reads this file; CLAUDE.md imports it).

Local search over meeting transcripts (Python, BM25, later a small FastAPI page). See README.md.

## Commands
- Install: `uv sync`
- Tests: `uv run pytest`
- Lint: `uv run ruff check .`

## Rules
- Model providers are optional and the core runs offline with local embedders. The default local embedder uses model2vec with `minishlab/potion-base-8M` at revision `bf8b056651a2c21b8d2565580b8569da283cab23`. Production downloads the pinned weights from Hugging Face on first real use and then reuses the cache.
- Tests and CI never call a network model or download model weights. The default test suite uses the deterministic `hash` embedder. `uv run pytest -m model` explicitly selects the real-model tests, which read cached weights only.
- Every change comes with tests. Never skip or weaken a test.
- Do only what the ticket asks. Put extra ideas in a new ticket.
- Never write a local user folder (`/Users/<name>/...`, `/home/<name>/...`) into a tracked file, plans included: write `~/...` instead. `tests/test_no_local_paths.py` checks every tracked file.
- PRs and code comments in English.
- A PR that changes a page the user sees (HTML, CSS, JS, templates, static files or the module that serves them) must have a screenshot of the changed page in its description, or a short video for an interaction (PRC-001). An image committed on the PR branch and linked from the description counts. CI fails the PR otherwise (.github/workflows/pr-media.yml).

## Requirements (OpenSpec + GSD)
- Requirement text lives only in `openspec/`: `specs/` = current behaviour, `changes/<id>/` = intended change. Never restate, reword or invent requirements elsewhere. GSD never edits `openspec/`. Exception: a GSD plan's `must_haves` (its `truths` and `prohibitions`) may restate a scenario or rule as a check for the current milestone, citing its ID (for example "(SRC-003 Syncing twice)"); openspec stays the source of truth, and the plans are archived when the milestone closes.
- `/gsd-new-milestone`: do not interview for requirements. Take every `### Requirement: ID Title` from the active change's delta specs (`openspec/changes/<id>/specs/`) and write `.planning/REQUIREMENTS.md` entries as `- [ ] **ID**: Title — openspec/changes/<id>/specs/<cap>/spec.md`. If the active change has no delta specs, take the IDs from `openspec/specs/`. Keep OpenSpec IDs as they are; do not continue GSD numbering; add no "table stakes".
- Every GSD agent: the full requirement text is in the linked spec, not in REQUIREMENTS.md. Read it before planning, executing or verifying.
- `/gsd-discuss-phase` / `/gsd-plan-phase`: list `openspec/changes/<id>/proposal.md`, `design.md` and the delta specs in `<canonical_refs>`.
- Implement only through GSD; OpenSpec `apply` means build through GSD. After the milestone's PR is merged: `openspec archive <id> --yes`.
