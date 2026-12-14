"""`mnv find` filters, options and result lines (SEM-004).

Requirement text: openspec/changes/add-collections-and-hybrid-search/specs/semantic-search/spec.md.

Stores are read only inside `closing(...)` and closed before each `main` call: DuckDB refuses a
second connection to the same file with a different configuration (40-RESEARCH Pitfall 1).

Filter tests assert on every printed line, not only the first: with the hash embedder the vector
list ranks every candidate, so "the expected item is first" proves nothing about exclusion
(40-RESEARCH Pitfall 3).
"""

import shutil
from pathlib import Path

import pytest

from mnv import store
from mnv.cli import main

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
UKRAINIAN_MEETING = ROOT / "tests" / "fixtures" / "ukrainian-meeting.txt"

# Result line fields: collection, type, id, score, title, date, time, speakers, text.
DATE = 5


@pytest.fixture(scope="module")
def dated_store(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Meetings on 2026-11-03, 2026-11-10 and 2026-11-17, and one without a date."""
    root = tmp_path_factory.mktemp("dated")
    folder = root / "meetings"
    folder.mkdir()
    for path in [*sorted(DATA.iterdir()), UKRAINIAN_MEETING]:
        shutil.copy(path, folder / path.name)
    store_dir = root / "dated"
    store.ingest(folder, store_dir, "hash")
    return store_dir


def run_find(
    capsys: pytest.CaptureFixture[str], *args: str
) -> tuple[int, list[list[str]], list[str]]:
    """Run `mnv find ARGS`; return the exit code, stdout lines split on tabs, stderr lines."""
    code = main(["find", *args])
    out, err = capsys.readouterr()
    return code, [line.split("\t") for line in out.splitlines()], err.splitlines()


def test_date_filter_from(dated_store: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, lines, err = run_find(capsys, "status", "--store", str(dated_store))
    assert (code, err) == (0, [])
    dates = {fields[DATE] for fields in lines}
    assert "2026-11-03" in dates and "no date" in dates

    args = ("status", "--from", "2026-11-10", "--store", str(dated_store))
    code, lines, err = run_find(capsys, *args)
    assert (code, err) == (0, [])
    assert lines
    assert all(fields[DATE] != "no date" for fields in lines)
    assert all(fields[DATE] >= "2026-11-10" for fields in lines)

    assert main(["find", *args]) == 0
    first = capsys.readouterr().out
    assert main(["find", *args]) == 0
    assert capsys.readouterr().out == first


def test_date_filter_to_includes_end_date(
    dated_store: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, lines, err = run_find(capsys, "status", "--to", "2026-11-10", "--store", str(dated_store))
    assert (code, err) == (0, [])
    dates = [fields[DATE] for fields in lines]
    assert "2026-11-10" in dates
    assert all(value != "no date" and value <= "2026-11-10" for value in dates)


def test_date_filter_same_day(dated_store: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, lines, err = run_find(
        capsys, "status", "--from", "2026-11-10", "--to", "2026-11-10", "--store", str(dated_store)
    )
    assert (code, err) == (0, [])
    assert lines
    assert all(fields[DATE] == "2026-11-10" for fields in lines)

    code, lines, err = run_find(
        capsys, "status", "--from", "2026-11-17", "--to", "2026-11-03", "--store", str(dated_store)
    )
    assert (code, lines, err) == (0, [], [])
