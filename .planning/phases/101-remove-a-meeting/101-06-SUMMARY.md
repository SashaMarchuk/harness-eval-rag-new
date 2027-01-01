---
phase: 101-remove-a-meeting
plan: "06"
status: complete
completed: 2027-01-02
---

# Corrective round after the independent review

This round has no separate plan. It follows the fifth lead decision on ticket 275. Each reproduction of the review became a test in tests/test_remove_scope.py. 27 of its first 34 cases failed before the change.

- Leftovers: a removal clears `.layers-*`, `.layers-staging` and the old adjacent temporary files in each store folder in scope, also without a store file. New temporary files in `.translations` and the summary cache start with `.mnv-tmp-` and go too.
- Locks: `store_locks` in src/mnv/build.py locks each resolved folder once, in a fixed order.
- Restore: a named ingest clears every removal record of its file, in the manifest and in all known stores, as `mnv add` does. `named_digests` in src/mnv/manifest.py gives the digests for both.
- Summaries: `live_sources` in src/mnv/enrich.py decides for `enrich --prune` and for a removal.
- A store folder can be a link. A link in place of the database file stays refused.
- After an interrupted removal, `mnv build` names the copy that stays and the command that removes every copy.
- File names are escaped in the output. README describes the three scopes. `lookup` and `provenance` are gone.
