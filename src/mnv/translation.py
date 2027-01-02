"""Prepare utterances before layer construction and persist completed translations."""

import json
import os
import sys
from collections import Counter
from dataclasses import dataclass, replace
from functools import cache
from pathlib import Path
from tempfile import NamedTemporaryFile

import regex
from py3langid.langid import MODEL_FILE, LanguageIdentifier

from mnv import local_translation, role_chat
from mnv.config import Config, RoleConfig, contains_credential, credential_values, provider_fields
from mnv.diagnostics import Diagnostic
from mnv.extras import install_command
from mnv.ingest import Transcript
from mnv.path_checks import TEMP_PREFIX, PathError, child
from mnv.providers import OpenAIProvider, ProviderError
from mnv.read_budget import current_budget


@cache
def _detector():
    return LanguageIdentifier.from_model_file(MODEL_FILE, norm_probs=True)


def detect(text):
    return _detector().classify(text)


def meeting_languages(texts):
    rankings = [_detector().rank(text) for text in texts]
    votes = Counter()
    for ranking in rankings:
        language, probability = ranking[0]
        votes[language] += probability
    threshold = sum(votes.values()) * 0.1
    languages = {"en"} | {code for code, weight in votes.items() if weight >= threshold}
    return [
        ranking[0][0] if ranking[0][1] >= 0.9
        else next(code for code, _ in ranking if code in languages)
        for ranking in rankings
    ]


_SCRIPT_LETTER = regex.compile(
    r"[\p{L}&&[\p{Han}\p{Hiragana}\p{Katakana}\p{Thai}\p{Lao}\p{Khmer}\p{Myanmar}]]",
    regex.VERSION1,
)


def eligible(text):
    return len(text.split()) >= 3 or len(_SCRIPT_LETTER.findall(text)) >= 6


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
    with NamedTemporaryFile(dir=path.parent, prefix=TEMP_PREFIX, delete=False) as stream:
        stream.write(reply.encode())
    try:
        os.replace(stream.name, path)
    finally:
        # Nothing is left to delete after a replacement.
        Path(stream.name).unlink(missing_ok=True)


def _valid(reply, text):
    return isinstance(reply, str) and bool(reply.strip()) and len(reply) <= 5 * len(text) + 200


@dataclass(frozen=True)
class Question:
    original: str
    text: str
    language: str | None
    status: str

    def payload(self):
        return {
            "question_original": self.original,
            "question": self.text,
            "question_language": self.language,
            "translation_status": self.status,
        }

    def lines(self):
        if self.status in ("multilingual", "english"):
            return []
        return [f"Question ({self.language}): {self.original}", f"Search ({self.status}): {self.text}"]


def store_languages(conn):
    rows = conn.execute(
        "SELECT language FROM utterances GROUP BY language "
        "HAVING count(*) * 10 >= (SELECT count(*) FROM utterances)"
    ).fetchall()
    return {row[0] for row in rows}


def prepare_question(config, query, conns):
    from mnv.store import check_mode

    stores = [conn for conn in conns if check_mode(conn, None) == "english"]
    if not stores:
        return Question(query, query, None, "multilingual")
    if config is None:
        config = Config({"translate": RoleConfig("local")}, frozenset(), frozenset())
    role = config.models["translate"]
    local = role.provider == "local"
    ranking = _detector().rank(query)
    language, probability = ranking[0]
    if probability < 0.4:
        languages = {"en"}
        for conn in stores:
            languages.update(store_languages(conn))
        language = next(code for code, _ in ranking if code in languages)
    if language == "en":
        return Question(query, query, language, "english")
    fallback = Question(query, query, language, "not translated")
    if len(query) > 1000 or (local and language not in local_translation.SUPPORTED):
        return fallback
    budget = current_budget.get()
    if budget is not None:
        budget.remaining()
        if role.provider == "command" and not budget.allow_isolated_commands:
            raise ProviderError(Diagnostic("command translation requires isolated command access"))
    # Command replies already use the structured chat recording path.
    recording = role_chat.active_recording() if role.provider == "openai" else None
    reply = None
    if recording is not None:
        key = role_chat.replay_key("translate", _model(config), messages(query, language))
        reply = recording.lookup("translate", key)
    missing = reply is None
    if missing:
        try:
            reply = translate(config, query, language)
        except (role_chat.ReplayError, TimeoutError):
            raise
        except (ProviderError, ImportError, OSError, RuntimeError, ValueError, TypeError, LookupError):
            # Provider and local runtime failures must not expose diagnostics or stop retrieval.
            if budget is not None:
                budget.remaining()
            return fallback
    secrets = credential_values(config.diagnostic_credential_names, os.environ)
    if not _valid(reply, query) or contains_credential(reply, secrets):
        return fallback
    if recording is not None and missing:
        recording.save(key, reply, config, plain_text=True)
    return Question(query, reply.strip(), language, "translated")


class Translations:
    def __init__(self, config: Config, folder: Path, replay=None, record=None):
        self.config = config
        self.folder = folder
        self.recording = None
        if replay or record:
            self.recording = role_chat.Recording(replay or record, record is not None)
        self.secrets = credential_values(config.diagnostic_credential_names, os.environ)
        self.runtime_checked = False
        self.missing_extra = 0
        self.failed = 0
        self.short = 0
        self.done = 0
        self.unsupported = Counter()
        self.failed_meetings = set()

    def _lookup(self, text, language):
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
                return reply, None, key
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
        return reply, path, key

    def _finish(self, job, reply, *, cached=False):
        name, rows, index, path, key = job
        item = rows[index]
        if not _valid(reply, item.text):
            self.failed += 1
            self.failed_meetings.add(name)
            return
        if contains_credential(reply, self.secrets):
            raise ProviderError(Diagnostic("translation contains a credential"))
        if self.recording is not None and path is not None:
            self.recording.save(key, reply, self.config)
        if not cached:
            _save(path, reply)
        rows[index] = replace(item, text=reply)

    def _progress(self, count, left, files_left):
        previous = self.done
        self.done += count
        if self.done // 100 > previous // 100:
            print(
                f"Translated {self.done} utterances, {left} left, {files_left} files left",
                file=sys.stderr,
            )

    def prepare(self, meetings: dict[str, Transcript], files_left=0):
        if self.config.language_mode != "english":
            return meetings
        local = self.config.models["translate"].provider == "local"
        pending = []
        prepared = {}
        for name, transcript in meetings.items():
            rows = []
            prepared[name] = replace(transcript, utterances=rows)
            # A stored utterance can already have its translation. It stays (STO-005).
            originals = [item.text if item.text_original is None else item.text_original
                         for item in transcript.utterances]
            languages = meeting_languages(originals)
            for item, text, language in zip(transcript.utterances, originals, languages, strict=True):
                if item.text != text:
                    rows.append(item)
                    continue
                rows.append(replace(item, text_original=text, language=language))
                if language == "en":
                    continue
                if not eligible(text):
                    self.short += 1
                elif local and language not in local_translation.SUPPORTED:
                    self.unsupported[language] += 1
                else:
                    pending.append((name, rows, len(rows) - 1))

        jobs = {}
        left = len(pending)
        for name, rows, index in pending:
            item = rows[index]
            reply, path, key = self._lookup(item.text, item.language)
            job = (name, rows, index, path, key)
            if path is None or _valid(reply, item.text):
                self._finish(job, reply, cached=True)
            elif local:
                jobs.setdefault(path, []).append(job)
                continue
            else:
                # Finish before the next lookup so repeats reuse the first reply.
                try:
                    reply = translate(self.config, item.text, item.language)
                except ProviderError:
                    reply = None
                self._finish(job, reply)
            left -= 1
            self._progress(1, left, files_left)
        if jobs:
            self._translate_local(list(jobs.values()), left, files_left)
        return prepared

    def _translate_local(self, jobs, left, files_left):
        if not self.runtime_checked:
            try:
                local_translation.check_runtime()
            except local_translation.MissingExtra:
                if self.config.requested_mode is not None:
                    raise
                self.missing_extra += left
                self._fail_jobs(jobs, files_left)
                return
            self.runtime_checked = True
        try:
            model = local_translation.load_model()
        except (ProviderError, OSError, RuntimeError, ValueError, ImportError):
            self._fail_jobs(jobs, files_left)
            return
        pieces = []
        replies = []
        remaining = []
        for owner, group in enumerate(jobs):
            _, rows, index, _, _ = group[0]
            parts = list(local_translation.pieces(rows[index].text))
            replies.append([None] * len(parts))
            remaining.append(len(parts))
            pieces.extend((text, owner, position) for position, text in enumerate(parts))
        pieces.sort(key=lambda part: len(part[0]))
        size = 32 if hasattr(model, "batch") else 1
        for start in range(0, len(pieces), size):
            batch = pieces[start:start + size]
            texts = [part[0] for part in batch]
            results = model.batch(texts) if hasattr(model, "batch") else [model(t) for t in texts]
            completed = 0
            for (text, owner, position), reply in zip(batch, results, strict=True):
                if _valid(reply, text):
                    replies[owner][position] = reply
                remaining[owner] -= 1
                if remaining[owner] == 0:
                    parts = replies[owner]
                    reply = None if None in parts else " ".join(parts)
                    group = jobs[owner]
                    self._finish(group[0], reply)
                    for name, rows, index, _, key in group[1:]:
                        self._finish((name, rows, index, None, key), reply, cached=True)
                    completed += len(group)
            left -= completed
            self._progress(completed, left, files_left)

    def _fail_jobs(self, jobs, files_left):
        for group in jobs:
            for job in group:
                self._finish(job, None)
        self._progress(sum(map(len, jobs)), 0, files_left)

    def missing_warning(self, again="repeat the import"):
        unit = "utterance" if self.missing_extra == 1 else "utterances"
        return f"{self.missing_extra} {unit} not translated. Run {install_command('translate')} and {again}."

    def has_summary(self):
        return bool(self.config.mode_explicit or self.done or self.short or self.unsupported)

    def summary(self):
        summary = f"translations failed: {self.failed}, unsupported: {sum(self.unsupported.values())}"
        if self.unsupported:
            counts = ", ".join(f"{code}: {count}" for code, count in sorted(self.unsupported.items()))
            summary += f" ({counts})"
        return f"{summary}, too short: {self.short}"
