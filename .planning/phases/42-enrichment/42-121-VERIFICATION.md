---
phase: 42-enrichment
verified: 2026-12-25T12:23:53Z
status: passed
score: 18/18 checks verified
covered_files: [".planning/phases/42-enrichment/42-01-PLAN.md",".planning/phases/42-enrichment/42-01-SUMMARY.md",".planning/phases/42-enrichment/42-02-PLAN.md",".planning/phases/42-enrichment/42-02-SUMMARY.md",".planning/phases/42-enrichment/42-03-PLAN.md",".planning/phases/42-enrichment/42-03-SUMMARY.md",".planning/phases/42-enrichment/42-04-PLAN.md",".planning/phases/42-enrichment/42-04-SUMMARY.md",".planning/phases/42-enrichment/42-05-PLAN.md",".planning/phases/42-enrichment/42-05-SUMMARY.md","README.md","pyproject.toml","src/mnv/build.py","src/mnv/cli.py","src/mnv/command_provider.py","src/mnv/config.py","src/mnv/enrich.py","src/mnv/enrich_cache.py","src/mnv/enrich_items.py","src/mnv/enrich_store.py","src/mnv/provider_json.py","src/mnv/providers.py","src/mnv/role_chat.py","src/mnv/store.py","src/mnv/windows.py","tests/fixtures/enrich/due-dates.json","tests/fixtures/enrich/meeting.txt","tests/fixtures/enrich/replies.json","tests/fixtures/formats/teams.vtt","tests/fixtures/topics.txt","tests/fixtures/ukrainian-meeting.txt","tests/test_config_docs.py","tests/test_console_script.py","tests/test_enrich_attempts.py","tests/test_enrich_cache.py","tests/test_enrich_cli.py","tests/test_enrich_items.py","tests/test_enrich_limits.py","tests/test_enrich_publication.py","uv.lock"]
covered_digest: "v4:sha256:f668c02b3084f9cd8359de311a0dcff43d92d37d1bcaeed9b9c74036bd40c6ae"
re_verification:
  previous_status: passed
  previous_score: 15/15
  gaps_closed: [ENR-002]
  gaps_remaining: []
  regressions: []
deferred:
  - truth: "ENR-005 supplemental replay after an identical-prompt edit"
    addressed_in: "Ticket #127"
    evidence: "Independent validator failed at 5279940. Owner decision on #114, comment 55."
behavior_unverified: 0
overrides_applied: 0
decision_coverage: {honored: 0, total: 0, not_honored: []}
---

# Phase 42 enrichment verification

## Ticket 121 re-verification at `e0fd97d`

Plan 05 passed all three checks. The CLI used the synthetic release meeting and recorded replies in `tests/fixtures/enrich/`, a local command provider and the hash embedder. Each test checked the provider log, a fresh DuckDB read and the cache JSON.

| Check | Result | Evidence |
| --- | --- | --- |
| ENR-002, individual fields | Verified | `tests/test_enrich_publication.py:294–336` changed only the title to `Liefertermin` or `Entregables`, or only the summary to French. Each run made three calls in order: segment, correction, meeting. DuckDB stored `Release plan` and the English fixture summary. The cache contained exactly the corrected segment and meeting replies. Replay added zero calls. |
| ENR-002 and ENR-005, cached fields and short title | Verified | `tests/test_enrich_cache.py:151–201` seeded each invalid field under current and legacy keys. Each repair repeated only the original segment prompt, kept the meeting summary and stored the valid `Status` reply in the current cache. A second replay added zero calls. Valid seeds needed zero calls on both replays. `tests/test_enrich_publication.py:377–406` also published `Status` in two calls and checked the stored summary, both cached replies and zero further calls. |
| CFG-006 and ENR-005, failure and recovery | Verified | `tests/test_enrich_publication.py:338–373` published a baseline, changed the model, then returned `Liefertermin` followed by another invalid title or summary. The CLI exited 1 after two segment attempts. Both note tables and the complete cache matched the baseline. Recovery made two fresh calls, published `Status` and added only the new valid segment and meeting replies. Replay kept the total at six calls. |

GSD's artifact check passed all three plan 05 files. Its link checker missed both Python imports. The actual imports at `src/mnv/enrich.py:17,22` and these calls confirm both links.

- `segment_check` at lines 245–247 checks the title and summary separately. Lines 512–519 pass the check to the provider before cache admission. `_summarize` at lines 475–477 forwards the attempt charge through `role_chat.py:33–42`. `provider_json.py:124–125,158–175` validates the result and allows one correction. Publication follows at line 543.
- `enrich.py:289–290,331–347` applies the same predicate to each candidate key. `enrich_cache.py:48–55` checks the schema and predicate before returning a reply.
- The diff from the classification commit `947a998` retained the existing assertions and both short-title cases. The changed Python files had no unresolved debt markers. No human checks or new advisory findings surfaced.

### Fresh offline checks

- `uv run --offline pytest -q tests/test_enrich_{publication,cache}.py -k 'language or short or title'` passed 73 cases. The filter deselected 43.
- `uv run --offline pytest -q 'tests/test_enrich_publication.py::test_invalid_language_correction_preserves_publication[title-Entregables]'` passed one case.
- `uv run --offline pytest -q tests/test_enrich_limits.py::test_correction_denied_after_admission tests/test_enrich_limits.py::test_token_cap_checks_actual_correction_input` passed both cases. The first checked the call cap and the second checked the actual correction prompt against the token cap. Both preserved the store.
- `uv run --offline pytest -q tests/test_enrich_*.py` passed 155 cases, including all 15 named scenarios below.
- `uv run --offline ruff check .` passed.
- `uv run --offline pytest -q` passed 2,292 tests in 301.75 seconds. The default selection deselected five model tests.

## Earlier phase evidence

All 15 named scenarios passed at `9985cf4`. The GSD verifier reran all six enrichment modules with `UV_OFFLINE=1 HF_HUB_OFFLINE=1 uv run pytest -q tests/test_enrich*.py`. All 85 cases passed in 20.99 seconds. The scenario table below identifies their assertions. The diff from `3e23d0a` contains only planning documents. The implementation, tests, fixtures, and pytest configuration match the previously verified revision, and GSD reproduced the covered digest above. Scenario numbers refer to source order. [Canonical scenarios](../../../openspec/changes/add-enrichment-and-access/specs/enrichment/spec.md) · [Task group 1](../../../openspec/changes/add-enrichment-and-access/tasks.md)

## Subsequent validator finding on #127

The independent validator returned `failed` at `5279940`. A segment reply contained one valid decision and one item missing its first utterance. After a speaker/text edit preserved the prompt byte for byte, the dry run planned two calls (256 input tokens). A zero-call cap blocked publication. Uncapped replay made a third provider call overall (`assert 3 == 2`). Owner comment 55 on #114 assigns this supplemental ENR-005 case to #127. The validator confirmed all 15 named scenarios on #114.

## Original finding on #121, recorded at `396ca5b`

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
