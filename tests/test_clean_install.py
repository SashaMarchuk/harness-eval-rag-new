"""Tests for CI-002: the clean install script and its workflow.

Requirement text: openspec/changes/one-store/specs/ci/spec.md. The install itself needs a
network, so it runs in .github/workflows/clean-install.yml. These tests run every other part.
"""

import importlib.util
import re
import subprocess
import sys
import zipfile
from contextlib import contextmanager, nullcontext
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / ".github" / "scripts" / "clean_install.py"
WORKFLOW = ROOT / ".github" / "workflows" / "clean-install.yml"
_spec = importlib.util.spec_from_file_location("clean_install", SCRIPT)
m = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(m)
MNV = Path(sys.executable).parent / "mnv"


@pytest.mark.parametrize("name", [
    "docs/a:b.md", "docs/what?.md", "a\\b.txt", "notes /x.txt", "notes./x.txt", "x.txt ",
    "src/aux.py", "con", "docs/NUL.tar.gz", "lpt1.txt", "LPT0", "docs/lpt0.txt", "d/" + "x" * 199, "a\tb.txt", "com¹.txt",
])
def test_name_that_windows_refuses(name):
    faults = m.windows_faults(["README.md", name])
    assert len(faults) == 1
    assert repr(name) in faults[0]


def test_names_that_only_letter_case_or_unicode_form_separates():
    assert "'docs/readme.md'" in m.windows_faults(["docs/README.md", "docs/readme.md"])[0]
    assert "'Docs'" in m.windows_faults(["docs/a.md", "Docs/b.md"])[0]
    assert len(m.windows_faults(["caf\u00e9.txt", "cafe\u0301.txt"])) == 1


def test_names_that_windows_accepts():
    names = [".github/x.yml", "a/b.c/d", "a/b.c/e", "Київ/нарада 1.txt", "console.py", "com10.txt", "com0.txt", "x/", "d/" + "x" * 198]
    assert m.windows_faults(names) == []


def test_every_tracked_name_works_on_windows():
    names = subprocess.run(
        ["git", "ls-files", "-z"], cwd=ROOT, check=True, capture_output=True
    ).stdout.decode("utf-8").split("\0")
    assert m.windows_faults([name for name in names if name]) == []


def test_wheel_with_a_refused_name_stops_before_the_install(tmp_path, monkeypatch):
    wheel = tmp_path / "x.whl"
    with zipfile.ZipFile(wheel, "w") as archive:
        archive.writestr("mnv/demo_data/12:30 call.txt", "")
    monkeypatch.setattr(m, "run", lambda *args, **kwargs: pytest.fail("installed a broken wheel"))
    with pytest.raises(m.InstallError, match="12:30 call.txt"):
        m.clean_install(wheel, tmp_path)


def test_commands_get_no_setting_of_the_caller(tmp_path, monkeypatch):
    for name in ("MNV_HOME", "MNV_EMBEDDER", "HF_HOME", "PYTHONPATH", "VIRTUAL_ENV", "GITHUB_TOKEN"):
        monkeypatch.setenv(name, "leak")
    env = m.clean_environment(tmp_path)
    assert "leak" not in env.values()
    assert all(Path(env[name]).is_relative_to(tmp_path) for name in ("HOME", "TMPDIR", "UV_CACHE_DIR"))


def test_steps_pass_with_the_real_command(tmp_path):
    root = tmp_path.resolve()
    env = m.clean_environment(root)
    m.first_hit([MNV], root, env)
    with m.open_reader(Path(sys.executable), root, env):
        m.second_import([MNV], root, env)


def test_second_import_that_keeps_the_old_text_fails(tmp_path, monkeypatch):
    root = tmp_path.resolve()
    env = m.clean_environment(root)
    m.first_hit([MNV], root, env)
    monkeypatch.setattr(m, "CHANGED_TEXT", m.MEETINGS[m.CHANGED])
    with pytest.raises(m.InstallError, match="3 utterances"):
        m.second_import([MNV], root, env)


@pytest.mark.parametrize("command", ["demo", "ingest", "find"])
def test_empty_output_fails_although_the_command_succeeds(tmp_path, monkeypatch, command):
    real = m.run

    def run(arguments, **options):
        output = real(arguments, **options)
        return "" if arguments[1] == command else output

    monkeypatch.setattr(m, "run", run)
    root = tmp_path.resolve()
    with pytest.raises(m.InstallError):
        m.first_hit([MNV], root, m.clean_environment(root))


def test_failed_command_fails_the_run(tmp_path):
    with pytest.raises(m.InstallError, match="exit code 3"):
        m.run([sys.executable, "-c", "raise SystemExit(3)"], env={}, cwd=tmp_path)


def test_block_must_be_proven(tmp_path, monkeypatch):
    replies = iter(['["192.0.2.1"]', "blocked: timeout", "connected"])
    monkeypatch.setattr(m, "run", lambda *args, **kwargs: next(replies))
    with pytest.raises(m.InstallError, match="needs a network"):
        m.reachable_address(Path("python"), env={}, cwd=tmp_path)
    with pytest.raises(m.InstallError, match="not blocked"):
        m.check_block(Path("python"), ["block"], "192.0.2.1", env={}, cwd=tmp_path)


def test_time_limit(capsys):
    m.check_time(180.0)
    assert "180.0 seconds" in capsys.readouterr().out
    with pytest.raises(m.InstallError, match="180.5 seconds"):
        m.check_time(180.5)


def test_every_user_command_runs_inside_the_block(tmp_path, monkeypatch):
    """The prefix of the block starts the probe, the demo, the import and the searches."""
    wheel = tmp_path / "x.whl"
    with zipfile.ZipFile(wheel, "w") as archive:
        archive.writestr("mnv/__init__.py", "")
    tool = tmp_path / "uv" / "tools" / "mini-mnv"
    calls = []

    def run(command, **options):
        calls.append([str(part) for part in command])
        return f'["{(tool / "mnv" / "__init__.py").as_posix()}", "python"]'

    monkeypatch.setattr(m.shutil, "which", lambda name, path=None: name)
    monkeypatch.setattr(m, "run", run)
    monkeypatch.setattr(m, "reachable_address", lambda python, **options: calls.append(["open"]))

    @contextmanager
    def block(program, env):
        calls.append(["start"])
        yield ["block"]

    monkeypatch.setattr(m, "network_block", block)
    monkeypatch.setattr(m, "check_block", lambda python, prefix, *args, **options: calls.append(["probe", *prefix]))
    monkeypatch.setattr(m, "check_lock", lambda python, **options: None)
    monkeypatch.setattr(m, "first_hit", lambda mnv, root, env: calls.append(mnv))
    monkeypatch.setattr(m, "open_reader", lambda python, root, env: nullcontext())
    monkeypatch.setattr(m, "second_import", lambda mnv, root, env: calls.append(["again", *mnv]))
    assert m.clean_install(wheel, tmp_path) >= 0
    assert calls[0][1:3] == ["tool", "install"]
    assert calls[-5:] == [["open"], ["start"], ["probe", "block"], ["block", "mnv"], ["again", "block", "mnv"]]


def test_build_lock_of_this_system(tmp_path):
    m.check_lock(Path(sys.executable), env=m.clean_environment(tmp_path), cwd=tmp_path)


def test_workflow():
    workflow = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    assert workflow[True] == {"push": {"branches": ["main"]}, "pull_request": None}
    assert workflow["permissions"] == {"contents": "read"}
    jobs = workflow["jobs"]
    assert set(jobs) == {"wheel", "install"}
    install = jobs["install"]
    assert install["needs"] == "wheel"
    assert install["strategy"] == {
        "fail-fast": False, "matrix": {"os": ["ubuntu-latest", "macos-latest", "windows-latest"]},
    }
    assert "clean_install.py dist/*.whl" in install["steps"][-1]["run"]
    for job in jobs.values():
        assert job["timeout-minutes"] <= 15
        assert "permissions" not in job and "continue-on-error" not in job
        for step in job["steps"]:
            assert not {"if", "continue-on-error"} & set(step)
            if "uses" in step:
                assert re.fullmatch(r"[\w./-]+@[0-9a-f]{40}", step["uses"])
            if step.get("uses", "").startswith("actions/checkout@"):
                assert step["with"]["persist-credentials"] is False
