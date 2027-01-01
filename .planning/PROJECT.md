# Meeting Notes Vectorization

## What this is
A local, deterministic search over meeting transcripts. It reads `.txt` and `.vtt` transcripts, chunks them with speaker and time, builds a BM25 index and answers questions with citations. Milestone 1 built the search core with a command-line search. Milestone 2 added a small FastAPI app with a JSON API, a search page and a meeting page. Milestone 3 let the user choose how many results the command-line search shows.

## Core value
Find the exact moment in a meeting where something was said, with a citation.

## Constraints
- Python 3.11+, uv, pytest, ruff.
- See [AGENTS.md](../AGENTS.md) for runtime and test constraints.

## Current State

**v15.0 One store, one way in** completed 2027-01-02. Every command, the page and the API use one DuckDB store. A meeting can be removed for good and a store can be rebuilt in place. See the [roadmap](milestones/v15.0-ROADMAP.md), [index](milestones/v15.0-REQUIREMENTS.md), [audit](milestones/v15.0-MILESTONE-AUDIT.md) and [OpenSpec archive](../openspec/changes/archive/2027-01-02-one-store/proposal.md).

**v14.0 Ranking that works in every language** completed 2026-12-29. See the [roadmap](milestones/v14.0-ROADMAP.md), [index](milestones/v14.0-REQUIREMENTS.md), [audit](milestones/v14.0-MILESTONE-AUDIT.md) and [OpenSpec archive](../openspec/changes/archive/2026-12-29-ranking-for-every-language/proposal.md).

**v12.0 Translate to English** completed 2026-12-29. See the [roadmap](milestones/v12.0-ROADMAP.md), [index](milestones/v12.0-REQUIREMENTS.md) and [audit](milestones/v12.0-MILESTONE-AUDIT.md).

**v11.0 First useful answer within minutes** completed 2026-12-28. See the [roadmap](milestones/v11.0-ROADMAP.md), [index](milestones/v11.0-REQUIREMENTS.md) and [audit](milestones/v11.0-MILESTONE-AUDIT.md).

**v10.0 Audit every component against open alternatives** completed 2026-12-27. See the [roadmap](milestones/v10.0-ROADMAP.md), [index](milestones/v10.0-REQUIREMENTS.md) and [audit](milestones/v10.0-MILESTONE-AUDIT.md).

**v9.0 Answers with citations and per-stage evals** completed 2026-12-26. See the [roadmap](milestones/v9.0-ROADMAP.md), [index](milestones/v9.0-REQUIREMENTS.md) and [audit](milestones/v9.0-MILESTONE-AUDIT.md).

**v8.0 Enrichment, shared access and MCP** shipped 2026-12-25. See the [milestone archive](milestones/v8.0-ROADMAP.md), [requirement index](milestones/v8.0-REQUIREMENTS.md) and [archived OpenSpec change](../openspec/changes/archive/2026-12-25-add-enrichment-and-access/proposal.md).

**v7.0 Collections, turn windows and hybrid search** shipped 2026-12-15. Meetings are routed into collections with one store each, and duplicate recordings are linked. `mnv find` and `mnv show` search turn windows, topic segments and a keyword index. See the [milestone archive](milestones/v7.0-ROADMAP.md), [requirement index](milestones/v7.0-REQUIREMENTS.md), and [archived OpenSpec change](../openspec/changes/archive/2026-12-15-add-collections-and-hybrid-search/proposal.md).

**v6.0 Providers and readers** shipped 2026-12-14. Optional model providers and roles are configured in one file, and `mnv sync` and `mnv add` bring transcripts in from folders, uploads and Google Drive with a reader per format. See the [milestone archive](milestones/v6.0-ROADMAP.md), [requirement index](milestones/v6.0-REQUIREMENTS.md), and [archived OpenSpec change](../openspec/changes/archive/2026-12-14-add-providers-and-readers/proposal.md).

**v5.0 MCP retrieval** shipped 2026-12-10. The local stdio server and retrieval evaluator are available in the installed CLI. See the [milestone archive](milestones/v5.0-ROADMAP.md), [validated requirement index](milestones/v5.0-REQUIREMENTS.md), and [archived OpenSpec change](../openspec/changes/archive/2026-12-10-add-mcp-retrieval/proposal.md).
v4.0 Layered embeddings shipped 2026-12-09. See the [milestone archive](milestones/v4.0-ROADMAP.md) and the [archived OpenSpec change](../openspec/changes/archive/2026-12-09-add-layered-embeddings/proposal.md).

v3.0 Search result limit shipped 2026-12-06: `mnv search "<query>" --limit N` shows at most N results, from 1 to 20. Without `--limit` it shows at most 5, as before. A bad value gives a usage error and exit code 2. Its requirement is now current behaviour in `openspec/specs/`; the change is archived as `openspec/changes/archive/2026-12-06-add-search-limit`.

v2.0 Web page and API shipped 2026-12-06: `GET /api/search` and `GET /api/meetings/<id>`, a search page at `/` and a meeting page at `/meetings/<id>` whose results open the meeting at the cited line, `mnv serve` to run the app locally, and a CI check that UI pull requests show a screenshot or video. Its change is archived as `openspec/changes/archive/2026-12-06-add-web-ui`.

v1.0 Search core shipped 2026-12-06: `.txt` and `.vtt` readers, chunking with speaker and time, a saved BM25 index (`mnv index`) and a command-line search with citations (`mnv search`), with CI on every push and pull request. Its change is archived as `openspec/changes/archive/2026-12-06-add-search-core`. See `.planning/MILESTONES.md`.

## Milestone closeout

The [OpenSpec archive](../openspec/changes/archive/2026-12-28-first-answer-in-minutes/proposal.md) follows PR 240 (Doctor integration) in a separate maintenance commit.

The [component audit](../openspec/changes/archive/2026-12-27-audit-open-alternatives/proposal.md) follows the last implementation merge in a separate maintenance commit.

The [OpenSpec change](../openspec/changes/archive/2026-12-26-add-answers-and-evals/proposal.md) was archived separately after the three implementation merges.

## Context

[AGENTS.md](../AGENTS.md) defines how GSD uses OpenSpec.

## Evolution

Update the roadmap and requirement status at phase transitions. Update the project history at milestone close after the implementation PR merges and the OpenSpec change is archived.

---
*Last updated: 2027-01-02 for milestone v15.0*
