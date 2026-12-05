"""Tests for IDX-001: the mnv index command on the sample data.

The requirement text lives in openspec/changes/add-search-core/specs/index/spec.md.
"""

import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from mnv.cli import main

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def copy_data(root: Path) -> Path:
    return Path(shutil.copytree(DATA_DIR, root / "data"))


def sha256_of(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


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


def test_two_builds_are_byte_identical(tmp_path, monkeypatch):
    work = tmp_path / "w"
    work.mkdir()
    copy_data(work)
    monkeypatch.chdir(work)

    assert main(["index", "data"]) == 0
    first = sha256_of(work / "index" / "index.json")
    assert main(["index", "data"]) == 0
    assert sha256_of(work / "index" / "index.json") == first

    # The spelling of the folder path must not change the bytes.
    other = tmp_path / "abs"
    other.mkdir()
    monkeypatch.chdir(other)
    assert main(["index", str(DATA_DIR)]) == 0
    assert sha256_of(other / "index" / "index.json") == first


def test_builds_are_hashseed_independent(tmp_path):
    # Runs main in a fresh interpreter, not the mnv console script (added in Plan 08-03).
    code = "import sys; from mnv.cli import main; sys.exit(main(['index', 'data']))"
    hashes = []
    for seed in ("1", "2"):
        folder = tmp_path / f"seed{seed}"
        folder.mkdir()
        copy_data(folder)
        result = subprocess.run(
            [sys.executable, "-c", code],
            cwd=folder,
            env={**os.environ, "PYTHONHASHSEED": seed},
            capture_output=True,
            text=True,
            check=False,
        )
        assert result.returncode == 0, result.stderr
        hashes.append(sha256_of(folder / "index" / "index.json"))

    assert hashes[0] == hashes[1]


def test_rebuild_over_existing_equals_fresh(tmp_path, monkeypatch):
    other = tmp_path / "other"
    other.mkdir()
    (other / "x.txt").write_text(
        "[00:00:01] Zed: completely different words here\n", encoding="utf-8"
    )

    p = tmp_path / "p"
    p.mkdir()
    monkeypatch.chdir(p)
    assert main(["index", str(other)]) == 0
    first_p = (p / "index" / "index.json").read_bytes()
    assert main(["index", str(DATA_DIR)]) == 0
    final_p = (p / "index" / "index.json").read_bytes()

    q = tmp_path / "q"
    q.mkdir()
    monkeypatch.chdir(q)
    assert main(["index", str(DATA_DIR)]) == 0
    fresh_q = (q / "index" / "index.json").read_bytes()

    assert final_p == fresh_q
    assert first_p != final_p
    assert sorted(os.listdir(p / "index")) == ["index.json"]


def reversed_order(paths: list[Path]) -> list[Path]:
    return paths[::-1]


def rotated_order(paths: list[Path]) -> list[Path]:
    return paths[1:] + paths[:1]


def test_listing_order_does_not_change_output(tmp_path, monkeypatch):
    base = tmp_path / "base"
    base.mkdir()
    monkeypatch.chdir(base)
    assert main(["index", str(DATA_DIR)]) == 0
    baseline = (base / "index" / "index.json").read_bytes()

    original = Path.iterdir
    calls = []
    for name, reorder in (("reversed", reversed_order), ("rotated", rotated_order)):

        def iterdir(self, _name=name, _reorder=reorder):
            if Path(self).resolve() == DATA_DIR:
                calls.append(_name)
                return iter(_reorder(sorted(original(self))))
            return original(self)

        monkeypatch.setattr(Path, "iterdir", iterdir)
        folder = tmp_path / name
        folder.mkdir()
        monkeypatch.chdir(folder)
        assert main(["index", str(DATA_DIR)]) == 0
        assert (folder / "index" / "index.json").read_bytes() == baseline

    assert sorted(set(calls)) == ["reversed", "rotated"]
