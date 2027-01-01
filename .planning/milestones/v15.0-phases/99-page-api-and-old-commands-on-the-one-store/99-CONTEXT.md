# Phase 99: Page, API and old commands on the one store

<domain>
Ticket 230, group 1 in the one-store task list. See the phase 99 roadmap entry.
</domain>

<decisions>
## Implementation decisions

- **D-01** — Use the existing ingest operation behind the legacy index parser. Keep the reporting adapter in `_run_index`. For IDX-001 (index compatibility), apply ticket comment 5 to the three fields in `src/mnv/cli.py`. Query the committed meetings and windows tables for totals. Use the actual store path for the saved line. Explain the window count in the stderr notice and README.
- **D-02** — For SRCH-001 (search compatibility), adapt the default find results to `format_hit` in `src/mnv/search.py`. Keep the existing parser and its SRCH-002 (result limit) validation. Use the header and indented snippet layout.
- **D-03** — For API-001 (search endpoint), use the SEM-004 (find command) window defaults in `_search_results`. Both page and API already call this helper. Use the store path through `_load_meeting` for API-002 (meeting lookup) and the meeting page. Preserve the existing response and link adapters.
- **D-04** — Use current find citations for both adapters per ticket comment 2 and design D6. Group 6 owns SEM-006 (passage selection). Group 2 owns the STO-001 (ingest) and STO-003 (store location) changes. Use the current ingest defaults here.
- **D-05** — For IDX-001, remove the file fallback in `create_app` and the legacy file readers and writers. Keep shared tokenization and scoring constants used by `find.py`, `terms.py`, `windows.py` and `embeddings.py`. Preserve the ONB-001 (offline demo) path with in-memory keyword scoring. Use a file existence check for the doctor notice.
- **D-06** — Use the README quick start for the ingest/find workflow from comment 2. Keep the alias explanation alongside it. For PRC-001 (page evidence), follow the sample-store screenshot handoff in comments 2 and 3.
</decisions>

<canonical_refs>
## Canonical references

Read these before planning.

- `openspec/changes/one-store/proposal.md`
- `openspec/changes/one-store/design.md` — D1 and D6
- `openspec/changes/one-store/tasks.md` — group 1
- `openspec/changes/one-store/specs/api/spec.md`
- `openspec/changes/one-store/specs/index/spec.md`
- `openspec/changes/one-store/specs/search/spec.md`
- `openspec/changes/one-store/specs/store/spec.md`
- `openspec/changes/one-store/specs/semantic-search/spec.md`
- `openspec/specs/api/spec.md`
- `openspec/specs/search/spec.md`
- `openspec/specs/web/spec.md`
- `openspec/specs/onboarding/spec.md`
- `openspec/specs/contributing/spec.md`
- `openspec/specs/semantic-search/spec.md`
- `openspec/specs/store/spec.md`
</canonical_refs>

<code_context>
## Existing code insights

- `src/mnv/cli.py` separates argument parsing, ingest and result printing.
- `src/mnv/api.py` currently selects utterances for configured searches and has a file fallback. `src/mnv/web.py` shares its search and meeting helpers.
- `src/mnv/demo.py` calls the old index builder. Check this caller before deleting file code.
- `src/mnv/doctor.py` already resolves stores and renders notices.
</code_context>

<specifics>
Use a pre-populated store for the count check. Use a fresh sample folder with the hash embedder for the ONB-002 (doctor) regression in ticket comment 3. Check both store and MCP diagnostics. Include a legacy file with invalid contents to expose any remaining reads.
</specifics>

<deferred>
See groups 2–6 in the task list.
</deferred>
