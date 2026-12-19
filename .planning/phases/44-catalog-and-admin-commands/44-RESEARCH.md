# Phase 44 implementation research

The argparse entry point in `src/mnv/cli.py` already builds nested commands and returns process status codes. `src/mnv/config.py` supplies the data directory and named collection declarations. Identify the effective collection universe using existing collection enumeration before writing the access query.

`src/mnv/manifest.py` uses explicit SQLite transactions and takes a write lock before a read that governs a mutation. Reuse that pattern for D-01 with a separate catalog database. Python's sqlite3, secrets, hashlib and json modules suffice for these tasks.

## Validation Architecture

Use temporary data directories, fresh connections, CLI invocation and SQLite and JSONL assertions. Use synthetic key material for output checks. See 44-VALIDATION.md for task coverage.
