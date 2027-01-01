---
phase: 101-remove-a-meeting
plan: "07"
status: complete
completed: 2027-01-02
---

# Merge with folder ingestion

Merge c49e9171 takes origin/main at dda12d24, which holds ticket 231.

- One `source_path`, the version of ticket 231 with shared `listings`. One hash, `canonical_key` in src/mnv/removal_ids.py, for the stored path and for the removal records.
- `known_stores` includes the store in the user's data folder. `user_store` in src/mnv/sources.py gives its path, also for the store selection in src/mnv/find.py.
- A removal clears the stored path hash with the other rows of the meeting.
- The ID rule starts with the stored path, also for a row that a build wrote. So a direct ingest of a built file keeps the ID, and an edit replaces the meeting. A file gets two IDs in one store only when the direct ingest comes before the build.
- The note about a kept old meeting names `mnv remove <id> --store DIR`. With the store, the command removes the old row alone, also when the manifest knows the file under that ID.
- A record by ID alone does not keep out a file that the store knows by its path.
- Tests for another file with the same name follow ticket 231: it is a second meeting, and its removal leaves the first one.

Merge b0a7df6e takes origin/main at a54dd8a3, which holds ticket 234. Its lock is now `try_lock` in src/mnv/file_lock.py. `build_lock`, `store_locks` and `writer_lock` all use it, and no other module imports fcntl or msvcrt. A test runs sync, build, ingest, add and a removal with a stand-in for the Windows lock. The removal did not run on Windows in this phase.

For a stored copy of a removed meeting, `mnv build` prints "<id> was removed, but a copy stays in <store>. Run mnv remove <id> to remove every copy." The line is also true after a removal for one collection.
