import subprocess
from pathlib import Path
from runpy import run_path

import pytest

audit = run_path(str(Path(__file__).with_name("packaging.py")))
run_to_hit = audit["run_to_hit"]


@pytest.mark.parametrize("output", ["", "No matches", "1. other, Ada, 00:00\nquartz"])
def test_first_hit_must_match(output):
    with pytest.raises(ValueError, match="ranked hit"):
        run_to_hit(lambda cmd: output, [["install"]], ["mnv"])


def test_failed_stage_stops_trace():
    attempted = []

    def fail(cmd):
        attempted.append(cmd)
        raise subprocess.CalledProcessError(1, cmd)

    with pytest.raises(subprocess.CalledProcessError):
        run_to_hit(fail, [["install"]], ["mnv"])
    assert attempted == [["install"]]


def test_ranked_hit_ends_trace():
    attempted = []

    def run(cmd):
        attempted.append(cmd)
        return "1. probe, Ada, 00:00\nquartz"

    hit, elapsed = run_to_hit(run, [["install"]], ["mnv"])
    assert hit == "1. probe, Ada, 00:00"
    assert elapsed >= 0
    assert attempted == [
        ["install"], ["mnv", "index", "input"], ["mnv", "search", "quartz", "--limit", "1"]
    ]


def test_runtime_must_come_from_install(tmp_path):
    runtime = tmp_path / "installed"
    audit["verify_runtime"](runtime, str(runtime / "site-packages/mnv/__init__.py"))
    with pytest.raises(ValueError, match="unexpected runtime"):
        audit["verify_runtime"](runtime, str(tmp_path / "outside/mnv/__init__.py"))


def test_localize_lock_preserves_hash_and_unavailable_wheels(tmp_path):
    lock = tmp_path / "uv.lock"
    wheel = tmp_path / "pkg-1-py3-none-any.whl"
    wheel.touch()
    other = "https://files.pythonhosted.org/packages/pkg-1-cp312-win_amd64.whl"
    original = f'url = "https://files.pythonhosted.org/packages/{wheel.name}", hash = "sha256:abc"'
    lock.write_text(original + f'\nurl = "{other}"')
    audit["localize_lock"](lock, tmp_path)
    assert lock.read_text() == f'url = "{wheel.as_uri()}", hash = "sha256:abc"\nurl = "{other}"'
