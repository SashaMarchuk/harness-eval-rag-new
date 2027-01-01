# Milestones

## v15.0 One store, one way in (Completed: 2027-01-02)

**Phases completed:** 8 phases (98–105), 16 plans and six OpenSpec groups

Ticket 235 verified ten IDs and preserved 72 original phase files. See the [roadmap](milestones/v15.0-ROADMAP.md), [index](milestones/v15.0-REQUIREMENTS.md), [audit](milestones/v15.0-MILESTONE-AUDIT.md) and [OpenSpec archive](../openspec/changes/archive/2027-01-02-one-store/proposal.md).

---

## v14.0 Ranking that works in every language (Completed: 2026-12-29)

**Phases completed:** 6 phases (92–97), 12 plans and four OpenSpec groups

Ticket 202 verified six IDs and preserved 52 original phase files. See the [roadmap](milestones/v14.0-ROADMAP.md), [index](milestones/v14.0-REQUIREMENTS.md), [audit](milestones/v14.0-MILESTONE-AUDIT.md) and [OpenSpec archive](../openspec/changes/archive/2026-12-29-ranking-for-every-language/proposal.md).

---

## v12.0 Translate to English (Completed: 2026-12-29)

**Phases completed:** 11 phases, 30 plans and eleven OpenSpec groups

**Key accomplishments:**
- Ticket 210 reconciled 17 IDs and preserved the original evidence. See the [roadmap](milestones/v12.0-ROADMAP.md), [index](milestones/v12.0-REQUIREMENTS.md) and [audit](milestones/v12.0-MILESTONE-AUDIT.md).

---

## v11.0 First useful answer within minutes (Shipped: 2026-12-28)

**Phases completed:** 9 phases (70–78), 15 plans and seven OpenSpec task groups

**Key accomplishments:**
- The seven groups passed all 19 scenarios. Phase 77 verified macOS test maintenance.
- The closeout preserved the original verification and review records.

**Closeout:** Ticket 172 preserved the [roadmap](milestones/v11.0-ROADMAP.md), [index](milestones/v11.0-REQUIREMENTS.md) and [audit](milestones/v11.0-MILESTONE-AUDIT.md). See the [OpenSpec archive](../openspec/changes/archive/2026-12-28-first-answer-in-minutes/proposal.md).

---

## v10.0 Audit every component against open alternatives (Shipped: 2026-12-27)

**Phases completed:** 12 phases (58–69), 16 plans, 10 OpenSpec tasks and one investigation

**Key accomplishments:**
- The [decision report](../docs/audit/REPORT.md) covers eight areas.
- The cross-language investigation traced the ranking defect. Ranking remains queued for milestone 14.

**Closeout:** Ticket 163 preserved the [roadmap](milestones/v10.0-ROADMAP.md), [index](milestones/v10.0-REQUIREMENTS.md) and [audit](milestones/v10.0-MILESTONE-AUDIT.md). See the [OpenSpec archive](../openspec/changes/archive/2026-12-27-audit-open-alternatives/proposal.md).

---

## v9.0 Answers with citations and per-stage evals (Shipped: 2026-12-26)

**Phases completed:** 4 phases (54–57), 14 plans, 7 OpenSpec tasks

**Key accomplishments:**
- PR #146 covered answers and command isolation.
- PR #148 covered retrieval and comparison.
- PR #149 covered judged evaluations and replay.

**Closeout:** Ticket #150 completed the [roadmap](milestones/v9.0-ROADMAP.md), [index](milestones/v9.0-REQUIREMENTS.md) and [audit](milestones/v9.0-MILESTONE-AUDIT.md). The separate [OpenSpec archive](../openspec/changes/archive/2026-12-26-add-answers-and-evals/proposal.md) is complete.

---

## v8.0 Enrichment, shared access and MCP (Shipped: 2026-12-25)

**Delivered:** Meeting enrichment, local MCP tools, a shared HTTP server and collection access controls.

**Phases completed:** 12 phases (42–53), 26 plans

**Key accomplishments:**

- Added enrichment and replay checks in phases 42, 50 and 52.
- Delivered stdio tools, catalog administration and shared HTTP access in phases 43–45.
- Completed credential redaction, provider cleanup, prefix checks, timeout handling and duplicate link fixes in phases 46–49 and 51.

**Closeout:** Ticket #141 archived the [change](../openspec/changes/archive/2026-12-25-add-enrichment-and-access/proposal.md), [roadmap](milestones/v8.0-ROADMAP.md) and [requirement index](milestones/v8.0-REQUIREMENTS.md). The [audit](milestones/v8.0-MILESTONE-AUDIT.md) records the merges and the successful strict validation.

---

## v7.0 Collections, turn windows and hybrid search (Shipped: 2026-12-15)

**Delivered:** Collections with routing and linked duplicate recordings, a store with turn windows and topic segments, and keyword and hybrid search through `mnv find` and `mnv show`.

**Phases completed:** 5 phases (38–41), 29 plans

**Key accomplishments:**

- Moved the store to format 2 with turn windows, window headers, topic segments over windows and the `terms` table, and removed the old topic segment layer (phase 38).
- Added collections with routing rules, a classifier pre-score, review with a privacy gate, duplicate links and one store per collection, through `mnv build`, `mnv route` and `mnv review` (phases 39 and 39.1).
- Added a keyword index for any script, hybrid ranking, `mnv find` and `mnv show` (phase 40).
- Added the openai prefix check to `mnv find`, `mnv semantic` and `mnv eval` (quick task 261215-3w1, PR #110).

**Closeout:** tech_debt. All 19 requirements are covered; see the [milestone audit](milestones/v7.0-MILESTONE-AUDIT.md). PRs #101, #103, #106 and #108 merged to `main`, plus quick task PR #110. This closeout PR (ticket #111) archived the OpenSpec change and the phases. Two known gaps are deferred: the MCP query paths do not yet compare an openai store's prefixes (STO-002, no issue yet), and #105. Phases 38, 39.1 and 40 have judgment-tier checks waiting for human review.

---

## v6.0 Providers and readers (Shipped: 2026-12-14)

**Delivered:** Optional model providers with roles, and readers that bring transcripts in from folders, uploads and Google Drive.

**Phases completed:** 6 phases (32–37), 37 plans

**Key accomplishments:**

- Added the configuration file, model roles and `mnv config check`, with secrets read only from environment variables.
- Added an OpenAI-compatible provider for embeddings and JSON replies, and a command provider with the classify and judge contracts.
- Added readers for plain text, WebVTT, SRT, Whisper JSON and DOCX, with reader choice, speaker lines, no lost text and a parse report.
- Added configured sources, `mnv sync` with a manifest, and `mnv add`; both read each file with its reader (phase 37).

**Closeout:** tech_debt. All 21 requirements are covered; see the [milestone audit](milestones/v6.0-MILESTONE-AUDIT.md). PRs #79, #83, #84, #90, #91 and #94 merged to `main`. One known gap is deferred: two first `mnv sync` runs at once on an empty data_dir can fail with "database is locked" (phase 36). Phases 35 and 37 have judgment-tier checks waiting for human review.

---

## v5.0 MCP retrieval (Shipped: 2026-12-10)

**Delivered:** Local MCP retrieval and a repeatable evaluation of retrieval quality.

**Phases completed:** 5 phases, 9 plans

**Key accomplishments:**

- Shipped the installed stdio server and validated schema and query calls through the SDK.
- Integrated and verified the guarded query executor on the shared store.
- Verified CLI and MCP ranking parity and context expansion.
- Built a canonical evaluation fixture and reproduced results on both local embedders.

**Closeout:** verified_closeout. All seven requirements passed the [milestone audit](milestones/v5.0-MILESTONE-AUDIT.md). PRs #64, #66, #67, #68, and #65 merged to `main`, and the harness recorded `all-done`.

Known verification overrides: 0 newly acknowledged, 2 carried forward from prior milestones. See STATE.md Deferred Items.

---

## v4.0 Layered embeddings (Shipped: 2026-12-09)

**Phases completed:** 5 phases, 10 plans

**Key accomplishments:**
- Merged the five implementation PRs for embeddings, transcript layers, ingest, and semantic search.
- Verified offline default tests, cached-model tests, and the installed CLI on the merged implementation.

**Closeout:** verified_closeout. GSD verified phases 21–25. Harness 1.0.4 ended with all five Codex implementation tickets done; tracker #42 remains open and unlabeled.

Known verification overrides: 0 newly acknowledged, 2 carried forward from prior milestones (see STATE.md Deferred Items).

---

## v3.0 Search result limit (Shipped: 2026-12-06)

**Phases completed:** 1 phases, 1 plans, 3 tasks

**Key accomplishments:**
- `mnv search` gets an optional `--limit N` (1 to 20, default 5), validated at parse time by an argparse `type=` callable that mirrors the API k rule, so a bad value exits 2 with a usage error and never prints a misleading result.

**Closeout:** verified_closeout. Phase 20 is complete and its verification passed. The validator passed ticket 38 with remarks, and the owner accepted all of them before PR #39 merged.

Known verification overrides: 0 newly acknowledged, 2 carried forward from a prior close (phases 01 and 07, see STATE.md Deferred Items)

---

## v2.0 Web page and API (Shipped: 2026-12-06)

**Phases completed:** 8 phases, 10 plans, 13 tasks

**Key accomplishments:**
- `GET /api/meetings/<id>` returns a meeting's title and every utterance in order from the saved index (format 2), with a fixed 404 for an unknown id and a fixed 503 for an unusable index.
- `GET /api/search?q=&k=` returns cited results as JSON (k from 1 to 20), with 400 for a bad `q` or `k` and 503 for an unusable index.
- A server-rendered search page at `/` and a meeting page at `/meetings/<id>`, both reusing the API lookups and escaping every value.
- Search result titles link to `/meetings/<id>#t-<seconds>`; the meeting page puts an id on the first utterance of each second and highlights it with a CSS `:target` rule, so a click lands on the cited line with no script.
- A stdlib-only PR media check fails any PR that changes a UI path (one list, `UI_PATH_GLOBS`) when its description has no screenshot or video, wired by a read-only `pr-media.yml` workflow, a PR template section and one CLAUDE.md rule.
- The search page route, the meeting page route and the search page renderers now live in `src/mnv/web.py`, served by the one app from `create_app`, with 44 responses byte-identical to base 2b024a6.
- `mnv serve [--host 127.0.0.1] [--port 8000]` runs the existing FastAPI app on the saved ./index index with uvicorn 0.55.0, with the lock adding only click and uvicorn.

**Closeout:** override_closeout. Verification of phases 12, 13, 14, 15 and 17 is stale (later phases changed the same files; phase 18 proved the moved pages byte-identical); every phase report says passed and every PR is merged.

Known verification overrides: 2 newly acknowledged, 0 carried forward from a prior close (see STATE.md Deferred Items)

---

## v1.0 Search core (Shipped: 2026-12-06)

**Phases completed:** 8 phases, 10 plans, 19 tasks

**Key accomplishments:**
- Stdlib `.txt` transcript reader (`mnv.ingest`) returning frozen `Utterance`/`Transcript` dataclasses, with a linear-time line regex and 16 tests including the real `data/` files.
- Stdlib-only `chunk_utterances` that groups utterances into chunks of at most 120 whitespace-split words, keeps utterances whole, and records meeting id, unique speakers, first start time and text.
- WebVTT reader (`parse_vtt`, `read_vtt`) in stdlib Python: speaker from the `<v Name>` tag or `Unknown`, truncated cue start, same `Transcript` shape as the `.txt` reader.
- Thirteen tests now pin the IDX-001 index: hand-computed BM25 statistics, the Unicode tokenizer, file selection, and byte-identical output across runs, hash seeds, folder spellings, rebuilds and listing orders. `src/mnv/index.py` needed no fix.
- Every expected failure of `mnv index` now ends with exit 1 and one `mnv: error:` line before anything is written, so an existing index is never damaged. The installed `mnv` console command runs `mnv index data` end to end.
- `chunk_utterances` now skips empty and whitespace-only utterances with one `str.strip()` guard, proved by 13 synthetic tests and a scenario test on the real weekly sync file.

---
