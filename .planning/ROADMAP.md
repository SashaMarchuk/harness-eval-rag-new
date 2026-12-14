# Roadmap: Meeting Notes Vectorization

## Milestones

- ✅ **v1.0 Search core** — Phases 1-11 (shipped 2026-12-06) — [archive](milestones/v1.0-ROADMAP.md)
- ✅ **v2.0 Web page and API** — Phases 12-19 (shipped 2026-12-06) — [archive](milestones/v2.0-ROADMAP.md)
- ✅ **v3.0 Search result limit** — Phase 20 (shipped 2026-12-06) — [archive](milestones/v3.0-ROADMAP.md)
- ✅ **v4.0 Layered embeddings** — Phases 21–25 (shipped 2026-12-09) — [archive](milestones/v4.0-ROADMAP.md)
- ✅ **v5.0 MCP retrieval** — Phases 27–31 (shipped 2026-12-10) — [archive](milestones/v5.0-ROADMAP.md)

- 🚧 **v6.0 Providers and readers** — Phases 32–37 (active)

## v6.0 Phases

Phase order and scope follow the [OpenSpec tasks](../openspec/changes/add-providers-and-readers/tasks.md).

- [ ] Phase 32: Configuration and roles (ticket #73)
- [ ] Phase 33: OpenAI-compatible provider (ticket #74)
- [ ] Phase 34: Command provider, classify and judge (ticket #75)
- [ ] Phase 35: Readers (ticket #76)
- [ ] Phase 36: Sources and the manifest (ticket #77)
- [ ] Phase 37: Wire readers into sync and add (ticket #93)

## Phase Details

### Phase 32: Configuration and roles

**Goal:** Deliver [OpenSpec task group 1](../openspec/changes/add-providers-and-readers/tasks.md) ([ticket #73](https://github.com/SashaMarchuk/harness-eval-rag-new/issues/73)).
**Depends on:** Phase 31
**Requirements**: CFG-001, CFG-002, CFG-003
**Success Criteria**:
  1. Verify the [CFG-001 scenarios](../openspec/changes/add-providers-and-readers/specs/providers/spec.md#requirement-cfg-001-configuration-file).
  2. Verify the [CFG-002 scenarios](../openspec/changes/add-providers-and-readers/specs/providers/spec.md#requirement-cfg-002-model-roles).
  3. Verify the [CFG-003 scenarios](../openspec/changes/add-providers-and-readers/specs/providers/spec.md#requirement-cfg-003-secrets).

<canonical_refs>
- openspec/changes/add-providers-and-readers/proposal.md
- openspec/changes/add-providers-and-readers/design.md
- openspec/changes/add-providers-and-readers/tasks.md
- openspec/changes/add-providers-and-readers/specs/embeddings/spec.md
- openspec/changes/add-providers-and-readers/specs/ingest/spec.md
- openspec/changes/add-providers-and-readers/specs/providers/spec.md
- openspec/changes/add-providers-and-readers/specs/sources/spec.md
</canonical_refs>

### Phase 33: OpenAI-compatible provider

**Goal:** Deliver [OpenSpec task group 2](../openspec/changes/add-providers-and-readers/tasks.md) ([ticket #74](https://github.com/SashaMarchuk/harness-eval-rag-new/issues/74)).
**Depends on:** Phase 32
**Requirements**: CFG-004, CFG-005, CFG-006, EMB-001
**Success Criteria**:
  1. Verify the [CFG-004 scenarios](../openspec/changes/add-providers-and-readers/specs/providers/spec.md#requirement-cfg-004-openai-compatible-provider).
  2. Verify the [CFG-005 scenarios](../openspec/changes/add-providers-and-readers/specs/providers/spec.md#requirement-cfg-005-openai-compatible-embeddings).
  3. Verify the [CFG-006 scenarios](../openspec/changes/add-providers-and-readers/specs/providers/spec.md#requirement-cfg-006-json-replies).
  4. Verify the [EMB-001 scenarios](../openspec/changes/add-providers-and-readers/specs/embeddings/spec.md#requirement-emb-001-embedders).

<canonical_refs>
- openspec/changes/add-providers-and-readers/proposal.md
- openspec/changes/add-providers-and-readers/design.md
- openspec/changes/add-providers-and-readers/tasks.md
- openspec/changes/add-providers-and-readers/specs/embeddings/spec.md
- openspec/changes/add-providers-and-readers/specs/ingest/spec.md
- openspec/changes/add-providers-and-readers/specs/providers/spec.md
- openspec/changes/add-providers-and-readers/specs/sources/spec.md
</canonical_refs>

### Phase 34: Command provider, classify and judge

**Goal:** Deliver [OpenSpec task group 3](../openspec/changes/add-providers-and-readers/tasks.md) ([ticket #75](https://github.com/SashaMarchuk/harness-eval-rag-new/issues/75)).
**Depends on:** Phase 33
**Requirements**: CFG-007, CFG-008, CFG-009
**Plans:** 4 plans
**Wave 1**
- [x] 34-01-PLAN.md — Dispatch configured structured chat calls to command and HTTP providers.
- [x] 34-04-PLAN.md — Validate both documented CLI configurations and privacy guidance.

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 34-02-PLAN.md — Verify process failures, resource limits and role restrictions.
- [x] 34-03-PLAN.md — Implement and verify classify and judge through both adapters.

**Success Criteria**:
  1. Verify the [CFG-007 scenarios](../openspec/changes/add-providers-and-readers/specs/providers/spec.md#requirement-cfg-007-command-provider).
  2. Verify the [CFG-008 scenarios](../openspec/changes/add-providers-and-readers/specs/providers/spec.md#requirement-cfg-008-classify-contract).
  3. Verify the [CFG-009 scenarios](../openspec/changes/add-providers-and-readers/specs/providers/spec.md#requirement-cfg-009-judge-contract).

<canonical_refs>
- openspec/changes/add-providers-and-readers/proposal.md
- openspec/changes/add-providers-and-readers/design.md
- openspec/changes/add-providers-and-readers/tasks.md
- openspec/changes/add-providers-and-readers/specs/embeddings/spec.md
- openspec/changes/add-providers-and-readers/specs/ingest/spec.md
- openspec/changes/add-providers-and-readers/specs/providers/spec.md
- openspec/changes/add-providers-and-readers/specs/sources/spec.md
</canonical_refs>

### Phase 35: Readers

**Goal:** Deliver [OpenSpec task group 4](../openspec/changes/add-providers-and-readers/tasks.md) ([ticket #76](https://github.com/SashaMarchuk/harness-eval-rag-new/issues/76)).
**Depends on:** Phase 34
**Requirements**: SRC-005, SRC-006, SRC-007, SRC-008, SRC-009, ING-001, ING-002
**Plans:** 8/8 plans executed
**Wave 1**
- [x] 35-01-PLAN.md — Show missing speakers and times as Unknown and --:--:-- in mnv search, the API and the web page.
- [x] 35-02-PLAN.md — Read speaker lines and paragraphs from bytes with the header, title, date and parse report.
- [x] 35-03-PLAN.md — Pin python-docx, read DOCX paragraphs as lines and add the deterministic DOCX fixture.

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 35-04-PLAN.md — Read WebVTT, SRT and Whisper JSON with cue merge, cue-id and URL-text fixes.

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 35-05-PLAN.md — Move read_transcript and mnv index onto the new readers.
- [x] 35-06-PLAN.md — Move the DuckDB store, layers and mnv semantic onto the new readers with nullable columns.

**Wave 4** *(blocked on Wave 3 completion)*
- [x] 35-07-PLAN.md — Wire DOCX, prove all six fixtures and turn the old helpers into thin wrappers.

**Wave 5** *(blocked on Wave 4 completion)*
- [x] 35-08-PLAN.md — Capture the PRC-001 screenshots of the search and meeting pages from synthetic data.

**Success Criteria**:
  1. Verify the [SRC-005 scenarios](../openspec/changes/add-providers-and-readers/specs/sources/spec.md#requirement-src-005-reader-choice).
  2. Verify the [SRC-006 scenarios](../openspec/changes/add-providers-and-readers/specs/sources/spec.md#requirement-src-006-speaker-lines).
  3. Verify the [SRC-007 scenarios](../openspec/changes/add-providers-and-readers/specs/sources/spec.md#requirement-src-007-no-lost-text).
  4. Verify the [SRC-008 scenarios](../openspec/changes/add-providers-and-readers/specs/sources/spec.md#requirement-src-008-header-title-and-date).
  5. Verify the [SRC-009 scenarios](../openspec/changes/add-providers-and-readers/specs/sources/spec.md#requirement-src-009-parse-report).
  6. Verify the [ING-001 scenarios](../openspec/changes/add-providers-and-readers/specs/ingest/spec.md#requirement-ing-001-read-plain-text-transcripts).
  7. Verify the [ING-002 scenarios](../openspec/changes/add-providers-and-readers/specs/ingest/spec.md#requirement-ing-002-read-webvtt-transcripts).

<canonical_refs>
- openspec/changes/add-providers-and-readers/proposal.md
- openspec/changes/add-providers-and-readers/design.md
- openspec/changes/add-providers-and-readers/tasks.md
- openspec/changes/add-providers-and-readers/specs/embeddings/spec.md
- openspec/changes/add-providers-and-readers/specs/ingest/spec.md
- openspec/changes/add-providers-and-readers/specs/providers/spec.md
- openspec/changes/add-providers-and-readers/specs/sources/spec.md
</canonical_refs>

### Phase 36: Sources and the manifest

**Goal:** Deliver [OpenSpec task group 5](../openspec/changes/add-providers-and-readers/tasks.md) ([ticket #77](https://github.com/SashaMarchuk/harness-eval-rag-new/issues/77)).
**Depends on:** Phase 35
**Requirements**: SRC-001, SRC-002, SRC-003, SRC-004
**Plans:** 5/5 plans executed
**Wave 1**
- [x] 36-01-PLAN.md — Sync one folder source end to end: WAL manifest, cache, new, unchanged, changed, removed and error lines, `--source`.

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 36-02-PLAN.md — Complete the `data_dir` and `sources` config: overrides, Drive fields, `credentials_env` as a credential, README table.
- [x] 36-03-PLAN.md — Accepted files, links and dot folders skipped, stable meeting ids and the clash rule, `format` stored.

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 36-04-PLAN.md — `mnv add` with refusals and `--format`, plus the #76 pending checks in STATE.md.
- [x] 36-05-PLAN.md — Google Drive source through fakes, the `gdrive` package extra and the regenerated `uv.lock`.

**Success Criteria**:
  1. Verify the [SRC-001 scenarios](../openspec/changes/add-providers-and-readers/specs/sources/spec.md#requirement-src-001-configured-sources).
  2. Verify the [SRC-002 scenarios](../openspec/changes/add-providers-and-readers/specs/sources/spec.md#requirement-src-002-accepted-files).
  3. Verify the [SRC-003 scenarios](../openspec/changes/add-providers-and-readers/specs/sources/spec.md#requirement-src-003-sync-and-the-manifest).
  4. Verify the [SRC-004 scenarios](../openspec/changes/add-providers-and-readers/specs/sources/spec.md#requirement-src-004-upload-and-meeting-ids).

<canonical_refs>
- openspec/changes/add-providers-and-readers/proposal.md
- openspec/changes/add-providers-and-readers/design.md
- openspec/changes/add-providers-and-readers/tasks.md
- openspec/changes/add-providers-and-readers/specs/embeddings/spec.md
- openspec/changes/add-providers-and-readers/specs/ingest/spec.md
- openspec/changes/add-providers-and-readers/specs/providers/spec.md
- openspec/changes/add-providers-and-readers/specs/sources/spec.md
</canonical_refs>

### Phase 37: Wire readers into sync and add

**Goal:** `mnv sync` and `mnv add` read each file they register with the reader that SRC-005 chooses, and print the SRC-009 parse summary ([ticket #93](https://github.com/SashaMarchuk/harness-eval-rag-new/issues/93)).
**Depends on:** Phase 36
**Requirements**: SRC-005, SRC-009, SRC-004
**Plans:** 1/3 plans executed
**Wave 1**
- [x] 37-01-PLAN.md — `mnv add` reads with `--format` or the SRC-005 order, prints the parse summary, refuses zero utterances; unknown reader names rejected.

**Wave 2** *(blocked on Wave 1 completion)*
- [ ] 37-02-PLAN.md — Folder `mnv sync` reads each file with the source `format` or the SRC-005 order and prints a `parsed` line; unreadable files are error lines.

**Wave 3** *(blocked on Wave 2 completion)*
- [ ] 37-03-PLAN.md — Drive sync reads files and Google Docs the same way; README line 21, the stale #76 rows in STATE.md, full test and lint gates.

**Success Criteria**:
  1. Verify the [SRC-005 scenarios](../openspec/changes/add-providers-and-readers/specs/sources/spec.md#requirement-src-005-reader-choice) through `mnv sync` (source `format`) and `mnv add --format`.
  2. Verify the [SRC-009 scenarios](../openspec/changes/add-providers-and-readers/specs/sources/spec.md#requirement-src-009-parse-report) through `mnv sync` and `mnv add`.
  3. Verify the [SRC-004 scenarios](../openspec/changes/add-providers-and-readers/specs/sources/spec.md#requirement-src-004-upload-and-meeting-ids) still pass.

<canonical_refs>
- openspec/changes/add-providers-and-readers/proposal.md
- openspec/changes/add-providers-and-readers/design.md
- openspec/changes/add-providers-and-readers/tasks.md
- openspec/changes/add-providers-and-readers/specs/ingest/spec.md
- openspec/changes/add-providers-and-readers/specs/sources/spec.md
</canonical_refs>
