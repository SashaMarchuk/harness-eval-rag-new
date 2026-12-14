"""`mnv find` keyword side and hybrid ranking (SEM-002, SEM-003).

Requirement text: openspec/changes/add-collections-and-hybrid-search/specs/semantic-search/spec.md.

Stores are read only inside `closing(...)` and closed before each `main` call: DuckDB refuses a
second connection to the same file with a different configuration (40-RESEARCH Pitfall 1).
"""

from contextlib import closing
from pathlib import Path

import pytest

from mnv import store
from mnv.cli import main
from mnv.find import Filters, find, store_ref

UKRAINIAN_MEETING = Path(__file__).resolve().parent / "fixtures" / "ukrainian-meeting.txt"
RELEASE_PHRASE = "перенесли реліз на п'ятницю"
RELEASE_WINDOW = "ukrainian-meeting#w0001"


@pytest.fixture(scope="module")
def ukrainian_store(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A hash store of the synthetic Ukrainian meeting; tests open their own connections."""
    store_dir = tmp_path_factory.mktemp("ukrainian-store")
    store.ingest(UKRAINIAN_MEETING, store_dir, "hash")
    return store_dir


def _window_text(store_dir: Path, window_id: str) -> str:
    with closing(store.open_store_reader(store_dir, guarded=True)) as conn:
        (text,) = conn.execute(
            "SELECT text FROM windows WHERE window_id = ?", [window_id]
        ).fetchone()
    return text


@pytest.mark.parametrize("query", ["п'ятницю", "РЕЛІЗ"], ids=["pyatnytsiu", "upper-reliz"])
def test_cyrillic_keywords_find_release_window(
    ukrainian_store: Path, query: str, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["find", query, "--store", str(ukrainian_store)]) == 0
    captured = capsys.readouterr()
    assert captured.err == ""
    first = captured.out.splitlines()[0].split("\t")
    assert len(first) == 9
    assert first[0] == ukrainian_store.name
    assert first[1] == "window"
    assert first[2] == RELEASE_WINDOW
    assert RELEASE_PHRASE in _window_text(ukrainian_store, RELEASE_WINDOW)

    hit = find([store_ref(ukrainian_store)], query, Filters(), 10, role=None)[0]
    assert hit.item_id == RELEASE_WINDOW
    assert hit.keyword_matched is True


def test_find_missing_store(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(tmp_path)
    assert main(["find", "billing", "--store", "nowhere"]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    (line,) = captured.err.splitlines()
    assert line.startswith("mnv: error:")
    assert "mnv ingest" in line
    assert list(tmp_path.iterdir()) == []
