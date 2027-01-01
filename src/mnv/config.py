"""Read model role declarations, `data_dir`, `sources` (SRC-001) and `layers` settings.

Phase 39 adds `index_dir`, `collections`, `routing` and `duplicates` (D-04 to D-06,
COL-001, COL-002, COL-004, COL-005), with `MNV_*` overrides for their scalar keys (CFG-001):
openspec/changes/add-collections-and-hybrid-search/specs/collections/spec.md
"""

import ipaddress
import math
import os
import re
from collections.abc import Callable, Collection, Iterator, Mapping
from dataclasses import dataclass, field
from decimal import Decimal
from itertools import combinations
from pathlib import Path
from typing import Any

import yaml

from mnv.diagnostics import Diagnostic
from mnv.gdrive import DRIVE_ID
from mnv.ingest import READERS
from mnv.limits import Limits
from mnv.provider_presets import PRESETS, expand_preset
from mnv.windows import LayerSettings

ROLE_DEFAULTS = {
    "embed": "model2vec",
    "summarize": "off",
    "answer": "off",
    "judge": "off",
    "classify": "off",
    "translate": "local",
}
_ENV_NAME = re.compile(r"[a-zA-Z_][a-zA-Z0-9_]*")
DATA_DIR_DEFAULT = ".mnv"
DEFAULT_SUFFIXES = (".txt", ".vtt", ".srt", ".json", ".docx")
# Lower case (overrides are lower-cased) and no "/", "." or "__": the name becomes
# a folder under <data_dir>/cache/ and a part of MNV_SOURCES__<NAME>__<KEY>.
SOURCE_NAME = re.compile(r"[a-z0-9]+(?:[-_][a-z0-9]+)*")
_SUFFIX = re.compile(r"\.[^./\\]+")
INDEX_DIR_DEFAULT = "index"
# COL-001: the name becomes a folder under index_dir, so no "/", "." or upper case.
COLLECTION_NAME = re.compile(r"[a-z0-9][a-z0-9-]{0,62}")
RULE_CONDITIONS = ("source", "folder", "name", "participants", "keywords")
# Conditions read as case-insensitive regular expressions (COL-001 "Condition forms").
RULE_PATTERNS = ("name", "participants", "keywords")
RULE_ACTIONS = ("collection", "exclude", "hold")
DUPLICATE_KEYS = ("threshold", "review_threshold", "source_priority")
ENRICH_KEYS = ("max_calls", "max_tokens")


class ConfigError(Exception):
    """A configuration error safe to report at the command line."""


@dataclass(frozen=True)
class _YamlScalarKey:
    """Keep a non-string key's YAML spelling for configuration diagnostics."""

    spelling: str
    value: Any


class _ConfigLoader(yaml.SafeLoader):
    def resolve(self, kind, value, implicit):
        # PyYAML's YAML 1.1 resolver normally treats plain "off" as false.
        if kind is yaml.ScalarNode and value == "off" and implicit[0]:
            return self.DEFAULT_SCALAR_TAG
        return super().resolve(kind, value, implicit)

    def construct_mapping(self, node, deep=False):
        mapping = super().construct_mapping(node, deep=deep)
        if len(mapping) != len(node.value):
            mark = node.start_mark
            raise ConfigError(
                Diagnostic("duplicate configuration key at line {}, column {}", mark.line + 1, mark.column + 1)
            )
        # Validate YAML duplicates using the original keys before retaining spellings.
        result = {}
        for key_node, _ in node.value:
            key = self.construct_object(key_node, deep=deep)
            diagnostic_key = key
            if isinstance(key_node, yaml.ScalarNode) and not isinstance(key, str):
                diagnostic_key = _YamlScalarKey(key_node.value, key)
            result[diagnostic_key] = mapping[key]
        return result


@dataclass(frozen=True)
class Field:
    accepts: Callable[[Any], bool]
    default: str | int | tuple[str, ...] | None = None
    required: bool = False
    scalar: bool = True


def _nonempty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _positive_int(value: Any) -> bool:
    return type(value) is int and value > 0


def _positive_number(value: Any) -> bool:
    if type(value) is int:
        return value > 0
    return type(value) is float and math.isfinite(value) and value > 0


def _fraction(value: Any) -> bool:
    """A number from 0 to 1: an int or a finite float, never a bool."""
    if type(value) is int:
        return 0 <= value <= 1
    return type(value) is float and math.isfinite(value) and 0 <= value <= 1


def _argv(value: Any) -> bool:
    return (
        isinstance(value, list)
        and bool(value)
        and _nonempty(value[0])
        and all(isinstance(arg, str) for arg in value)
    )


_OPENAI_FIELDS = {
    "base_url": Field(_nonempty, required=True),
    "model": Field(_nonempty, required=True),
    "api_key_env": Field(lambda value: isinstance(value, str) and bool(_ENV_NAME.fullmatch(value))),
    "timeout_s": Field(_positive_number, default=60),
    "max_concurrency": Field(_positive_int, default=4),
    "max_retries": Field(lambda value: type(value) is int and value >= 0, default=3),
}
_OPENAI_EMBED_FIELDS = {
    "batch_size": Field(_positive_int, default=32),
    "dimensions": Field(_positive_int),
    "query_prefix": Field(lambda value: isinstance(value, str)),
    "document_prefix": Field(lambda value: isinstance(value, str)),
    "max_input_chars": Field(_positive_int, default=4000),
}
_OPENAI_CHAT_FIELDS = {"json_mode": Field(lambda value: value in ("auto", "prompt"), default="auto")}
_COMMAND_FIELDS = {
    "argv": Field(_argv, required=True, scalar=False),
    "timeout_s": Field(_positive_number, default=600),
    "max_concurrency": Field(_positive_int, default=1),
    "output_field": Field(_nonempty),
}
_EMBED_COMMAND_ERROR = "models.embed does not accept command"
_LAYER_DEFAULTS = LayerSettings()
# D-15: whole numbers (bool is refused) with a lower bound per key; the defaults live
# only in LayerSettings (D-01).
LAYER_FIELDS = {
    name: Field(lambda value, low=low: type(value) is int and value >= low,
                default=getattr(_LAYER_DEFAULTS, name))
    for name, low in (
        ("window_max_tokens", 50),
        ("overlap_max_tokens", 0),
        ("segment_max_windows", 6),
    )
}


def _suffixes(value: Any) -> bool:
    return (
        isinstance(value, list)
        and bool(value)
        and all(isinstance(item, str) and _SUFFIX.fullmatch(item) for item in value)
    )


def _drive_ids(value: Any) -> bool:
    return (
        isinstance(value, list)
        and bool(value)
        and all(isinstance(item, str) and DRIVE_ID.fullmatch(item) for item in value)
    )


def _env_name(value: Any) -> bool:
    return isinstance(value, str) and bool(_ENV_NAME.fullmatch(value))


SOURCE_COMMON_FIELDS = {
    "format": Field(_nonempty),
    "suffixes": Field(_suffixes, default=DEFAULT_SUFFIXES, scalar=False),
}
SOURCE_TYPE_FIELDS = {
    "folder": {"path": Field(_nonempty, required=True)},
    "gdrive": {
        "folder_ids": Field(_drive_ids, required=True, scalar=False),
        # Names the variable that holds the key-file path; it is a credential (CFG-003).
        "credentials_env": Field(_env_name, required=True),
    },
}
SOURCE_TYPES = tuple(SOURCE_TYPE_FIELDS)


def source_fields(source_type: Any) -> dict[str, Field]:
    """Return the option schema of a source type, or every source field for an unknown type."""
    # Tuple membership, so an unhashable raw value counts as an unknown type.
    if source_type in SOURCE_TYPES:
        return SOURCE_COMMON_FIELDS | SOURCE_TYPE_FIELDS[source_type]
    fields = SOURCE_COMMON_FIELDS.copy()
    for type_fields in SOURCE_TYPE_FIELDS.values():
        fields.update(type_fields)
    return fields


def provider_fields(role: str, provider: str) -> dict[str, Field]:
    """Return the option schema for a supported provider and role."""
    if provider == "openai":
        specific = _OPENAI_EMBED_FIELDS if role == "embed" else _OPENAI_CHAT_FIELDS
        return _OPENAI_FIELDS | specific
    if provider == "command" and role != "embed":
        return _COMMAND_FIELDS.copy()
    return {}


def _providers(role: str) -> tuple[str, ...]:
    if role == "translate":
        return ("local", "openai", "command")
    return ("model2vec", "hash", "openai", "off") if role == "embed" else ("openai", "command", "off")


def _role_fields(role: str) -> dict[str, Field]:
    fields = {}
    for provider in _providers(role):
        fields.update(provider_fields(role, provider))
    return fields


@dataclass(frozen=True)
class RoleConfig:
    provider: str | None
    options: dict[str, Any] = field(default_factory=dict)

    @property
    def env_names(self) -> tuple[str, ...]:
        return tuple(value for key, value in self.options.items() if key.endswith("_env"))


@dataclass(frozen=True)
class SourceConfig:
    """One named entry of the `sources` section (SRC-001)."""

    name: str
    type: str | None
    options: dict[str, Any] = field(default_factory=dict)

    @property
    def path(self) -> str | None:
        return self.options.get("path")

    @property
    def format(self) -> str | None:
        return self.options.get("format")

    @property
    def suffixes(self) -> tuple[str, ...]:
        return tuple(self.options.get("suffixes", DEFAULT_SUFFIXES))

    @property
    def folder_ids(self) -> tuple[str, ...]:
        return tuple(self.options.get("folder_ids", ()))

    @property
    def credentials_env(self) -> str | None:
        return self.options.get("credentials_env")


@dataclass(frozen=True)
class CollectionConfig:
    """One named entry of the `collections` section (D-04)."""

    name: str
    description: str | None = None


@dataclass(frozen=True)
class RoutingRule:
    """One entry of `routing.rules`, numbered from 1 in file order (D-05)."""

    number: int
    action: str
    collection: str | None = None
    source: str | None = None
    folder: str | None = None
    name: re.Pattern[str] | None = None
    participants: re.Pattern[str] | None = None
    keywords: re.Pattern[str] | None = None


CLASSIFY_THRESHOLD_DEFAULT = 0.8


@dataclass(frozen=True)
class RoutingConfig:
    rules: tuple[RoutingRule, ...] = ()
    # COL-002: the least score that routes a file to its best collection.
    classify_threshold: float = CLASSIFY_THRESHOLD_DEFAULT


@dataclass(frozen=True)
class DuplicateSettings:
    """The `duplicates` section (D-06): link, review band and primary order (COL-004, COL-005)."""

    threshold: float = 0.5
    review_threshold: float = 0.3
    source_priority: tuple[str, ...] = ()


@dataclass(frozen=True)
class EnrichSettings:
    max_calls: int | None = None
    max_tokens: int | None = None


@dataclass(frozen=True)
class AnswerSettings:
    retrieve_k: int = 20
    context_k: int = 8
    max_context_tokens: int = 6000
    rerank: str = "off"
    support_check: bool = False
    support_threshold: float = 0.5
    min_similarity: float | None = None
    min_relevance: float = 0.5


@dataclass(frozen=True)
class SearchSettings:
    fusion: str = "convex"
    keyword_weight: float = 0.5


@dataclass(frozen=True)
class ServerSettings:
    allowed_hosts: tuple[str, ...] = ("127.0.0.1:*", "localhost:*")
    allowed_origins: tuple[str, ...] = ()


@dataclass(frozen=True)
class AuditSettings:
    log_queries: bool = False


def _host_pattern(value: str) -> bool:
    match = re.fullmatch(r"(\[[^\]]+\]|[a-zA-Z0-9._-]+)(?::(\*|[0-9]{1,5}))?", value)
    if not match:
        return False
    host, port = match.groups()
    if host.startswith("["):
        try:
            ipaddress.IPv6Address(host[1:-1])
        except ValueError:
            return False
    return port in (None, "*") or 1 <= int(port) <= 65535


SECTION_FIELDS = {
    "search": {
        "fusion": Field(lambda value: value in ("rrf", "convex")),
        "keyword_weight": Field(_fraction),
    },
    "language": {"mode": Field(lambda value: value in ("english", "multilingual"))},
    "answer": {
        "retrieve_k": Field(_positive_int),
        "context_k": Field(_positive_int),
        "max_context_tokens": Field(_positive_int),
        "rerank": Field(lambda value: value in ("off", "classify", "local")),
        "support_check": Field(lambda value: type(value) is bool or value in ("on", "off")),
        "support_threshold": Field(_fraction),
        "min_similarity": Field(
            lambda value: value is None or value == "off"
            or (type(value) in (float, int) and -1 <= value <= 1)
        ),
        "min_relevance": Field(_fraction),
    },
    "server": {
        "allowed_hosts": Field(
            lambda value: isinstance(value, list)
            and all(isinstance(item, str) and _host_pattern(item) for item in value),
            scalar=False,
        ),
        "allowed_origins": Field(
            lambda value: isinstance(value, list) and all(map(_nonempty, value)),
            scalar=False,
        ),
    },
    "audit": {"log_queries": Field(lambda value: type(value) is bool)},
    "limits": {
        "max_file_mb": Field(_positive_int),
        "max_unpacked_mb": Field(_positive_int),
        "max_json_depth": Field(_positive_int),
        "max_line_chars": Field(_positive_int),
        "max_results": Field(_positive_int),
        "max_response_chars": Field(_positive_int),
        "timeout_s": Field(_positive_number),
        "requests_per_minute": Field(lambda value: value is None or _positive_int(value)),
    },
}


@dataclass(frozen=True)
class Config:
    models: dict[str, RoleConfig]
    credential_names: frozenset[str]
    diagnostic_credential_names: frozenset[str]
    data_dir: Path = Path(DATA_DIR_DEFAULT)
    sources: dict[str, SourceConfig] = field(default_factory=dict)
    layers: LayerSettings = field(default_factory=LayerSettings)
    index_dir: Path = Path(INDEX_DIR_DEFAULT)
    collections: dict[str, CollectionConfig] = field(default_factory=dict)
    routing: RoutingConfig = field(default_factory=RoutingConfig)
    duplicates: DuplicateSettings = field(default_factory=DuplicateSettings)
    limits: Limits = field(default_factory=Limits)
    enrich: EnrichSettings = field(default_factory=EnrichSettings)
    answer: AnswerSettings = field(default_factory=AnswerSettings)
    server: ServerSettings = field(default_factory=ServerSettings)
    audit: AuditSettings = field(default_factory=AuditSettings)
    language_mode: str = "english"
    mode_explicit: bool = False
    search: SearchSettings = field(default_factory=SearchSettings)
    implicit_embed: bool = False
    index_dir_explicit: bool = False

    @property
    def uses_default_embedder(self) -> bool:
        return self.implicit_embed and (
            self.embedder_env_is_credential or "MNV_EMBEDDER" not in os.environ
        )

    @property
    def requested_mode(self) -> str | None:
        return self.language_mode if self.mode_explicit else None

    @property
    def embedder_env_is_credential(self) -> bool:
        return "MNV_EMBEDDER" in self.diagnostic_credential_names

    def missing_environment(self, environ: Mapping[str, str]) -> list[tuple[str, str]]:
        """Return (config path, variable) for each named variable that is not set."""
        models = [
            (Diagnostic(f"models.{role}"), name)
            for role, declaration in self.models.items()
            for name in declaration.env_names
            if name not in environ
        ]
        sources = [
            (Diagnostic("sources.{}", source), variable)
            for source in sorted(self.sources)
            for key, variable in self.sources[source].options.items()
            if key.endswith("_env") and variable not in environ
        ]
        return models + sources

    def validate_complete(self) -> None:
        """Require the provider and its mandatory options before use."""
        for role, declaration in self.models.items():
            if declaration.provider is None:
                raise ConfigError(Diagnostic("missing required key models.{}.type", Diagnostic(role)))
            for name, description in provider_fields(role, declaration.provider).items():
                if description.required and name not in declaration.options:
                    raise ConfigError(Diagnostic("missing required key models.{}.{}", Diagnostic(role), Diagnostic(name)))

    def validate_sources(self, names: Collection[str] | None = None) -> None:
        """Require the type, the mandatory options and a reader name in `format` (SRC-005).

        Checks each named source (default: all) before any of its files is read.
        """
        for name in sorted(self.sources if names is None else names):
            source = self.sources[name]
            if source.type is None:
                raise ConfigError(Diagnostic("missing required key sources.{}.type", name))
            for key, description in source_fields(source.type).items():
                if description.required and key not in source.options:
                    raise ConfigError(Diagnostic("missing required key sources.{}.{}", name, Diagnostic(key)))
            if source.format is not None and source.format not in READERS:
                raise ConfigError(
                    Diagnostic("sources.{}.format has an invalid value: expected one of {}", name, Diagnostic(', '.join(READERS)))
                )


def _parse_yaml(text: str, context: str) -> Any:
    try:
        return yaml.load(text, Loader=_ConfigLoader)
    except (yaml.YAMLError, ValueError, LookupError, AttributeError, OverflowError, RecursionError) as exc:
        mark = getattr(exc, "problem_mark", None)
        location = Diagnostic(" at line {}, column {}", mark.line + 1, mark.column + 1) if mark else ""
        raise ConfigError(Diagnostic("invalid {}{}", context, location)) from None


def _read_config(path: Path, *, missing_ok: bool = False) -> dict:
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        if missing_ok:
            return {}
        raise ConfigError(Diagnostic("cannot read configuration file")) from None
    except UnicodeError:
        raise ConfigError(Diagnostic("configuration file must be UTF-8")) from None
    except (OSError, ValueError):
        raise ConfigError(Diagnostic("cannot read configuration file")) from None

    document = _parse_yaml(text, Diagnostic("configuration YAML"))
    if document is None:
        return {}
    if not isinstance(document, dict):
        raise ConfigError(Diagnostic("expected a configuration mapping"))
    return document


def credential_values(names: frozenset[str], environ: Mapping[str, str]) -> set[str]:
    return {environ[name] for name in names if environ.get(name)}


def contains_credential(text: str, secrets: Collection[str]) -> bool:
    return any(secret in text for secret in secrets)


def _escape_diagnostic(text: str) -> str:
    return "".join(char if char.isprintable() else repr(char)[1:-1] for char in text)


def redaction_markers(secrets: Collection[str]) -> Iterator[str]:
    for marker in ("<redacted>", "<hidden>", "***"):
        if not contains_credential(marker, secrets):
            yield marker


def redaction_marker(secrets: Collection[str]) -> str:
    return next(redaction_markers(secrets), "")


def redact_diagnostic(text: str, secrets: Collection[str], *, fixed_prefix: int = 0) -> str:
    def matches(value: str) -> bool:
        position = text.rfind(value)
        return position >= 0 and position + len(value) > fixed_prefix

    if any(matches(secret) for secret in secrets):
        return redaction_marker(secrets)
    # Argument parsers and exception messages may show repr() of a value.
    for secret in secrets:
        escaped = _escape_diagnostic(secret.replace("\\", "\\\\"))
        forms = (escaped, escaped.replace("'", r"\'"), escaped.replace('"', r'\"'))
        if any(matches(form) for form in forms):
            return redaction_marker(secrets)
    return text


def _key_path(parent: str, key: Any, secrets: Collection[str] = ()) -> str:
    name = key
    if isinstance(key, _YamlScalarKey):
        name = key.spelling
        try:
            value = (
                key.value.decode("utf-8", errors="surrogateescape")
                if isinstance(key.value, bytes)
                else str(key.value)
            )
        except ValueError:
            # Compare the exact decimal spelling only when it could expose a secret.
            # Decimal accepts large integers without the int-to-string digit limit.
            numeric_secrets = {
                secret for secret in secrets
                if re.fullmatch(r"-?[0-9]+", secret)
                and (key.value < 0 or not secret.startswith("-"))
            }
            if numeric_secrets and contains_credential(str(Decimal(key.value)), numeric_secrets):
                return redaction_marker(secrets)
        else:
            # A spelling such as hexadecimal or base64 may encode a credential.
            if contains_credential(value, secrets):
                return redaction_marker(secrets)
    if isinstance(name, str):
        # Check the complete path for credentials that span the separator.
        # Only a match wholly inside a fixed schema label is safe to display.
        fixed_prefix = 0
        if isinstance(parent, Diagnostic):
            fixed_prefix = len(parent.template.partition("{}")[0])
        spelling = _escape_diagnostic(name.replace("\\", "\\\\"))
        for part in (name, spelling):
            path = f"{parent}.{part}" if parent else part
            if redact_diagnostic(path, secrets, fixed_prefix=fixed_prefix) != path:
                return redaction_marker(secrets)
        if name:
            return Diagnostic("{}.{}", parent, spelling) if parent else spelling
    return Diagnostic("{}.<invalid key>", parent) if parent else "<invalid key>"



def _file_models(document: dict, secrets: set[str]) -> dict:
    for name in document:
        if name not in (
            "models", "data_dir", "sources", "layers", "index_dir", "collections", "routing",
            "duplicates", "enrich", *SECTION_FIELDS,
        ):
            key = _key_path("", name, secrets)
            raise ConfigError(Diagnostic("unknown key {}", key))
    if "models" not in document:
        return {"embed": {"type": ROLE_DEFAULTS["embed"]}}
    models = document["models"]
    if not isinstance(models, dict):
        raise ConfigError(Diagnostic("models must be a mapping"))

    for role, declaration in models.items():
        if role not in ROLE_DEFAULTS:
            key = _key_path(Diagnostic("models"), role, secrets)
            raise ConfigError(Diagnostic("unknown key {}", key))
        path = Diagnostic(f"models.{role}")
        if not isinstance(declaration, dict):
            continue
        provider = expand_preset(role, declaration).get("type")
        fields = (
            provider_fields(role, provider) if provider in _providers(role) else _role_fields(role)
        )
        for name in declaration:
            if name != "type" and name not in fields:
                if role == "embed" and provider == "command" and name in _COMMAND_FIELDS:
                    raise ConfigError(Diagnostic(_EMBED_COMMAND_ERROR))
                key = _key_path(path, name, secrets)
                raise ConfigError(Diagnostic("unknown key {}", key))
    return models.copy()


def _check_source_keys(name: str, declaration: dict, secrets: Collection[str]) -> None:
    path = Diagnostic("sources.{}", name)
    source_type = declaration.get("type")
    if "type" in declaration and source_type not in SOURCE_TYPES:
        raise ConfigError(Diagnostic("{}.type has an invalid type", path))
    fields = source_fields(source_type)
    for key in declaration:
        if key != "type" and key not in fields:
            raise ConfigError(Diagnostic("unknown key {}", _key_path(path, key, secrets)))


def _file_sources(document: dict, secrets: set[str]) -> dict:
    """Check the shape and keys of `data_dir` and `sources`, and return their raw values."""
    declared = document.get("sources", {})
    if not isinstance(declared, dict):
        raise ConfigError(Diagnostic("sources must be a mapping"))

    sources = {}
    for name, declaration in declared.items():
        # A valid name reaches later diagnostics, so it must not hold a credential.
        if (
            not isinstance(name, str)
            or not SOURCE_NAME.fullmatch(name)
            or contains_credential(name, secrets)
        ):
            raise ConfigError(Diagnostic("invalid source name {}", _key_path(Diagnostic("sources"), name, secrets)))
        if not isinstance(declaration, dict):
            raise ConfigError(Diagnostic("sources.{} must be a mapping", name))
        _check_source_keys(name, declaration, secrets)
        sources[name] = declaration.copy()
    return {
        "data_dir": document.get("data_dir", DATA_DIR_DEFAULT),
        "sources": sources,
        "layers": _file_layers(document, secrets),
        "index_dir": document.get("index_dir", INDEX_DIR_DEFAULT),
        "collections": _file_collections(document, secrets),
        "routing": _file_routing(document, secrets),
        "duplicates": _file_duplicates(document, secrets),
        **{section: _file_section(document, section, secrets) for section in SECTION_FIELDS},
        "enrich": _file_enrich(document, secrets),
    }


def _file_collections(document: dict, secrets: set[str]) -> dict:
    """Check the shape, names and keys of `collections` (D-04), and return its raw values."""
    declared = document.get("collections", {})
    if not isinstance(declared, dict):
        raise ConfigError(Diagnostic("collections must be a mapping"))
    collections = {}
    for name, declaration in declared.items():
        # The name becomes a folder under index_dir and reaches later diagnostics.
        if (
            not isinstance(name, str)
            or not COLLECTION_NAME.fullmatch(name)
            or contains_credential(name, secrets)
        ):
            raise ConfigError(
                Diagnostic("invalid collection name {}", _key_path(Diagnostic("collections"), name, secrets))
            )
        if declaration is None:
            declaration = {}
        if not isinstance(declaration, dict):
            raise ConfigError(Diagnostic("collections.{} must be a mapping", name))
        for key in declaration:
            if key != "description":
                path = _key_path(Diagnostic("collections.{}", name), key, secrets)
                raise ConfigError(Diagnostic("unknown key {}", path))
        collections[name] = declaration.copy()
    return collections


def _file_routing(document: dict, secrets: set[str]) -> dict:
    """Check the shape and keys of `routing` and each rule (D-05), and return its raw values."""
    declared = document.get("routing", {})
    if not isinstance(declared, dict):
        raise ConfigError(Diagnostic("routing must be a mapping"))
    for key in declared:
        if key not in ("rules", "classify_threshold"):
            raise ConfigError(Diagnostic("unknown key {}", _key_path(Diagnostic("routing"), key, secrets)))
    rules = declared.get("rules", [])
    if not isinstance(rules, list):
        raise ConfigError(Diagnostic("routing.rules must be a list"))
    for number, rule in enumerate(rules, 1):
        path = Diagnostic(f"routing.rules[{number}]")
        if not isinstance(rule, dict):
            raise ConfigError(Diagnostic("{} must be a mapping", path))
        for key in rule:
            if key not in RULE_CONDITIONS and key not in RULE_ACTIONS:
                raise ConfigError(Diagnostic("unknown key {}", _key_path(path, key, secrets)))
    routing = {"rules": [rule.copy() for rule in rules]}
    if "classify_threshold" in declared:
        routing["classify_threshold"] = declared["classify_threshold"]
    return routing


def _file_duplicates(document: dict, secrets: set[str]) -> dict:
    """Check the shape and keys of `duplicates` (D-06), and return its raw values."""
    declared = document.get("duplicates", {})
    if not isinstance(declared, dict):
        raise ConfigError(Diagnostic("duplicates must be a mapping"))
    for key in declared:
        if key not in DUPLICATE_KEYS:
            raise ConfigError(Diagnostic("unknown key {}", _key_path(Diagnostic("duplicates"), key, secrets)))
    return declared.copy()


def _file_section(document: dict, section: str, secrets: set[str]) -> dict:
    declared = document.get(section, {})
    if not isinstance(declared, dict):
        raise ConfigError(Diagnostic("{} must be a mapping", Diagnostic(section)))
    for key in declared:
        if key not in SECTION_FIELDS[section]:
            raise ConfigError(Diagnostic("unknown key {}", _key_path(Diagnostic(section), key, secrets)))
    return declared.copy()


def _validate_sections(settings: dict) -> None:
    for section, fields in SECTION_FIELDS.items():
        for key, value in settings[section].items():
            description = fields[key]
            if not description.accepts(value):
                raise ConfigError(Diagnostic("{}.{} has an invalid value", Diagnostic(section), Diagnostic(key)))
            if not description.scalar:
                settings[section][key] = tuple(value)
    answer = settings["answer"]
    if answer.get("support_check") in ("on", "off"):
        answer["support_check"] = answer["support_check"] == "on"
    if answer.get("min_similarity") == "off":
        answer["min_similarity"] = None


def _file_enrich(document: dict, secrets: set[str]) -> dict:
    declared = document.get("enrich", {})
    if not isinstance(declared, dict):
        raise ConfigError(Diagnostic("enrich must be a mapping"))
    for key in declared:
        if key not in ENRICH_KEYS:
            raise ConfigError(Diagnostic("unknown key {}", _key_path(Diagnostic("enrich"), key, secrets)))
    return declared.copy()


def _build_enrich(raw: dict) -> EnrichSettings:
    for key, value in raw.items():
        if value is not None and (type(value) is not int or value < 0):
            raise ConfigError(Diagnostic("enrich.{} has an invalid value", Diagnostic(key)))
    return EnrichSettings(**raw)


def _file_layers(document: dict, secrets: set[str]) -> dict:
    """Check the shape and keys of `layers`, and return its raw values."""
    declared = document.get("layers", {})
    if not isinstance(declared, dict):
        raise ConfigError(Diagnostic("layers must be a mapping"))
    for key in declared:
        if key not in LAYER_FIELDS:
            raise ConfigError(Diagnostic("unknown key {}", _key_path(Diagnostic("layers"), key, secrets)))
    return declared.copy()


def _build_layers(raw: dict) -> LayerSettings:
    """Check merged `layers` values (D-15): each key's own rule, then the cross-field rule."""
    values = {name: description.default for name, description in LAYER_FIELDS.items()}
    values.update(raw)
    for name, description in LAYER_FIELDS.items():
        if not description.accepts(values[name]):
            raise ConfigError(Diagnostic("layers.{} has an invalid value", Diagnostic(name)))
    if values["overlap_max_tokens"] >= values["window_max_tokens"]:
        raise ConfigError(Diagnostic("layers.overlap_max_tokens has an invalid value"))
    return LayerSettings(**values)


def _build_duplicates(raw: dict) -> DuplicateSettings:
    """Check merged `duplicates` values (D-06): each key, then review_threshold <= threshold."""
    defaults = DuplicateSettings()
    threshold = raw.get("threshold", defaults.threshold)
    review_threshold = raw.get("review_threshold", defaults.review_threshold)
    for key, value in (("threshold", threshold), ("review_threshold", review_threshold)):
        if not _fraction(value):
            raise ConfigError(Diagnostic("duplicates.{} has an invalid value", Diagnostic(key)))
    if review_threshold > threshold:
        raise ConfigError(Diagnostic("duplicates.review_threshold has an invalid value"))
    # Source names, not configured sources only: uploads use the source `upload`.
    priority = raw.get("source_priority", list(defaults.source_priority))
    if (
        not isinstance(priority, list)
        or not all(isinstance(name, str) and SOURCE_NAME.fullmatch(name) for name in priority)
        or len(set(priority)) != len(priority)
    ):
        raise ConfigError(Diagnostic("duplicates.source_priority has an invalid value"))
    return DuplicateSettings(float(threshold), float(review_threshold), tuple(priority))


def _build_sources(raw: dict, secrets: set[str]) -> tuple[Path, dict[str, SourceConfig]]:
    """Check values and apply defaults once file values and overrides are merged."""
    data_dir = raw["data_dir"]
    if not _nonempty(data_dir):
        raise ConfigError(Diagnostic("data_dir has an invalid value"))

    sources = {}
    for name, declaration in raw["sources"].items():
        # An override may change the type, so the keys are checked again.
        _check_source_keys(name, declaration, secrets)
        path = Diagnostic("sources.{}", name)
        source_type = declaration.get("type")
        fields = source_fields(source_type)
        options = {
            key: description.default for key, description in fields.items()
            if source_type is not None and description.default is not None
        }
        for key, value in declaration.items():
            if key == "type":
                continue
            if not fields[key].accepts(value):
                raise ConfigError(Diagnostic("{}.{} has an invalid value", path, Diagnostic(key)))
            options[key] = tuple(value) if isinstance(value, list) else value
        sources[name] = SourceConfig(name, source_type, options)
    return Path(data_dir), sources


def _build_collections(raw: dict, secrets: set[str]) -> dict[str, CollectionConfig]:
    """Check merged collection values; names were checked when the file was read."""
    collections = {}
    for name, declaration in raw.items():
        description = declaration.get("description")
        if "description" in declaration and not _nonempty(description):
            raise ConfigError(Diagnostic("collections.{}.description has an invalid value", name))
        collections[name] = CollectionConfig(name, description)
    return collections


def _build_rule(
    number: int, declaration: dict, collections: Mapping[str, CollectionConfig]
) -> RoutingRule:
    """Check one rule (D-05). Messages name the rule number and never quote a value."""
    path = Diagnostic(f"routing.rules[{number}]")
    actions = [key for key in RULE_ACTIONS if key in declaration]
    if len(actions) != 1:
        raise ConfigError(Diagnostic("{} needs exactly one of {}", path, Diagnostic(', '.join(RULE_ACTIONS))))
    action = actions[0]
    conditions = [key for key in RULE_CONDITIONS if key in declaration]
    if not conditions:
        raise ConfigError(Diagnostic("{} needs at least one condition", path))
    collection = None
    if action == "collection":
        collection = declaration["collection"]
        if not isinstance(collection, str) or collection not in collections:
            raise ConfigError(Diagnostic("{}.collection names an unknown collection", path))
    elif declaration[action] is not True:
        raise ConfigError(Diagnostic("{}.{} has an invalid value", path, Diagnostic(action)))
    values: dict[str, Any] = {}
    for key in conditions:
        value = declaration[key]
        if not _nonempty(value):
            raise ConfigError(Diagnostic("{}.{} has an invalid value", path, Diagnostic(key)))
        if key in RULE_PATTERNS:
            try:
                value = re.compile(value, re.IGNORECASE)
            except (re.error, RecursionError, OverflowError):
                raise ConfigError(Diagnostic("{}.{} has an invalid value", path, Diagnostic(key))) from None
        values[key] = value
    return RoutingRule(number, action, collection, **values)


def _build_routing(
    raw: dict, collections: Mapping[str, CollectionConfig], secrets: set[str]
) -> RoutingConfig:
    """Build the rules in file order; no message quotes a value or a pattern (D-05)."""
    threshold = raw.get("classify_threshold", CLASSIFY_THRESHOLD_DEFAULT)
    if not _fraction(threshold):
        raise ConfigError(Diagnostic("routing.classify_threshold has an invalid value"))
    return RoutingConfig(
        tuple(
            _build_rule(number, declaration, collections)
            for number, declaration in enumerate(raw["rules"], 1)
        ),
        float(threshold),
    )


def _declared_credentials(models: dict, sources: dict) -> frozenset[str]:
    names = set()
    for role in ROLE_DEFAULTS:
        declaration = models.get(role)
        if not isinstance(declaration, dict):
            continue
        declaration = expand_preset(role, declaration)
        provider = declaration.get("type")
        fields = (
            provider_fields(role, provider) if provider in _providers(role) else _role_fields(role)
        )
        for key, description in fields.items():
            if key.endswith("_env") and description.accepts(declaration.get(key)):
                names.add(declaration[key])
    for declaration in sources.values():
        if not isinstance(declaration, dict):
            continue
        # An unknown or missing type gets every source field, like a role without a provider.
        for key, description in source_fields(declaration.get("type")).items():
            if key.endswith("_env") and description.accepts(declaration.get(key)):
                names.add(declaration[key])
    return frozenset(names)


def _set_override(models: dict, role: str, key: str | None, value: Any) -> None:
    if key is None:
        models[role] = value
        return
    declaration = models.get(role)
    options = declaration.copy() if isinstance(declaration, dict) else {}
    options[key] = value
    models[role] = options


def _reference_scalar(raw: str) -> str | None:
    """Probe a possible reference without constructing a YAML value or reporting errors."""
    try:
        node = yaml.compose(raw, Loader=_ConfigLoader)
    except (yaml.YAMLError, RecursionError):
        return None
    if isinstance(node, yaml.ScalarNode) and node.tag == _ConfigLoader.DEFAULT_SCALAR_TAG:
        return node.value
    return None


def _credential_metadata(name: str) -> tuple[str, str, str | None] | None:
    """Return (section, entry, key) for an override that can change a credential reference."""
    parts = name[4:].lower().split("__")
    if parts[0] == "models" and len(parts) in (2, 3) and parts[1] in ROLE_DEFAULTS:
        role = parts[1]
        key = parts[2] if len(parts) == 3 else None
        if key in (None, "type") or (key.endswith("_env") and key in _role_fields(role)):
            return "models", role, key
    if parts[0] == "sources" and len(parts) == 3 and SOURCE_NAME.fullmatch(parts[1]):
        key = parts[2]
        if key == "type" or (key.endswith("_env") and key in source_fields(None)):
            return "sources", parts[1], key
    return None


def _resolve_credentials(
    models: dict, sources: dict, overrides: list[str], environ: Mapping[str, str]
) -> tuple[frozenset[str], frozenset[str]]:
    metadata = {}
    for name in overrides:
        entry = _credential_metadata(name)
        if entry is not None:
            metadata[name] = entry

    file_names = _declared_credentials(models, sources)
    metadata_names = frozenset(metadata)
    candidates: dict[str, str | None] = {}

    def candidate(name: str) -> str | None:
        if name not in candidates:
            candidates[name] = _reference_scalar(environ[name])
        return candidates[name]

    def replay(reserved: frozenset[str]) -> tuple[frozenset[str], frozenset[str]]:
        preview = {"models": models.copy(), "sources": sources.copy()}
        diagnostic_names = set(file_names)
        for name, (section, entry, key) in metadata.items():
            if name in reserved:
                continue
            value = candidate(name)
            if value is not None:
                _set_override(preview[section], entry, key, value)
                if key is not None and key.endswith("_env") and _ENV_NAME.fullmatch(value):
                    diagnostic_names.add(value)
        effective = _declared_credentials(preview["models"], preview["sources"])
        return effective, effective | diagnostic_names

    # Only reserved names which could change metadata affect the next replay.
    reserved = file_names & metadata_names
    seen = set()
    while reserved not in seen:
        seen.add(reserved)
        effective, diagnostic_names = replay(reserved)
        if effective & metadata_names == reserved:
            return effective, diagnostic_names
        reserved = effective & metadata_names

    # A replay can oscillate outside a valid solution. Check the possible
    # ownership sets, bounded by the number of credential fields in the schema.
    possible = file_names | {
        candidate(name)
        for name, (_, _, key) in metadata.items()
        if key is not None and key.endswith("_env")
    }
    claimable = sorted(possible & metadata_names)
    source_names = set(sources) | {
        entry for section, entry, _ in metadata.values() if section == "sources"
    }
    slots = sum(
        key.endswith("_env") for role in ROLE_DEFAULTS for key in _role_fields(role)
    ) + len(source_names) * sum(key.endswith("_env") for key in source_fields(None))
    resolved = None
    for size in range(min(slots, len(claimable)) + 1):
        for claims in combinations(claimable, size):
            reserved = frozenset(claims)
            effective, diagnostic_names = replay(reserved)
            if effective & metadata_names != reserved:
                continue
            if resolved is not None:
                raise ConfigError(Diagnostic("ambiguous credential references in environment overrides"))
            resolved = effective, diagnostic_names
    if resolved is None:
        raise ConfigError(Diagnostic("ambiguous credential references in environment overrides"))
    return resolved


def _scalar_override(raw: str, path: str) -> Any:
    value = _parse_yaml(raw, Diagnostic("YAML scalar for {}", path))
    if type(value) not in (str, int, float, bool, type(None)):
        raise ConfigError(Diagnostic("{} must be a YAML scalar", path))
    return value


def _model_override(parts: list[str], path: str) -> tuple[str, str | None]:
    if len(parts) not in (2, 3) or parts[1] not in ROLE_DEFAULTS:
        raise ConfigError(Diagnostic("unknown key {}", path))
    role = parts[1]
    key = parts[2] if len(parts) == 3 else None
    if key not in (None, "type"):
        description = _role_fields(role).get(key)
        if description is None:
            raise ConfigError(Diagnostic("unknown key {}", path))
        if not description.scalar:
            raise ConfigError(Diagnostic("{} does not accept a scalar override", path))
    return role, key


def _source_override(parts: list[str], path: str, source_path: str) -> tuple[str, str]:
    if len(parts) == 1:
        raise ConfigError(Diagnostic("{} does not accept a scalar override", path))
    name = parts[1]
    if not SOURCE_NAME.fullmatch(name):
        raise ConfigError(Diagnostic("invalid source name {}", source_path))
    if len(parts) == 2:
        raise ConfigError(Diagnostic("{} does not accept a scalar override", path))
    if len(parts) != 3:
        raise ConfigError(Diagnostic("unknown key {}", path))
    key = parts[2]
    if key != "type":
        # Every source field: a type override may follow this one in name order.
        description = source_fields(None).get(key)
        if description is None:
            raise ConfigError(Diagnostic("unknown key {}", path))
        if not description.scalar:
            raise ConfigError(Diagnostic("{} does not accept a scalar override", path))
    return name, key


def _collection_override(parts: list[str], path: str, collection_path: str, safe: bool) -> str:
    """Check `MNV_COLLECTIONS__<NAME>__DESCRIPTION` like a source override (CFG-001)."""
    if len(parts) == 1:
        raise ConfigError(Diagnostic("{} does not accept a scalar override", path))
    name = parts[1]
    # The name becomes a folder under index_dir and reaches later diagnostics (T-39-11).
    if not safe or not COLLECTION_NAME.fullmatch(name):
        raise ConfigError(Diagnostic("invalid collection name {}", collection_path))
    if len(parts) == 2:
        raise ConfigError(Diagnostic("{} does not accept a scalar override", path))
    if parts[2:] != ["description"]:
        raise ConfigError(Diagnostic("unknown key {}", path))
    return name


def _override_path(parts: list[str], normalized_name: str, normalized_secrets: set[str]) -> str:
    if any(secret in normalized_name for secret in normalized_secrets):
        return redaction_marker(normalized_secrets)
    path = ".".join(_key_path("", part) for part in parts)
    return redact_diagnostic(path, normalized_secrets)


def _apply_overrides(
    models: dict, settings: dict, overrides: list[str], environ: Mapping[str, str],
    credentials: frozenset[str], secrets: set[str],
) -> None:
    # Environment override paths are case-normalized before they are displayed.
    normalized_secrets = {secret.lower() for secret in secrets}
    for name in overrides:
        if name in credentials:
            continue
        normalized_name = name.lower()
        parts = normalized_name[4:].split("__")
        path = _override_path(parts, normalized_name, normalized_secrets)
        if parts[0] == "models":
            role, key = _model_override(parts, path)
            _set_override(models, role, key, _scalar_override(environ[name], path))
        elif parts == ["data_dir"]:
            settings["data_dir"] = _scalar_override(environ[name], path)
        elif parts[0] == "sources":
            source_path = _override_path(parts[:2], normalized_name, normalized_secrets)
            name_parts = parts[1:2]
            if name_parts and _override_path(name_parts, parts[1], normalized_secrets) != parts[1]:
                # A valid name reaches later diagnostics, so it must not hold a credential.
                raise ConfigError(Diagnostic("invalid source name {}", source_path))
            source, key = _source_override(parts, path, source_path)
            value = _scalar_override(environ[name], path)
            _set_override(settings["sources"], source, key, value)
        elif parts[0] == "enrich":
            if len(parts) != 2 or parts[1] not in ENRICH_KEYS:
                raise ConfigError(Diagnostic("unknown key {}", path))
            settings["enrich"][parts[1]] = _scalar_override(environ[name], path)
        elif parts[0] == "layers":
            if len(parts) != 2 or parts[1] not in LAYER_FIELDS:
                raise ConfigError(Diagnostic("unknown key {}", path))
            settings["layers"][parts[1]] = _scalar_override(environ[name], path)
        elif parts == ["index_dir"]:
            settings["index_dir"] = _scalar_override(environ[name], path)
        elif parts[0] in SECTION_FIELDS:
            fields = SECTION_FIELDS[parts[0]]
            if len(parts) != 2 or parts[1] not in fields:
                raise ConfigError(Diagnostic("unknown key {}", path))
            if not fields[parts[1]].scalar:
                raise ConfigError(Diagnostic("{} does not accept a scalar override", path))
            settings[parts[0]][parts[1]] = _scalar_override(environ[name], path)
        elif parts in (["routing", "classify_threshold"], ["duplicates", "threshold"],
                       ["duplicates", "review_threshold"]):
            settings[parts[0]][parts[1]] = _scalar_override(environ[name], path)
        elif parts in (["routing"], ["routing", "rules"], ["duplicates"],
                       ["duplicates", "source_priority"]):
            raise ConfigError(Diagnostic("{} does not accept a scalar override", path))
        elif parts[0] == "collections":
            collection_path = _override_path(parts[:2], normalized_name, normalized_secrets)
            safe = len(parts) < 2 or _override_path(
                parts[1:2], parts[1], normalized_secrets
            ) == parts[1]
            collection = _collection_override(parts, path, collection_path, safe)
            value = _scalar_override(environ[name], path)
            _set_override(settings["collections"], collection, "description", value)
        else:
            raise ConfigError(Diagnostic("unknown key {}", path))


def _build_role(role: str, declaration: Any, secrets: set[str]) -> RoleConfig:
    path = Diagnostic(f"models.{role}")
    if declaration == "off" and role != "translate":
        return RoleConfig("off")
    if not isinstance(declaration, dict):
        raise ConfigError(Diagnostic("{} must be a mapping or off", path))

    name = declaration.get("type")
    if isinstance(name, str) and name in PRESETS:
        if role == "embed" and not PRESETS[name].embeddings:
            raise ConfigError(Diagnostic("{} does not accept {}", path, name))
        declaration = expand_preset(role, declaration)
    provider = declaration.get("type")
    if "type" in declaration and provider not in _providers(role):
        if role == "embed" and provider == "command":
            raise ConfigError(Diagnostic(_EMBED_COMMAND_ERROR))
        raise ConfigError(Diagnostic("{}.type has an invalid provider", path))

    fields = _role_fields(role) if provider is None else provider_fields(role, provider)
    options = {
        name: desc.default for name, desc in fields.items()
        if provider is not None and desc.default is not None
    }
    for name, value in declaration.items():
        if name == "type":
            continue
        if name not in fields:
            key = _key_path(path, name, secrets)
            raise ConfigError(Diagnostic("unknown key {}", key))
        if not fields[name].accepts(value):
            raise ConfigError(Diagnostic("{}.{} has an invalid value", path, Diagnostic(name)))
        options[name] = value
    return RoleConfig(provider, options)


def _diagnostic_config(path: str | Path | None, environ: Mapping[str, str]):
    """Resolve credential references before validating the rest of the configuration."""
    selected = path if path is not None else environ.get("MNV_CONFIG")
    document = (
        _read_config(Path("mnv.yaml"), missing_ok=True)
        if selected is None
        else _read_config(Path(selected))
    )
    declared_models = document.get("models")
    file_models = declared_models if isinstance(declared_models, dict) else {}
    declared_sources = document.get("sources")
    file_sources = declared_sources if isinstance(declared_sources, dict) else {}
    overrides = [
        name for name in sorted(environ)
        if name.startswith("MNV_") and name not in ("MNV_CONFIG", "MNV_EMBEDDER", "MNV_HOME")
    ]
    # Superseded references protect diagnostics and the legacy embedder selector,
    # while only effective references reserve names in the scalar override namespace.
    credentials, diagnostic_names = _resolve_credentials(
        file_models, file_sources, overrides, environ
    )
    secrets = credential_values(diagnostic_names, environ)
    return document, overrides, credentials, diagnostic_names, secrets


def diagnostic_values(path: Path | None) -> set[str]:
    """Collect credentials for early error traces without loading a provider."""
    try:
        return _diagnostic_config(path, os.environ)[-1]
    except ConfigError:
        return set()


def load_config(
    path: str | Path | None = None, *, environ: Mapping[str, str] | None = None,
    require_index_dir: bool = False, diagnostic_secrets: set[str] | None = None,
) -> Config:
    """Load and validate role descriptions without constructing a provider."""
    environ = os.environ if environ is None else environ
    document, overrides, credentials, diagnostic_names, secrets = _diagnostic_config(path, environ)
    if diagnostic_secrets is not None:
        diagnostic_secrets.update(secrets)
    if require_index_dir and "index_dir" not in document:
        raise ConfigError(Diagnostic("missing required key index_dir"))
    models = _file_models(document, secrets)
    settings = _file_sources(document, secrets)
    _apply_overrides(models, settings, overrides, environ, credentials, secrets)
    models.setdefault("translate", {"type": ROLE_DEFAULTS["translate"]})
    roles = {role: _build_role(role, models.get(role, "off"), secrets) for role in ROLE_DEFAULTS}
    data_dir, sources = _build_sources(settings, secrets)
    layers = _build_layers(settings["layers"])
    index_dir = settings["index_dir"]
    if not _nonempty(index_dir):
        raise ConfigError(Diagnostic("index_dir has an invalid value"))
    collections = _build_collections(settings["collections"], secrets)
    routing = _build_routing(settings["routing"], collections, secrets)
    duplicates = _build_duplicates(settings["duplicates"])
    _validate_sections(settings)
    return Config(
        roles,
        credentials,
        diagnostic_names,
        data_dir=data_dir,
        sources=sources,
        layers=layers,
        index_dir=Path(index_dir),
        index_dir_explicit="index_dir" in document or any(
            name.lower() == "mnv_index_dir" and name not in credentials for name in overrides
        ),
        collections=collections,
        routing=routing,
        duplicates=duplicates,
        limits=Limits(**settings["limits"]),
        server=ServerSettings(**settings["server"]),
        audit=AuditSettings(**settings["audit"]),
        enrich=_build_enrich(settings["enrich"]),
        language_mode=settings["language"].get("mode", "english"),
        mode_explicit="mode" in settings["language"],
        implicit_embed="models" not in document and not any(
            name.upper().startswith("MNV_MODELS__EMBED") for name in overrides
        ),
        search=SearchSettings(**settings["search"]),
        answer=AnswerSettings(**settings["answer"]),
    )
