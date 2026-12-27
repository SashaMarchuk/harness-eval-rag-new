"""Guard complete CLI output before writing to stdout."""

import sys

from mnv.config import redact_diagnostic, redaction_marker, redaction_markers


def print_output(secrets: set[str], *lines: str) -> None:
    output = "\n".join(lines) + "\n"
    if redact_diagnostic(output, secrets) == output:
        sys.stdout.write(output)
        return

    masked = [redact_diagnostic(line, secrets) != line for line in lines]
    multiline = sorted((value for value in secrets if "\n" in value), key=lambda s: (-len(s), s))
    for marker in (*redaction_markers(secrets), ""):
        summary = "\n".join(marker if hide else line for line, hide in zip(lines, masked)) + "\n"
        for value in multiline:
            replacement = marker + ("\n" if value.endswith("\n") else "")
            summary = summary.replace(value, replacement)
        # Recheck after replacement: the marker plus adjacent text might form
        # another credential. Check the final newline before writing as well.
        if redact_diagnostic(summary, secrets) == summary:
            sys.stdout.write(summary)
            return

    sys.stdout.write(redact_diagnostic(redaction_marker(secrets) + "\n", secrets))
