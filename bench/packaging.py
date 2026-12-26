"""Run cold installs on fresh local source copies. Bootstrap tools are prerequisites."""

import argparse
import json
import os
import platform
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from datetime import date
from importlib.metadata import version
from pathlib import Path
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
PROJECT_FILES = ("pyproject.toml", "uv.lock", "LICENSE")
TOOLS = ("uv==0.13.8", "pip==25.3", "pipx==1.8.0", "pex==2.75.0")
VERSIONS = {"current": "0.13.8", "uv_tool": "0.13.8", "pipx": "1.8.0", "pex": "2.75.0"}


def run_to_hit(run, install, executable):
    start = perf_counter()
    for command in install:
        run(command)
    run([*executable, "index", "input"])
    output = run([*executable, "search", "quartz", "--limit", "1"])
    elapsed = perf_counter() - start
    if not output.startswith("1. probe, ") or "quartz" not in output:
        raise ValueError("expected ranked hit for probe")
    return output.splitlines()[0], elapsed


def size(path):
    return sum(p.stat().st_size for p in path.rglob("*") if p.is_file() and not p.is_symlink())


def source_revision(project):
    if not (project / ".git").exists():
        return "unavailable"
    git = ["git", "--no-optional-locks", "-C", str(project)]
    try:
        head = subprocess.check_output([*git, "rev-parse", "HEAD"], text=True).strip()
        changes = subprocess.check_output([
            *git, "status", "--porcelain", "--untracked-files=all", "--",
            *PROJECT_FILES, "src", ":(exclude,glob)src/**/__pycache__/**",
        ])
    except (OSError, subprocess.CalledProcessError):
        return "unavailable"
    return f"{head} (modified)" if changes else head


def measure(candidate, root, benchmark):
    if sys.version_info[:2] != (3, 12):
        raise ValueError("expected Python 3.12")
    for spec in TOOLS:
        name, required = spec.split("==")
        if version(name) != required:
            raise ValueError(f"expected {spec}")
    source = root / "project"
    source.mkdir()
    revision = source_revision(ROOT)
    for name in PROJECT_FILES:
        shutil.copyfile(ROOT / name, source / name)
    shutil.copytree(ROOT / "src", source / "src", ignore=shutil.ignore_patterns("__pycache__"))
    (source / "input").mkdir()
    (source / "input/probe.txt").write_text("Ada: quartz\n")
    wheels = root / "wheels"
    wheels.mkdir()
    home = root / "home"
    home.mkdir()
    env = {
        "HOME": str(home), "TMPDIR": str(root), "PATH": os.environ["PATH"],
        "UV_CACHE_DIR": str(root / "uv-cache"), "UV_TOOL_DIR": str(root / "tools"),
        "UV_TOOL_BIN_DIR": str(root / "bin"), "PIPX_HOME": str(root / "pipx"),
        "PIPX_BIN_DIR": str(root / "bin"), "PEX_ROOT": str(root / "pex"),
        "UV_PYTHON_DOWNLOADS": "never", "UV_PYTHON": sys._base_executable,
        "PIP_DISABLE_PIP_VERSION_CHECK": "1", "PIP_FIND_LINKS": str(wheels),
        "MNV_EMBEDDER": "hash", "HF_HUB_OFFLINE": "1", "PYTHONNOUSERSITE": "1",
    }
    commands = []

    def run(command):
        commands.append(shlex.join(command))
        if command[0] == "pipx":
            env["PIP_NO_INDEX"] = "1"
        if command[:2] == ["uv", "sync"]:
            localize_lock(source / "uv.lock", wheels)
        try:
            return subprocess.check_output(command, cwd=source, env=env, text=True)
        except subprocess.CalledProcessError as exc:
            raise RuntimeError(f"failed stage {commands[-1]}: {exc.returncode}") from exc

    export = ["uv", "export", "--frozen", "--no-emit-project", "--no-hashes",
              "--no-header", "--no-annotate", "--output-file", "requirements.txt"]
    if candidate != "current":
        export.append("--no-dev")
    download = ["python", "-m", "pip", "download", "--no-cache-dir", "--only-binary=:all:",
                "--no-deps", "--dest", "../wheels", "-r", "requirements.txt", "hatchling==1.28.0",
                "pathspec", "trove-classifiers", "pluggy"]
    if candidate == "pipx":
        download.append("pip==25.3")
    if candidate == "current":
        download.append("editables==0.5")
    install = [export, download]
    offline = ["--offline", "--no-index", "--find-links", "../wheels"]
    install.append(["uv", "sync", "--frozen", *offline])
    executable = [".venv/bin/mnv"]
    runtime = source / ".venv"
    if candidate == "uv_tool":
        install[-1] = ["uv", "tool", "install", *offline, "."]
        executable = ["../bin/mnv"]
        runtime = root / "tools/mini-mnv"
    elif candidate == "pipx":
        install[-1] = ["pipx", "install", "--python", "python", "."]
        executable = ["../bin/mnv"]
        runtime = root / "pipx/venvs/mini-mnv"
    elif candidate == "pex":
        install[-1] = ["uv", "build", "--wheel", *offline]
        install.append(["pex", "mini-mnv", "--no-index", "--find-links", "../wheels",
                        "--find-links", "dist", "--no-build", "--venv", "-c", "mnv",
                        "-o", "mnv.pex"])
        executable = ["./mnv.pex"]
        runtime = root / "pex"
    hit, seconds = run_to_hit(run, install, executable)
    artifacts = {p.name: p.stat().st_size for p in sorted(wheels.iterdir())}
    installed = size(runtime)
    if candidate == "pex":
        installed += (source / "mnv.pex").stat().st_size
    record = {
        "candidate": candidate, "platform": platform.system(), "architecture": platform.machine(),
        "python": platform.python_version(), "installer_version": VERSIONS[candidate],
        "revision": revision, "date": date.today().isoformat(), "commands": commands,
        "transfer_bytes": sum(artifacts.values()), "installed_bytes": installed,
        "elapsed_seconds": seconds, "hit": hit, "artifacts": artifacts,
        "runtime": str(runtime.relative_to(root)), "prerequisites": list(TOOLS),
    }
    if candidate == "current":
        record["local_scope"] = "Wheel URLs in the disposable lock point to the downloaded files."
    if benchmark:
        run_benchmark(candidate, runtime, env)
    return record


def localize_lock(lock, wheels):
    """Preserve locked versions and hashes while pointing at fetched wheel payloads."""
    def replace(match):
        wheel = wheels / Path(match.group()).name
        return wheel.as_uri() if wheel.is_file() else match.group()

    lock.write_text(re.sub(r'https://files\.pythonhosted\.org/[^"]+\.whl', replace, lock.read_text()))


def run_benchmark(candidate, runtime, env):
    python = runtime / "bin/python"
    if candidate == "pex":
        env["PEX_INTERPRETER"] = "1"
        env["PEX_EXTRA_SYS_PATH"] = str(ROOT / "bench")
        python = runtime.parent / "project/mnv.pex"
    identity = subprocess.check_output(
        [python, "-c", "import mnv, sys; print(sys.prefix); print(mnv.__file__)"],
        cwd=ROOT, env=env, text=True
    )
    prefix, module = identity.splitlines()
    verify_runtime(runtime, prefix)
    verify_runtime(runtime.parent / "src" if candidate == "current" else runtime, module)
    args = [python, "bench/run.py", "--area", "packaging", "--candidate", candidate,
            "--set", "tests/eval/bench", "--json"]
    result = subprocess.check_output(args, cwd=ROOT, env=env, text=True)
    path = ROOT / "bench/results/packaging" / f"{candidate}.json"
    if candidate == "current" and path.exists():
        if json.loads(path.read_text())["rows"] != json.loads(result)["rows"]:
            raise ValueError("baseline disagrees with installed runtime")
    else:
        path.write_text(result)


def verify_runtime(runtime, identity):
    if not Path(identity.strip()).resolve().is_relative_to(runtime.resolve()):
        raise ValueError("unexpected runtime")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("candidate", choices=VERSIONS)
    parser.add_argument("--benchmark", action="store_true")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        record = measure(args.candidate, Path(tmp), args.benchmark)
    print(json.dumps(record, indent=2))


if __name__ == "__main__":
    main()
