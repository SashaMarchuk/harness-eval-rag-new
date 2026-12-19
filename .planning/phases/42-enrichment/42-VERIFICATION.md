---
phase: 42-enrichment
verified: 2026-12-19T20:48:40Z
status: gaps_found
score: 10/11 checks verified
covered_files: [".planning/phases/42-enrichment/42-01-PLAN.md",".planning/phases/42-enrichment/42-01-SUMMARY.md",".planning/phases/42-enrichment/42-02-PLAN.md",".planning/phases/42-enrichment/42-02-SUMMARY.md",".planning/phases/42-enrichment/42-03-PLAN.md",".planning/phases/42-enrichment/42-03-SUMMARY.md",".planning/phases/42-enrichment/42-04-PLAN.md",".planning/phases/42-enrichment/42-04-SUMMARY.md","README.md","pyproject.toml","src/mnv/build.py","src/mnv/cli.py","src/mnv/command_provider.py","src/mnv/config.py","src/mnv/enrich.py","src/mnv/enrich_cache.py","src/mnv/enrich_items.py","src/mnv/enrich_store.py","src/mnv/providers.py","src/mnv/role_chat.py","src/mnv/store.py","src/mnv/windows.py","tests/fixtures/enrich/due-dates.json","tests/fixtures/enrich/meeting.txt","tests/fixtures/enrich/replies.json","tests/fixtures/topics.txt","tests/fixtures/ukrainian-meeting.txt","tests/test_config_docs.py","tests/test_console_script.py","tests/test_enrich_attempts.py","tests/test_enrich_cache.py","tests/test_enrich_cli.py","tests/test_enrich_items.py","tests/test_enrich_limits.py","tests/test_enrich_publication.py","uv.lock"]
covered_digest: "v4:sha256:c7099f8ca1dbe6545d8bb9dabaddfb2cb6cbf4a9660479cd9058a17c4ddb80fa"
re_verification:
  previous_status: passed
  previous_score: 10/10
  gaps_closed: []
  gaps_remaining: []
  regressions: ["ENR-002 same-script segment language validation"]
gaps:
  - truth: "ENR-002 and ticket 114 decision 1"
    status: failed
    reason: "Two offline CLI runs published and cached wrong-language segment replies."
    artifacts:
      - path: src/mnv/enrich.py
        issue: "MeetingLanguage.accepts returns true on an unknown meeting language or low-confidence output sharing its script."
    missing:
      - "Exercise and correct both observed same-script language mismatches before writing cache entries or publishing notes."
behavior_unverified: 0
overrides_applied: 0
decision_coverage: {honored: 0, total: 0, not_honored: []}
---

# Phase 42 enrichment verification

At `bae3486`, the two roadmap checks and eight plan truths passed. A further acceptance check against ENR-002 and the first decision in ticket 114 failed. The [canonical scenarios](../../../openspec/changes/add-enrichment-and-access/specs/enrichment/spec.md) and [fixture scope](../../../openspec/changes/add-enrichment-and-access/tasks.md) define the verification inputs.

## Blocking finding

Two offline probes used `tests/test_enrich_cli.py::setup_project` to build a synthetic DuckDB store with the hash embedder and a local recorded-reply command. Each invoked `main(["enrich"])`, queried `segment_notes` from a fresh read-only connection, and compared the cache JSON to the supplied segment reply.

| Input | Recorded segment reply | Observed result |
| --- | --- | --- |
| English `tests/fixtures/enrich/meeting.txt` | Use `replies.json` segment and meeting replies, replacing the segment title with `Entrega el viernes`. | Meeting detected as English. The detector returned Spanish with confidence 0.246 for the title. Exit 0, two provider calls, Spanish title published, full invalid segment reply cached. |
| `Anna: We ship on Friday.` | Title `Livraison vendredi`, summary `Nous allons publier la nouvelle version du logiciel vendredi matin avec toute notre équipe.`, empty items, then meeting reply `{"summary":"We ship on Friday."}`. | Meeting language was undetermined. The detector recognized the summary as French with confidence 0.99981. Exit 0, two provider calls, French title and summary published, full invalid segment reply cached. |

Both probes reached the meeting call without a correction. The acceptance gap concerns ENR-002 and the recorded cache decision. The two existing Ukrainian/English negative cases pass and exercise disjoint scripts.

## Scenario and fixture evidence

The verifier ran `UV_OFFLINE=1 HF_HUB_OFFLINE=1 uv run pytest -q tests/test_enrich*.py`. All 65 cases passed in 16.74 seconds. Scenario numbers follow source order within each ID.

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

The GSD gate recognized zero machine-tagged decisions in CONTEXT.md. The following checks covered all three numbered owner decisions.

| Decision | Evidence at the reviewed commit |
| --- | --- |
| 1 | Both variants of `test_failed_segment_preserves_meeting_and_continues` observed the correction attempt and a single summary call for the later meeting. `test_partial_segment_reuse_and_invalid_reply_exclusion` inspected the sole cache entry after failure and confirmed only the first valid segment survived. `test_mixed_items` checked each reason and the three surviving rows. |
| 2 | `test_token_admission_stops_before_later_smaller_meeting` observed zero calls. `test_correction_denied_after_admission` and `test_token_cap_checks_actual_correction_input` checked that the provider never received a refused attempt. `test_http_counts_retries_fallbacks_and_correction` matched five charged prompts to five requests. `test_http_final_status_is_typed` checked final 429 and 402. The same typed statuses reach the stop branch in `_enrich_locked`. `test_prior_failure_takes_precedence_over_configured_cap` returned 1. `test_call_limit_and_resume` returned 0 at the configured cap. |
| 3 | `model_identity` reads configured argv in `enrich_cache.py`. The command provider expands placeholders at invocation. The README documents changing `summarize-v1` to `summarize-v2`. `test_invalidates_changed_input[model]` changed the wrapper path and observed two fresh calls. |

### Corrective changes

The passing suite exercised `test_publish_preserves_private_store_mode` (0600 after replacement under umask 022), `test_shared_summary_survives_removal_of_first_meeting` (three calls before and after prune/replay), and `test_legacy_summary_is_reused_under_zero_budget` (unchanged store bytes without a provider or embedding call). `test_prune_keeps_shared_inputs_and_obsolete_models` retained entries for an on-disk collection removed from configuration.

### Test quality and human verification

All six enrichment test modules ran against the corrective commit. No acceptance check needs a human decision. The two independently reproduced failures above share one cause and are additional to the 65 passing test cases.
