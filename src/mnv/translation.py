"""Prepare utterances before layer construction and persist completed translations."""

import json
import os
import sys
from collections import Counter
from dataclasses import replace
from functools import cache
from pathlib import Path
from tempfile import NamedTemporaryFile

from py3langid.langid import MODEL_FILE, LanguageIdentifier

from mnv import local_translation, role_chat
from mnv.config import Config, contains_credential, credential_values, provider_fields
from mnv.diagnostics import Diagnostic
from mnv.ingest import Transcript
from mnv.path_checks import PathError, child
from mnv.providers import OpenAIProvider, ProviderError


@cache
def _detector():
    return LanguageIdentifier.from_model_file(MODEL_FILE, norm_probs=True)


def detect(text):
    return _detector().classify(text)


def messages(text, language):
    return [
        {"role": "system", "content": f"Translate from {language} to English. Return only the translation."},
        {"role": "user", "content": text},
    ]


def translate(config: Config, text: str, language: str) -> str:
    role = config.models["translate"]
    if role.provider == "local":
        return local_translation.load_model()(text)
    prompt = messages(text, language)
    if role.provider == "command":
        return role_chat.chat_role_json(config, "translate", prompt, {"type": "string"})
    with OpenAIProvider("translate", role) as client:
        return client.chat(prompt)


def _model(config):
    role = config.models["translate"]
    if role.provider == "local":
        return [local_translation.LOCAL_MODEL_ID, local_translation.LOCAL_REVISION]
    if role.provider == "command":
        return role.options["argv"]
    return role.options["model"]


def _save(path, reply):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        stream.write(reply.encode())
    os.replace(stream.name, path)


def _valid(reply, text):
    return isinstance(reply, str) and bool(reply.strip()) and len(reply) <= 5 * len(text) + 200


class Translations:
    def __init__(self, config: Config, folder: Path, replay=None, record=None):
        self.config = config
        self.folder = folder
        self.recording = None
        if replay or record:
            self.recording = role_chat.Recording(replay or record, record is not None)
        self.secrets = credential_values(config.diagnostic_credential_names, os.environ)
        self.runtime_checked = False
        self.failed = 0
        self.unsupported = Counter()
        self.failed_meetings = set()

    def _reply(self, text, language):
        config = self.config
        role = config.models["translate"]
        if role.provider not in ("local", "openai", "command"):
            raise ProviderError(Diagnostic("set models.translate.type"))
        for name, field in provider_fields("translate", role.provider).items():
            if field.required and name not in role.options:
                raise ProviderError(Diagnostic("set models.translate.{}", Diagnostic(name)))
        model = _model(config)
        prompt = messages(text, language)
        key = role_chat.replay_key("translate", model, prompt)
        recording = self.recording
        if recording is not None:
            if key in recording.replies:
                reply = recording.replies[key]
                if isinstance(reply, str) and contains_credential(reply, self.secrets):
                    raise ProviderError(Diagnostic("translation contains a credential"))
                return reply
            if not recording.record:
                raise ProviderError(Diagnostic("translate replay miss: {}", key))
        cache_identity = [role.provider, role.options.get("base_url"), model]
        if role.provider == "local":
            cache_identity.append(local_translation.ADAPTER_VERSION)
        identity = json.dumps(cache_identity, sort_keys=True)
        cache_key = role_chat.replay_key("translate", identity, prompt)
        try:
            path = child(self.folder.parent, self.folder.name, cache_key)
        except PathError as exc:
            raise ProviderError(Diagnostic("invalid translation cache path: {}", exc)) from exc
        reply = path.read_text(encoding="utf-8") if path.is_file() else None
        cached = _valid(reply, text)
        if not cached:
            if role.provider == "local" and not self.runtime_checked:
                local_translation.check_runtime()
                self.runtime_checked = True
            try:
                reply = translate(config, text, language)
            except ProviderError:
                return None
        if not _valid(reply, text):
            return None
        if contains_credential(reply, self.secrets):
            raise ProviderError(Diagnostic("translation contains a credential"))
        if recording is not None:
            recording.save(key, reply, config)
        if not cached:
            _save(path, reply)
        return reply

    def prepare(self, meetings: dict[str, Transcript]):
        if self.config.language_mode != "english":
            return meetings
        local = self.config.models["translate"].provider == "local"
        pending = []
        prepared = {}
        for name, transcript in meetings.items():
            rows = []
            prepared[name] = replace(transcript, utterances=rows)
            for item in transcript.utterances:
                text = item.text
                language, probability = detect(text)
                rows.append(replace(item, text_original=text, language=language))
                if len(text.split()) < 3 or language == "en" or probability < 0.9:
                    continue
                if local and language not in local_translation.SUPPORTED:
                    self.unsupported[language] += 1
                    continue
                pending.append((name, rows, len(rows) - 1))
        for count, (name, rows, index) in enumerate(pending, 1):
            item = rows[index]
            reply = self._reply(item.text, item.language)
            if _valid(reply, item.text):
                rows[index] = replace(item, text=reply)
            else:
                self.failed += 1
                self.failed_meetings.add(name)
            if count % 100 == 0:
                print(f"Translated {count} utterances, {len(pending) - count} left", file=sys.stderr)
        return prepared

    def summary(self):
        summary = f"translations failed: {self.failed}, unsupported: {sum(self.unsupported.values())}"
        if self.unsupported:
            counts = ", ".join(f"{code}: {count}" for code, count in sorted(self.unsupported.items()))
            summary += f" ({counts})"
        return summary
