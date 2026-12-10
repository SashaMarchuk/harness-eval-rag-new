"""Run a configured local command for a structured chat reply."""

import json
import os
import re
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
    redaction_marker,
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
        # Mask raw multiline values before splitting stderr into diagnostic lines.
        marker = redaction_marker(secrets)
        for secret in sorted(secrets, key=len, reverse=True):
            if secret.splitlines() != [secret]:
                masked = "".join(
                    marker + part[len(part.splitlines()[0]):]
                    for part in secret.splitlines(keepends=True)
                )
                stderr = stderr.replace(secret, masked)
        lines = [redact_diagnostic(line, secrets) for line in stderr.splitlines()]
        if lines:
            detail += "\n" + "\n".join(lines[-20:])
        return detail

    def request(
        self, messages: Sequence[Mapping[str, str]], schema: Mapping[str, Any],
    ) -> str:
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
                    completed = subprocess.run(
                        argv, input=prompt.encode("utf-8"), capture_output=True,
                        timeout=self._timeout, shell=False, check=False,
                    )
                finally:
                    self._slots.release()
                if completed.returncode:
                    raise self.error(self._exit_detail(completed))
                if "{out_file}" in self._tokens:
                    return output_file.read_text(encoding="utf-8")
                return completed.stdout.decode("utf-8")
        except subprocess.TimeoutExpired:
            detail = "timed out"
        except UnicodeError:
            detail = "input or output must be UTF-8"
        except (OSError, ValueError, OverflowError):
            detail = "could not execute command or read its output"
        raise self.error(detail)
