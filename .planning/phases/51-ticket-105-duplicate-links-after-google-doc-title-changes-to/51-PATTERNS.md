# Phase 51 — Retained duplicate dates

Mapped 2026-12-25. The selected approach records Drive file type in the manifest.

## File Classification

| File | Role | Data flow | Closest analog | Match |
| --- | --- | --- | --- | --- |
| `src/mnv/build.py` | service | batch | Same file, `_kept_members` and `_stored_dates` | exact |
| `src/mnv/manifest.py` | persistence | SQLite | `SCHEMA` and `open_manifest` | exact |
| `src/mnv/sources.py` | sync | Drive | `_record` transaction | exact |
| `src/mnv/routing.py` | reader | manifest | `_read_file` | exact |
| `tests/test_gdrive.py` | test | fake Drive | `test_drive_doc_export_builds_as_text_with_created_date` | exact |
| `tests/test_duplicates.py` | test | file I/O | Same file, suffix rename and header cases | exact |

## Pattern Assignments

### Build

`src/mnv/build.py:480–501,519–562` joins stored transcripts to dates using `replace(transcript, date=dates[meeting_id])`. Keep the read inside `with closing(duckdb.connect(str(path), read_only=True)) as conn:`. Preserve the existing `StoreError` handling.

At lines 537–549, a matching current name and cache suffix erase the distinction between an export and a renamed file. Compare `src/mnv/routing.py:155–169` and `filename = None if doc_export else name`. This describes the current parse only.

### Manifest

Follow the idempotent table declarations in `src/mnv/manifest.py`. In `src/mnv/sources.py`, trace the MIME type from the Drive listing to the existing transaction in `_record`, including the unchanged branch. Compare the two manifest reads in routing and build. A left join keeps rows without a marker visible.

### Tests

In `tests/test_duplicates.py:1269–1327`, reuse `@pytest.mark.parametrize("variant", ["removal_only", "full", "failed_write"])` and `_build_after_exclusion` (1205–1227). Compare `_links` before and after. Use `_break_cache` (548–553) for unreadable input and `_write_dated` (871–884) for header controls. The suffix matrix covers real files. For legacy fixtures (964–1008), explicitly omit any new provenance record. A fresh insert may otherwise exercise only the new path.

## Legacy data

See `src/mnv/ingest.py:773–796` for the date helper. Suffixes alone cannot disambiguate every legacy row. The next successful Drive sync can supply the missing evidence.
