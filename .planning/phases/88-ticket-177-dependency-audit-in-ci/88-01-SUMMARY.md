---
phase: 88-ticket-177-dependency-audit-in-ci
plan: "01"
status: complete
---

# Dependency audit

Phase 88 (dependency audit), plan 01, ticket 177. Implementation commit 68fac37 on harness/20261227-232310-581956/t177.
GSD execution used the existing phase and the ticket's milestone 12 placement. No shared planning writes. The operator approved the workflow, manifest and lock in commit 68fac37 after review through 2393fe8. Hosted checks and both reviews remain required for merge.
Verified pip-audit 2.10.1 against PyPI and https://github.com/pypa/pip-audit. uv sync --locked --python 3.11 and uv add --dev pip-audit==2.10.1 succeeded.
uv run --locked python security/audit.py: 97 packages, 0 findings, 0 blocking. The first scan omitted pip and packaging. Added --disable-pip and checked all applicable pins against the report.
uv run pytest tests/test_dependency_audit.py tests/test_ci_workflow.py: 32 passed. The original workflow tests assumed one job. Applied their checks to each job and restarted the full suite.
uv run pytest tests/test_dependency_audit.py::test_expired_ignore_names_entry: 1 passed. SEC-004 (dependency audit) covered fixable, ignored, unrelated, unfixed and expired cases.
HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 uv run pytest: 3770 passed, 5 deselected, 1 expected failure.
uv run ruff check .: passed. openspec validate --all --strict: 26 passed. git diff --cached --check: passed.
No translation or ranking edits. No push, merge or pull request.

After approval, the local audit, focused tests, expired entry test, full offline suite, Ruff and strict OpenSpec checks reproduced the results above. uv lock --check passed.
