---
phase: 77-ticket-214-macos-access-control-test-maintenance
verified: 2026-12-27T03:30:22Z
status: passed
score: 3/3 must-haves verified
covered_files: [".planning/phases/77-ticket-214-macos-access-control-test-maintenance/77-01-PLAN.md",".planning/phases/77-ticket-214-macos-access-control-test-maintenance/77-01-SUMMARY.md","openspec/specs/collections/spec.md","src/mnv/build.py","src/mnv/cli.py","src/mnv/enrich.py","src/mnv/enrich_store.py","tests/test_enrich_publication.py"]
covered_digest: "v4:sha256:f1b5ec8f6acadf2a9bbd622bcb3cf21d26615304719e7063d807868ce6ad3d0b"
behavior_unverified: 0
overrides_applied: 0
human_verification: []
---

# Phase 77 — macOS access control test maintenance

Initial verification for ticket 214 (macOS test maintenance) in milestone v11.0. The roadmap assigns no OpenSpec IDs or separate success criteria. Plan 01 supplies three checks. COL-006 (Collection stores) provides publication context.

## Goal achievement

| Plan check | Status | Evidence |
| --- | --- | --- |
| 1 | Verified | The test reads native file access control lists (ACLs) and resolves the original account independently. |
| 2 | Verified | A deliberate fault failed at the snapshot comparison. The restored test passed 50 consecutive runs on macOS 26.5.2. |
| 3 | Verified | Exit 0. 2770 passed, 5 deselected, 1 expected failure in 384.41 seconds. Ruff and strict OpenSpec passed. All eight phase records were present. |

## Artifact and data flow

The GSD artifact check passed for `tests/test_enrich_publication.py`. The previous helper compared two `ls -le` listings. Each lookup could print the same account as a name or a UUID. The exact cause of the variable lookup remains unknown.

Lines 479–505 resolve the nobody account through `mbr_uid_to_uuid`. One entry must match its 16-byte qualifier, the deny tag and the read permission. Lines 509–525 use `acl_get_fd` and `acl_copy_ext` to collect the complete ordered list. Lines 527–536 require a nonempty original snapshot, successful enrichment, equal bytes from a fresh file descriptor and the expected published notes. The first-build test remains intact.

## Key link

The GSD direct reference check returned “Target not referenced in source”. The test imports `mnv.cli.main` at line 21. The indirect path runs through `cli.py` lines 456 and 544, `enrich.py` line 601 and `enrich_store.py` line 153. In `build.py`, `staged_store` calls `_copy_store_access` at line 788. The Darwin branch calls `_copy_darwin_acl` at line 701 before replacement at line 794. The fault run confirmed this link.

## Behavioral checks

The focused command passed once before the fault.

```sh
UV_OFFLINE=1 HF_HUB_OFFLINE=1 uv run pytest -q tests/test_enrich_publication.py::test_enrich_preserves_named_darwin_acl
```

I temporarily replaced only `_copy_darwin_acl(store, tmp)` at line 701 with `pass`. Pytest exited 1 after reporting `b: enriched`. The assertion `assert _acl_snapshot(store) == original` failed at line 535. The new snapshot was empty and the original contained data. I restored the saved bytes in a Python `finally` block and verified byte equality.

The following loop exited 0. Runs 1 through 50 each reported exactly one pass.

```sh
test "$(uname -s)" = Darwin || exit 1
for i in $(seq 1 50); do
  result=$(UV_OFFLINE=1 HF_HUB_OFFLINE=1 uv run pytest -q tests/test_enrich_publication.py::test_enrich_preserves_named_darwin_acl) || exit 1
  grep -Eq '^1 passed in ' <<< "$result" || exit 1
  echo "$i: $result"
done

```

## Repository checks

| Command | Result |
| --- | --- |
| `UV_OFFLINE=1 HF_HUB_OFFLINE=1 PYTEST_ADDOPTS="tests bench" uv run pytest` | Exit 0. 2770 passed, 5 deselected, 1 expected failure in 384.41 seconds |
| `uv run --offline ruff check .` | Exit 0. All checks passed. |
| `openspec validate --all --strict` | Exit 0. 25 passed, 0 failed. |
| `git diff --exit-code HEAD -- src openspec` | Exit 0. No changes. |
| `git diff --check HEAD` | Exit 0. No whitespace errors. |

The state check in plan 01 returned exit 0 for phases 70 through 77 in order. The diff from the classification commit shows unchanged records for the seven parallel phases. The only code change was the publication test. The test contains no skip markers or placeholder assertions. The deliberate fault stayed outside Git history.

## Human verification

None. This phase covers automated tests only.

## Gaps

None.

_Verifier: gsd-verifier_
