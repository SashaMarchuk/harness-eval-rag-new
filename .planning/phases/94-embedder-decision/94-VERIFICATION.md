---
phase: 94-embedder-decision
verified: 2026-12-29T08:51:46Z
status: gaps_found
score: 3/5
behavior_unverified: 0
overrides_applied: 0
covered_files: [
    ".planning/phases/94-embedder-decision/94-01-PLAN.md",
    ".planning/phases/94-embedder-decision/94-01-SUMMARY.md",
    ".planning/phases/94-embedder-decision/94-02-PLAN.md",
    ".planning/phases/94-embedder-decision/94-02-SUMMARY.md",
    ".planning/phases/94-embedder-decision/94-03-PLAN.md",
    ".planning/phases/94-embedder-decision/94-03-SUMMARY.md",
    ".planning/phases/94-embedder-decision/94-04-PLAN.md",
    ".planning/phases/94-embedder-decision/94-04-SUMMARY.md",
    ".planning/phases/94-embedder-decision/94-05-PLAN.md",
    ".planning/phases/94-embedder-decision/94-05-SUMMARY.md",
    "README.md",
    "bench/candidates/embeddings/static.py",
    "bench/embedding_decision.py",
    "bench/test_embedder_decision.py",
    "docs/audit/embedding-decision.json",
    "docs/audit/embeddings.md",
    "src/mnv/build.py",
    "src/mnv/cli.py",
    "src/mnv/config.py",
    "src/mnv/doctor.py",
    "src/mnv/embeddings.py",
    "src/mnv/mcp_describe.py",
    "src/mnv/mcp_query_safety.py",
    "src/mnv/semantic.py",
    "src/mnv/store.py",
    "tests/test_cli_doctor.py",
    "tests/test_embedding_audit.py",
    "tests/test_http_access.py",
    "tests/test_store_embedders.py"
  ]
covered_digest: "v4:sha256:14fb328e0b8fa605ed2b4f327aee664b38b5e92dbaeaba7c612db43f79205650"
gaps:
  - truth: "94-03 doctor cache check"
    status: failed
    reason: "The model check uses the configuration fallback even when the store supplies the mode."
    artifacts:
      - path: src/mnv/doctor.py
        issue: "_stores reads the stored mode but _weights reads config.language_mode."
    missing:
      - "Check the recorded model for existing stores with no configured selector."
  - truth: "94-05 access regression check"
    status: failed
    reason: "The answer access test selected hash in multilingual mode."
    artifacts:
      - path: tests/test_http_answer.py
        issue: "test_access_applies uses the shared two_collections fixture."
      - path: tests/conftest.py
        issue: "offline_embedder sets MNV_EMBEDDER to hash."
    missing:
      - "Exercise access checks with implicit selection and deterministic offline vectors."
---

# Phase 94 verification

Goal from the roadmap is embedder decision. Initial verification covered five plans. The roadmap lists no separate success criteria. No later phase covers the access test gap.

## Evidence

| Plan | Result | Evidence |
| --- | --- | --- |
| 94-01 | Verified | The static adapter caches one encoder for build and query. The isolated lifetime test observed two loads for two adapters and six calls. |
| 94-02 | Verified against committed results | The paired audit test checked four candidates per mode. The pooled gain was +0.456 with bounds +0.351 and +0.553. QMSum lower bound was -0.021. The training gain was -0.0009 with lower bound -0.0114. The two tables give both timing orders. |
| 94-03 | Failed | Existing writes retained both identities. Explicit conflicts returned 1 and preserved bytes. At 100 MB the notice was absent. At 101 and 512 MB the uncached notice preceded the loader. The cached 512 MB case was silent. The parent probe removed the mode after ingesting a synthetic multilingual store with a mocked loader. Doctor printed `ok language.mode multilingual (store)` and `ok cached weights minishlab/potion-base-8M` for a store recording the 128M model. |
| 94-04 | Verified | Both find cases returned 0 and called both models. The mixed fixture also covers ask, HTTP and MCP query embedding. Joint scaling yields 0.5, 1/6 and 0 for the three controlled scores. |
| 94-05 | Failed | README records the 0.086 loss and three selector cases. The review lists old-pin tests. The access matrix selects the default but the separate answer access test selects hash. |

## Artifacts and links

All five artifact checks passed. The automated link checker found no literal target references for the five descriptive links. Manual tracing found the following connections.

- D5 maps to the strict boundary and winner tests through the decision module.
- The replay and timing entry points share the pinned static encoder and the candidate modules. The replay uses recorded replies and the QMSum evaluator. The timing runner uses the adapter build and query methods.
- Configuration supplies the implicit selector to build, ingest and doctor. Existing metadata determines the alias. The backend checks the pinned revision and vector width.
- Find calls semantic store resolution. MCP reads the same identity. The HTTP search test checks both encoder calls.
- The README links to the audit. The audit test reads the Markdown and JSON and recalculates the winners. The README values were checked directly against those tables.

## Behavioral checks

Each named test ran with `nice -n 10 uv run --offline pytest -q`.

| Test | Passed cases |
| --- | --- |
| bench/test_embedder_decision.py::test_encoder_reused_across_build_and_queries | 1 |
| bench/test_embedder_decision.py::test_strict_bounds | 8 |
| tests/test_embedding_audit.py::test_decisions_match_paired_bounds | 1 |
| tests/test_store_embedders.py::test_new_store_notice_before_download | 4 |
| tests/test_store_embedders.py::test_explicit_mismatch_preserves_store_bytes | 2 |
| tests/test_store_embedders.py::test_implicit_writes_preserve_existing_models | 1 |
| tests/test_store_embedders.py::test_find_uses_each_store_identity | 2 |
| tests/test_http_answer.py::test_access_applies | 1 |

The count probe called groups with 240, 60 and 481 questions. Each count passed. Adding one question to each group separately raised a count error. The strict bound checks rejected -0.03 and -0.02 and accepted -0.029 and -0.019 with the other conditions met.

The access probe wrapped build.embedder_name to record the returned selector during the named test. The observed pair was `('multilingual', 'hash')`. The fixture in test_http_access.py clears the environment selector separately. That setup does not reach test_http_answer.py.

## Coverage

The synthetic input probe used the multilingual default with deterministic offline vectors. The CLI ingested 1,200 entries per format and returned a budget hit with `find budget --store store --limit 1`. Ingest and find both exited 0. TXT and DOCX each produced 73 windows, JSON produced 80 and SRT and VTT each produced 67. A second ingest reported all five files unchanged.

RNK-003 maps to all five plans. EMB-001 is covered by the pinned identity and store tests. The lead decisions were “English mode: potion-base-8M stays.” and “Multilingual mode: potion-multilingual-128M”. The audit and code agree with both. The disabled role test remains intact.

## Independent replay

The four audit commands for bench/run.py ran in forward and reverse order with offline caches and one thread. The 8M model returned 0.5875 recall@5 on 240 questions both times. Build times were 1.156 and 0.838 seconds. Query p95 was 108.26 and 101.84 ms. The synthetic portion of bench/embedding_decision.py reproduced all 8M group recalls on 300 questions per mode. The three other candidates lacked cached snapshots in both orders. The machine rule against real meeting data prevented QMSum replay. The audit supplies the QMSum figures.

The focused suite passed 127 tests. A separate in-memory fixture probe checked the default selector with deterministic vectors for the answer access test and three server tests. All four passed. The checked-in shared fixture still selects hash.
