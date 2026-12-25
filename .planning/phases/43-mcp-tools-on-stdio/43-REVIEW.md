---
phase: 43-mcp-tools-on-stdio
reviewed: 2026-12-25T10:27:33Z
depth: standard
files_reviewed: 17
files_reviewed_list:
  - README.md
  - src/mnv/cli.py
  - src/mnv/config.py
  - src/mnv/find.py
  - src/mnv/mcp_describe.py
  - src/mnv/mcp_fetch.py
  - src/mnv/mcp_query.py
  - src/mnv/mcp_query_safety.py
  - src/mnv/mcp_search.py
  - src/mnv/mcp_server.py
  - tests/test_config.py
  - tests/test_find.py
  - tests/test_mcp_fetch_payload.py
  - tests/test_mcp_query.py
  - tests/test_mcp_retrieval.py
  - tests/test_mcp_search_payload.py
  - tests/test_mcp_server.py
findings:
  critical: 5
  warning: 2
  info: 0
  total: 7
  necessity: 0
status: issues_found
---

# Phase 43 stdio code review

## Summary

Static review found five user-visible errors and two warnings. The most direct failure is a search hit that the same client cannot open. The review traced the stored citation from enrichment through both retrieval tools.

## Narrative Findings (AI reviewer)

### CR-01 — BLOCKER — Valid enriched items can fail to open

**File:** `src/mnv/mcp_fetch.py:151-157`

Enrichment validates both citation positions against the entire meeting at `src/mnv/enrich.py:189-192`. An overlapping window can contain a turn owned by the preceding segment. Search finds the item by meeting and position. Opening it adds a segment predicate, discards the valid endpoint, and reports a missing utterance.

**Fix:** Resolve both positions within the meeting. Keep the item's segment for parent expansion. Test a search followed by get on an item whose cited turn belongs to the preceding segment.

### CR-02 — BLOCKER — Concise get returns full enriched text

**File:** `src/mnv/mcp_fetch.py:175-178`

The display code truncates `untrusted_text` but copies the entire decoded `fields` dictionary. The publisher stores the same passage in `fields.text` for decisions and quotes, or `fields.what` for commitments. A long passage therefore appears in full in the concise response, including inside expanded results.

**Fix:** Apply the selected format to these duplicate text fields as well. Test a long passage in each enriched type and check both representations.

### CR-03 — BLOCKER — Replacing a store leaves the SQL tool list stale

**File:** `src/mnv/mcp_server.py:38-40,58-65`

SQL registration uses the startup embedder. After a local store is replaced with a remote one, tool discovery still lists SQL, although execution rejects it and describe drops its schema. Replacing a remote store with a local one leaves both SQL and its schema unavailable. The existing replacement test at `tests/test_mcp_query.py` checks rejection but never lists the tools after replacement.

**Fix:** Refresh discovery and the schema decision from the current single store. Retain the execution-time check. Test listing, describing and calling tools after replacement in both directions.

### CR-04 — BLOCKER — Meeting citations and utterance neighbours can follow the wrong order

**File:** `src/mnv/mcp_fetch.py:131-135,191-195`

The layer builder assigns source positions before sorting fully timed transcripts by start time at `src/mnv/layers.py:171-175`. Get uses source position alone. For three turns recorded in file order at 30, 10 and 20 seconds, a meeting citation starts at 30 seconds and the reported neighbours do not match the assembled transcript.

**Fix:** Follow the layer builder's order for both operations. Use time and source position when every turn has a time, and source position when a time is missing. Cover out-of-order, tied and missing times.

### CR-05 — BLOCKER — The speaker-count example merges different meetings

**File:** `src/mnv/mcp_query.py:122-125`

The SQL example in describe groups by title. Two weekly meetings titled “Team sync” produce one combined count for Priya. The store's meeting key is its ID, and the title has no uniqueness constraint.

**Fix:** Return and group by meeting ID and title. Test the example with two meetings sharing a title and different speaker counts.

### WR-01 — WARNING — The provider concurrency test changes later tests

**File:** `tests/test_mcp_query.py:524-526`

Running the generated `sitecustomize.py` installs a second Python audit hook in the test runner. Its private `_network_blocked` stays true after fixture teardown. Restoring `httpx.Client` leaves the hook active. Any later test that opens an IP socket, including a loopback listener, then fails depending on test order.

**Fix:** Share only the fake provider setup with the test runner through a fixture. Leave the subprocess bootstrap in child processes and let the existing fixture control the runner's network guard.

### WR-02 — WARNING — Get exposes a database error on an older store

**File:** `src/mnv/mcp_fetch.py:229-234`

The factory opens format 1 stores for describe and SQL. Get checks only for the optional items table, then queries `utterances.window_ids` and the windows table. Both are missing in format 1, as shown by the fixture at `tests/test_mcp_query.py:143-178`. Even a meeting lookup that already matched falls through to the incompatible projections and returns a database error.

**Fix:** Select projections and available layers by store format, or give an actionable rebuild message for unsupported retrieval. Exercise get against the existing format 1 fixture.
