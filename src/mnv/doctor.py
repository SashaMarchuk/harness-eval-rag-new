"""Inspect local setup without creating a store or downloading weights."""

import asyncio
import os
import shutil
from contextlib import closing
from pathlib import Path
from typing import NamedTuple

import duckdb

from mnv import embeddings
from mnv.config import DATA_DIR_DEFAULT, Config, ConfigError, RoleConfig, redact_diagnostic
from mnv.find import open_find_store, resolve_stores
from mnv.openai_embeddings import OpenAIEmbedder
from mnv.output import print_output
from mnv.providers import OpenAIProvider, ProviderError, _parse_url
from mnv.search import strip_control_chars
from mnv.semantic import check_store_embedder
from mnv.store import StoreError


class Check(NamedTuple):
    name: str
    status: str = "ok"
    fix: str = ""


def config_problems(config: Config) -> list[str]:
    missing = config.missing_environment(os.environ)
    if missing:
        return [f"{path} requires environment variable {name}" for path, name in missing]
    config.validate_complete()
    config.validate_sources()
    return []


def diagnostic(message: str, secrets: set[str]) -> str:
    safe = redact_diagnostic(message, secrets)
    line = strip_control_chars(" ".join(safe.splitlines()))
    # YAML escapes can produce unpaired surrogates that stdout cannot encode.
    printable = line.encode("utf-8", "backslashreplace").decode("utf-8")
    return redact_diagnostic(printable, secrets)


def _alternate(check: Check) -> tuple[str, str]:
    if check.name.startswith("provider "):
        return "model connection", "Review the role settings and test the service."
    if check.name.startswith("store"):
        return "meeting index", "Rebuild the affected index."
    return {
        "configuration": ("settings", "Review mnv.yaml with mnv config check."),
        "data folder": ("source directory", "Configure sources and sync them to create the directory."),
        "cached weights": ("local model", "Check the embedder settings and install its weights."),
        "MCP server": ("MCP tools", "Verify the index and reinstall the server dependencies."),
    }[check.name]


def _render(checks: list[Check], secrets: set[str]) -> int:
    lines = []
    # Only the fixed remedy prefix is exempt. Screen descriptions against
    # every credential before adding the prefix.
    prefix = "fix: "
    output_secrets = {value for value in secrets if not prefix.startswith(value)}

    def add(label: str, text: str, alternate: str) -> None:
        # Include earlier lines and the trailing newline in each candidate.
        if redact_diagnostic(text, secrets) != text:
            text = alternate
        for description in (text, alternate):
            line = label + diagnostic(description, secrets)
            output = "\n".join([*lines, line]) + "\n"
            if redact_diagnostic(output, output_secrets) == output:
                break
        lines.append(line)

    for check in checks:
        name, fix = _alternate(check)
        add(check.status + " ", check.name, name)
        if check.fix:
            add(prefix, check.fix, fix)
    # Retain the shared guard when even the alternate wording is unsafe.
    print_output(output_secrets, *lines)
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
    refs = resolve_stores(config, store=None if config.collections else config.index_dir)
    checks = []
    for ref in refs:
        name = f"store {ref.collection}" if ref.configured else "store"
        try:
            with closing(open_find_store(ref)) as reader:
                check_store_embedder(reader, role=config.models["embed"])
                reader.execute("SELECT meeting_id FROM meetings LIMIT 1")
        except (duckdb.Error, StoreError, OSError):
            action = "mnv build" if ref.configured else "mnv ingest"
            checks.append(Check(name, "fail", f"Check {ref.store_dir} and rebuild with {action}."))
        else:
            checks.append(Check(name))
    return checks


def _weights(config: Config) -> Check:
    role = config.models["embed"]
    if role.provider != "off":
        override = role.provider if config.embedder_env_is_credential else None
        try:
            name, _ = embeddings.select_embedder(override, role=role)
            if name == "model2vec":
                embeddings.get_embedder(name, role=role, local_files_only=True, quiet=True)
        except embeddings.ModelLoadError:
            return Check("cached weights", "warn", "Run mnv ingest online to cache model2vec.")
        except (ValueError, embeddings.ProviderError):
            return Check("cached weights", "fail", "Set MNV_EMBEDDER to a supported embedder.")
    return Check("cached weights")


def _mcp(config: Config) -> Check:
    failure = Check("MCP server", "fail", "Check your stores and reinstall MCP with uv sync.")
    try:
        from mnv import mcp_server

        server = mcp_server.create_server(
            None if config.collections else config.index_dir, config=config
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
        return Check(name, "fail", f"Check the endpoint {options['base_url']}, model and API key.")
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


def run_doctor(config: Config, secrets: set[str], *, offline: bool) -> int:
    try:
        problems = config_problems(config)
    except ConfigError as exc:
        return configuration_failure(str(exc), secrets)
    if problems:
        return configuration_failure(", ".join(problems), secrets)
    checks = [Check("configuration"), _data_folder(config), *_stores(config), _weights(config)]
    checks.append(_mcp(config))
    if not offline:
        checks.extend(_providers(config))
    return _render(checks, secrets)
