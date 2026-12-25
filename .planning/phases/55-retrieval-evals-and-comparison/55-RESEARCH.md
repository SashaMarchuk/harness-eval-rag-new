# Phase 55 retrieval integration

Read the active eval delta and group 2 task list before execution. Use the existing Python standard library and repository search interfaces.

- EVAL-001 uses `eval.evaluate` and `rank_vector` for three legacy rates. Keep that path intact. The optional stage belongs in the parser and dispatch in `cli.py`.
- `find.find` merges ranked hits. `FindHit` carries a collection and item ID. Resolve positions from the same store. The windows table stores endpoint IDs. The utterances table stores one-based positions used by `show.py`. The segments table stores utterance IDs. Check the item projections in `find.py` for other types.
- `resolve_stores` needs a direct store or configured collections. The offline fixture in `test_eval.py` uses a direct ingest store. Use `open_find_store` for read-only checks before ranking. Keep compared configurations independent.
- `config.py` applies overrides and tracks credential names. Use a public projection of resolved settings. Reuse CLI diagnostic redaction across both files.
- The default CI job already runs pytest. A collected offline test can enforce the gate through the public command. The previous retrieval fixture preserves repeated targets. Verify every input against the canonical list.
- Use the OpenSpec owner handoff from phase 54. Keep measurement evidence separate from the later threshold edit.
