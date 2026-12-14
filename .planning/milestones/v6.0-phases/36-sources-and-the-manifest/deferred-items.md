# Phase 36 deferred items

## From plan 36-02

- **`mnv sync` on a `gdrive` source raises an uncaught `TypeError` until plan 36-05 lands.** Plan 36-02 lets the config accept a complete `gdrive` source. `sources.sync()` still sends every source to `_sync_folder`, which calls `Path(source.path)` with `None`. Probe: a `mnv.yaml` with `sources: {drive: {type: gdrive, folder_ids: [root], credentials_env: DRIVE_KEY}}` and `DRIVE_KEY=x` makes `mnv sync` print a traceback and exit 1. The fix belongs in `src/mnv/sources.py`, which plan 36-02 does not own. Plan 36-05 adds the Drive branch of `sync()`. Its verifier should confirm that a `gdrive` source no longer reaches `_sync_folder`.

  **Resolved by plan 36-05** (commit `e5ab3df`): `sources.sync()` sends a `gdrive` source to `_sync_drive`, never to `_sync_folder`. `tests/test_gdrive.py::test_drive_source_exports_doc_and_downloads_vtt` syncs a complete `gdrive` source end to end.
