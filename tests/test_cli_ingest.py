import subprocess
import sys
from pathlib import Path

import duckdb

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
PRODUCT_REVIEW = DATA_DIR / "2026-11-10-product-review.txt"
MNV = Path(sys.executable).with_name("mnv")


def run_mnv(cwd: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run([str(MNV), *args], cwd=cwd, capture_output=True, text=True, check=False)


def test_console_script_ingests_product_review(tmp_path):
    result = run_mnv(tmp_path, "ingest", str(PRODUCT_REVIEW), "--embedder", "hash")

    assert result.returncode == 0, result.stderr
    assert result.stderr == ""
    assert result.stdout == (
        "2026-11-10-product-review: 9 utterances, 2 segments\nsaved: index/layers.duckdb\n"
    )
    with duckdb.connect(str(tmp_path / "index" / "layers.duckdb"), read_only=True) as conn:
        assert conn.execute("SELECT meeting_id FROM meetings").fetchall() == [
            ("2026-11-10-product-review",)
        ]
        assert conn.execute("SELECT count(*) FROM utterances").fetchone() == (9,)
