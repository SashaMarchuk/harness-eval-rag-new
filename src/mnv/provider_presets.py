"""Defaults for OpenAI-compatible model roles."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Preset:
    base_url: str
    api_key_env: str | None = None
    embeddings: bool = True
    json_mode: str = "auto"


PRESETS = {
    "ollama": Preset("http://localhost:11434/v1"),
    "lmstudio": Preset("http://localhost:1234/v1"),
    "vllm": Preset("http://localhost:8000/v1"),
    "llamacpp": Preset("http://localhost:8080/v1"),
    "openrouter": Preset("https://openrouter.ai/api/v1", "OPENROUTER_API_KEY", embeddings=False),
    "gemini": Preset("https://generativelanguage.googleapis.com/v1beta/openai", "GEMINI_API_KEY"),
    "anthropic": Preset(
        "https://api.anthropic.com/v1", "ANTHROPIC_API_KEY", embeddings=False, json_mode="prompt"
    ),
}


def expand_preset(role: str, declaration: dict) -> dict:
    name = declaration.get("type")
    if not isinstance(name, str) or name not in PRESETS:
        return declaration
    preset = PRESETS[name]
    defaults = {"base_url": preset.base_url}
    if preset.api_key_env:
        defaults["api_key_env"] = preset.api_key_env
    if role != "embed":
        defaults["json_mode"] = preset.json_mode
    return {**defaults, **declaration, "type": "openai"}
