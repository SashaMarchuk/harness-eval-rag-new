# Design: one store

## D1. Old names stay
`index` and `search` are in people's scripts, so they keep their names, options and output shape and only change what they read. A notice on standard error keeps standard output usable in scripts.

## D2. A project store wins over the data folder
Someone who already has `index/layers.duckdb` keeps using it with no setting. Only a user with neither a configuration nor a project store gets the data folder.

## D3. Meeting ids from subfolders
The id stays the file name without its extension, as today. When a different file already holds that id, the id gains a short suffix made from the path relative to the ingested folder, or from the full path when that id is taken too, so ids of existing stores do not change.

## D4. Deleting means the bytes are gone
Deleting rows leaves old blocks in a DuckDB file. Removal and rebuild therefore write a complete new file next to the old one and swap it in with one atomic rename. A removed meeting is remembered only as a hash of its source and id, so the record itself reveals nothing.
The tool deletes only files it named itself, chooses what to remove from the option alone, and reads everything again before it reports success.

## D5. Rebuild from what is stored
Utterances are the source of every layer, and they are in the store. A rebuild needs no source file, so it also works for uploads and for sources that have since been deleted.

## D6. Order
Group 1 removes the second store. Group 2 changes ingest and the default location on top of it. Groups 3 and 4 share the write-new-then-swap helper, so group 4 follows group 3. Group 5 tests the installed result after groups 2 and 4; it does not wait for group 6, because its job runs on every pull request. Group 6 changes what a result cites and needs the page and the API of group 1.

## D7. Cite the place, not the window
Ranking works on windows, because a single utterance is often too short to match. A window can hold a whole short meeting, so its start time points at the greeting. A trial compared which utterance of the right window to cite; the number is the share that lies in the relevant passage:

| Cited utterance | BEN-001 (240 questions) | QMSum (84 questions, 35 real meetings) |
| --- | ---: | ---: |
| first of the window | 33% | 79% |
| best keyword score | 48% | 94% |
| nearest vector | 68% | 90% |

The nearest vector is good on both and needs no second setting. The vectors of utterances are already in the store, and only the returned results need the choice.
