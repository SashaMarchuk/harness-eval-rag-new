# Phase 104 research

The dependency is phase 99. See the canonical references in 104-CONTEXT.md and the lead decision in ticket 265, comment 5.

- find.py closes the store stack in rank_candidates before search calls combine. The tuning benchmark also calls rank_candidates. Keep its public return shape.
- store.py indexes utterance membership through window_ids and segment_id. windows.py can split one turn across windows. Use stored positions for ties and links.
- cli.py serializes FindHit with asdict. api.py currently chooses speakers[0]. web.py uses time fragments. Repeated times make these ambiguous.
- mcp_search.py has two serializers. The tool requests end + 1 hits for the cursor. Its visible slice is offset:end.
- tests/test_cli_search.py provides an offline model example. The HTML tests use FastAPI. The project has no declared browser dependency.
- D7 describes an earlier trial. The current measurement uses the lead's full containment rule.
