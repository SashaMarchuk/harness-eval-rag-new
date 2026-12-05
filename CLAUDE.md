# Mini MN Vectorization

Local search over meeting transcripts (Python, BM25, later a small FastAPI page). See README.md.

## Commands
- Install: `uv sync`
- Tests: `uv run pytest`
- Lint: `uv run ruff check .`

## Rules
- Keep it small and deterministic: no API keys, no network calls, no embeddings.
- Every change comes with tests. Never skip or weaken a test.
- Do only what the ticket asks. Put extra ideas in a new ticket.
- PRs and code comments in English.

## Requirements (OpenSpec + GSD)
- Requirement text lives only in `openspec/`: `specs/` = current behaviour, `changes/<id>/` = intended change. Never restate, reword or invent requirements elsewhere. GSD never edits `openspec/`.
- `/gsd-new-milestone`: do not interview for requirements. Take every `### Requirement: ID Title` from the active change's delta specs (`openspec/changes/<id>/specs/`) and write `.planning/REQUIREMENTS.md` entries as `- [ ] **ID**: Title — openspec/changes/<id>/specs/<cap>/spec.md`. If the active change has no delta specs, take the IDs from `openspec/specs/`. Keep OpenSpec IDs as they are; do not continue GSD numbering; add no "table stakes".
- Every GSD agent: the full requirement text is in the linked spec, not in REQUIREMENTS.md. Read it before planning, executing or verifying.
- `/gsd-discuss-phase` / `/gsd-plan-phase`: list `openspec/changes/<id>/proposal.md`, `design.md` and the delta specs in `<canonical_refs>`.
- Implement only through GSD; OpenSpec `apply` means build through GSD. After the milestone's PR is merged: `openspec archive <id> --yes`.
