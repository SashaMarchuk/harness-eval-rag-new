# Design: enrichment, access, answers and evals

## Context
Builds on milestone 6 (providers, collections, windows, hybrid search) and milestone 5 (local MCP server). Everything stays testable offline with fake providers, recorded JSON and in-process HTTP tests. Facts were checked at the source on 2026-12-09.

## D1. Enrichment: one structured pass, validated against the transcript
- Anthropic's Contextual Retrieval shows that a short generated context per chunk improves retrieval; generating one per window is too expensive for long meetings, so the segment title and summary are generated once per segment and reused as the header of every window inside it (LAY-005). This trade is not benchmarked by any source; EVAL-003 lets a team measure it.
- Proposition-style items (Dense X Retrieval, arXiv 2312.06648) are used only for decisions, commitments and quotes, where a short self-contained statement with a speaker and a turn range is what people ask for.
- LLM output is untrusted. Every item cites a turn range; quotes must be verbatim substrings of the cited text; a person named must occur in the meeting. Items that fail are dropped and counted, which is also the faithfulness signal for evals.
- Long meetings: extraction runs per segment and merges, so no request depends on a model's context size.
- Cost: results are cached by a hash of the input text, prompt version, schema version and model; only changed meetings are processed. Limits are counted in calls and tokens, not money, because providers report tokens and prices differ.

## D2. Access: grants only, union of grants, per collection
- Open WebUI replaced a stored visibility field with a flat grant table (user, group or anyone; read or write). Onyx applies access as the union of a user's grants, pushed into every index query. We copy both ideas: no visibility enum (public is a grant to `anyone`, team access is a grant to a team), a single `is_admin` flag instead of roles, and access decided at the collection, never per passage.
- Per-collection store files (milestone 6) make isolation structural: a request opens only the stores the caller may read.
- API keys: SHA-256 of a high-entropy key is enough (Onyx, Open WebUI); show once; store a display hint (prefix and last four characters), expiry, last use and revocation. RAGFlow stores tokens in plain text; we do not.
- Audit: our own fields (Onyx keeps its audit log in its non-MIT `ee/` folder, not read or copied).

## D3. MCP: three tools, API keys, no SQL over HTTP
- Anthropic, "Writing effective tools for agents": few consolidated tools, `response_format` with concise and detailed output, pagination and truncation with sensible defaults, meaningful names next to ids, actionable errors. RAGFlow ships three MCP tools; Onyx ships search tools plus resources. `describe`, `search`, `get` cover list, retrieve and expand.
- Agent-written SQL (`run_query`) stays local: DuckDB's security guide calls its settings defence in depth and says real sandboxing needs processes or containers; transcripts are untrusted text that can steer an agent, so SQL over HTTP for many users is out of scope.
- MCP authorization is optional in the specification; a server that implements it over HTTP must serve OAuth Protected Resource Metadata (RFC 9728) and validate token audiences. Static API keys are therefore a documented "API-key profile", not the specification's flow. The Python SDK v2 offers `token_verifier` with `AuthSettings`, but `AuthSettings.issuer_url` is mandatory, so the server uses its own small bearer-key middleware and keeps the SDK auth stack for the later OAuth work. The caller's identity reaches the tools through the request context.
- Tool annotations (`readOnlyHint`) are hints; read-only is enforced by opening stores read-only.

## D4. Answers: cited claims, support checks, abstention
- The answer model returns claims, each with the ids of the retrieved items it relies on. A claim without a valid citation is marked without any model call. This makes "every claim cited" mechanical instead of a prompt hope.
- Support checks use the `classify` contract (question and text to a probability), so a yes/no classifier service, a chat model, or a local NLI model can do it. Vectara's HHEM-2.1-Open (Apache-2.0, about 0.1B parameters) is English-only, so the README must say that a support model has to cover the transcripts' languages.
- Reranking is optional: a `rerank` endpoint, or the `classify` role asked whether a passage answers the query (pointwise relevance, as Qwen3-Reranker does).

## D5. Evals per stage, without an eval library
- Retrieval metrics follow BEIR / pytrec_eval definitions (recall@k, MRR, nDCG). Answer faithfulness and context precision follow the ragas definitions, re-implemented in a few lines so ragas is not a dependency; answer relevancy is dropped (it needs extra generations and an embedder and adds little). No standard exists for meeting extraction; we define type match plus turn-range overlap with one-to-one matching, then precision, recall and F1.
- Gold evidence is written as utterance ranges, not window ids, so a gold file survives re-chunking.
- LLM judges are not deterministic even at temperature 0, so CI replays recorded judge outputs and checks the arithmetic with a scripted judge; only retrieval runs live (with the `hash` embedder).
