"""Run a configured local command for a structured chat reply."""

import json
import os
import re
import subprocess
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import BoundedSemaphore, Lock
from typing import Any
from uuid import uuid4
from weakref import WeakValueDictionary

from mnv.command_cleanup import INVOCATION_ENV, stop_command
from mnv.config import (
    RoleConfig,
    credential_values,
    provider_fields,
    redact_diagnostic,
)
from mnv.diagnostics import Diagnostic
from mnv.path_checks import contained
from mnv.provider_json import with_schema_instruction
from mnv.providers import ProviderError
from mnv.read_budget import current_budget

_PLACEHOLDER = re.compile(r"\{(?:schema_file|schema|out_file)\}")
_slots_by_role: WeakValueDictionary[tuple, BoundedSemaphore] = WeakValueDictionary()
# Keep a strong reference when a timed-out slot cannot safely be returned.
_quarantined: set[BoundedSemaphore] = set()
_slots_lock = Lock()


class CommandProvider:
    """Run the role's argv template with a private working area per reply."""

    def __init__(
        self, role: str, config: RoleConfig, *, credential_names: frozenset[str] = frozenset(),
        before_attempt: Callable[[str], None] | None = None,
    ):
        self.role = role
        self._before_attempt = before_attempt
        self._credential_names = credential_names
        fields = provider_fields(role, "command")
        options = config.options
        for name, field in fields.items():
            if (name in options or field.required) and not field.accepts(options.get(name)):
                raise self.error(Diagnostic("invalid {}", Diagnostic(name)))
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

    def error(self, detail: str, *, exit_code: int | None = None) -> ProviderError:
        return ProviderError(Diagnostic("{} command: {}", Diagnostic(self.role), detail), exit_code=exit_code)

    def _exit_detail(self, completed: subprocess.CompletedProcess[bytes]) -> str:
        detail = Diagnostic("exited with code {}", completed.returncode)
        secrets = credential_values(self._credential_names, os.environ)
        stderr = completed.stderr.decode("utf-8", errors="replace")
        # Children can normalize line endings or emit only part of a multiline value.
        sensitive_lines = secrets | {line for value in secrets for line in value.splitlines() if line}
        tail = stderr.splitlines()[-20:]
        if tail:
            message = "\n".join(redact_diagnostic(line, sensitive_lines) for line in tail)
            detail = Diagnostic("{}\n{}", detail, message)
        return detail

    def _run(self, argv: list[str], prompt: bytes) -> subprocess.CompletedProcess[bytes]:
        budget = current_budget.get()
        wait = min(self._timeout, budget.remaining()) if budget else self._timeout
        if not self._slots.acquire(timeout=wait):
            if budget:
                budget.remaining()
            raise self.error(Diagnostic("timed out waiting for a command slot"))
        reusable = True
        try:
            invocation = uuid4().hex
            if budget:
                budget.remaining()
            if self._before_attempt is not None:
                self._before_attempt(prompt.decode("utf-8"))
            if budget:
                budget.remaining()
            process = subprocess.Popen(
                argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                env={**os.environ, INVOCATION_ENV: invocation},
                start_new_session=os.name == "posix",
            )
            timeout = self._timeout
            try:
                if budget:
                    timeout = min(timeout, budget.remaining())
                stdout, stderr = process.communicate(prompt, timeout=timeout)
            except BaseException as exc:
                reusable = False
                reusable = stop_command(process, invocation)
                if isinstance(exc, subprocess.TimeoutExpired) and timeout < self._timeout:
                    raise TimeoutError from exc
                raise
            finally:
                # Windows communicate reader threads own the output pipes and close
                # them at EOF. Closing them here could block on a surviving writer.
                if os.name == "posix":
                    for stream in (process.stdin, process.stdout, process.stderr):
                        stream.close()
            if budget:
                budget.remaining()
            return subprocess.CompletedProcess(argv, process.returncode, stdout, stderr)
        finally:
            if reusable:
                self._slots.release()
            else:
                with _slots_lock:
                    _quarantined.add(self._slots)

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
                completed = self._run(argv, prompt.encode("utf-8"))
                if completed.returncode:
                    raise self.error(self._exit_detail(completed), exit_code=completed.returncode)
                if "{out_file}" in self._tokens:
                    return contained(Path(directory), output_file).read_bytes()
                return completed.stdout
        except subprocess.TimeoutExpired:
            detail = Diagnostic("timed out")
        except UnicodeEncodeError:
            detail = Diagnostic("input must be UTF-8")
        except (OSError, ValueError, OverflowError) as exc:
            if isinstance(exc, TimeoutError) and current_budget.get() is not None:
                raise
            detail = Diagnostic("could not execute command or read its output")
        raise self.error(detail)
