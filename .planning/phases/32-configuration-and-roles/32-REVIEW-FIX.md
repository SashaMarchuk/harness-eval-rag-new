---
phase: 32-configuration-and-roles
fixed_at: 2026-12-10T12:17:31Z
review_path: .planning/phases/32-configuration-and-roles/32-REVIEW.md
iteration: 1
findings_in_scope: 2
fixed: 2
skipped: 0
status: all_fixed
---

## Fixed Issues

### CR-01: Ingest can disclose a credential after a role override

Commit `fe3ae46` preserves the reservation of the legacy selector when ingest reads the effective configuration. The installed CLI passes the disclosure regression with both active and overridden roles.

### WR-01: Malformed tagged scalars can escape the CLI error handler

Commit `3e42104` translates PyYAML constructor errors into a single CLI diagnostic. Six installed-CLI regressions cover invalid tagged scalars in files and environment variables.
