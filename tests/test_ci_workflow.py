"""Shape tests for the CI workflow (CI-001), kept in .github/workflows/ci.yml.

The workflow is read as plain text with the standard library, so the tests need no
YAML parser. The workflow must stay in the block style used in the file.
"""

import re
from pathlib import Path

import pytest

WORKFLOW = Path(__file__).resolve().parent.parent / ".github" / "workflows" / "ci.yml"
PYTEST_CONDITION = "if: ${{ !cancelled() && steps.sync.outcome == 'success' }}"


def _text() -> str:
    return WORKFLOW.read_text(encoding="utf-8")


def _top_block(text: str, key: str) -> list[str]:
    """Return the lines under a top-level key, up to the next column-0 line."""
    lines = text.splitlines()
    start = next((i for i, line in enumerate(lines) if line == f"{key}:"), None)
    assert start is not None, f"no top-level {key}: block"
    block = []
    for line in lines[start + 1 :]:
        if line and not line[0].isspace():
            break
        block.append(line)
    return block


def _sub_block(block: list[str], key: str) -> list[str]:
    """Return the lines under a 2-space-indented key inside a top-level block."""
    start = next((i for i, line in enumerate(block) if line.rstrip() == f"  {key}:"), None)
    assert start is not None, f"no bare {key}: key in block"
    sub = []
    for line in block[start + 1 :]:
        if line.strip() and len(line) - len(line.lstrip(" ")) <= 2:
            break
        sub.append(line)
    return sub


def test_triggers_push_main_and_pull_request():
    on_block = _top_block(_text(), "on")
    keys = [m.group(1) for line in on_block if (m := re.match(r"^  ([A-Za-z_]+):", line))]
    assert keys == ["push", "pull_request"], f"on: must have exactly push and pull_request: {keys}"

    push = _sub_block(on_block, "push")
    push_text = "\n".join(push)
    assert re.search(r"^\s+branches:\s*\[\s*main\s*\]\s*$", push_text, re.MULTILINE), (
        "push must be limited to branches: [main]"
    )
    for key in ("branches-ignore", "paths", "paths-ignore", "tags", "tags-ignore"):
        assert not re.search(rf"^\s+{key}:", push_text, re.MULTILINE), f"push must not set {key}"

    pull_request = [line for line in _sub_block(on_block, "pull_request") if line.strip()]
    assert pull_request == [], f"pull_request must have no filter keys: {pull_request}"


def test_pytest_step_runs_pytest():
    text = _text()
    expected = f"      - name: Pytest\n        {PYTEST_CONDITION}\n        run: uv run pytest"
    assert re.search(rf"^{re.escape(expected)}[ \t]*$", text, re.MULTILINE), (
        "Pytest must run after a successful dependency sync, even if Ruff fails"
    )


def test_failures_are_not_swallowed():
    text = _text()
    assert not re.search(r"^\s*(-\s+)?continue-on-error:", text, re.MULTILINE), (
        "continue-on-error would let a failed check pass"
    )
    conditions = [line.strip() for line in text.splitlines() if re.match(r"^\s*(-\s+)?if:", line)]
    assert conditions == [PYTEST_CONDITION], (
        "only Pytest may override the default success condition"
    )
    for line in text.splitlines():
        if re.match(r"^\s*(-\s+)?run:", line):
            assert "||" not in line, f"shell OR fallback hides a failure: {line!r}"


def test_ruff_step_runs_ruff_check():
    text = _text()
    match = re.search(r"^[ \t]+run:[ \t]*uv run ruff check \.[ \t]*$", text, re.MULTILINE)
    assert match, "no step runs exactly `uv run ruff check .`"
    above = [line for line in text[: match.start()].splitlines() if line.strip()][-1]
    assert above.strip() == "- name: Ruff", f"the Ruff run must follow '- name: Ruff': {above!r}"


@pytest.fixture(params=["check", "audit", "windows"])
def job(request):
    jobs = _top_block(_text(), "jobs")
    return "\n".join(_sub_block(jobs, request.param))


def test_steps_run_in_order(job):
    text = job
    markers = [
        "actions/checkout@",
        "astral-sh/setup-uv@",
        "      - name: Sync dependencies\n        id: sync\n        run: uv sync --locked",
        "run: uv run ruff check .",
        "run: uv run pytest",
    ]
    if "run: uv run --locked python security/audit.py" in text:
        markers[2:] = ["run: uv sync --locked", "run: uv run --locked python security/audit.py"]
    if "runs-on: windows-latest" in text:
        markers[2:] = ["run: uv sync --locked", "run: uv run pytest tests/test_file_swap.py "]
    for marker in markers:
        assert text.count(marker) == 1, f"{marker!r} must occur exactly once"
    offsets = [text.index(marker) for marker in markers]
    assert offsets == sorted(offsets), f"steps are out of order: {markers} at {offsets}"


def test_token_is_read_only(job):
    text = _text()
    lines = text.splitlines()
    assert [line for line in lines if line.lstrip().startswith("permissions:")] == [
        "permissions:"
    ], "exactly one permissions: key, at column 0, is allowed"
    entries = [line.strip() for line in _top_block(text, "permissions") if line.strip()]
    assert entries == ["contents: read"], f"permissions must be only contents: read: {entries}"
    assert not re.search(r":[ \t]*write[ \t]*$", text, re.MULTILINE), "no write value is allowed"

    lines = job.splitlines()
    checkout = next(i for i, line in enumerate(lines) if "uses: actions/checkout@" in line)
    step = []
    for line in lines[checkout + 1 :]:
        if re.match(r"^\s*-\s", line):
            break
        step.append(line.strip())
    assert "persist-credentials: false" in step, "checkout must set persist-credentials: false"


def test_only_pinned_first_party_actions(job):
    assert sum("uses:" in line for line in _text().splitlines()) == 6
    uses = [
        m.group(1).split("#", 1)[0].strip()
        for m in re.finditer(r"^\s*(?:-\s+)?uses:\s*(.+)$", job, re.MULTILINE)
    ]
    assert len(uses) == 2, f"exactly two actions are allowed: {uses}"
    names = {value.split("@", 1)[0] for value in uses}
    assert names == {"actions/checkout", "astral-sh/setup-uv"}, f"unexpected actions: {names}"
    for value in uses:
        ref = value.split("@", 1)[1] if "@" in value else ""
        assert re.fullmatch(r"[0-9a-f]{40}", ref), f"{value!r} must be pinned by a commit SHA"
