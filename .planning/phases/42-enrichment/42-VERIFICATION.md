---
phase: 42-enrichment
verified: 2026-12-25T10:43:28Z
status: passed
score: 4/4 ticket 130 acceptance checks verified
covered_files: [".planning/phases/42-enrichment/42-01-PLAN.md",".planning/phases/42-enrichment/42-01-SUMMARY.md",".planning/phases/42-enrichment/42-02-PLAN.md",".planning/phases/42-enrichment/42-02-SUMMARY.md",".planning/phases/42-enrichment/42-03-PLAN.md",".planning/phases/42-enrichment/42-03-SUMMARY.md",".planning/phases/42-enrichment/42-04-PLAN.md",".planning/phases/42-enrichment/42-04-SUMMARY.md",".planning/phases/42-enrichment/42-06-PLAN.md",".planning/phases/42-enrichment/42-06-SUMMARY.md",".planning/phases/42-enrichment/42-CONTEXT.md","README.md","openspec/changes/add-enrichment-and-access/design.md","openspec/changes/add-enrichment-and-access/proposal.md","openspec/changes/add-enrichment-and-access/specs/enrichment/spec.md","openspec/changes/add-enrichment-and-access/tasks.md","openspec/specs/collections/spec.md","openspec/specs/providers/spec.md","pyproject.toml","src/mnv/build.py","src/mnv/cli.py","src/mnv/command_provider.py","src/mnv/config.py","src/mnv/enrich.py","src/mnv/enrich_cache.py","src/mnv/enrich_items.py","src/mnv/enrich_store.py","src/mnv/providers.py","src/mnv/role_chat.py","src/mnv/store.py","src/mnv/windows.py","tests/fixtures/enrich/due-dates.json","tests/fixtures/enrich/meeting.txt","tests/fixtures/enrich/replies.json","tests/fixtures/formats/teams.vtt","tests/fixtures/topics.txt","tests/fixtures/ukrainian-meeting.txt","tests/test_config_docs.py","tests/test_console_script.py","tests/test_enrich_attempts.py","tests/test_enrich_cache.py","tests/test_enrich_cli.py","tests/test_enrich_items.py","tests/test_enrich_limits.py","tests/test_enrich_publication.py","uv.lock"]
covered_digest: "v4:sha256:c213c5cde55faa0d9e0a53c0d3c243ebfa75588344065d87179ed503c4e62aea"
re_verification:
  previous_status: passed
  previous_score: 15/15
  gaps_closed: []
  gaps_remaining: []
  regressions: []
deferred:
  - truth: "ENR-002 language validation on live and cached replies"
    addressed_in: "Ticket #121"
    evidence: "Owner decision on #114, comment 31. The German and Spanish counterexamples remain open, with evidence at 396ca5b."
  - truth: "ENR-005 supplemental replay after an identical-prompt edit"
    addressed_in: "Ticket #127"
    evidence: "Independent validator failed at 5279940. Owner decision on #114, comment 55."
behavior_unverified: 0
overrides_applied: 0
decision_coverage: {honored: 3, total: 3, not_honored: []}
---

# Phase 42 enrichment verification

## Ticket 130 — canonical enrichment decisions

Plan 42-06 passed all four checks. The verification worker fetched [the owner’s answer on ticket 114](https://github.com/SashaMarchuk/harness-eval-rag-new/issues/114#issuecomment-7872771761) and confirmed all three decisions. I compared the original context at `efea2e9` (classification) with the current [decision index](42-CONTEXT.md) and the linked provisions.

| Acceptance check | Verdict | Evidence |
| --- | --- | --- |
| Publication | VERIFIED | Context line 15 links ENR-001, ENR-002, ENR-004, CFG-006 and COL-006. Enrichment lines 30–34 also point to ENR-005 at lines 98–100. See `_enrich_locked`, `test_failed_segment_preserves_meeting_and_continues`, `test_mixed_items` and `test_partial_segment_reuse_and_invalid_reply_exclusion`. |
| Admission, retries and exit status | VERIFIED | Context line 16 links ENR-001, ENR-005, CFG-004 and CFG-006. Compare enrichment lines 102–119 with `plan_meeting`, `_Budget.charge` and `_usage_limit`. Tests cover `test_dry_run_mixed_cache_and_uncached_summary`, `test_http_counts_retries_fallbacks_and_correction` and `test_prior_failure_takes_precedence_over_configured_cap`. |
| Command model identity | VERIFIED | Context line 17 links ENR-005 and CFG-007. Enrichment lines 121–125 agree with `enrich_cache.py:26–31`, `command_provider.py:125–129`, the wrapper example at `README.md:229–230` and `test_invalidates_changed_input[model]`. |
| Decision and regression preservation | VERIFIED | Context lines 13–17 retain the source and replace the three prose entries with links. All 78 prior requirement and scenario headings remain across the three specs, including ENR-003 and all 15 original enrichment scenarios. `git diff --exit-code efea2e9 -- src tests README.md pyproject.toml uv.lock` returned 0. |

GSD verified one artifact and three specification destinations. A separate Python check matched all 11 labels and fragments to unique headings. It resolved all six canonical references and three source paths. The verification worker confirmed strict OpenSpec validation and Ruff passed.

The seven named tests above passed in eight cases with `UV_OFFLINE=1 HF_HUB_OFFLINE=1 uv run pytest -q` in 5.19 seconds. These checks exercised recorded replies from the phase fixtures. The full offline run (`UV_OFFLINE=1 HF_HUB_OFFLINE=1 uv run pytest -q`) passed 2,227 tests in 222.74 seconds. The default selection excluded five real-model tests. No new debt markers, deferred human checks or missing requirements surfaced. The earlier findings below remain outside this documentation review.

### Advisory

None for ticket 130.

## Previous verification — 2026-12-19

The following evidence uses the original scenario order and the prior report’s fingerprint.

All 15 named scenarios passed at `9985cf4`. The GSD verifier reran all six enrichment modules with `UV_OFFLINE=1 HF_HUB_OFFLINE=1 uv run pytest -q tests/test_enrich*.py`. All 85 cases passed in 20.99 seconds. The scenario table below identifies their assertions. The diff from `3e23d0a` contains only planning documents. The implementation, tests, fixtures, and pytest configuration match the previously verified revision, and GSD reproduced the covered digest above. Scenario numbers refer to source order. [Canonical scenarios](../../../openspec/changes/add-enrichment-and-access/specs/enrichment/spec.md) · [Task group 1](../../../openspec/changes/add-enrichment-and-access/tasks.md)

## Subsequent validator finding on #127

The independent validator returned `failed` at `5279940`. A segment reply contained one valid decision and one item missing its first utterance. After a speaker/text edit preserved the prompt byte for byte, the dry run planned two calls (256 input tokens). A zero-call cap blocked publication. Uncapped replay made a third provider call overall (`assert 3 == 2`). Owner comment 55 on #114 assigns this supplemental ENR-005 case to #127. The validator confirmed all 15 named scenarios on #114.

## Open finding on #121, recorded at `396ca5b`

Each reproduction created a fresh project with `tests/test_enrich_cli.py::setup_project`, synthetic `tests/fixtures/enrich/meeting.txt`, the hash embedder and a local command provider. The provider sent the fixture segment reply with only its title changed, followed by the fixture meeting reply. After `main(["enrich"])`, a fresh DuckDB reader checked the title and the verifier inspected the cache JSON. A second invocation measured replay.

| English fixture with replacement title | First run | Cached value and replay |
| --- | --- | --- |
| German `Liefertermin` (delivery date) | Exit 0, two calls. DuckDB stored `Liefertermin`. | Cache contained `Liefertermin`. Replay exited 0 with zero calls. |
| Spanish `Entregables` (deliverables) | Exit 0, two calls. DuckDB stored `Entregables`. | Cache contained `Entregables`. Replay exited 0 with zero calls. |

The probe observed no correction attempt. Both values reached `segment_notes` and the cache through the normal CLI. The targeted run of `test_same_script_language_mismatch`, `test_short_english_title_is_published`, `test_whitespace_edit_reuses_validated_prompt` and `test_replay_cache_from_before_whitespace_normalization` passed all 10 cases in 2.50 seconds. The last two tests exercised ordinary and individually filtered replies, including the legacy prune and replay cases.

## Earlier language probes at `8a8e9b9`

Three independent offline runs used `tests/test_enrich_cli.py::setup_project`, the hash embedder and the fake command. Each supplied the suspect segment reply, the English fixture segment reply, then the meeting reply. Each invoked `main(["enrich"])`, checked the second prompt for the correction request, read `segment_notes` from a fresh DuckDB connection and searched all cache JSON for the rejected title.

| Input | Recorded segment reply | Observed result |
| --- | --- | --- |
| English `tests/fixtures/enrich/meeting.txt` | Spanish title `Entrega el viernes` and English fixture summary | Three calls, exit 0, corrected English fields published. Cache excluded the Spanish title. |
| `Anna: We ship on Friday.` | Title `Livraison vendredi`, summary `Nous allons publier la nouvelle version du logiciel vendredi matin avec toute notre équipe.` | Three calls, exit 0, corrected English fields published. Cache excluded the French title. |
| English `tests/fixtures/enrich/meeting.txt` | Spanish title `Plan de lanzamiento` and English fixture summary | Three calls, exit 0, corrected English fields published. Cache excluded the Spanish title. |

Both cases of `test_same_script_language_mismatch` also passed. Each isolated one field, supplied the same invalid reply twice and observed exit 1, two calls, unchanged store bytes and an empty cache. A later corrected run succeeded. `segment_check` tests each field independently. Both `plan_meeting`'s cache-read validator and the live summarize call use it. Short-text language identification remains a statistical judgment.

## Scenario and fixture evidence

`UV_OFFLINE=1 HF_HUB_OFFLINE=1 uv run pytest -q tests/test_enrich*.py` passed all 85 cases in 20.12 seconds at `3e23d0a`. Relative to the owner’s round-five baseline at `396ca5b`, the test diff adds 71 cache-test lines and 127 publication-test lines, with zero deletions. The recorded fixtures and pytest configuration are unchanged.

| ID / scenario | Test evidence | Observed result |
| --- | --- | --- |
| ENR-001 / 1–2 | `test_role_off`, `test_enrich_while_build_is_running` | Both returned 1 with one identifying diagnostic. The subprocess invoked during build left store bytes and provider log unchanged. |
| ENR-001 / 3–4 | `test_prompt_lines_and_publish`, `test_calls_per_meeting` | The captured stdin contained numbered utterances in a delimited data block. The three-segment input generated four calls in order and passed all three titles to the final call. |
| ENR-001 / 5 | `test_dry_run_without_cache`, `test_dry_run_mixed_cache_and_uncached_summary` | Preview matched the independent sum of prompt token counts plus the meeting allowance. Provider logs and store/cache state stayed unchanged. |
| ENR-002 / 1 | `test_headers_vectors_and_terms` | A fresh DuckDB connection found the recorded title on every window, updated hash vectors and keyword rows, and unchanged extractive content. |
| ENR-002 / 2 | `test_failed_segment_preserves_meeting_and_continues` | Two 20-word titles exhausted one correction. The failed meeting retained its original rows on both first run and replacement. The next meeting published and the CLI returned 1. |
| ENR-003 / 1 | `test_mixed_items` | DuckDB returned all ten columns in order, JSON fields and the expected embeddings for each accepted item. |
| ENR-003 / 2–3 | `test_dates_and_stable_item_ids` | The dated fixture retained November 6 and nulled the old and malformed dates while retaining the phrase. A new model identity forced an actual replay and returned identical rows, including IDs, with the duplicate stored once. |
| ENR-004 / 1 | `test_mixed_items`, `test_item_person_and_shape_checks_are_local` | A fresh reader returned one decision, commitment and quote. CLI output identified three rejected siblings by ordinal and reason in the mixed fixture. |
| ENR-005 / 1 | `test_replay_skips_provider_embedding_and_store_write` | A second run left the provider call count and store bytes unchanged. |
| ENR-005 / 2 | `test_call_limit_and_resume` | Three two-segment meetings with a four-call cap yielded one published meeting after three calls. Lifting the cap produced the remaining two in six calls. |
| ENR-005 / 3 | `test_prune_absent_cache`, `test_prune_keeps_shared_inputs_and_obsolete_models` | Prune removed orphaned cache data, kept live entries across model and collection boundaries, and made zero provider calls. |
| ENR-005 / 4 | `test_usage_limit_retains_finished_meetings_and_cache` | Command exit 75 in meeting B stopped before C, returned 1 and left only A published. Resume completed B and C. |
| Task group 1 fixtures | `test_prompt_lines_and_publish`, `test_calls_per_meeting`, `test_mixed_items`, `test_dates_and_stable_item_ids` | The suite read `tests/fixtures/enrich/{meeting.txt,replies.json,due-dates.json}` and the synthetic topics transcript. A local fake command replayed JSON over stdin/stdout against real indexed stores. |

## Artifacts, wiring and decisions

The four plan artifact checks passed. The GSD static key-link checker returned “Target not referenced in source” for all four links. Inspection and execution verified each Python import and invocation:

| Plan | Verified runtime link | Behavioral evidence |
| --- | --- | --- |
| 42-01 | `CLI enrichment handler` dispatches to `enrich`; stored utterances flow through the role call into `publish_notes` | CLI, concurrent reader, lock and failed-publication tests |
| 42-02 | `_validated_segment` calls `validate_item` before `publish_notes` writes the accepted rows | Mixed-reply replay and forced replacement |
| 42-03 | `plan_meeting` reads from `EnrichCache`; `_enrich_locked` writes validated notes | Cache invalidation, partial reuse, preview and prune |
| 42-04 | `_summarize` passes `budget.charge` to `chat_role_json` | Command stdin accounting, HTTP transport retries, fallback and correction denial |

### Decision coverage

The GSD gate recognized zero machine-tagged decisions in CONTEXT.md. The table records the passing cases for the three owner decisions. Decision 1 also has the cache-admission failure reproduced above.

| Decision | Evidence at the reviewed commit |
| --- | --- |
| 1 | Both variants of `test_failed_segment_preserves_meeting_and_continues` observed the correction attempt and a single summary call for the later meeting. `test_partial_segment_reuse_and_invalid_reply_exclusion` inspected the sole cache entry after failure and confirmed only the first valid segment survived. `test_mixed_items` checked each reason and the three surviving rows. |
| 2 | `test_token_admission_stops_before_later_smaller_meeting` observed zero calls. `test_correction_denied_after_admission` and `test_token_cap_checks_actual_correction_input` checked that the provider never received a refused attempt. `test_http_counts_retries_fallbacks_and_correction` matched five charged prompts to five requests. `test_http_final_status_is_typed` checked final 429 and 402. The same typed statuses reach the stop branch in `_enrich_locked`. `test_prior_failure_takes_precedence_over_configured_cap` returned 1. `test_call_limit_and_resume` returned 0 at the configured cap. |
| 3 | `model_identity` reads configured argv in `enrich_cache.py`. The command provider expands placeholders at invocation. The README documents changing `summarize-v1` to `summarize-v2`. `test_invalidates_changed_input[model]` changed the wrapper path and observed two fresh calls. |

### Corrective changes

The passing suite exercised `test_publish_preserves_private_store_mode` (0600 after replacement under umask 022), `test_shared_summary_survives_removal_of_first_meeting` (three calls before and after prune/replay), and `test_legacy_summary_is_reused_under_zero_budget` (unchanged store bytes without a provider or embedding call). `test_prune_keeps_shared_inputs_and_obsolete_models` retained entries for an on-disk collection removed from configuration. For both ordinary and individually filtered replies, `test_whitespace_edit_reuses_validated_prompt` observed zero new calls after a whitespace edit producing the same prompt. `test_replay_cache_from_before_whitespace_normalization` pruned zero live entries and preserved the store bytes during replay.

### Rendered-prompt and upgrade regressions

`test_speaker_text_boundary_edit_reuses_rendered_prompt` used a synthetic Teams VTT transcript. Both cases changed the parsed speaker and text, rebuilt the store and asserted the rendered prompt remained identical. After pruning, dry run reported zero calls and zero tokens. With `max_calls: 0`, enrichment restored the previous notes and the fake provider log still contained only its original two calls. The upgrade case first replayed an entry stored under the previous structured key. `test_replay_structured_segment_cache_under_zero_budget` independently seeded both normalized and raw legacy key formats and observed the recorded summary with an empty provider log. The code in `plan_meeting` revalidates each candidate. `_enrich_locked` promotes accepted legacy replies on replay, and prune derives live identities from the stored transcripts.

### Test quality and human verification

At `f55937e`, `test_publish_preserves_private_store_mode` observed a nonempty DuckDB write-ahead log during commit. Its staging directory had mode 0700 under umask 022. After publication the directory was gone and the store retained mode 0600. Both cases of `test_embedding_failure_discards_private_store` checked the original store bytes and removal of staging. `test_cleanup_error_after_swap_preserves_publication_outcome` forced directory removal to fail after the swap. The next writer read back the committed row and completed cleanup.

The verification worker ran the complete offline `uv run pytest` suite at `3e23d0a`. All 2,210 selected tests passed in 187.87 seconds. The existing `not model` configuration deselected five. `uv run ruff check .` reported `All checks passed!`.

All six enrichment test modules ran against `3e23d0a` on Darwin. The five publication tests added since the previous verification exercised the following paths through `build` and `enrich`.

| Test | Observed outcome |
| --- | --- |
| `test_build_preserves_configured_source_at_staging_path` | The transcript survived sync and build at the usual staging path. A fresh reader found its meeting ID in the published store. |
| `test_enrich_preserves_named_darwin_acl` | The named deny entry survived enrichment and the reader found the new summary. |
| `test_first_build_inherits_collection_file_acl` | The newly published store had the collection’s inherited deny entry. |
| `test_access_copy_error_preserves_published_store` | Failure to copy access metadata returned 1 and preserved both the inode and bytes of the published store. |
| `test_next_publication_recovers_fallback_staging` | Following a simulated cleanup failure, the next writer read the committed row and removed the marked fallback directory. The source transcript and an unrelated archive file survived. |

### Advisory

None.
