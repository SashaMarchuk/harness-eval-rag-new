# Design: one store

## D1. Old names stay
`index` and `search` are in people's scripts, so they keep their names, options and output shape and only change what they read. A notice on standard error keeps standard output usable in scripts.

## D2. A project store wins over the data folder
Someone who already has `index/layers.duckdb` keeps using it with no setting. Only a user with neither a configuration nor a project store gets the data folder.

## D3. Meeting ids from subfolders
The id stays the file name without its extension, as today. When a different file already holds that id, the id gains a short suffix made from the path relative to the ingested folder, so ids of existing stores do not change.

## D4. Deleting means the bytes are gone
Deleting rows leaves old blocks in a DuckDB file. Removal and rebuild therefore write a complete new file next to the old one and swap it in with one atomic rename. A removed meeting is remembered only as a hash of its source and id, so the record itself reveals nothing.

## D5. Rebuild from what is stored
Utterances are the source of every layer, and they are in the store. A rebuild needs no source file, so it also works for uploads and for sources that have since been deleted.

## D6. Order
Group 1 removes the second store. Group 2 changes ingest and the default location on top of it. Groups 3 and 4 share the write-new-then-swap helper, so group 4 follows group 3. Group 5 tests the installed result and comes last.
