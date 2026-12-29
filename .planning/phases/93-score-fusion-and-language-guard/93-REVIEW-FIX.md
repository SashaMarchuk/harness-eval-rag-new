---
phase: 93-score-fusion-and-language-guard
fixed_at: 2026-12-29T01:14:52.388795+00:00
review_path: 93-REVIEW.md
iteration: 1
findings_in_scope: 2
fixed: 2
skipped: 0
status: all_fixed
---

# Phase 93 review fixes

## WR-01 (model downloads)

Commit bc2133b adds a shared offline check before model evaluation.
The regression test checks both the dataset loader and ranking report.
The hash path still works without the flag.

## WR-02 (mode refresh coverage)

Commit 0a511f3 uses the offline sample corpus and the real mode runner.
The test checks both modes in the published JSON after a simulated change.
It also checks that the previous audit survives an unchanged decision.

## Recheck

All 55 focused tests passed. No findings remain open.

## Review of the revised ranking

The second lead decision replaced the initial tuning and scaling rules.
Commit 9ecb9aa applied the changes. All five folds selected 0.5.
The separate training check passed. See docs/audit/ranking.md for the
first result and the revised measurements.

The third lead decision accepted the new default. The access test
compares the full server with a server configured for each user.
It compares search results and answer responses, including the ordered
evidence sent to the answer provider. The board collection has the
highest raw keyword and vector scores. Both restricted users lack access.
The comparison passed with and without an explicit collection filter.

## Explicit reciprocal rank fusion tests

- test_matrix_retrieval and test_answers_respect_access retain the access matrix. Its assertions compare scores across subsets and require a fixed citation order. The new default test checks isolation across servers.
- test_discovery_and_interleaved_readers, test_live_revocations_and_empty_scope, test_server_connection_refuses_write, test_errors_hide_diagnostics and test_concurrent_sessions_keep_separate_scopes share the existing access matrix for discovery, revocation, read-only connections, diagnostic handling and concurrent sessions.
- test_query_without_keyword_tokens_ranks_by_vector checks the reciprocal score at every rank.
- test_enriched_ranking_uses_stored_text_and_vectors checks the exact first-place vector-only score.
- test_search_scope_filters_and_cap checks the two rank terms in the filtered MCP response.
- test_remote_mcp_search_uses_explicit_config checks the same two rank terms through the remote provider fixture.
- test_sem_003_keyword_matches_displace_perfect_cross_language_match preserves the original ranking control for the cross-language regression.

The CLI collection-order test uses the default and checks the resulting score.
