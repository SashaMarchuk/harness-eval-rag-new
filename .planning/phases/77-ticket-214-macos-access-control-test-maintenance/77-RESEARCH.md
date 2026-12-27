# Phase 77 — macOS access control test maintenance

Ticket 184 (milestone setup) recorded the failed enrichment test in its execution brief and result. The 01:06 UTC validation showed the same principal as user:nobody and a UUID. The later pass did not settle the cause of the lookup variation. The test compares display text from two independent calls to /bin/ls.

The Darwin copy routine in src/mnv/build.py uses acl_get_fd and acl_set_fd. The test can inspect the ordered entries directly through Darwin's access control list API. Resolve nobody independently with pwd.getpwnam and mbr_uid_to_uuid. Check the SDK signatures and release native allocations. An isolated process can replace the copy routine temporarily to exercise the original enrichment path.

## Validation Architecture

Use the existing Darwin test in tests/test_enrich_publication.py. The milestone setup run included tests and bench and took 333 seconds. See the phase validation map for execution commands.
