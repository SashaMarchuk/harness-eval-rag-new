"""Enrich stored meetings with the configured summarize role."""

from contextlib import ExitStack, nullcontext
from dataclasses import dataclass

import duckdb

from mnv.build import LOCK_FILE, BuildResult, _Embedders, build_lock, embedder_name
from mnv.config import Config, ConfigError, EnrichSettings
from mnv.embeddings import ModelLoadError, select_embedder
from mnv.enrich_cache import CacheKey, EnrichCache, digest
from mnv.enrich_items import Item, ItemRejected, validate_item
from mnv.enrich_store import Meeting, Segment, publish_notes, read_meetings, store_width
from mnv.openai_embeddings import OpenAIEmbedder
from mnv.providers import ProviderError
from mnv.role_chat import chat_role_json
from mnv.role_contracts import _data_message
from mnv.store import STORE_FILE, StoreError
from mnv.windows import token_count

SEGMENT_SCHEMA = {
    "type": "object",
    "properties": {
        "title": {"type": "string"},
        "summary": {"type": "string"},
        # Validate the envelope here and reject invalid entries individually.
        "items": {"type": "array", "items": {}},
    },
    "required": ["title", "summary", "items"],
    "additionalProperties": False,
}
MEETING_SCHEMA = {
    "type": "object",
    "properties": {"summary": {"type": "string"}},
    "required": ["summary"],
    "additionalProperties": False,
}


def segment_prompt(meeting: Meeting, segment: Segment) -> dict[str, str]:
    language = _language(meeting)
    lines = [
        f"[{position}] {' '.join((speaker or '-').split())}: {' '.join(text.split())}"
        for position, speaker, text in segment.utterances
    ]
    return _data_message(
        "Write a segment title (at most 12 words) and summary (at most 80 words) "
        "in the meeting's language.\n"
        "Extract decisions, commitments and quotes into the items array. Each item "
        "has type (decision, commitment or quote), first_utterance and last_utterance "
        "(inclusive numbered positions). Decisions have text; commitments have who, "
        "to_whom (null when unstated), what, due_phrase and due_date (ISO YYYY-MM-DD "
        "or null; resolve relative dates using the meeting date); quotes have speaker "
        "and verbatim text. Use an empty items array when there are none.\n"
        f"Meeting date: {meeting.date or 'unknown'}\nLanguage: infer from the transcript",
        ["\n".join(lines), *language],
    )


def meeting_prompt(meeting: Meeting, notes: list[dict]) -> dict[str, str]:
    return _data_message(
        "Write a meeting summary of at most 200 words in the meeting's language.\n"
        f"Meeting date: {meeting.date or 'unknown'}",
        [f"{note['title']}\n{note['summary']}" for note in notes],
    )


def _word_limit(text: str, limit: int) -> bool:
    try:
        text.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return 0 < len(text.split()) <= limit


def segment_check(reply: dict) -> bool:
    return _word_limit(reply["title"], 12) and _word_limit(reply["summary"], 80)


def meeting_check(reply: dict) -> bool:
    return _word_limit(reply["summary"], 200)


def _language(meeting: Meeting) -> list[str]:
    return [line for line in meeting.metadata if line.casefold().startswith("language:")]


def _utterances(meeting: Meeting) -> dict[int, tuple[str | None, str]]:
    return {position: (speaker, text) for segment in meeting.segments
            for position, speaker, text in segment.utterances}


def segment_source(meeting: Meeting, segment: Segment) -> str:
    # Identical prompt inputs can be shared across meetings. Cached items are
    # rechecked against the entire current meeting before they can be reused.
    return digest(["segment", meeting.date, _language(meeting), segment.utterances])


def meeting_source(meeting: Meeting) -> str:
    return digest(["meeting", meeting.date, [segment_source(meeting, s) for s in meeting.segments]])


def _validated_segment(note: dict, meeting: Meeting, segment: Segment) -> tuple[dict, list[Item], list[str]]:
    items, drops, accepted = [], [], []
    utterances = _utterances(meeting)
    for index, raw in enumerate(note["items"], 1):
        try:
            item = validate_item(raw, meeting.meeting_id, segment.segment_id, utterances, meeting.date)
        except ItemRejected as exc:
            drops.append(f"{segment.segment_id} item {index}: {exc}")
        else:
            items.append(item)
            accepted.append({"type": item.type, "first_utterance": item.first,
                             "last_utterance": item.last, **item.fields})
    return {**note, "items": accepted}, items, drops


def _cached_segment_valid(note: dict, meeting: Meeting, segment: Segment) -> bool:
    if not segment_check(note):
        return False
    validated, _, drops = _validated_segment(note, meeting, segment)
    return not drops and validated == note


@dataclass(frozen=True)
class SegmentWork:
    segment: Segment
    prompt: dict[str, str]
    key: CacheKey
    filtered_key: CacheKey
    note: dict | None


@dataclass(frozen=True)
class MeetingWork:
    segments: list[SegmentWork]
    summary: dict | None
    calls: int
    tokens: int


def plan_meeting(cache: EnrichCache, meeting: Meeting) -> MeetingWork:
    """Estimate uncached work without writing anything or calling a provider."""
    segments = []
    meeting_input = meeting_source(meeting)
    for segment in meeting.segments:
        prompt = segment_prompt(meeting, segment)
        key = cache.key(segment_source(meeting, segment), prompt, SEGMENT_SCHEMA)
        filtered_key = cache.key(meeting_input, prompt, SEGMENT_SCHEMA)

        def valid(reply, s=segment):
            return _cached_segment_valid(reply, meeting, s)

        note = cache.read(filtered_key, SEGMENT_SCHEMA, valid)
        if note is None:
            note = cache.read(key, SEGMENT_SCHEMA, valid)
        segments.append(SegmentWork(segment, prompt, key, filtered_key, note))
    missing = [work for work in segments if work.note is None]
    summary = None
    if not missing:
        prompt = meeting_prompt(meeting, [work.note for work in segments])
        key = cache.key(meeting_source(meeting), prompt, MEETING_SCHEMA)
        summary = cache.read(key, MEETING_SCHEMA, meeting_check)
    return MeetingWork(
        segments, summary, len(missing) + int(summary is None),
        sum(token_count(work.prompt["content"]) for work in missing)
        + (92 * len(segments) if summary is None else 0),
    )


def _preview_or_prune(config: Config, collection: str | None, meeting_id: str | None,
                      *, prune: bool) -> BuildResult:
    cache = EnrichCache(config.data_dir / "enrich-cache", config.models["summarize"])
    result = BuildResult()
    live_sources = set()
    calls = tokens = 0
    names = sorted(config.collections) if prune or collection is None else [collection]
    for name in names:
        store = config.index_dir / name / STORE_FILE
        if not store.exists():
            continue
        try:
            meetings = read_meetings(store, None if prune else meeting_id, include_duplicates=prune)
            for meeting in meetings:
                if prune:
                    live_sources.add(meeting_source(meeting))
                    live_sources.update(segment_source(meeting, s) for s in meeting.segments)
                else:
                    work = plan_meeting(cache, meeting)
                    calls += work.calls
                    tokens += work.tokens
        except (StoreError, duckdb.Error, OSError) as exc:
            result.errors.append(f"{name}: {exc}")
    if prune:
        if not result.failed:
            try:
                removed = cache.prune(live_sources)
            except OSError as exc:
                result.errors.append(f"cannot prune enrichment cache: {exc}")
            else:
                result.lines.append(f"Pruned {removed} cache entries")
    else:
        result.lines.append(f"Planned {calls} calls, {tokens} input tokens")
    return result


def enrich(
    config: Config, collection: str | None = None, meeting_id: str | None = None,
    *, dry_run: bool = False, prune: bool = False,
) -> BuildResult:
    if config.models["summarize"].provider in (None, "off"):
        raise ConfigError("mnv enrich requires the summarize role, which is off")
    if collection is not None and collection not in config.collections:
        raise ConfigError(f"unknown collection {collection}")
    if dry_run or prune:
        # A preview of an unbuilt index must not create even a lock file.
        lock = (build_lock(config.index_dir) if prune or (config.index_dir / LOCK_FILE).exists()
                else nullcontext())
        with lock:
            return _preview_or_prune(config, collection, meeting_id, prune=prune)
    role = config.models["embed"]
    try:
        alias, backend = select_embedder(embedder_name(config), role=role)
    except (ValueError, ProviderError) as exc:
        raise StoreError(str(exc)) from exc
    remote_role = role if backend is OpenAIEmbedder else None
    with build_lock(config.index_dir), ExitStack() as resources:
        embedders = _Embedders(alias, backend, remote_role, resources)
        return _enrich_locked(config, collection, meeting_id, embedders)


class _ConfiguredLimit(Exception):
    """The run's remaining configured budget cannot cover the next work."""


def _usage_limit(error: Exception) -> str | None:
    # Store publication and segment diagnostics preserve the underlying provider error.
    provider = error if isinstance(error, ProviderError) else error.__cause__
    if isinstance(provider, ProviderError):
        if provider.status_code in (402, 429):
            return f"HTTP {provider.status_code}"
        if provider.exit_code == 75:
            return "command exit code 75"
    return None


@dataclass
class _Budget:
    settings: EnrichSettings
    calls: int = 0
    tokens: int = 0

    def check(self, calls: int, tokens: int) -> None:
        if self.settings.max_calls is not None and self.calls + calls > self.settings.max_calls:
            raise _ConfiguredLimit("enrich.max_calls")
        if self.settings.max_tokens is not None and self.tokens + tokens > self.settings.max_tokens:
            raise _ConfiguredLimit("enrich.max_tokens")

    def charge(self, prompt: str) -> None:
        tokens = token_count(prompt)
        self.check(1, tokens)
        self.calls += 1
        self.tokens += tokens

    def report(self, result: BuildResult) -> BuildResult:
        result.lines.append(f"Summarize attempts: {self.calls} calls, {self.tokens} input tokens")
        return result


def _summarize(config: Config, budget: _Budget, prompt: dict, schema: dict, check) -> dict:
    return chat_role_json(config, "summarize", [prompt], schema, check=check,
                          before_attempt=budget.charge)



def _enrich_locked(
    config: Config, collection: str | None, meeting_id: str | None, embedders: _Embedders,
) -> BuildResult:
    result = BuildResult()
    budget = _Budget(config.enrich)
    cache = EnrichCache(config.data_dir / "enrich-cache", config.models["summarize"])
    names = [collection] if collection is not None else sorted(config.collections)
    for name in names:
        store = config.index_dir / name / STORE_FILE
        if not store.exists():
            continue
        try:
            width = store_width(store, embedders.backend, embedders.remote_role)
            meetings = read_meetings(store, meeting_id)
        except (StoreError, duckdb.Error, OSError) as exc:
            result.errors.append(f"{name}: {exc}")
            continue
        for meeting in meetings:
            drops = []
            try:
                notes = []
                items: list[Item] = []
                identities = []
                work = plan_meeting(cache, meeting)
                budget.check(work.calls, work.tokens)
                for segment_work in work.segments:
                    segment = segment_work.segment
                    prompt, key, note = segment_work.prompt, segment_work.key, segment_work.note
                    try:
                        cached = note is not None
                        if not cached:
                            note = _summarize(config, budget, prompt, SEGMENT_SCHEMA, segment_check)
                    except ProviderError as exc:
                        raise StoreError(f"{segment.segment_id}: {exc}") from exc
                    note, segment_items, segment_drops = _validated_segment(note, meeting, segment)
                    if not cached:
                        # A dropped item can become valid if another segment changes.
                        cache.write(segment_work.filtered_key if segment_drops else key, note)
                    items.extend(segment_items)
                    drops.extend(segment_drops)
                    notes.append(note)
                    identities.append([key.key, note])
                prompt = meeting_prompt(meeting, notes)
                key = cache.key(meeting_source(meeting), prompt, MEETING_SCHEMA)
                reply = work.summary if work.summary is not None else cache.read(key, MEETING_SCHEMA, meeting_check)
                if reply is None:
                    reply = _summarize(config, budget, prompt, MEETING_SCHEMA, meeting_check)
                    cache.write(key, reply)
                publication = digest([identities, key.key, reply])
                if work.calls == 0 and meeting.published == publication:
                    continue
                publish_notes(store, meeting, notes, reply["summary"], embedders.get(width), items, publication)
            except _ConfiguredLimit as exc:
                result.lines.append(f"{meeting.meeting_id}: stopped at configured limit {exc}")
                return budget.report(result)
            except (ProviderError, ModelLoadError, StoreError, duckdb.Error, OSError) as exc:
                limit = _usage_limit(exc)
                if limit:
                    result.errors.append(f"{meeting.meeting_id}: stopped at provider usage limit ({limit})")
                    return budget.report(result)
                result.errors.append(f"{meeting.meeting_id}: {exc}")
            else:
                result.lines.append(f"{meeting.meeting_id}: enriched")
            finally:
                if drops:
                    result.lines.append(f"{meeting.meeting_id}: {len(drops)} items dropped")
                    result.lines.extend(drops)
    return budget.report(result)
