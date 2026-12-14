"""`mnv show <meeting_id>` prints a meeting with its utterance positions (SEM-005).

Requirement text: openspec/changes/add-collections-and-hybrid-search/specs/semantic-search/spec.md.

Stores are read only inside `closing(...)` and closed before each `main` call: DuckDB refuses a
second connection to the same file with a different configuration (40-RESEARCH Pitfall 1).
"""

from contextlib import closing
from pathlib import Path

import duckdb
import pytest

from mnv.cli import main
from mnv.search import display_speaker, format_time
from mnv.store import STORE_FILE

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
SAMPLE_ID = "2026-11-10-product-review"


def _stored_meeting(
    store_dir: Path, meeting_id: str
) -> tuple[str, str | None, list[tuple[int, int | None, str | None, str]]]:
    with closing(duckdb.connect(str(store_dir / STORE_FILE), read_only=True)) as conn:
        title, date = conn.execute(
            "SELECT title, date FROM meetings WHERE meeting_id = ?", [meeting_id]
        ).fetchone()
        rows = conn.execute(
            "SELECT position, start_seconds, speaker, text FROM utterances "
            "WHERE meeting_id = ? ORDER BY position",
            [meeting_id],
        ).fetchall()
    return title, date, rows


def test_sample_meeting_positions(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(tmp_path)
    assert main(["ingest", str(DATA), "--embedder", "hash"]) == 0
    capsys.readouterr()
    title, date, rows = _stored_meeting(tmp_path / "index", SAMPLE_ID)
    assert date == "2026-11-10"
    assert [row[0] for row in rows] == list(range(1, 10))

    assert main(["show", SAMPLE_ID, "--store", "index"]) == 0
    out, err = capsys.readouterr()
    assert err == ""
    lines = out.splitlines()
    assert lines[0] == f"{title}\t2026-11-10"
    assert len(lines) == 1 + 9
    for i, (_position, start, speaker, text) in enumerate(rows, start=1):
        assert lines[i] == f"{i} {format_time(start)} {display_speaker(speaker)}: {text}"

    # The same command prints the same output again.
    assert main(["show", SAMPLE_ID, "--store", "index"]) == 0
    assert capsys.readouterr() == (out, "")
