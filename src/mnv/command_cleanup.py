"""Bounded cleanup of a timed-out command and its descendants."""

import os
import subprocess
import sys
import time
from pathlib import Path

import psutil


def _windows_tree(pid: int, timeout: float) -> bool:
    root = os.environ.get("SystemRoot")
    if not root:
        return False
    try:
        result = subprocess.run(
            [Path(root) / "System32" / "taskkill.exe", "/F", "/T", "/PID", str(pid)],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=timeout, check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return False
    return result.returncode == 0


def _possible_posix_orphan(proc: psutil.Process, adopters: set[int], started: float) -> bool:
    for parent in proc.parents():
        if parent.create_time() < started:
            return parent.pid in adopters
    return True


def _unaccounted_work(started: float, deadline: float) -> bool:
    """Check for orphans whose original ancestry the OS can no longer report."""
    adopters = {1}
    if os.name == "posix" and sys.platform != "darwin":
        # Allow for ancestral subreapers (for example on Linux).
        provider = psutil.Process()
        adopters.update(p.pid for p in [provider, *provider.parents()])

    old_sessions: set[int] = set()
    inspected: set[int] = set()
    pending = set(psutil.pids())
    while pending and time.monotonic() < deadline:
        recent = []
        for pid in pending:
            if time.monotonic() >= deadline:
                return True
            try:
                proc = psutil.Process(pid)
                if os.name == "nt":
                    # Windows retains the creator PID until it disappears or is recycled.
                    if proc.create_time() >= started and proc.parent() is None:
                        return True
                else:
                    # A child of our new POSIX session cannot join a pre-existing one.
                    sid = os.getsid(pid)
                    if proc.create_time() < started:
                        old_sessions.add(sid)
                    elif proc.status() != psutil.STATUS_ZOMBIE:
                        recent.append((proc, sid))
            except (ProcessLookupError, psutil.NoSuchProcess):
                continue
        for proc, sid in recent:
            try:
                if sid not in old_sessions and _possible_posix_orphan(proc, adopters, started):
                    return True
            except psutil.NoSuchProcess:
                if proc.is_running():
                    return True
        # Catch forks during inspection, including children of processes that vanished.
        inspected.update(pending)
        pending = set(psutil.pids()) - inspected
    return bool(pending)


def _still_working(proc: psutil.Process) -> bool:
    try:
        return proc.is_running() and proc.status() != psutil.STATUS_ZOMBIE
    except psutil.NoSuchProcess:
        return False


def stop_command(process: subprocess.Popen, timeout: float) -> bool:
    """Return true only after observed workers exit and no orphan is ambiguous."""
    deadline = time.monotonic() + min(timeout, 2.0)
    confirmed = True
    try:
        root = psutil.Process(process.pid)
        started = root.create_time()
        descendants = root.children(recursive=True)
        if os.name == "nt":
            confirmed = _windows_tree(process.pid, min(timeout, 1.0))
        for child in reversed(descendants):
            try:
                child.kill()
            except psutil.NoSuchProcess:
                pass
            except (psutil.Error, OSError):
                confirmed = False
    except (psutil.Error, OSError):
        confirmed = False

    try:
        process.kill()
        process.wait(timeout=max(0, deadline - time.monotonic()))
        if confirmed:
            while time.monotonic() < deadline:
                try:
                    live_child = any(_still_working(child) for child in descendants)
                    if not live_child and not _unaccounted_work(started, deadline):
                        return True
                except (psutil.Error, OSError):
                    # A process can disappear or become inaccessible during a census.
                    pass
                time.sleep(0.02)
    except (psutil.Error, OSError, subprocess.TimeoutExpired):
        pass
    return False
