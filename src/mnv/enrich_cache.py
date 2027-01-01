"""Content-addressed storage for validated enrichment replies."""

import hashlib
import json
import os
import re
import tempfile
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from jsonschema.validators import validator_for

from mnv.config import RoleConfig
from mnv.path_checks import TEMP_PREFIX, child, contained

# Change these when prompt semantics or validation rules change.
PROMPT_VERSION = 1
SCHEMA_VERSION = 2


def digest(value: object) -> str:
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def model_identity(role: RoleConfig) -> str:
    if role.provider == "command":
        identity = [role.provider, role.options["argv"], role.options.get("output_field")]
    else:
        identity = [role.provider, role.options.get("base_url"), role.options.get("model")]
    return digest(identity)


@dataclass(frozen=True)
class CacheKey:
    key: str
    source: str


class EnrichCache:
    def __init__(self, directory: Path, role: RoleConfig):
        self.directory = directory
        self.model = model_identity(role)

    def key(self, source: str, prompt: dict, schema: dict) -> CacheKey:
        return CacheKey(digest([source, prompt, PROMPT_VERSION, SCHEMA_VERSION, schema, self.model]), source)

    def read(self, key: CacheKey, schema: dict, check: Callable[[dict], bool]) -> dict | None:
        return self.read_with_context(key, schema, check)[0]

    def read_with_context(
        self, key: CacheKey, schema: dict, check: Callable[[dict], bool],
    ) -> tuple[dict | None, bool | None]:
        """Return the validated reply and its writer's segment context, if known."""
        try:
            entry = json.loads(child(self.directory, f"{key.key}.json").read_text(encoding="utf-8"))
            if not isinstance(entry, dict) or entry.get("source") != key.source:
                return None, False
            reply = entry.get("reply")
            if not validator_for(schema)(schema).is_valid(reply) or not check(reply):
                return None, False
            return reply, entry.get("multi_segment")
        except (OSError, ValueError, RecursionError):
            return None, False

    def write(self, key: CacheKey, reply: dict, *, owner: str | None = None, multi_segment: bool = False) -> None:
        entry = {"source": key.source, "reply": reply}
        if owner is None:
            entry["multi_segment"] = multi_segment
        if owner is not None:
            # Several transcript revisions or meetings may produce the same summary
            # prompt. Keep their provenance separate from the reusable prompt key.
            try:
                old = json.loads(child(self.directory, f"{key.key}.json").read_text(encoding="utf-8"))
            except (FileNotFoundError, ValueError, RecursionError):
                old = None
            owners = old.get("owners") if isinstance(old, dict) else None
            if not isinstance(owners, list) or not all(isinstance(s, str) for s in owners):
                owners = []
            entry["owners"] = sorted({*owners, owner})
            if entry == old:
                return
        write_entry(self.directory, key.key, entry)

    def prune(self, live_sources: set[str]) -> int:
        removed = 0
        for path in self.directory.glob("*.json"):
            if not re.fullmatch(r"[a-f0-9]{64}", path.stem):
                continue
            try:
                entry = json.loads(contained(self.directory, path).read_text(encoding="utf-8"))
            except (ValueError, RecursionError):
                continue
            source = entry.get("source") if isinstance(entry, dict) else None
            # Unrecognized entries have no proven input identity.
            if isinstance(source, str) and re.fullmatch(r"[a-f0-9]{64}", source):
                owners = entry.get("owners", [source])
                if not isinstance(owners, list) or any(
                    not isinstance(s, str) or s in live_sources for s in owners
                ):
                    continue
                path.unlink()
                removed += 1
        return removed


def write_entry(directory: Path, key: str, entry: dict) -> None:
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=directory,
                                     prefix=TEMP_PREFIX, delete=False) as tmp:
        path = Path(tmp.name)
        try:
            json.dump(entry, tmp, ensure_ascii=True)
            tmp.flush()
            os.fsync(tmp.fileno())
            tmp.close()
            os.replace(path, child(directory, f"{key}.json"))
        finally:
            path.unlink(missing_ok=True)
