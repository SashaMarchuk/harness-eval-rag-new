# Phase 87 research

The integration branch and this checkout agree on the source tree. Use the phase context for the lead's interpretation. The only scenario in the delta is SEC-003 (Escape table).

- `ingest.read_txt_dir` and the index folder scan call `is_file` on discovered entries. Check before following a link. `sources.walk_folder` already skips links. `upload.add_file` receives a local path.
- `sources.py` hashes source keys in `cache_name`. The manifest stores a relative cache path separately. `routing.py` reads it and sync uses it during cleanup. A valid folder key can contain directories.
- `find.resolve_stores` and `build.py` join collection names. Check the final store file too. Keep the database's external access guard.
- `api.py` and `web.py` expose meeting lookups. `http_server.py` selects collections. No HTTP upload or static mount appears in the current source. Test the absence of filesystem access at those boundaries and recheck the route inventory at execution.

Use temporary synthetic files and a scoped audit hook. A positive control must detect an actual open. A rejection alone cannot prove the order of checks.
