# Phase 42 enrichment research

## User Constraints

Use phase context decisions 1–3 as the owner’s answers on publication, attempt accounting and command identity. [42-CONTEXT.md](42-CONTEXT.md)

## Project Constraints (from AGENTS.md)

Use the existing offline harness with the hash embedder. Keep model downloads out of tests, add tests for changes, keep provider configuration optional, and preserve the pinned production embedder. Keep notes scoped to this ticket, use repository-relative paths and English comments, and keep requirements in OpenSpec. The page-media rule applies to changes to a page or its serving module. [VERIFIED: AGENTS.md:7-26]

## Architecture Patterns

| Responsibility | Existing implementation and planning implication |
| --- | --- |
| Store publication | Build takes `fcntl.LOCK_EX \| fcntl.LOCK_NB`. Its writer clears stale temporary files, copies the database, commits and checkpoints, closes the connection, then calls `os.replace(tmp, store)`. Share these primitives and stage one meeting’s complete update at a time. [VERIFIED: src/mnv/build.py:175-185,627-697] |
| Provider dispatch | `chat_role_json` dispatches through `chat_json` and `validated_json_reply`. The correction loop uses `for attempt in range(2)`; the HTTP client separately calls `self._send(operation, body, headers)` inside its retry loop. Place an optional budget callback at each actual outbound send or process launch, preserving existing callers. A callback at role dispatch would miss retries. [VERIFIED: src/mnv/role_chat.py:14-39, src/mnv/provider_json.py:157-175, src/mnv/providers.py:172-192] |
| Command errors | The command adapter checks `completed.returncode` and raises `self.error(self._exit_detail(completed))`. Preserve a typed return code so run control never has to parse stderr. Derive identity before the temporary substitution loop. [VERIFIED: src/mnv/command_provider.py:110-130] |
| Persistence and cleanup | Existing cleanup uses the exact membership of `term_docs`; a meeting ID prefix is unsafe. Extend deletion to enrichment rows when build replaces or removes meetings. Exercise old stores by enriching a database created without enrichment tables. [VERIFIED: src/mnv/store.py:248-259, src/mnv/build.py:653-671] |

## Standard Stack and Reuse

Reuse the configured store embedder and dimension check. Use `token_count` for budget estimates and `term_rows` for the changed keyword rows and document lengths. Keep quote validation separate from keyword folding, which uses `unicodedata.normalize("NFKD", text)` and removes combining marks. [VERIFIED: src/mnv/store.py:229-245, src/mnv/windows.py:63-78, src/mnv/terms.py:13-32]

## Validation Architecture

| Spec | Planned observation |
| --- | --- |
| ENR-001 | Run the CLI through the same fake command on a dry and a real run. Inspect invocation order, prompts, estimates, filters, lock diagnostics and store contents. |
| ENR-002 | Compare the database through old and fresh reader connections, including headers, vectors, terms and extractive summary. Inject validation and publication failures. |
| ENR-003 | Read item rows from DuckDB after replay. Compare schema, stable keys, date fields and embeddings with synthetic fixture expectations. |
| ENR-004 | Return mixed recorded items in one response and compare the resulting rows and rejection reasons. |
| ENR-005 | Count actual sends across cache hits, retries and resume. Compare exit status and visible meetings, including partial cache reuse, pruning and a prior failure followed by a cap. |

Use one fixture family from task group 1 and the repository gates `uv run pytest` and `uv run ruff check .`. [VERIFIED: AGENTS.md:7-15]

## Security Domain

Treat transcripts and returned items as untrusted input. Bind stored values to SQL parameters, retain diagnostic redaction, and use local reply-schema validation. Limit cache and store publication to validated values. Include a quoted transcript delimiter in a synthetic prompt test; distinguish malformed envelopes from individually rejected items. [VERIFIED: src/mnv/store.py:326-359, src/mnv/provider_json.py:144-169, 42-CONTEXT.md:13-17]
