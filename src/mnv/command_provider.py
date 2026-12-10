"""Run a configured local command for a structured chat reply."""

import json
import os
import re
import signal
import subprocess
from collections.abc import Mapping, Sequence
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import BoundedSemaphore, Lock
from typing import Any
from weakref import WeakValueDictionary

from mnv.config import (
    RoleConfig,
    credential_values,
    provider_fields,
    redact_diagnostic,
)
from mnv.provider_json import with_schema_instruction
from mnv.providers import ProviderError

_PLACEHOLDER = re.compile(r"\{(?:schema_file|schema|out_file)\}")
_slots_by_role: WeakValueDictionary[tuple, BoundedSemaphore] = WeakValueDictionary()
_slots_lock = Lock()


class CommandProvider:
    """Run the role's argv template with a private working area per reply."""

    def __init__(
        self, role: str, config: RoleConfig, *, credential_names: frozenset[str] = frozenset(),
    ):
        self.role = role
        self._credential_names = credential_names
        fields = provider_fields(role, "command")
        options = config.options
        for name, field in fields.items():
            if (name in options or field.required) and not field.accepts(options.get(name)):
                raise self.error(f"invalid {name}")
        self._argv = tuple(options["argv"])
        self._timeout = options.get("timeout_s", fields["timeout_s"].default)
        limit = options.get("max_concurrency", fields["max_concurrency"].default)
        key = (role, self._argv, limit)
        with _slots_lock:
            slots = _slots_by_role.get(key)
            if slots is None:
                slots = BoundedSemaphore(limit)
                _slots_by_role[key] = slots
            self._slots = slots
        self._tokens = {match for arg in self._argv for match in _PLACEHOLDER.findall(arg)}

    def error(self, detail: str) -> ProviderError:
        return ProviderError(f"{self.role} command: {detail}")

    def _exit_detail(self, completed: subprocess.CompletedProcess[bytes]) -> str:
        detail = f"exited with code {completed.returncode}"
        secrets = credential_values(self._credential_names, os.environ)
        stderr = completed.stderr.decode("utf-8", errors="replace")
        # Children can normalize line endings or emit only part of a multiline value.
        sensitive_lines = secrets | {line for value in secrets for line in value.splitlines() if line}
        tail = stderr.splitlines()[-20:]
        if tail:
            detail += "\n" + "\n".join(redact_diagnostic(line, sensitive_lines) for line in tail)
        return detail

    def _run(self, argv: list[str], prompt: bytes) -> subprocess.CompletedProcess[bytes]:
        with subprocess.Popen(
            argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            start_new_session=os.name == "posix",
        ) as process:
            try:
                stdout, stderr = process.communicate(prompt, timeout=self._timeout)
            except subprocess.TimeoutExpired:
                # Keep the slot until the launcher's work has been terminated.
                if os.name == "posix":
                    try:
                        os.killpg(process.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                else:
                    self._kill_windows_tree(process)
                raise
            except BaseException:
                process.kill()
                raise
            return subprocess.CompletedProcess(argv, process.returncode, stdout, stderr)

    def _kill_windows_tree(self, process: subprocess.Popen[bytes]) -> None:
        try:
            system_root = os.environ.get("SystemRoot")
            if system_root:
                taskkill = Path(system_root) / "System32" / "taskkill.exe"
                subprocess.run(
                    [taskkill, "/F", "/T", "/PID", str(process.pid)],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                    timeout=self._timeout, check=False,
                )
        except (OSError, subprocess.TimeoutExpired):
            # Preserve the command timeout if the tree cleanup utility is unavailable.
            pass
        finally:
            process.kill()

    def request(
        self, messages: Sequence[Mapping[str, str]], schema: Mapping[str, Any],
    ) -> bytes:
        serialized = json.dumps(dict(schema), ensure_ascii=False)
        if self._tokens.isdisjoint({"{schema_file}", "{schema}"}):
            messages = with_schema_instruction(messages, serialized)
        prompt = "\n\n".join(f"{message['role']}:\n{message['content']}" for message in messages)

        try:
            with TemporaryDirectory(prefix="mnv-command-") as directory:
                schema_file = Path(directory) / "schema.json"
                output_file = Path(directory) / "result.json"
                if "{schema_file}" in self._tokens:
                    schema_file.write_text(serialized, encoding="utf-8")
                substitutions = {
                    "{schema_file}": str(schema_file),
                    "{schema}": serialized,
                    "{out_file}": str(output_file),
                }
                argv = [
                    _PLACEHOLDER.sub(lambda match: substitutions[match[0]], arg)
                    for arg in self._argv
                ]
                if not self._slots.acquire(timeout=self._timeout):
                    raise self.error("timed out waiting for a command slot")
                try:
                    completed = self._run(argv, prompt.encode("utf-8"))
                finally:
                    self._slots.release()
                if completed.returncode:
                    raise self.error(self._exit_detail(completed))
                if "{out_file}" in self._tokens:
                    return output_file.read_bytes()
                return completed.stdout
        except subprocess.TimeoutExpired:
            detail = "timed out"
        except UnicodeEncodeError:
            detail = "input must be UTF-8"
        except (OSError, ValueError, OverflowError):
            detail = "could not execute command or read its output"
        raise self.error(detail)
