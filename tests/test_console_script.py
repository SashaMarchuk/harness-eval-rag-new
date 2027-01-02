"""Tests for the mnv console command (IDX-001 command, D-09).

The requirement text lives in openspec/specs/index/spec.md.
"""

import io
import json
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

from mnv.cli import main

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
# The venv script next to the interpreter that runs the tests.
MNV = Path(sys.executable).parent / "mnv"


def test_entry_point_declared():
    with open(ROOT / "pyproject.toml", "rb") as f:
        data = tomllib.load(f)

    assert data["project"]["scripts"] == {"mnv": "mnv.cli:main"}
    assert data["project"]["dependencies"] == [
        "duckdb==2.0.1",
        "fastapi>=0.165.2",
        "httpx==0.29.0",
        "jsonschema==4.26.0",
        # lxml: imported directly by mnv.docx_text (phase 35 review IN-05).
        "lxml>=6.2.1",
        "markdown-it-py==4.4.0",
        "mcp>=2.3,<3",
        "model2vec==0.12.1",
        "numpy>=2.4.6",
        "psutil>=6",
        "py3langid>=0.4.0",
        # python-docx: openspec/changes/archive/2026-12-14-add-providers-and-readers/tasks.md group 4.
        "python-docx==1.2.0",
        "pyyaml==6.0.4",
        "uvicorn>=0.55.0",
        "wordfreq>=3.1.1,<4",
    ]
    assert data["project"]["optional-dependencies"] == {
        "gdrive": ["google-api-python-client==2.204.1", "google-auth==2.63.5"],
        "rerank": ["onnxruntime==1.32.0", "tokenizers==0.23.3", "huggingface-hub==2.6.0"],
        "translate": ["transformers==5.27.0", "torch==2.14.1", "sentencepiece==0.2.1"],
    }


def test_console_script_indexes_sample_data(tmp_path):
    shutil.copytree(DATA_DIR, tmp_path / "data")
    (tmp_path / "mnv.yaml").write_text("index_dir: index\n")

    result = subprocess.run(
        [str(MNV), "index", "data"], cwd=tmp_path, capture_output=True, text=True, check=False
    )

    assert result.returncode == 0, result.stderr
    assert result.stdout == "meetings: 3\nchunks: 3\nsaved: index/layers.duckdb\n"
    assert "mnv ingest" in result.stderr
    assert (tmp_path / "index" / "layers.duckdb").is_file()
    assert not (tmp_path / "index" / "index.json").exists()


def test_console_script_usage_error_exits_2(tmp_path):
    result = subprocess.run([str(MNV)], cwd=tmp_path, capture_output=True, text=True, check=False)

    assert result.returncode == 2
    assert "Check mnv --help." in result.stderr


# Covers SRCH-001 (openspec/specs/search/spec.md).
def test_console_script_searches_sample_data(tmp_path):
    shutil.copytree(DATA_DIR, tmp_path / "data")
    (tmp_path / "mnv.yaml").write_text("index_dir: index\n")

    indexed = subprocess.run(
        [str(MNV), "index", "data"], cwd=tmp_path, capture_output=True, text=True, check=False
    )
    assert indexed.returncode == 0, indexed.stderr

    result = subprocess.run(
        [str(MNV), "search", "database connections outage"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    first = result.stdout.splitlines()[0]
    expected = subprocess.run(
        [str(MNV), "find", "database connections outage", "--json"],
        cwd=tmp_path, capture_output=True, text=True, check=True,
    )
    hit = json.loads(expected.stdout)["results"][0]
    assert first.startswith(f"1. {hit['meeting_id']}, ")
    assert result.stderr == ""


# CI-002: redirected output on Windows uses a code page that holds no Cyrillic text.
def test_redirected_windows_output_is_utf8(tmp_path, monkeypatch):
    monkeypatch.delenv("PYTHONIOENCODING", raising=False)
    monkeypatch.chdir(tmp_path)
    (tmp_path / "Нарада.txt").write_text("[00:01:30] Тарас: Рахунок подвоївся.\n", encoding="utf-8")
    assert main(["ingest", "Нарада.txt", "--embedder", "hash"]) == 0
    out, err = (io.TextIOWrapper(io.BytesIO(), encoding="cp1252", errors=errors)
                for errors in ("strict", "backslashreplace"))
    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.setattr(sys, "stdout", out)
    monkeypatch.setattr(sys, "stderr", err)

    assert main(["find", "рахунок подвоївся"]) == 0

    out.flush()
    assert "Рахунок подвоївся." in out.buffer.getvalue().decode("utf-8")
    assert (out.errors, err.encoding, err.errors) == ("strict", "utf-8", "backslashreplace")


def test_chosen_output_encoding_is_kept(monkeypatch):
    monkeypatch.setenv("PYTHONIOENCODING", "cp1252")
    monkeypatch.setattr(sys, "platform", "win32")
    out = io.TextIOWrapper(io.BytesIO(), encoding="cp1252")
    monkeypatch.setattr(sys, "stdout", out)
    assert main(["help", "--all"]) == 0
    assert out.encoding == "cp1252"
