import subprocess
import sys
from pathlib import Path


def _check(cwd: Path, *options: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [str(Path(sys.executable).with_name("mnv")), *options, "config", "check"],
        cwd=cwd,
        capture_output=True,
        text=True,
        check=False,
    )


def test_config_check_defaults(tmp_path, monkeypatch):
    monkeypatch.delenv("MNV_CONFIG", raising=False)
    result = _check(tmp_path)

    assert result.returncode == 0, result.stderr
    assert result.stderr == ""
    assert result.stdout.splitlines() == [
        "embed: model2vec",
        "summarize: off",
        "answer: off",
        "judge: off",
        "classify: off",
    ]


def test_config_check_explicit_hash(tmp_path):
    (tmp_path / "selected.yaml").write_text("models: {embed: {type: hash}}", encoding="utf-8")
    result = _check(tmp_path, "--config", "selected.yaml")

    assert result.returncode == 0, result.stderr
    assert result.stderr == ""
    assert result.stdout.splitlines() == [
        "embed: hash",
        "summarize: off",
        "answer: off",
        "judge: off",
        "classify: off",
    ]
