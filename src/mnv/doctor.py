"""Inspect local setup without creating a store or downloading weights."""

import asyncio
import os
import shutil
import sys
from collections.abc import Iterable, Iterator
from contextlib import closing
from pathlib import Path
from typing import NamedTuple
from urllib.parse import quote

import duckdb

from mnv import embeddings, local_translation
from mnv.config import (
    DATA_DIR_DEFAULT,
    INDEX_DIR_DEFAULT,
    Config,
    ConfigError,
    RoleConfig,
    _escape_diagnostic,
    redact_diagnostic,
    redaction_markers,
)
from mnv.extras import install_command
from mnv.find import open_find_store, resolve_stores, store_directory
from mnv.openai_embeddings import OpenAIEmbedder
from mnv.path_checks import child
from mnv.providers import OpenAIProvider, ProviderError, _parse_url
from mnv.search import strip_control_chars
from mnv.semantic import check_store_embedder
from mnv.sources import SourceError, accepted, walk_folder
from mnv.store import StoreError, StoreMismatch, check_mode, rebuild_command


class Check(NamedTuple):
    name: str
    status: str = "ok"
    remedy: str = ""
    detail: str = ""
    endpoint: str = ""


def config_problems(config: Config) -> list[str]:
    missing = config.missing_environment(os.environ)
    if missing:
        return [f"{path} requires environment variable {name}" for path, name in missing]
    config.validate_complete()
    config.validate_sources()
    return []


def diagnostic(message: str, secrets: set[str]) -> str:
    safe = redact_diagnostic(message, secrets)
    return redact_diagnostic(_printable_line(safe), secrets)


def _printable_line(message: str) -> str:
    line = strip_control_chars(" ".join(message.splitlines()))
    # Escape only characters the terminal cannot print, including YAML surrogates.
    encoding = getattr(sys.stdout, "encoding", None) or "utf-8"
    return line.encode(encoding, "backslashreplace").decode(encoding)


def _mask_spans(text: str, secrets: set[str]) -> str:
    if redact_diagnostic(text, secrets) == text:
        return text

    # Find all matches before replacing them so overlapping values stay covered.
    spans = []
    used_chars = set()
    for value in secrets:
        escaped = _escape_diagnostic(value.replace("\\", "\\\\"))
        for form in {value, escaped, escaped.replace("'", r"\'"), escaped.replace('"', r'\"')}:
            used_chars.update(form)
            start = text.find(form)
            while form and start != -1:
                spans.append((start, start + len(form)))
                start = text.find(form, start + 1)

    parts = []
    end = 0
    for start, stop in sorted(spans):
        if start > end or not parts:
            parts.append(text[end:start])
        end = max(end, stop)
    parts.append(text[end:])
    return _join_masked(parts, secrets, used_chars)


def _join_masked(parts: list[str], secrets: set[str], used_chars: set[str]) -> str:
    for marker in (*redaction_markers(secrets), "[masked]", ""):
        masked = marker.join(parts)
        if redact_diagnostic(masked, secrets) == masked:
            return masked
    # A character absent from every credential form breaks any match across
    # a replacement boundary, even when all the usual markers collide.
    encoding = getattr(sys.stdout, "encoding", None) or "utf-8"
    for codepoint in range(ord("!"), 0x110000):
        marker = chr(codepoint)
        if not marker.isprintable() or marker in used_chars:
            continue
        try:
            marker.encode(encoding)
        except UnicodeEncodeError:
            continue
        return marker.join(parts)
    return ""


def _printable_endpoint(value: str, secrets: set[str]) -> str:
    masked = _mask_spans(value, secrets)
    if value.isascii():
        return masked
    # Use the provider's wire spelling before diagnostic() folds line separators.
    # Never encode a credential into a new spelling before masking it.
    url = _parse_url(value)
    if url is not None:
        if masked == value:
            return _mask_spans(str(url), secrets)
        # A masked path still needs the provider's ASCII hostname, not path quoting.
        scheme, _, rest = value.partition("://")
        host = rest.partition("/")[0].partition(":")[0]
        if not host.isascii() and masked.startswith(f"{scheme}://{host}"):
            masked = masked.replace(host, url.raw_host.decode("ascii"), 1)
    printable = "".join(char if char.isascii() else quote(char) for char in masked)
    return _mask_spans(printable, secrets)


def _write_lines(lines: list[tuple[str, str]], secrets: set[str]) -> None:
    # Fixed check labels can coincide with a credential. Break matches that
    # cross into variable text without hiding the action or a safe URL.
    output = "".join(f"{label}{value}\n" for label, value in lines)
    if redact_diagnostic(output, secrets) == output:
        sys.stdout.write(output)
        return

    matches = []
    for secret in secrets:
        start = output.find(secret)
        while secret and start != -1:
            matches.append((start, start + len(secret)))
            start = output.find(secret, start + 1)

    offset = 0
    boundaries = set()
    for label, value in lines:
        start = offset + len(label)
        end = start + len(value)
        if value:
            for left, right in matches:
                if left < start < right:
                    boundaries.add(start)
                if left < end < right:
                    boundaries.add(end)
        offset = end + 1

    if boundaries:
        # A separator absent from every secret cannot complete a new match.
        parts = []
        start = 0
        for position in sorted(boundaries):
            parts.append(output[start:position])
            start = position
        parts.append(output[start:])
        output = _join_masked(parts, secrets, set("".join(secrets)))
    sys.stdout.write(output)


def _render(checks: list[Check], secrets: set[str], notices: Iterable[str] = ()) -> int:
    lines = []
    for check in checks:
        line = f"{check.status} {check.name}"
        detail = " " + diagnostic(check.detail, secrets) if check.detail else ""
        lines.append((line, detail))
        if check.remedy:
            remedy = _mask_spans(check.remedy, secrets)
            if check.endpoint:
                endpoint = _printable_endpoint(check.endpoint, secrets)
                advice = _mask_spans(", model and API key.", secrets)
                remedy = f"{remedy} {endpoint}{advice}"
                # A match across either boundary must not erase a safe URL.
                if redact_diagnostic(remedy, secrets) != remedy:
                    remedy = endpoint
            # Terminal escaping can create a new match inside a safe path.
            lines.append(("fix: ", _mask_spans(_printable_line(remedy), secrets)))
    for notice in notices:
        lines.append(("info: ", diagnostic(_mask_spans(notice, secrets), secrets)))
    _write_lines(lines, secrets)
    return int(any(check.status == "fail" for check in checks))


def configuration_failure(problem: str, secrets: set[str]) -> int:
    return _render([Check("configuration", "fail", f"Correct your configuration: {problem}")], secrets)


def _data_folder(config: Config) -> Check:
    folder = config.data_dir
    try:
        if folder.is_dir() and os.access(folder, os.R_OK | os.X_OK):
            return Check("data folder")
        if folder == Path(DATA_DIR_DEFAULT) and not folder.exists() and not config.sources:
            return Check("data folder", "warn", "Run mnv sync after configuring sources to create .mnv.")
    except OSError:
        pass
    return Check("data folder", "fail", f"Set data_dir to a readable directory or repair {folder}.")


def _stores(config: Config) -> list[Check]:
    refs = resolve_stores(config)
    checks = []
    modes: dict[str, None] = {}
    aliases: dict[str, None] = {}
    for ref in refs:
        detail = ref.collection if ref.configured else ""
        mode = config.language_mode
        source = "set" if config.requested_mode is not None else "default"
        try:
            with closing(open_find_store(ref)) as reader:
                mode = check_mode(reader, config.requested_mode)
                if config.requested_mode is None and mode != config.language_mode:
                    source = "store"
                alias = check_store_embedder(reader, role=config.models["embed"])
                reader.execute("SELECT meeting_id FROM meetings LIMIT 1")
        except StoreMismatch:
            remedy = f"Run {ref.rebuild or rebuild_command(ref.store_dir)}, or change the settings back."
            checks.append(Check("store", "fail", remedy, detail))
        except (duckdb.Error, StoreError, OSError):
            action = "mnv build" if ref.configured else "mnv ingest"
            remedy = f"Check {ref.store_dir} and rebuild with {action}."
            checks.append(Check("store", "fail", remedy, detail))
        else:
            checks.append(Check("store", detail=detail))
            aliases[alias] = None
        checks.append(Check("language.mode", detail=f"{detail} {mode} ({source})".strip()))
        modes[mode] = None
    if "english" in modes:
        checks.append(_translate_package())
    checks.extend(_weights(config, aliases))
    return checks


def _translate_package() -> Check:
    try:
        local_translation.check_runtime()
    except ProviderError:
        return Check(
            "translate package missing",
            "warn",
            "Only needed for meetings and questions in other languages. "
            f"Run {install_command('translate')}",
        )
    return Check("translate package", detail="installed")


def _weights(config: Config, aliases: dict[str, None]) -> list[Check]:
    # Search follows each store even when writes use another provider or are disabled.
    role = config.models["embed"]
    checks = []
    if config.uses_default_embedder:
        if not aliases:
            aliases[embeddings.default_embedder(config.language_mode)] = None
    elif role.provider != "off":
        override = role.provider if config.embedder_env_is_credential else None
        try:
            name, _ = embeddings.select_embedder(override, role=role)
            aliases[name] = None
        except (ValueError, embeddings.ProviderError):
            checks.append(Check("cached weights", "fail", "Set MNV_EMBEDDER to a supported embedder."))

    for alias in aliases:
        if alias in ("hash", "openai"):
            continue
        name, backend = embeddings.select_embedder(alias, role=role)
        try:
            embeddings.get_embedder(name, role=role, local_files_only=True, quiet=True)
            checks.append(Check("cached weights", detail=backend.model_id))
        except embeddings.ModelLoadError:
            checks.append(Check("cached weights", "warn", "Run mnv ingest online to cache model2vec.",
                                detail=backend.model_id))
    return checks or [Check("cached weights")]


def _mcp(config: Config) -> Check:
    failure = Check("MCP server", "fail", "Check your stores and reinstall MCP with uv sync.")
    try:
        from mnv import mcp_server

        # Validate the store itself, even when discovery would allow an empty scope.
        server = mcp_server.create_server(
            None if config.collections else store_directory(config), config=config
        )
        tools = asyncio.run(server.list_tools())
        if {"describe", "search", "get"} <= {tool.name for tool in tools}:
            return Check("MCP server")
    except (RuntimeError, ImportError, ValueError, OSError, duckdb.Error, StoreError):
        return failure
    return failure


def _probe(config: Config, roles: list[str]) -> Check:
    name = "provider " + ", ".join(roles)
    first = roles[0]
    options = config.models[first].options
    probe = RoleConfig("openai", {
        **options, "max_retries": 0, "timeout_s": min(options["timeout_s"], 5),
    })
    try:
        if first == "embed":
            # Construction sends and validates one dimension probe.
            OpenAIEmbedder(probe).close()
        else:
            with OpenAIProvider(first, probe) as client:
                client.chat([{"role": "user", "content": "Reply OK."}])
    except (ProviderError, OSError, ValueError, OverflowError):
        return Check(name, "fail", "Check the endpoint", endpoint=options["base_url"])
    return Check(name)


def _providers(config: Config) -> list[Check]:
    checks = []
    groups: dict[tuple[str, str | None], list[str]] = {}
    for role, declaration in config.models.items():
        options = declaration.options
        name = f"provider {role}"
        if declaration.provider == "command":
            if shutil.which(options["argv"][0]):
                checks.append(Check(name))
            else:
                checks.append(Check(name, "fail", f"Install the executable in models.{role}.argv."))
        elif declaration.provider == "openai":
            url = _parse_url(options["base_url"])
            if url is None:
                checks.append(Check(name, "fail", f"Set a valid HTTP URL in models.{role}.base_url."))
                continue
            key = (str(url).rstrip("/"), options.get("api_key_env"))
            groups.setdefault(key, []).append(role)
    checks.extend(_probe(config, roles) for roles in groups.values())
    return checks


def _notices(config: Config) -> Iterator[str]:
    if any((folder / "index.json").is_file() for folder in (config.index_dir, Path(INDEX_DIR_DEFAULT))):
        yield "index.json can be deleted."
    for source in config.sources.values():
        if source.type != "folder" or not source.path or ".md" in source.suffixes:
            continue
        try:
            data = config.data_dir.resolve()
            listing = walk_folder(Path(source.path), exclude=(data, child(data, "cache")))
        except (SourceError, OSError, ValueError):
            continue
        if any(path and accepted(path.name, (".md",)) for _, path in listing.entries):
            yield f"{source.name}: add .md to suffixes to read Markdown files"


def run_doctor(config: Config, secrets: set[str], *, offline: bool) -> int:
    try:
        problems = config_problems(config)
    except ConfigError as exc:
        return configuration_failure(str(exc), secrets)
    if problems:
        return configuration_failure(", ".join(problems), secrets)
    checks = [Check("configuration"), _data_folder(config), *_stores(config)]
    checks.append(_mcp(config))
    if not offline:
        checks.extend(_providers(config))
    return _render(checks, secrets, _notices(config))
