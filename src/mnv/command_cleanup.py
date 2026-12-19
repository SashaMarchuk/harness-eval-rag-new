"""Bounded cleanup of a timed-out command and its descendants."""

import os
import signal
import subprocess
import time
from pathlib import Path

import psutil

INVOCATION_ENV = "MNV_COMMAND_INVOCATION_ID"
_CLEANUP_TIMEOUT_S = 2.0
_WINDOWS_TREE_TIMEOUT_S = 1.0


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


def _kill_group(pgid: int) -> None:
    """Signal the private group while the launcher PID is still reserved."""
    try:
        os.killpg(pgid, signal.SIGKILL)
    except ProcessLookupError:
        pass


def _still_working(proc: psutil.Process) -> bool:
    try:
        return proc.is_running() and proc.status() != psutil.STATUS_ZOMBIE
    except psutil.NoSuchProcess:
        return False


def _invocation_workers(invocation: str, deadline: float) -> list[psutil.Process]:
    """Find surviving workers that retained this launch's environment marker."""
    snapshot = set(psutil.pids())
    pending = snapshot
    while True:
        workers = []
        retry = set()
        for pid in pending:
            if time.monotonic() >= deadline:
                raise TimeoutError
            try:
                proc = psutil.Process(pid)
                try:
                    environ = proc.environ()
                except SystemError:
                    # A native proc_environ failure leaves membership unknown.
                    retry.add(pid)
                    continue
                if environ.get(INVOCATION_ENV) != invocation:
                    continue
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                # Uninspectable processes provide no evidence of membership.
                continue
            try:
                if not _still_working(proc):
                    continue
            except psutil.AccessDenied:
                # Membership is established. Keep tracking until exit is confirmed.
                pass
            workers.append(proc)
        if workers:
            return workers
        # A worker can hand off to a new PID and exit during inspection.
        current = set(psutil.pids())
        retry.intersection_update(current)
        if retry:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError
            time.sleep(min(0.02, remaining))
        pending = (current - snapshot) | retry
        if not pending:
            return []
        snapshot = current


def stop_command(process: subprocess.Popen, invocation: str) -> bool:
    """Reap the launcher and stop its identifiable workers before slot reuse."""
    deadline = time.monotonic() + _CLEANUP_TIMEOUT_S
    confirmed = True
    descendants = []
    try:
        # Popen still owns the unreaped launcher PID or Windows process handle.
        descendants = psutil.Process(process.pid).children(recursive=True)
    except psutil.NoSuchProcess:
        pass
    except (psutil.Error, OSError):
        confirmed = False

    try:
        if os.name == "nt":
            confirmed = _windows_tree(process.pid, _WINDOWS_TREE_TIMEOUT_S) and confirmed
        else:
            # Includes inherited-group workers even if their parent has exited.
            _kill_group(process.pid)
    except OSError:
        confirmed = False

    for child in reversed(descendants):
        try:
            # psutil checks the PID and birth time before signalling.
            child.kill()
        except psutil.NoSuchProcess:
            pass
        except (psutil.Error, OSError):
            confirmed = False

    try:
        process.kill()
        process.wait(timeout=max(0, deadline - time.monotonic()))
        while confirmed:
            try:
                if not any(_still_working(child) for child in descendants):
                    descendants = _invocation_workers(invocation, deadline)
                    if not descendants:
                        return True
                    for child in descendants:
                        try:
                            child.kill()
                        except psutil.NoSuchProcess:
                            pass
            except (psutil.Error, OSError):
                # A recorded worker may exit during inspection.
                pass
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                break
            time.sleep(min(0.02, remaining))
    except (OSError, subprocess.TimeoutExpired):
        pass
    return False
