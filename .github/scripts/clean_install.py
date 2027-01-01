"""Install the wheel like a new user and time the way to the first hit (CI-002).

Requirement text: openspec/changes/one-store/specs/ci/spec.md.

    uv build --wheel --out-dir dist
    python .github/scripts/clean_install.py dist/*.whl

Everything happens in a new temporary folder with its own home, caches and tool folders. The
commands get a short list of environment variables, so no setting of the caller reaches them.

After the install every command runs without a network, enforced by the system:

- Linux: a new network namespace that has no connected interface (`unshare`, with `sudo`
  when the system does not allow it to a plain user).
- macOS: a sandbox profile that denies all network operations (`sandbox-exec`).
- Windows: an outbound firewall rule for the Python program that runs mnv. It needs an
  administrator and is deleted at the end.

A probe with the same Python program must reach the package index without the block and must
fail with it. A block that does not work therefore fails the run.
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unicodedata
import zipfile
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

LIMIT_SECONDS = 180
COMMAND_TIMEOUT = 300
PROBE_HOST = "pypi.org"
# What a program needs to start. Everything else of the caller is dropped.
KEPT_VARIABLES = (
    "PATH", "LANG", "SYSTEMROOT", "SYSTEMDRIVE", "WINDIR", "COMSPEC", "PATHEXT",
    "PROGRAMDATA", "PROGRAMFILES", "NUMBER_OF_PROCESSORS", "PROCESSOR_ARCHITECTURE",
)
MEETINGS = {
    "2026-11-10-design-review.txt": (
        "[00:00:06] Lena: The pricing page needs a shorter banner.\n"
        "[00:01:15] Marco: I will send a new draft.\n"
    ),
    "customers/2026-11-03-weekly-sync.txt": (
        "[00:00:05] Anna: Good morning, everyone.\n"
        "[00:02:10] Priya: Customers on annual plans were charged twice in October.\n"
    ),
    "customers/Київ/Нарада про рахунки.txt": (
        "[00:00:04] Олена: Вітаю всіх на зустрічі.\n"
        "[00:01:30] Тарас: Рахунок клієнта подвоївся через помилку.\n"
    ),
}
# phrase, meeting, time, speaker, cited text
QUESTIONS = (
    ("charged twice", "2026-11-03-weekly-sync", "00:02:10", "Priya",
     "Customers on annual plans were charged twice in October."),
    ("рахунок клієнта подвоївся", "Нарада про рахунки", "00:01:30", "Тарас",
     "Рахунок клієнта подвоївся через помилку."),
)
# An edit of one file after the first import: file, new text, and its question as above.
CHANGED = "customers/2026-11-03-weekly-sync.txt"
CHANGED_TEXT = MEETINGS[CHANGED] + "[00:03:20] Marco: The refund goes out on Thursday.\n"
# The Ukrainian meeting is written again too: without the translate extra its translation is retried.
SECOND_LINES = (
    "2026-11-10-design-review: unchanged", "2026-11-03-weekly-sync: 3 utterances",
    "Нарада про рахунки: 2 utterances",
)
CHANGED_QUESTION = (
    "refund Thursday", "2026-11-03-weekly-sync", "00:03:20", "Marco", "The refund goes out on Thursday.",
)
DEMO_LINES = ("Launch review | Maya | 01:15", "The launch date is June 18.")
_RESERVED = re.compile(r"(?:CON|PRN|AUX|NUL|CONIN\$|CONOUT\$|COM[1-9¹²³]|LPT[0-9¹²³])", re.IGNORECASE)
# Windows allows 260 characters by default, and the checkout folder needs its share.
MAX_PATH_LENGTH = 200
_FORBIDDEN = re.compile(r'[<>:"|?*\\\x00-\x1f]')


class InstallError(Exception):
    """A step of the clean install did not do what a new user needs."""


def windows_faults(names: list[str]) -> list[str]:
    """Name every path in a list that Windows cannot store beside the others."""
    faults = []
    seen: dict[str, str] = {}
    for name in names:
        if len(name) > MAX_PATH_LENGTH:
            faults.append(f"{name!r}: longer than {MAX_PATH_LENGTH} characters")
        parts = name.rstrip("/").split("/")
        for index, part in enumerate(parts):
            if _FORBIDDEN.search(part):
                faults.append(f"{name!r}: a character that Windows does not allow")
            elif part != part.rstrip(" ."):
                faults.append(f"{name!r}: ends with a dot or a space")
            elif _RESERVED.fullmatch(part.split(".")[0].rstrip(" ")):
                faults.append(f"{name!r}: a reserved device name")
            path = "/".join(parts[: index + 1])
            other = seen.setdefault(unicodedata.normalize("NFC", path).casefold(), path)
            if other != path:
                faults.append(f"{path!r}: differs from {other!r} only in letter case or Unicode form")
    return list(dict.fromkeys(faults))


def expect(condition: bool, message: str) -> None:
    if not condition:
        raise InstallError(message)


def run(command: list, *, env: dict[str, str], cwd: Path) -> str:
    """Run one command, show what it printed and return its output."""
    # An inline program is shown as one mark, so the log keeps one line for each command.
    shown = ["<program>" if "\n" in str(part) else str(part) for part in command]
    print(f"$ {' '.join(shown)}", flush=True)
    result = subprocess.run(
        command, env=env, cwd=cwd, stdin=subprocess.DEVNULL, capture_output=True,
        timeout=COMMAND_TIMEOUT, check=False,
    )
    output = result.stdout.decode("utf-8", "replace")
    print(output + result.stderr.decode("utf-8", "replace"), flush=True)
    expect(result.returncode == 0, f"exit code {result.returncode}: {command[0]}")
    return output


def clean_environment(root: Path) -> dict[str, str]:
    env = {name: os.environ[name] for name in KEPT_VARIABLES if name in os.environ}
    folders = {
        "HOME": "home", "USERPROFILE": "home", "APPDATA": "home/AppData/Roaming",
        "LOCALAPPDATA": "home/AppData/Local", "TMPDIR": "tmp", "TEMP": "tmp", "TMP": "tmp",
        "UV_CACHE_DIR": "uv/cache", "UV_TOOL_DIR": "uv/tools", "UV_TOOL_BIN_DIR": "uv/bin",
    }
    for name, folder in folders.items():
        path = root / folder
        path.mkdir(parents=True, exist_ok=True)
        env[name] = str(path)
    env["UV_NO_CONFIG"] = "1"
    return env


def default_store(home: Path) -> Path:
    """The store folder STO-003 names for a user without any setting."""
    if sys.platform == "darwin":
        folder = home / "Library" / "Application Support"
    elif sys.platform == "win32":
        folder = home / "AppData" / "Local"
    else:
        folder = home / ".local" / "share"
    return folder / "mnv" / "layers.duckdb"


def _namespace_prefix(env: dict[str, str]) -> list[str]:
    settings = [f"{name}={value}" for name, value in env.items()]
    plain = ["unshare", "--user", "--map-current-user", "--net", "--"]
    # sudo drops the environment, so the user and the variables are set again inside.
    root = [
        "sudo", "-n", "unshare", "--net", "--", "setpriv", f"--reuid={os.getuid()}",
        f"--regid={os.getgid()}", "--init-groups", "env", "-i", *settings,
    ]
    for prefix in (plain, root):
        try:
            if subprocess.run([*prefix, "true"], capture_output=True, check=False).returncode == 0:
                return prefix
        except FileNotFoundError:
            continue
    raise InstallError("cannot create a network namespace on this system")


@contextmanager
def network_block(program: Path, env: dict[str, str]) -> Iterator[list[str]]:
    """Yield the command prefix that runs a command of `program` without a network."""
    if sys.platform == "darwin":
        yield ["/usr/bin/sandbox-exec", "-p", "(version 1)(allow default)(deny network*)"]
    elif sys.platform == "win32":
        rule = f"mnv-clean-install-{os.getpid()}"
        firewall = ["netsh", "advfirewall", "firewall"]
        try:
            added = subprocess.run(
                [*firewall, "add", "rule", f"name={rule}", "dir=out", "action=block",
                 f"program={program}", "enable=yes", "profile=any"],
                capture_output=True, check=False,
            )
            expect(added.returncode == 0, "cannot add the firewall rule; run as an administrator")
            yield []
        finally:
            subprocess.run([*firewall, "delete", "rule", f"name={rule}"], capture_output=True, check=False)
    else:
        yield _namespace_prefix(env)


_ADDRESSES = (
    "import json, socket; "
    f"print(json.dumps([a[4][0] for a in socket.getaddrinfo('{PROBE_HOST}', 443, socket.AF_INET)]))"
)
# The address is resolved before, so a failure here is a refused connection, not a missing DNS.
_PROBE = """
import socket, sys
try:
    socket.create_connection((sys.argv[1], 443), timeout=10).close()
except OSError as exc:
    print("blocked:", type(exc).__name__, exc)
else:
    print("connected")
"""
_LOCK = """
import sys
from pathlib import Path
from mnv.build import BuildError, build_lock
folder = Path(sys.argv[1])
with build_lock(folder):
    try:
        with build_lock(folder):
            print("locked twice")
    except BuildError as exc:
        print(exc)
with build_lock(folder):
    print("free again")
"""

# Another program that keeps the store open, like a server in the middle of a request.
_READER = """
import sys, duckdb
conn = duckdb.connect(sys.argv[1], read_only=True)
for _ in range(2):
    print(conn.execute("SELECT count(*) FROM utterances").fetchone()[0], flush=True)
    sys.stdin.readline()
"""


def reachable_address(python: Path, *, env: dict[str, str], cwd: Path) -> str:
    """Find an address that the program reaches, before the block starts."""
    address = json.loads(run([python, "-I", "-c", _ADDRESSES], env=env, cwd=cwd))[0]
    reply = run([python, "-I", "-c", _PROBE, address], env=env, cwd=cwd)
    expect(reply.strip() == "connected", "the probe needs a network to compare with")
    return address


def check_block(python: Path, prefix: list[str], address: str, *, env: dict[str, str], cwd: Path) -> None:
    """Prove the block: the connection that worked before must fail now."""
    reply = run([*prefix, python, "-I", "-c", _PROBE, address], env=env, cwd=cwd)
    expect(reply.startswith("blocked:"), "the network is not blocked")


def check_lock(python: Path, *, env: dict[str, str], cwd: Path) -> None:
    """The build lock uses another system call on Windows, so check the real one."""
    lines = run([python, "-I", "-c", _LOCK, str(cwd / "lock")], env=env, cwd=cwd).splitlines()
    expect(lines == ["a build is running", "free again"], f"the build lock does not hold: {lines}")


def check_find(mnv: list, question: tuple[str, ...], *, env: dict[str, str], cwd: Path) -> None:
    phrase, *expected = question
    output = run([*mnv, "find", phrase], env=env, cwd=cwd)
    rows = [line.split("\t") for line in output.splitlines() if "\t" in line]
    expect(bool(rows), f"no hit for {phrase!r}")
    found = [rows[0][2].split("#")[0], *rows[0][6:9]]
    expect(found == expected, f"wrong first hit for {phrase!r}: {found}")


def first_hit(mnv: list, root: Path, env: dict[str, str]) -> None:
    """Demo, folder import and search, each from another folder, with their outputs checked."""
    demo_folder, notes, elsewhere = (root / name for name in ("demo", "my notes", "elsewhere"))
    for folder in (demo_folder, notes, elsewhere):
        folder.mkdir()
    for name, text in MEETINGS.items():
        path = notes / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    demo = run([*mnv, "demo"], env=env, cwd=demo_folder)
    for line in DEMO_LINES:
        expect(line in demo, f"the demo does not show {line!r}")

    store = default_store(Path(env["HOME"]))
    expect(not store.exists(), f"the store exists before the import: {store}")
    lines = run([*mnv, "ingest", notes, "--embedder", "hash"], env=env, cwd=root).splitlines()
    for name in MEETINGS:
        start = f"{Path(name).stem}: 2 utterances"
        expect(any(line.startswith(start) for line in lines), f"the import does not show {start!r}")
    expect(f"saved: {store.as_posix()}" in lines, f"the import does not name {store}")
    expect(store.is_file(), f"the import wrote no store at {store}")

    for question in QUESTIONS:
        check_find(mnv, question, env=env, cwd=elsewhere)


@contextmanager
def open_reader(python: Path, root: Path, env: dict[str, str]) -> Iterator[None]:
    """Keep the store open in another process, which must read the same rows before and after."""
    store = default_store(Path(env["HOME"]))
    with subprocess.Popen(
        [python, "-I", "-c", _READER, store], env=env, cwd=root, text=True,
        stdin=subprocess.PIPE, stdout=subprocess.PIPE,
    ) as reader:
        try:
            before = reader.stdout.readline()
            expect(before.strip().isdigit(), "the other program cannot read the store")
            yield
            print(file=reader.stdin, flush=True)
            expect(reader.stdout.readline() == before, "the open reader lost its store")
        finally:
            reader.kill()


def second_import(mnv: list, root: Path, env: dict[str, str]) -> None:
    """Change one file and import the folder again, so an existing store is written."""
    notes = root / "my notes"
    (notes / CHANGED).write_text(CHANGED_TEXT, encoding="utf-8")
    lines = run([*mnv, "ingest", notes, "--embedder", "hash"], env=env, cwd=root).splitlines()
    for start in SECOND_LINES:
        expect(any(line.startswith(start) for line in lines), f"the second import does not show {start!r}")
    for question in (CHANGED_QUESTION, *QUESTIONS):
        check_find(mnv, question, env=env, cwd=root / "elsewhere")


def check_time(seconds: float) -> None:
    print(f"Install to first hit: {seconds:.1f} seconds (limit {LIMIT_SECONDS}) on {sys.platform}")
    expect(seconds <= LIMIT_SECONDS, f"{seconds:.1f} seconds from the install to the first hit")


def clean_install(wheel: Path, root: Path) -> float:
    with zipfile.ZipFile(wheel) as archive:
        faults = windows_faults(archive.namelist())
    expect(not faults, "the wheel has names that Windows does not accept: " + "; ".join(faults))
    uv = shutil.which("uv")
    expect(uv is not None, "uv is not installed")
    env = clean_environment(root)

    start = time.monotonic()
    run([uv, "tool", "install", "--python", sys.executable, wheel], env=env, cwd=root)
    mnv = shutil.which("mnv", path=env["UV_TOOL_BIN_DIR"])
    expect(mnv is not None, "the install made no mnv command")
    tool = Path(env["UV_TOOL_DIR"]) / "mini-mnv"
    python = tool / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
    facts = "import json, os, sys, mnv; print(json.dumps([mnv.__file__, os.path.realpath(sys._base_executable)]))"
    module, program = json.loads(run([python, "-I", "-c", facts], env=env, cwd=root))
    expect(Path(module).is_relative_to(tool), f"mnv comes from {module}, not from the wheel")

    # The Windows rule holds for the program in every process, so the comparison comes first.
    address = reachable_address(python, env=env, cwd=root)
    with network_block(Path(program), env) as prefix:
        check_block(python, prefix, address, env=env, cwd=root)
        first_hit([*prefix, mnv], root, env)
        seconds = time.monotonic() - start
        probe = """
import sys, shutil, duckdb, traceback, os
from pathlib import Path
from mnv import file_swap
store = Path(sys.argv[1]); copy = store.with_name("copy.duckdb"); new = store.with_name("new.duckdb")
for holder in ("duckdb", "open"):
    shutil.copyfile(store, copy); shutil.copyfile(store, new)
    held = duckdb.connect(str(copy), read_only=True) if holder == "duckdb" else open(copy, "rb")
    for act in (lambda: os.replace(new, copy), lambda: file_swap._posix_rename(new, copy)):
        try:
            act(); print(holder, "replaced", copy.exists(), new.exists()); shutil.copyfile(store, new)
        except BaseException as exc:
            print(holder, repr(exc))
    if holder == "duckdb": print(held.execute("select count(*) from utterances").fetchone())
    held.close()
"""
        print("REPRO", subprocess.run([python, "-I", "-c", probe, default_store(Path(env["HOME"]))], env=env, cwd=root, capture_output=True, text=True))
        for command in (["remove", "2026-11-10-design-review", "--yes"], ["ingest", root / "my notes", "--embedder", "hash"]):
            with open_reader(python, root, env):
                print("REPRO", subprocess.run([*prefix, mnv, *command], env=env, cwd=root, capture_output=True))
        expect(False, "end of the reproduction")
    check_lock(python, env=env, cwd=root)
    return seconds


def main() -> int:
    parser = argparse.ArgumentParser(description="Install the wheel like a new user and find a phrase.")
    parser.add_argument("wheel", type=Path)
    wheel = parser.parse_args().wheel.resolve()
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    try:
        with tempfile.TemporaryDirectory(prefix="mnv-clean-install-", ignore_cleanup_errors=True) as folder:
            check_time(clean_install(wheel, Path(folder).resolve()))
    except (InstallError, subprocess.TimeoutExpired) as exc:
        print(f"clean install failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
