"""The mnv command line (IDX-001, SRCH-001, SRCH-002, STO-001, SRC-003, SRC-004, SRC-005, SRC-009).

Requirement text: openspec/specs/index/spec.md (index)
and openspec/specs/search/spec.md (search, including SRCH-002, `mnv search --limit N`).

mnv serve (ticket 29) runs the web app from mnv.api; its pages and API are specified in
openspec/specs/.

mnv sync (SRC-003) and mnv add (SRC-004) are specified in
openspec/changes/add-providers-and-readers/specs/sources/spec.md. The reader choice (SRC-005)
and the parse summary (SRC-009) used by mnv sync and mnv add are specified in the same file.

mnv build (COL-001, COL-006), mnv route (COL-001, COL-003) and mnv review (COL-003) are
specified in openspec/changes/add-collections-and-hybrid-search/specs/collections/spec.md.
mnv find (SEM-002, SEM-003, SEM-004) and mnv show (SEM-005) are specified in
openspec/changes/add-collections-and-hybrid-search/specs/semantic-search/spec.md.
"""

import argparse
import io
import ipaddress
import json
import os
import re
import shlex
import sqlite3
import sys
from contextlib import closing, contextmanager
from contextvars import ContextVar
from copy import deepcopy
from datetime import date
from itertools import pairwise
from logging import LogRecord
from pathlib import Path

import duckdb
import uvicorn
from uvicorn.logging import AccessFormatter, DefaultFormatter

from mnv import mcp_config, rerank
from mnv.admin_cli import register_admin_commands, run_admin
from mnv.answer import answer_result
from mnv.api import MAX_K, create_app
from mnv.build import BuildError
from mnv.catalog import CatalogError
from mnv.config import (
    Config,
    ConfigError,
    diagnostic_values,
    load_config,
    redact_diagnostic,
    redaction_marker,
    redaction_markers,
)
from mnv.diagnostics import Diagnostic, mask_boundaries, trace_frames
from mnv.eval import EvalError
from mnv.find import (
    DEFAULT_FIND_LIMIT,
    DEFAULT_TYPE,
    FIND_TYPES,
    MAX_FIND_LIMIT,
    Filters,
    FindHit,
    held_types,
    resolve_stores,
    search_configured,
    store_directory,
)
from mnv.help_cli import add_commands, register_help, show_all
from mnv.ingest import READERS, ReaderRefusal
from mnv.manifest import MANIFEST_FILE, ManifestError, manifest_snapshot, open_manifest
from mnv.path_checks import PathError, child
from mnv.providers import ProviderError
from mnv.review import ReviewError, check_collection, record_decision, review_lines
from mnv.search import (
    MAX_RESULTS,
    NO_MATCH_MESSAGE,
    Hit,
    SearchError,
    display_speaker,
    format_hit,
    format_time,
    make_snippet,
    strip_control_chars,
)
from mnv.show import show_meeting
from mnv.sources import CacheInputError, SourceError, format_line, sync
from mnv.store import StoreError, StoreMismatch
from mnv.upload import UPLOAD_SOURCE, add_file

# Same rule as the API's k: ASCII digits only (\d also matches non-ASCII digits),
# and at most 9 of them, so int() never gets a huge string.
_LIMIT_RE = re.compile(r"[0-9]{1,9}")


def _parse_limit(raw: str) -> int:
    """--limit N (SRCH-002): a whole number from 1 to MAX_K, else a usage error."""
    if _LIMIT_RE.fullmatch(raw) is None or not 1 <= int(raw) <= MAX_K:
        raise argparse.ArgumentTypeError(f"must be a whole number from 1 to {MAX_K}")
    return int(raw)


def _parse_find_limit(raw: str) -> int:
    """--limit N on mnv find (SEM-004): a whole number from 1 to MAX_FIND_LIMIT."""
    if _LIMIT_RE.fullmatch(raw) is None or not 1 <= int(raw) <= MAX_FIND_LIMIT:
        raise argparse.ArgumentTypeError(f"must be a whole number from 1 to {MAX_FIND_LIMIT}")
    return int(raw)


def _parse_date(raw: str) -> str:
    """--from / --to DATE (SEM-004): ISO `YYYY-MM-DD` only, returned unchanged.

    The regex is needed because Python 3.11+ `date.fromisoformat` also accepts `20261110`.
    """
    if re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", raw) is None:
        raise argparse.ArgumentTypeError("must be a date YYYY-MM-DD")
    try:
        date.fromisoformat(raw)
    except ValueError:
        raise argparse.ArgumentTypeError("must be a date YYYY-MM-DD") from None
    return raw


def _parse_format(raw: str) -> str:
    """--format READER (SRC-004, SRC-005): one of mnv.ingest.READERS, else a usage error."""
    if raw not in READERS:
        raise argparse.ArgumentTypeError(f"must be one of {', '.join(READERS)}")
    return raw


class _UsageError(Exception):
    pass


class _ArgumentParser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        raise _UsageError(message)


def _usage_config(arguments: list[str], parsed: Path | None) -> Path | None:
    # A parser can fail on a root option before it reaches a later --config.
    tokens = iter(enumerate(arguments))
    selected = parsed
    for index, token in tokens:
        if token in ("-", "--") or not token.startswith("-"):
            break
        option, equals, value = token.partition("=")
        if not (option.startswith("--") and len(option) > 2 and "--config".startswith(option)):
            continue
        if not equals and index + 1 < len(arguments):
            following = arguments[index + 1]
            # argparse accepts a bare dash or negative number as an option value.
            if not following.startswith("-") or re.fullmatch(r"-(?:\d+|\d*\.\d+)?", following):
                _, value = next(tokens)
        if value:
            selected = Path(value)
    return selected


def _diagnostic(message: str, secrets: set[str]) -> str:
    safe = redact_diagnostic(message, secrets)
    clean = _field(" ".join(safe.splitlines())).replace("Traceback", "traceback")
    return redact_diagnostic(clean, secrets)


def _field(value: str) -> str:
    return strip_control_chars(value).replace("\u2028", " ").replace("\u2029", " ")


_debug = ContextVar("debug", default=False)


def _trace(error: BaseException | None, secrets: set[str]) -> None:
    lines = []
    if error is None:
        try:
            raise RuntimeError("handling point")
        except RuntimeError as caught:
            error = caught
            lines.append("CLI handling point (original exception unavailable)")

    # Keep original frames and chains. Exception text, source and locals can
    # include raw arguments or credentials that configuration never resolved.
    seen = set()
    while error is not None and id(error) not in seen:
        seen.add(id(error))
        lines.append("Traceback (most recent call last):")
        lines.extend(trace_frames(error.__traceback__, lambda value: _diagnostic(value, secrets), secrets))
        kind = type(error)
        name = kind.__name__
        if kind.__module__ != "builtins" and not kind.__module__.startswith("mnv."):
            name = _diagnostic(name, secrets)
        lines.append(name)
        error = error.__cause__ or (None if error.__suppress_context__ else error.__context__)
    print("\n".join(lines), file=sys.stderr)


def _usage_message(message: str) -> Diagnostic:
    # argparse supplies the option labels and choices. Its rejected values
    # are already quoted, so keep them opaque even when they contain punctuation.
    if message.startswith("unrecognized arguments: "):
        return Diagnostic("unrecognized arguments: {}", message.removeprefix("unrecognized arguments: "))
    if message.startswith("ambiguous option: "):
        option, _, matches = message.removeprefix("ambiguous option: ").rpartition(" could match ")
        if matches:
            return Diagnostic("ambiguous option: {} could match " + matches, option)
    if message.startswith("argument "):
        prefix, _, reason = message.partition(": ")
        for label in ("invalid int value: ", "invalid fromisoformat value: ", "ignored explicit argument "):
            if reason.startswith(label):
                return Diagnostic(prefix + ": " + label + "{}", reason.removeprefix(label))
        if reason.startswith("invalid choice: "):
            value, separator, choices = reason.removeprefix("invalid choice: ").rpartition(" (choose from ")
            if separator:
                return Diagnostic(prefix + ": invalid choice: {} (choose from " + choices, value)
    return Diagnostic(message)


def _redact_diagnostic_fields(message: Diagnostic, secrets: set[str], repair: str) -> str:
    safe = message.redact_fields(lambda value: _diagnostic(value, secrets))
    parts = list(safe.parts())
    prefix = "mnv: error: "
    return mask_boundaries(parts, secrets, prefix=prefix, repair=repair)


def _command_error(
    failure: str | BaseException, secrets: set[str], repair: str = "", *, message: str | None = None
) -> int:
    if _debug.get():
        _trace(failure if isinstance(failure, BaseException) else None, secrets)
    if message is None:
        if isinstance(failure, Exception) and len(failure.args) == 1 and isinstance(failure.args[0], Diagnostic):
            message = failure.args[0]
        elif isinstance(failure, (ProviderError, duckdb.Error, sqlite3.Error, OSError)):
            message = Diagnostic("{}", str(failure))
        else:
            message = str(failure) if isinstance(failure, BaseException) else failure
    if isinstance(message, Diagnostic):
        message = _redact_diagnostic_fields(message, secrets, repair)
    detail = " ".join(message.splitlines()).strip()
    if repair:
        detail = f"{detail.rstrip('.')}. {repair}"
    print(f"mnv: error: {detail}", file=sys.stderr)
    return 1


def _config_hint(path: Path | None) -> str:
    if path is not None:
        return "the file selected by --config" if path != Path("mnv.yaml") else "mnv.yaml"
    selected = os.environ.get("MNV_CONFIG")
    if selected is not None and Path(selected) != Path("mnv.yaml"):
        return "the file selected by MNV_CONFIG"
    return "mnv.yaml"


def _repair(command: str, error: Exception, path: Path | None) -> str:
    message = str(error)
    if message.startswith("Could not load minishlab/"):
        return "Check the model cache and retry."
    if message.startswith("Unknown embedder:"):
        return "Set MNV_EMBEDDER to a supported embedder."
    if isinstance(error, (rerank.RerankError, StoreMismatch)):
        return ""
    if isinstance(error, StoreError) and message.endswith((
        "run mnv ingest first", "run mnv ingest first.", "run mnv build first",
        "run mnv ingest or mnv build first", "with mnv build or mnv ingest",
        "and rebuild it with mnv ingest",
    )):
        return ""
    if message.startswith("unknown collection "):
        return f"Choose a collection listed in {_config_hint(path)}."
    if isinstance(error, ConfigError) and not message.startswith(("unknown source ", "no sources ")):
        return f"Check {_config_hint(path)} and retry."
    if command in ("add", "index", "ingest"):
        return _LIMIT_REMEDY if isinstance(error, ReaderRefusal) else "Check the input path and file permissions."
    if command in ("search", "semantic"):
        return "Check the store path and run mnv ingest."
    if command in ("find", "show", "ask"):
        return "Check the store path and run mnv build."
    if command == "eval":
        return "Check the evaluation files and options."
    if command == "sync":
        return "Check the source settings and access."
    if command in ("server", "serve"):
        return "Check the host and port."
    if command in ("users", "keys", "teams", "grants"):
        return "Check the catalog and identifiers."
    if command == "rebuild" and message != "a build is running":
        return ""
    return _meeting_repair(message)


def _meeting_repair(message: str) -> str:
    if message == "a build is running":
        return "Wait for it to finish and retry."
    if "run mnv rebuild " in message:
        return ""
    return "Check the meeting and configuration."


def _print_output(secrets: set[str], *lines: str) -> None:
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


def _parser() -> _ArgumentParser:
    parser = _ArgumentParser(prog="mnv", description="Local search over meeting transcripts")
    parser.add_argument("--debug", action="store_true", help="show error tracebacks")
    parser.add_argument("--config", type=Path, metavar="FILE", help="configuration file")
    subparsers = add_commands(parser)
    register_admin_commands(subparsers)
    config_parser = subparsers.add_parser("config", help="inspect configuration")
    config_commands = config_parser.add_subparsers(dest="config_command", required=True)
    config_commands.add_parser("check", help="check the configuration")
    index_parser = subparsers.add_parser(
        "index", help="alias for mnv ingest (each chunk is a search window)",
        description="Use mnv ingest instead. Each chunk is a search window.",
    )
    index_parser.add_argument("folder", type=Path)
    remove = subparsers.add_parser("remove", help="permanently remove a meeting")
    remove.add_argument("meeting_id")
    selector = remove.add_mutually_exclusive_group()
    selector.add_argument("--store", type=Path, metavar="DIR")
    selector.add_argument("--collection", metavar="NAME")
    remove.add_argument("--yes", action="store_true")
    rebuild = subparsers.add_parser(
        "rebuild", help="make a store again with the configured embedder and language mode",
        description="Reads only the store, never the source files. The old store stays until the new one is complete.",
    )
    selector = rebuild.add_mutually_exclusive_group()
    selector.add_argument("--store", type=Path, metavar="DIR")
    selector.add_argument("--collection", metavar="NAME")
    ingest_parser = subparsers.add_parser("ingest", help="save transcript layers in DuckDB")
    ingest_parser.add_argument("path", type=Path, nargs="+")
    ingest_parser.add_argument("--store", type=Path)
    recordings = ingest_parser.add_mutually_exclusive_group()
    recordings.add_argument("--replay", type=Path, metavar="DIR")
    recordings.add_argument("--record", type=Path, metavar="DIR")
    ingest_parser.add_argument("--embedder", choices=("hash", "model2vec", "openai"))
    search_parser = subparsers.add_parser("search", help="search transcript windows")
    search_parser.add_argument("query", help="words to search for")
    search_parser.add_argument(
        "--limit",
        type=_parse_limit,
        default=MAX_RESULTS,
        metavar="N",
        help=f"most results to print, 1 to {MAX_K} (default: {MAX_RESULTS})",
    )
    semantic_parser = subparsers.add_parser("semantic", help="search transcript layers by meaning")
    semantic_parser.add_argument("query")
    semantic_parser.add_argument(
        "--layer", choices=("utterance", "segment", "meeting", "all"), default="all"
    )
    semantic_parser.add_argument("--store", type=Path)
    semantic_parser.add_argument("--limit", type=_parse_limit, default=MAX_RESULTS)
    ask_parser = subparsers.add_parser("ask", help="answer a question with meeting citations")
    ask_parser.add_argument("question")
    ask_stores = ask_parser.add_mutually_exclusive_group()
    ask_stores.add_argument("--store", type=Path, metavar="DIR")
    ask_stores.add_argument("--collection", dest="collections", action="append", metavar="NAME")
    ask_parser.add_argument("--json", action="store_true")
    find_parser = subparsers.add_parser("find", help="hybrid keyword and meaning search")
    find_parser.add_argument("query")
    find_parser.add_argument("--json", action="store_true")
    # D-05: one store or chosen collections, never both; with neither, every collection.
    find_stores = find_parser.add_mutually_exclusive_group()
    find_stores.add_argument("--store", type=Path, metavar="DIR", help="read only this store")
    find_stores.add_argument(
        "--collection",
        dest="collections",
        action="append",
        metavar="NAME",
        help="read only this collection's store, repeatable (default: every collection)",
    )
    find_parser.add_argument(
        "--index-dir",
        type=Path,
        metavar="DIR",
        help="folder that holds the collection stores (default: the configured index_dir)",
    )
    find_parser.add_argument(
        "--from", dest="date_from", type=_parse_date, metavar="DATE",
        help="only meetings on or after this date (YYYY-MM-DD)",
    )
    find_parser.add_argument(
        "--to", dest="date_to", type=_parse_date, metavar="DATE",
        help="only meetings on or before this date (YYYY-MM-DD)",
    )
    find_parser.add_argument(
        "--limit",
        type=_parse_find_limit,
        default=DEFAULT_FIND_LIMIT,
        metavar="N",
        help=f"most results to print, 1 to {MAX_FIND_LIMIT} (default: {DEFAULT_FIND_LIMIT})",
    )
    # No list default: argparse appends to it, so `--type meeting` would also keep `window`.
    find_parser.add_argument(
        "--type",
        dest="types",
        action="append",
        choices=FIND_TYPES,
        help=f"item type to search, repeatable (default: {DEFAULT_TYPE})",
    )
    find_parser.add_argument(
        "--speaker", metavar="NAME", help="only items with this speaker (case-insensitive)"
    )
    find_parser.add_argument(
        "--include-duplicates",
        action="store_true",
        help="also return items of meetings linked as duplicates of another",
    )
    show_parser = subparsers.add_parser("show", help="print a meeting with utterance positions")
    show_parser.add_argument("meeting_id")
    # D-05: one store or one collection, never both; with neither, every collection (D-13).
    show_stores = show_parser.add_mutually_exclusive_group()
    show_stores.add_argument("--store", type=Path, metavar="DIR", help="read only this store")
    show_stores.add_argument(
        "--collection",
        metavar="NAME",
        help="read only this collection's store (default: every collection)",
    )
    show_parser.add_argument(
        "--index-dir",
        type=Path,
        metavar="DIR",
        help="folder that holds the collection stores (default: the configured index_dir)",
    )
    eval_parser = subparsers.add_parser("eval", help="evaluate retrieval, answers, summaries or extraction")
    eval_parser.add_argument("--file", type=Path, default=Path("tests/eval/retrieval.json"))
    eval_parser.add_argument("--store", type=Path)
    eval_parser.add_argument("stage", nargs="?", choices=["retrieval", "answer", "summary", "extraction"])
    eval_parser.add_argument("--config", type=Path, metavar="FILE", default=argparse.SUPPRESS)
    eval_parser.add_argument("--gold", type=Path, metavar="FILE")
    eval_parser.add_argument("--compare", nargs=2, type=Path, metavar=("A.yaml", "B.yaml"))
    eval_parser.add_argument("--collection", action="append", metavar="NAME")
    eval_parser.add_argument("--type", choices=FIND_TYPES, action="append", metavar="T")
    eval_parser.add_argument("--k", nargs="+", type=_parse_find_limit, default=[5, 10], metavar="K")
    eval_parser.add_argument("--limit", type=int, metavar="N")
    eval_parser.add_argument("--replay", type=Path, metavar="DIR")
    eval_parser.add_argument("--record", action="store_true")
    eval_parser.add_argument("--json", action="store_true")
    eval_parser.add_argument("--dry-run", action="store_true")

    mcp_parser = subparsers.add_parser("mcp", help="run the local MCP server over stdio")
    mcp_config.register(mcp_parser)
    scope = mcp_parser.add_mutually_exclusive_group()
    scope.add_argument("--store", type=Path)
    scope.add_argument("--index-dir", type=Path)
    sync_parser = subparsers.add_parser(
        "sync", help="copy source files into the cache and record them"
    )
    sync_parser.add_argument("--source", metavar="NAME", help="sync only this source")
    add_parser = subparsers.add_parser("add", help="register one transcript file")
    add_parser.add_argument("file", type=Path)
    add_parser.add_argument(
        "--source",
        default=UPLOAD_SOURCE,
        metavar="NAME",
        help=f"source name for the file, not one configured in sources (default: {UPLOAD_SOURCE})",
    )
    add_parser.add_argument(
        "--format", type=_parse_format, metavar="READER", help="reader to use for the file"
    )
    build_parser = subparsers.add_parser(
        "build", help="route meetings and build one store per collection"
    )
    build_parser.add_argument(
        "--collection", metavar="NAME", help="rebuild only this collection"
    )
    enrich_parser = subparsers.add_parser("enrich", help="summarize stored meetings")
    enrich_parser.add_argument("--collection", metavar="NAME")
    enrich_parser.add_argument("--meeting", metavar="ID")
    enrich_mode = enrich_parser.add_mutually_exclusive_group()
    enrich_mode.add_argument("--dry-run", action="store_true", help="preview calls and input tokens")
    enrich_mode.add_argument("--prune", action="store_true", help="remove orphaned cache entries")
    route_parser = subparsers.add_parser(
        "route", help="route every synced file and print each decision"
    )
    route_parser.add_argument(
        "--dry-run", action="store_true", help="print the decisions and change nothing"
    )
    review_parser = subparsers.add_parser(
        "review", help="list held files or record a person's decision"
    )
    review_parser.add_argument("key", nargs="?", metavar="KEY", help="meeting id")
    review_choice = review_parser.add_mutually_exclusive_group()
    review_choice.add_argument(
        "--collection", metavar="NAME", help="route the meeting to this collection"
    )
    review_choice.add_argument(
        "--exclude", action="store_true", help="keep the meeting out of every collection"
    )
    server_parser = subparsers.add_parser("server", help="run the authenticated MCP service")
    server_parser.add_argument("--host", default="127.0.0.1")
    server_parser.add_argument("--port", type=int, default=8765)
    server_parser.add_argument(
        "--allow-isolated-commands", action="store_true",
        help="allow HTTP answer commands only when an external sandbox isolates every command",
    )
    serve_parser = subparsers.add_parser("serve", help="run the web app on this machine")
    serve_parser.add_argument(
        "--host", default="127.0.0.1", help="address to listen on (default: 127.0.0.1)"
    )
    serve_parser.add_argument(
        "--port", type=int, default=8000, help="port to listen on (default: 8000)"
    )
    doctor_parser = subparsers.add_parser("doctor", help="diagnose setup problems")
    doctor_parser.add_argument("--offline", action="store_true", help="skip provider checks")
    demo_parser = subparsers.add_parser(
        "demo", help="search bundled sample meetings", allow_abbrev=False
    )
    demo_parser.add_argument("--download", action="store_true", help="allow model download")
    register_help(subparsers)
    return parser


def _use_utf8_output() -> None:
    """Write redirected output on Windows as UTF-8: its code page cannot hold every transcript."""
    if sys.platform != "win32" or os.environ.get("PYTHONIOENCODING"):
        return
    for stream in (sys.stdout, sys.stderr):
        # A terminal keeps its own encoding. Replaced streams can lack `reconfigure`.
        if isinstance(stream, io.TextIOWrapper) and not stream.isatty():
            stream.reconfigure(encoding="utf-8", errors=stream.errors)


def main(argv: list[str] | None = None) -> int:
    _use_utf8_output()
    arguments = sys.argv[1:] if argv is None else argv
    # A root option can fail before argparse reaches a later --debug.
    options = arguments[:arguments.index("--")] if "--" in arguments else arguments
    token = _debug.set("--debug" in options)
    try:
        return _main(arguments)
    finally:
        _debug.reset(token)


def _main(arguments: list[str]) -> int:
    parser = _parser()
    args = argparse.Namespace()
    try:
        parser.parse_args(arguments, namespace=args)
        if args.command == "help":
            return show_all(args.help_commands)
        if args.command == "semantic" and not args.query.strip():
            parser.error("query must not be blank")
        if args.command == "ask" and not args.question.strip():
            parser.error("question must not be blank")
        if args.command == "find" and not args.query.strip():
            parser.error("query must not be blank")
        if args.command == "find" and args.speaker is not None and not args.speaker.strip():
            parser.error("--speaker must not be blank")
        if args.command == "review":
            chosen = args.collection is not None or args.exclude
            if args.key is not None and not chosen:
                parser.error("give --collection NAME or --exclude with a meeting id")
            if args.key is None and chosen:
                parser.error("--collection and --exclude need a meeting id")
        if args.command in ("serve", "server"):
            if not args.host:
                parser.error("--host must not be empty")
            if not 0 <= args.port <= 65535:
                parser.error("--port must be between 0 and 65535")
    except _UsageError as exc:
        command = getattr(args, "command", None)
        client_command = ("mcp", "config") in pairwise(arguments)
        nested_debug = client_command and _debug.get()
        if command is not None:
            # A failed subparser still leaves the parsed global options available.
            _debug.set(args.debug)
        if command in (None, "mcp") and (
            getattr(args, "mcp_command", None) == "config"
            or client_command
            or any(arg.partition("=")[0] == "--client" for arg in arguments)
        ):
            # A nested parser can fail before it returns its own --debug flag.
            return mcp_config.report_error(
                "invalid options. Use mnv mcp config --client NAME [--config FILE]. "
                f"Choose {mcp_config.CHOICES}",
                _debug.get() or nested_debug,
                _usage_config(arguments, getattr(args, "config", None)),
            )
        secrets = set()
        if _debug.get() and (command in ("demo", "help", "eval") or (command is None and "eval" in arguments)):
            secrets = diagnostic_values(_usage_config(arguments, getattr(args, "config", None)))
        if command == "doctor":
            _command_error(exc, secrets, message="invalid doctor arguments. Use mnv doctor [--offline].")
            raise SystemExit(2) from None
        if command == "demo":
            return _command_error(exc, secrets, message="invalid demo arguments. Use mnv demo [--download].")
        if command == "help":
            return _command_error(exc, secrets, message="invalid help arguments. Run mnv help --all.")
        if command == "eval" or (command is None and "eval" in arguments):
            # Comparison paths and credentials may be unavailable on parse failure.
            message = "invalid evaluation arguments"
            command = "eval"
        else:
            path = _usage_config(arguments, getattr(args, "config", None))
            try:
                load_config(path, diagnostic_secrets=secrets)
            except ConfigError:
                # Only use fixed text when credentials could not be resolved.
                message = "invalid arguments"
                if command in ("serve", "server"):
                    if str(exc) == "argument --port: expected one argument":
                        message = "--port needs a value"
                    elif str(exc).startswith(("argument --port: invalid int value:", "--port must ")):
                        message = "--port must be between 0 and 65535"
                message += f". Cannot load configuration. Check {_config_hint(path)}"
            else:
                message = _usage_message(str(exc))
        help_command = f"mnv {command}" if command else "mnv"
        _command_error(exc, secrets, f"Check {help_command} --help.", message=message)
        raise SystemExit(2) from None

    if args.command == "mcp" and args.mcp_command == "config":
        try:
            print(mcp_config.render(args.client, args.config))
        except OSError:
            return mcp_config.report_error(
                "cannot access the configuration file. Check its path and permissions.", args.debug, args.config
            )
        except ValueError as exc:
            return mcp_config.report_error(str(exc), args.debug, args.config)
        return 0

    _debug.set(args.debug)
    secrets = set()
    try:
        if args.command == "demo":
            from mnv.demo import run_demo

            return run_demo(download=args.download)
        if args.command == "eval" and args.stage and args.compare:
            return _run_eval(args, None, secrets)
        try:
            config = load_config(args.config, diagnostic_secrets=secrets)
        except ConfigError as exc:
            # File access failures use the CLI error handler, including --debug.
            if args.command == "doctor" and not isinstance(exc.__context__, OSError):
                from mnv.doctor import configuration_failure

                return configuration_failure(str(exc), secrets)
            raise
        return _dispatch(args, config, secrets)
    except CacheInputError as exc:
        print(exc, file=sys.stderr)
        return 1
    except (
        CatalogError, ConfigError, SearchError, StoreError, EvalError, SourceError, ReaderRefusal,
        ManifestError, BuildError, ReviewError, ProviderError, duckdb.Error, sqlite3.Error, OSError,
        PathError,
    ) as exc:
        if args.command == "demo":
            secrets = diagnostic_values(args.config)
        return _command_error(exc, secrets, _repair(args.command, exc, args.config))


def _dispatch(args: argparse.Namespace, config: Config, secrets: set[str]) -> int:
    if hasattr(args, "admin_handler"):
        return run_admin(args, config)
    if args.command == "doctor":
        from mnv.doctor import run_doctor

        return run_doctor(config, secrets, offline=args.offline)
    if args.command == "config":
        return _run_config_check(config, secrets)
    if args.command == "semantic":
        return _run_semantic(args, config, secrets)
    if args.command == "ask":
        return _run_ask(args, config, secrets)
    if args.command == "find":
        return _run_find(args, config, secrets)
    if args.command == "show":
        return _run_show(args, config, secrets)
    if args.command == "search":
        return _run_search(args, config, secrets)
    if args.command == "remove":
        from mnv.remove import remove_meeting

        lines = remove_meeting(config, args.meeting_id, args.store, args.collection, args.yes)
        _print_output(secrets, *lines)
        return int(not args.yes)
    if args.command == "rebuild":
        return _run_rebuild(args, config, secrets)
    if args.command == "ingest":
        return _run_ingest(args, config, secrets)
    if args.command == "eval":
        return _run_eval(args, config, secrets)
    if args.command == "mcp":
        return _run_mcp(args, config)
    if args.command == "server":
        from mnv.http_server import create_app as shared_app

        app = shared_app(config, allow_isolated_commands=args.allow_isolated_commands)
        return _run_listener(args, app, secrets, access_log=False)
    if args.command == "serve":
        return _run_serve(args, config, secrets)
    if args.command == "sync":
        return _run_sync(args, config, secrets)
    if args.command == "add":
        return _run_add(args, config, secrets)
    if args.command == "build":
        return _run_build(args, config, secrets)
    if args.command == "enrich":
        return _run_enrich(args, config, secrets)
    if args.command == "route":
        return _run_route(args, config, secrets)
    if args.command == "review":
        return _run_review(args, config, secrets)
    return _run_index(args, config, secrets)


def _run_config_check(config: Config, secrets: set[str]) -> int:
    summaries = []
    for role, declaration in config.models.items():
        variables = ", ".join(
            redact_diagnostic(name, secrets) for name in declaration.env_names
        )
        suffix = f" (env: {variables})" if variables else ""
        provider = declaration.provider or "unconfigured"
        summaries.append(f"{role}: {provider}{suffix}")
    _print_output(secrets, *summaries)

    missing = config.missing_environment(os.environ)
    if not missing:
        config.validate_complete()
        config.validate_sources()
        return 0

    for path, name in missing:
        _command_error(Diagnostic("{} requires environment variable {}", path, name), secrets, "Set it and retry.")
    return 1


@contextmanager
def _report_skips(command: str, secrets: set[str]):
    skipped: list[str] = []
    try:
        yield skipped
    finally:
        if skipped:
            _print_output(secrets, *(format_line("skipped", command, name) for name in skipped))
            sys.stdout.flush()


def _print_warnings(warnings: list[str], secrets: set[str]) -> None:
    for warning in warnings:
        print(f"mnv: warning: {_diagnostic(warning, secrets)}", file=sys.stderr)


def _run_ingest(args: argparse.Namespace, config: Config, secrets: set[str]) -> int:
    lines = _ingest(
        args.path, store_directory(config, args.store), config, secrets, command=args.command,
        embedder=args.embedder, replay=args.replay, record=args.record,
    )
    _print_output(secrets, *lines)
    return 0


def _ingest(
    path: Path | list[Path], store: Path, config: Config, secrets: set[str], *, command: str,
    embedder: str | None = None, replay: Path | None = None, record: Path | None = None,
) -> list[str]:
    from mnv.embeddings import env_embedder
    from mnv.store import ingest

    if embedder is None and not config.embedder_env_is_credential:
        try:
            embedder = env_embedder()
        except ValueError as exc:
            raise StoreError(Diagnostic("{}", exc)) from exc
    if embedder is None and not config.uses_default_embedder:
        embedder = config.models["embed"].provider
        if embedder is None:
            raise ConfigError(Diagnostic("missing required key models.embed.type"))
        if embedder == "off":
            raise ConfigError(Diagnostic("ingest requires the embed role, which is off"))
    warnings = []
    with _report_skips(command, secrets) as skipped:
        lines = ingest(
            path, store, embedder, role=config.models["embed"], layers=config.layers,
            config=config, replay=replay, record=record,
            skipped=skipped, warnings=warnings, limits=config.limits,
        )
    _print_warnings(warnings, secrets)
    if config.collections and store == config.index_dir:
        message = f"mnv build fills collections. Read this store with mnv find --store {shlex.quote(str(store))}"
        print(f"mnv: {_diagnostic(message, secrets)}", file=sys.stderr)
    return lines


def _run_mcp(args: argparse.Namespace, config: Config) -> int:
    from mnv.mcp_server import create_server

    create_server(args.store, config=config, index_dir=args.index_dir).run(transport="stdio")
    return 0


_LIMIT_REMEDY = "Use a smaller file or raise the limit and retry."


def _run_sync(args: argparse.Namespace, config: Config, secrets: set[str]) -> int:
    if not config.sources:
        raise ConfigError(Diagnostic("no sources configured"))
    if args.source is not None and args.source not in config.sources:
        raise ConfigError(Diagnostic("unknown source {}", args.source))
    # `--source NAME` syncs that one source, so only that one must be complete.
    config.validate_sources(None if args.source is None else [args.source])
    result = sync(config, args.source)
    # Sync records normalize control characters before they reach the CLI.
    secrets = secrets | {_field(value) for value in secrets}
    if result.lines:
        _print_output(secrets, *result.lines)
    for line in result.lines:
        if line.startswith("error\t"):
            if isinstance(line, Diagnostic):
                source, label, reason = line.fields
            else:
                _, source, label, reason = line.split("\t", 3)
            message = Diagnostic("source {}: {}: {}", source, label, reason)
            _command_error(message, secrets, "Check the source file and retry.")
    for message in result.refusals:
        _command_error(message, secrets, _LIMIT_REMEDY)
    for message in result.errors:
        _command_error(message, secrets, "Check the source settings and access.")
    return 1 if result.failed else 0


def _run_build(args: argparse.Namespace, config: Config, secrets: set[str]) -> int:
    from mnv.build import build

    result = build(config, args.collection)
    if result.lines:
        _print_output(secrets, *result.lines)
    for warning in result.warnings:
        print(f"mnv: warning: {_diagnostic(warning, secrets)}", file=sys.stderr)
    for message in result.errors:
        _command_error(message, secrets, _meeting_repair(message))
    return 1 if result.failed else 0


def _run_rebuild(args: argparse.Namespace, config: Config, secrets: set[str]) -> int:
    from mnv.rebuild import rebuild_store

    result = rebuild_store(config, args.store, args.collection)
    _print_output(secrets, *result.lines)
    for warning in result.warnings:
        print(f"mnv: warning: {_diagnostic(warning, secrets)}", file=sys.stderr)
    return 0


def _run_enrich(args: argparse.Namespace, config: Config, secrets: set[str]) -> int:
    from mnv.enrich import enrich

    result = enrich(config, args.collection, args.meeting, dry_run=args.dry_run, prune=args.prune)
    if result.lines:
        _print_output(secrets, *result.lines)
    for message in result.errors:
        _command_error(message, secrets, _meeting_repair(message))
    return int(result.failed)


def _run_route(args: argparse.Namespace, config: Config, secrets: set[str]) -> int:
    """D-02: route every manifest file and print each decision; builds no store."""
    from mnv.routing import all_decisions, decision_line, route_manifest, save_decisions

    if not config.collections:
        raise ConfigError(Diagnostic("no collections configured"))
    # Resolution 7: without a manifest there is nothing to route, and opening one would
    # create it, so a dry run on a fresh project writes nothing.
    if not child(config.data_dir, MANIFEST_FILE).is_file():
        return 0
    if args.dry_run:
        # COL-003: a dry run reads a private copy, so even an old manifest is not migrated.
        with manifest_snapshot(config.data_dir) as conn:
            run = route_manifest(conn, config)
    else:
        with closing(open_manifest(config.data_dir)) as conn:
            run = route_manifest(conn, config)
            save_decisions(conn, run)
    decisions = all_decisions(run)
    lines = [decision_line(meeting_id, decisions[meeting_id]) for meeting_id in sorted(decisions)]
    if lines:
        _print_output(secrets, *lines)
    for message in run.errors:
        _command_error(message, secrets, _meeting_repair(message))
    return 1 if run.errors else 0


def _run_review(args: argparse.Namespace, config: Config, secrets: set[str]) -> int:
    """D-01, D-03: list held files, or record a person's decision for one meeting id."""
    exists = child(config.data_dir, MANIFEST_FILE).is_file()
    if args.key is None:
        lines = []
        if exists:
            # Listing only reads, so an old manifest is not migrated by it.
            with manifest_snapshot(config.data_dir) as conn:
                lines = review_lines(conn)
        _print_output(secrets, *(lines or ["nothing to review"]))
        return 0
    collection = None if args.exclude else args.collection
    # T-39-18: the name is checked before any manifest is opened.
    check_collection(config, collection)
    if not exists:
        raise ReviewError(Diagnostic("unknown meeting id {}", args.key))
    with closing(open_manifest(config.data_dir)) as conn:
        line = record_decision(conn, config, args.key, collection)
    _print_output(secrets, line)
    return 0


def _run_add(args: argparse.Namespace, config: Config, secrets: set[str]) -> int:
    warnings = []
    lines = add_file(config, args.file, source=args.source, format=args.format, warnings=warnings)
    _print_warnings(warnings, secrets)
    _print_output(secrets, *lines)
    return 0


def _run_index(args: argparse.Namespace, config: Config, secrets: set[str]) -> int:
    from contextlib import closing

    from mnv.store import open_store_reader, store_file

    if args.folder.is_file():
        raise StoreError(Diagnostic("not a folder: {}", args.folder))
    store = store_directory(config)
    _ingest(args.folder, store, config, secrets, command=args.command)
    with closing(open_store_reader(store, guarded=True)) as reader:
        meetings, windows = reader.execute(
            "SELECT (SELECT count(*) FROM meetings), (SELECT count(*) FROM windows)"
        ).fetchone()
    print("mnv: use mnv ingest instead (each chunk is a search window).", file=sys.stderr)
    _print_output(
        secrets,
        f"meetings: {meetings}",
        f"chunks: {windows}",
        f"saved: {store_file(store).as_posix()}",
    )
    return 0


def _search_hit(hit: FindHit) -> Hit:
    citation = hit.citation
    if citation:
        return Hit(
            meeting_id=hit.meeting_id,
            speaker=citation.speaker,
            start_seconds=citation.start_seconds,
            snippet=make_snippet(citation.text),
            score=hit.fused,
            position=citation.position,
            text_original=citation.text_original,
        )
    return Hit(
        meeting_id=hit.meeting_id,
        speaker=hit.speakers[0] if hit.speakers else None,
        start_seconds=hit.start_seconds,
        snippet=make_snippet(hit.text),
        score=hit.fused,
    )


def _run_search(args: argparse.Namespace, config: Config, secrets: set[str]) -> int:
    hits = []
    if args.query.strip():
        hits, _ = search_configured(config, args.query, args.limit)
    if not hits:
        _print_output(secrets, NO_MATCH_MESSAGE)
        return 0
    _print_output(secrets, *(format_hit(rank, _search_hit(hit)) for rank, hit in enumerate(hits, start=1)))
    return 0


def _hit_text_fields(hit, *, single_limit: int = 200) -> tuple[str, ...]:
    if hit.text_original is None:
        return (_field(hit.text[:single_limit]),)
    return _field(hit.text[:200]), _field(hit.text_original[:200]), _field(hit.language or "")


def _run_semantic(args: argparse.Namespace, config: Config, secrets: set[str]) -> int:
    from mnv.semantic import semantic_result

    hits, question = semantic_result(
        store_directory(config, args.store), args.query, args.layer, args.limit, role=config.models["embed"],
        mode=config.requested_mode, config=config,
    )

    summaries = [_field(line) for line in question.lines()]
    for rank, hit in enumerate(hits, 1):
        fields = (
            str(rank),
            hit.layer,
            _field(hit.item_id),
            f"{hit.score:.3f}",
            format_time(hit.start_seconds),
            _field(hit.label),
            *_hit_text_fields(hit, single_limit=160),
        )
        summaries.append("\t".join(fields))
    if summaries:
        _print_output(secrets, *summaries)
    return 0


def _citation_line(citation: dict) -> str:
    speakers = ", ".join(display_speaker(name) for name in citation["speakers"])
    return _field(
        f"  {citation['title']} | {citation['date'] or 'no date'} | {speakers} | "
        f"{citation['time']} | {citation['collection']} | {citation['id']}"
    )


def _citation_lines(citations: list[dict]) -> list[str]:
    lines = []
    for citation in citations:
        lines.append(_citation_line(citation))
        if "text_original" in citation:
            original = citation["text_original"]
            english = citation.get("source_text", citation["text"])
            lines.append(f"    {_field(original)}")
            if english != original:
                lines.append(f"    {_field(english)}")
    return lines


def _run_ask(args: argparse.Namespace, config: Config, secrets: set[str]) -> int:
    stores = resolve_stores(config, store=args.store, collections=args.collections)
    answer = answer_result(config, stores, args.question)
    result = answer.public
    if args.json:
        _print_output(secrets, json.dumps(result, ensure_ascii=False))
        return 0
    lines = [_field(line) for line in answer.question.lines()]
    if result["abstained"]:
        lines.append(result["message"])
    for claim in result["claims"]:
        label = " [uncited]" if claim["uncited"] else ""
        if "support_score" in claim:
            if claim["unsupported"]:
                label = " [unsupported]"
            label += f" [support: {claim['support_score']:.2f}]"
        # Keep claim layout while filtering terminal control sequences.
        text = re.sub(r"\r(?!\n)|[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]", " ", claim["text"])
        lines.append(text + label)
        lines.extend(_citation_lines(claim["citations"]))
    if result["closest_hits"]:
        lines.append("Closest hits")
        lines.extend(_citation_lines(result["closest_hits"]))
    _print_output(secrets, *lines)
    return 0


def _find_line(hit: FindHit) -> str:
    """One SEM-004 result line: tab-separated, every free-text field cleaned."""
    citation = hit.citation
    speakers = (citation.speaker,) if citation else hit.speakers
    fields = (
        _field(hit.collection),
        hit.item_type,
        _field(hit.item_id),
        f"{hit.fused:.4f}",
        _field(hit.title),
        _field(hit.date or "no date"),
        format_time(citation.start_seconds if citation else hit.start_seconds),
        _field(", ".join(display_speaker(speaker) for speaker in speakers)),
        *_hit_text_fields(citation or hit),
        *((str(citation.position),) if citation else ()),
    )
    return "\t".join(fields)


def _run_find(args: argparse.Namespace, config: Config, secrets: set[str]) -> int:
    types = tuple(dict.fromkeys(args.types or [DEFAULT_TYPE]))
    stores = resolve_stores(
        config, store=args.store, collections=args.collections, index_dir=args.index_dir
    )
    held = held_types(stores, types)
    filters = Filters(
        types=held,
        speaker=args.speaker,
        date_from=args.date_from,
        date_to=args.date_to,
        include_duplicates=args.include_duplicates,
    )
    hits, question = search_configured(
        config, args.query, args.limit, filters=filters,
        store=args.store, collections=args.collections, index_dir=args.index_dir,
    )
    # D-16: one line per requested type that none of the searched stores holds, in the order given.
    for item_type in types:
        if item_type not in held:
            print(f"mnv: the store has no items of type {item_type}", file=sys.stderr)
    if args.json:
        from dataclasses import asdict

        results = []
        for hit in hits:
            row = asdict(hit)
            if hit.citation:
                row["citation"] = hit.citation.payload()
            results.append(row)
        result = {**question.payload(), "results": results}
        _print_output(secrets, json.dumps(result, ensure_ascii=False))
        return 0
    lines = [_field(line) for line in question.lines()]
    for hit in hits:
        lines.append(_find_line(hit))
    if lines:
        _print_output(secrets, *lines)
    return 0


def _run_show(args: argparse.Namespace, config: Config, secrets: set[str]) -> int:
    collections = None if args.collection is None else [args.collection]
    stores = resolve_stores(
        config, store=args.store, collections=collections, index_dir=args.index_dir
    )
    meeting = show_meeting(stores, args.meeting_id)
    lines = [f"{_field(meeting.title)}\t{_field(meeting.date or 'no date')}"]
    for position, start, speaker, text, original in meeting.utterances:
        lines.append(
            f"{position} {format_time(start)} {_field(display_speaker(speaker))}: {_field(original or text)}"
        )
        if original and original != text:
            lines.append(f"  {_field(text)}")
    _print_output(secrets, *lines)
    return 0


def _run_eval(args: argparse.Namespace, config: Config | None, secrets: set[str]) -> int:
    from mnv.eval import evaluate

    if args.stage:
        from mnv.retrieval_eval import run

        # Stage evaluation redacts user-supplied labels before formatting the report.
        print(run(args, config, secrets))
        return 0
    assert config is not None
    rates = evaluate(
        args.file, store_directory(config, args.store), role=config.models["embed"], mode=config.requested_mode
    )

    _print_output(
        secrets,
        f"utterance_hit@5: {rates.utterance:.2f}",
        f"segment_hit@3: {rates.segment:.2f}",
        f"meeting_hit@1: {rates.meeting:.2f}",
    )
    return 0


class _ServerDiagnosticFormatter(DefaultFormatter):
    def __init__(self, secrets: set[str], **kwargs) -> None:
        super().__init__(**kwargs)
        self.secrets = secrets

    def format(self, record: LogRecord) -> str:
        message = _diagnostic(super().format(record), self.secrets)
        return f"{record.levelname}: {message}" if message == redaction_marker(self.secrets) else message


class _ServerAccessFormatter(AccessFormatter):
    def __init__(self, secrets: set[str], **kwargs) -> None:
        super().__init__(**kwargs)
        self.secrets = secrets

    def format(self, record: LogRecord) -> str:
        return redact_diagnostic(super().format(record), self.secrets)


def _run_serve(args: argparse.Namespace, config: Config, secrets: set[str]) -> int:
    if args.host != "localhost":
        try:
            loopback = ipaddress.ip_address(args.host).is_loopback
        except ValueError:
            loopback = False
        if not loopback:
            return _command_error("mnv serve is local only. Use mnv server for shared access.", secrets)

    app = create_app(store_directory(config), config=config)
    return _run_listener(args, app, secrets)


def _run_listener(args, app, secrets, **options):
    # Uvicorn logs the original bind exception before exiting with status 3.
    # Capture it here so only the CLI reports the failure.
    failures = []
    started = False

    def capture(record: LogRecord) -> bool:
        nonlocal started
        if not started and isinstance(record.msg, OSError):
            failures.append(record.msg)
        if str(record.msg).startswith("Uvicorn running on"):
            started = True
        return started

    log_config = deepcopy(uvicorn.config.LOGGING_CONFIG)
    log_config["filters"] = {"bind": {"()": lambda: capture}}
    log_config["handlers"]["default"].update(filters=["bind"])
    log_config["formatters"]["default"].update(
        {"()": _ServerDiagnosticFormatter, "secrets": secrets}
    )
    if secrets:
        log_config["formatters"]["access"].update(
            {"()": _ServerAccessFormatter, "secrets": secrets}
        )
    options["log_config"] = log_config
    try:
        uvicorn.run(app, host=args.host, port=args.port, workers=1, **options)
    except SystemExit as exc:
        if exc.code != 3:
            raise
        failure = failures[0] if failures else "Listener startup failed"
        _command_error(failure, secrets, "Check the host and port.")
        return 3
    return 0
