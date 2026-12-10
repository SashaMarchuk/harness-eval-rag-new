"""Read model role declarations for configuration inspection."""

from dataclasses import dataclass
from pathlib import Path

import yaml

ROLE_DEFAULTS = {
    "embed": "model2vec",
    "summarize": "off",
    "answer": "off",
    "judge": "off",
    "classify": "off",
}


class ConfigError(Exception):
    """A configuration error safe to report at the command line."""


class _ConfigLoader(yaml.SafeLoader):
    pass


@dataclass(frozen=True)
class RoleConfig:
    provider: str


@dataclass(frozen=True)
class Config:
    models: dict[str, RoleConfig]


def _read_config(path: Path) -> dict:
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, ValueError) as exc:
        raise ConfigError("cannot read configuration file") from exc
    try:
        document = yaml.load(text, Loader=_ConfigLoader)
    except (yaml.YAMLError, ValueError, RecursionError) as exc:
        mark = getattr(exc, "problem_mark", None)
        location = f" at line {mark.line + 1}, column {mark.column + 1}" if mark else ""
        raise ConfigError(f"invalid configuration YAML{location}") from exc
    if document is None:
        return {}
    if not isinstance(document, dict):
        raise ConfigError("expected a configuration mapping")
    return document


def load_config(path: Path | None = None) -> Config:
    """Load role descriptions without constructing a provider."""
    document = _read_config(path) if path is not None else {}
    model_roles = document.get("models")
    if "models" not in document:
        return Config({role: RoleConfig(provider) for role, provider in ROLE_DEFAULTS.items()})
    if not isinstance(model_roles, dict):
        raise ConfigError("models must be a mapping")

    models = {}
    for role in ROLE_DEFAULTS:
        value = model_roles.get(role, "off")
        provider = value.get("type") if isinstance(value, dict) else value
        if not isinstance(provider, str) or provider not in ("hash", "model2vec", "off"):
            raise ConfigError(f"models.{role} has an invalid provider")
        models[role] = RoleConfig(provider)
    return Config(models)
