"""Tests for the mnv console command (IDX-001 command, D-09).

The requirement text lives in openspec/changes/add-search-core/specs/index/spec.md.
"""

import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
# The venv script next to the interpreter that runs the tests.
MNV = Path(sys.executable).parent / "mnv"


def test_entry_point_declared():
    with open(ROOT / "pyproject.toml", "rb") as f:
        data = tomllib.load(f)

    assert data["project"]["scripts"] == {"mnv": "mnv.cli:main"}
    assert data["project"]["dependencies"] == []


def test_console_script_indexes_sample_data(tmp_path):
    shutil.copytree(DATA_DIR, tmp_path / "data")

    result = subprocess.run(
        [str(MNV), "index", "data"], cwd=tmp_path, capture_output=True, text=True, check=False
    )

    assert result.returncode == 0, result.stderr
    assert result.stdout == "meetings: 3\nchunks: 4\nsaved: index/index.json\n"
    assert (tmp_path / "index" / "index.json").is_file()


def test_console_script_usage_error_exits_2(tmp_path):
    result = subprocess.run([str(MNV)], cwd=tmp_path, capture_output=True, text=True, check=False)

    assert result.returncode == 2
    assert "usage: mnv" in result.stderr
