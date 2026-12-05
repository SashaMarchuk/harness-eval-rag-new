"""Tests for IDX-001: the mnv index command on the sample data.

The requirement text lives in openspec/changes/add-search-core/specs/index/spec.md.
"""

import json
import shutil
from pathlib import Path

from mnv.cli import main

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def copy_data(root: Path) -> Path:
    return Path(shutil.copytree(DATA_DIR, root / "data"))


def test_index_sample_data(tmp_path, monkeypatch, capsys):
    copy_data(tmp_path)
    monkeypatch.chdir(tmp_path)

    assert main(["index", "data"]) == 0
    assert capsys.readouterr().out == "meetings: 3\nchunks: 4\nsaved: index/index.json\n"

    saved = json.loads((tmp_path / "index" / "index.json").read_text(encoding="utf-8"))
    assert saved["num_meetings"] == 3
    assert saved["num_chunks"] == 4

    files = [meeting["file"] for meeting in saved["meetings"]]
    assert files == [
        "2026-11-03-weekly-sync.txt",
        "2026-11-10-product-review.txt",
        "2026-11-17-incident-retro.vtt",
    ]
    assert files == sorted(p.name for p in DATA_DIR.iterdir() if p.suffix in {".txt", ".vtt"})
    assert [meeting["chunks"] for meeting in saved["meetings"]] == [2, 1, 1]

    stems = {Path(name).stem for name in files}
    assert {chunk["meeting_id"] for chunk in saved["chunks"]} == stems

    (retro,) = [c for c in saved["chunks"] if c["meeting_id"] == "2026-11-17-incident-retro"]
    assert retro["start_seconds"] == 4
    assert retro["speakers"][0] == "Priya"
