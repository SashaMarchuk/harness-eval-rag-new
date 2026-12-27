"""Keep diagnostic fields separate until they reach the CLI."""

import traceback
from collections.abc import Callable, Iterator
from types import TracebackType


class Diagnostic(str):
    """Keep a code-owned template and its fields across exception and batch boundaries."""

    def __new__(cls, template: str, *fields: object):
        text = template.format(*fields) if fields else template
        message = super().__new__(cls, text)
        message.template = template
        message.fields = fields
        return message

    def first_line(self) -> 'Diagnostic':
        """Keep the first line structured and discard any provider echo after it."""
        if len(self.splitlines()) <= 1:
            return self
        template = self.template.partition("\n")[0]
        fields = []
        for value in self.fields[:template.count("{}")]:
            lines = str(value).splitlines()
            fields.append(value.first_line() if isinstance(value, Diagnostic) else (lines or [""])[0])
            if len(lines) > 1:
                parts = template.split("{}", len(fields))
                template = "{}".join(parts[:-1]) + "{}"
                break
        return Diagnostic(template, *fields)

    def redact_fields(self, redact: Callable[[str], str]) -> 'Diagnostic':
        def field(value: object) -> str:
            if isinstance(value, Exception) and len(value.args) == 1 and isinstance(value.args[0], Diagnostic):
                value = value.args[0]
            if isinstance(value, Diagnostic):
                return value.redact_fields(redact)
            return redact(str(value))

        return Diagnostic(self.template, *(field(value) for value in self.fields))

    def parts(self) -> Iterator[tuple[str, bool]]:
        """Yield text and whether it came from a variable field."""
        if not self.fields:
            yield str(self), False
            return
        literals = self.template.split("{}")
        for literal, value in zip(literals, self.fields):
            yield literal, False
            if isinstance(value, Diagnostic):
                yield from value.parts()
            else:
                yield str(value), True
        yield literals[-1], False

    def render(self, redact: Callable[[str], str]) -> str:
        return str(self.redact_fields(redact))


def trace_frames(tb: TracebackType | None, redact: Callable[[str], str]) -> Iterator[str]:
    """Format locations without importing source excerpts or including locals."""
    for frame, number in traceback.walk_tb(tb):
        code = frame.f_code
        path = redact(code.co_filename)
        name = redact(code.co_name)
        yield f'  File "{path}", line {number}, in {name}'
