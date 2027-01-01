"""Enrich stored meetings with the configured summarize role."""

import re
import unicodedata
from collections import Counter
from contextlib import ExitStack, nullcontext
from dataclasses import dataclass
from functools import cache, lru_cache, partial
from pathlib import Path

import duckdb
from py3langid.langid import MODEL_FILE, LanguageIdentifier
from wordfreq import available_languages, cB_to_freq, get_frequency_dict, read_cBpack

from mnv.build import LOCK_FILE, BuildResult, _Embedders, build_lock, embedder_name
from mnv.config import Config, ConfigError, EnrichSettings
from mnv.diagnostics import Diagnostic
from mnv.embeddings import ModelLoadError, select_embedder
from mnv.enrich_cache import CacheKey, EnrichCache, digest
from mnv.enrich_items import Item, ItemRejected, validate_item
from mnv.enrich_store import Meeting, Segment, publish_notes, read_meetings, store_width
from mnv.openai_embeddings import OpenAIEmbedder
from mnv.path_checks import PathError, child
from mnv.providers import ProviderError
from mnv.role_chat import chat_role_json
from mnv.role_contracts import _data_message
from mnv.sources import stored_folders
from mnv.store import StoreError, rebuild_command, store_file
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


def _prompt_utterances(segment: Segment) -> list[tuple[int, str | None, str]]:
    rows = []
    for position, speaker, text in segment.prompt_lines:
        label = " ".join((speaker or "-").split())
        rows.append((position, None if label == "-" else label, " ".join(text.split())))
    return rows


def segment_prompt(meeting: Meeting, segment: Segment) -> dict[str, str]:
    language = _language(meeting)
    lines = [
        f"[{position}] {speaker if speaker is not None else '-'}: {text}"
        for position, speaker, text in _prompt_utterances(segment)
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


@cache
def _detector() -> LanguageIdentifier:
    return LanguageIdentifier.from_model_file(MODEL_FILE, norm_probs=True)


def _scripts(text: str) -> Counter:
    return Counter(unicodedata.name(c, "").split(" ", 1)[0] for c in text if c.isalpha())


def _plausible_languages(ranked: list) -> set[str]:
    best, probability = ranked[0]
    if probability >= 0.6:
        return {best}
    return {code for code, score in ranked if score >= probability / 10}


@cache
def _wordlists(size: str) -> dict[str, str]:
    return available_languages(size)


def _compound_splits(word: str):
    if 8 <= len(word) <= 64:
        for i in range(4, len(word) - 3):
            yield word[:i], word[i:]


@lru_cache(maxsize=1024)
def _large_scores(code: str, words: tuple[str, ...]) -> tuple[float, float]:
    """Return whole-word and compound scores in one dictionary scan."""
    # wordfreq caches whole dictionaries indefinitely. Keep only the score
    # for each recent lookup. The last matching bucket has the rarest word.
    remaining = set(words)
    # A productive compound may be missing even when both roots are
    # attested. Ignore short fragments that match by chance.
    splits = {word: list(_compound_splits(word)) for word in remaining}
    roots = {root for pairs in splits.values() for pair in pairs for root in pair}
    seen = set()
    compound = 0.0
    for index, bucket in enumerate(read_cBpack(_wordlists("large")[code])):
        remaining.difference_update(bucket)
        if not remaining:
            return cB_to_freq(-index), compound
        if roots and not compound:
            seen.update(roots.intersection(bucket))
            if all(any(left in seen and right in seen for left, right in splits.get(word, ()))
                   for word in remaining):
                compound = cB_to_freq(-index)
    return 0.0, compound


def _short_text_match(text: str, expected: set[str], ranked: list, transcript_words: set[str]) -> bool | None:
    # Character n-grams give little evidence for short headings. Compare the
    # least frequent word in each language's bundled dictionary.
    words = tuple(re.findall(r"[^\W\d_]+", text.lower()))
    if not 1 <= len(words) <= 4 or not expected <= _wordlists("small").keys():
        return None

    def frequency(code, size):
        if size == "large":
            return _large_scores(code, words)[0]
        frequencies = get_frequency_dict(code, size)
        return min(frequencies.get(word, 0) for word in words)

    def shared_words_favor_foreign(code):
        # A shared rare word can hide a stronger signal elsewhere in the phrase.
        foreign = get_frequency_dict(code, "small")
        local_lists = [get_frequency_dict(lang, "small") for lang in expected]
        return all(word in foreign for word in words) and any(
            foreign[word] > 10 * max(dictionary.get(word, 0) for dictionary in local_lists)
            for word in words
        )

    def favors_meeting(code, contexts):
        if not contexts:
            return False
        competing = get_frequency_dict(code, "small") if code in _wordlists("small") else {}
        for language, (context, unknown) in contexts.items():
            # A common word in the competing language may be a quotation.
            # Require stronger evidence before treating it as a name.
            # Quoted compounds can be rare even when both roots are common.
            # Shared roots alone do not distinguish a name like WireGuard.
            common = get_frequency_dict(language, "small")
            foreign_compound = any(
                left in competing and right in competing and (left not in common or right not in common)
                for word in unknown for left, right in _compound_splits(word)
            )
            threshold = 10 if foreign_compound or not unknown.isdisjoint(competing) else 1
            if _large_scores(language, context)[0] > threshold * _large_scores(code, context)[0]:
                return True
        return False

    # Rare words can be absent from every small list. Only load larger
    # dictionaries when the common words give no evidence either way.
    for size in ("small", "large"):
        supported = _wordlists(size).keys()
        alternatives = [code for code, _ in ranked[:10] if code in supported and code not in expected]
        if not expected <= supported:
            continue
        local = max(frequency(code, size) for code in expected)
        # Rare spellings can be much more frequent in another language.
        # Keep them when both the dictionary and detector support them.
        if size == "large" and local and not expected.isdisjoint(_plausible_languages(ranked)):
            return True
        contexts = {}
        if size == "large" and not local:
            # Names in the transcript can occur in unrelated dictionaries.
            # Compare the remaining words before dismissing each foreign match.
            for language in expected:
                common = get_frequency_dict(language, "small")
                unknown = set(words).difference(common)
                context = tuple(word for word in words if word in common)
                if context and unknown and unknown <= transcript_words:
                    contexts[language] = context, unknown
            # Short compounds can rank far below the detector's first guesses.
            # Check the remaining dictionaries before falling back to it.
            alternatives.extend(sorted(supported - expected - set(alternatives)))
        if not alternatives:
            continue
        # Shared vocabulary is valid when usage is comparable. Stop at
        # the first decisive mismatch to avoid loading more dictionaries.
        for code in alternatives:
            if frequency(code, size) > 10 * local and not favors_meeting(code, contexts):
                return False
        if local:
            if size == "small" and len(words) > 1:
                plausible = _plausible_languages(ranked)
                if expected.isdisjoint(plausible):
                    return not any(
                        shared_words_favor_foreign(code) for code in alternatives if code in plausible
                    )
            return True
        # Whole words take precedence. A rare borrowed root can otherwise
        # make a known foreign word look like a local compound.
        if size == "large":
            local = max(_large_scores(code, words)[1] for code in expected)
            if any(_large_scores(code, words)[1] > 10 * local and not favors_meeting(code, contexts)
                   for code in alternatives):
                return False
    return None


@dataclass(frozen=True)
class MeetingLanguage:
    codes: set[str]
    scripts: set[str]
    transcript_words: set[str]

    @classmethod
    def infer(cls, meeting: Meeting):
        transcript = " ".join(text for segment in meeting.segments for _, _, text in segment.utterances)
        counts = _scripts(transcript)
        # Include commonly used scripts in multilingual and mixed-script text.
        scripts = {name for name, count in counts.items() if count >= counts.total() * 0.05}
        words = set(re.findall(r"[^\W\d_]+", transcript.lower()))
        return cls(_plausible_languages(_detector().rank(transcript)), scripts, words)

    def accepts(self, text: str) -> bool:
        scripts = _scripts(text)
        if scripts and self.scripts and self.scripts.isdisjoint(scripts):
            return False
        if not scripts or not self.scripts:
            return True
        ranked = _detector().rank(text.lower())
        lexical_match = _short_text_match(text, self.codes, ranked, self.transcript_words)
        if lexical_match is not None:
            return lexical_match
        return not self.codes.isdisjoint(_plausible_languages(ranked))


def _segment_lengths_valid(reply: dict) -> bool:
    return _word_limit(reply["title"], 12) and _word_limit(reply["summary"], 80)


def _segment_language_valid(reply: dict, language: MeetingLanguage) -> bool:
    return language.accepts(reply["title"]) and language.accepts(reply["summary"])


def segment_check(reply: dict, language: MeetingLanguage) -> bool:
    return _segment_lengths_valid(reply) and _segment_language_valid(reply, language)


def meeting_check(reply: dict) -> bool:
    return _word_limit(reply["summary"], 200)


def _language(meeting: Meeting) -> list[str]:
    return [line for line in meeting.metadata if line.casefold().startswith("language:")]


def _utterances(meeting: Meeting) -> tuple[dict[int, tuple[str | None, str]], dict[int, str]]:
    utterances = {position: (speaker, text) for segment in meeting.segments
                  for position, speaker, text in segment.utterances}
    originals = {position: text for segment in meeting.segments
                 for position, text in segment.originals.items()}
    return utterances, originals


def segment_source(meeting: Meeting, segment: Segment, *, legacy: bool = False) -> str:
    # Identical prompt inputs can be shared across meetings. Cached items are
    # rechecked against the entire current meeting before they can be reused.
    rows = segment.utterances if legacy else _prompt_utterances(segment)
    source = ["segment", meeting.date, _language(meeting), rows]
    if segment.originals:
        source.append(segment.originals)
    return digest(source)


def meeting_source(meeting: Meeting, *, legacy: bool = False) -> str:
    return digest(["meeting", meeting.date, [segment_source(meeting, s, legacy=legacy) for s in meeting.segments]])


def _collision_source(meeting: Meeting, prompt_source: str) -> str:
    return digest(["collision", meeting.meeting_id, prompt_source])


@dataclass
class ValidatedSegment:
    note: dict
    items: list[Item]
    drops: list[str]
    has_transcript_dependent_drop: bool
    has_permanent_drop: bool


def _validated_segment(note: dict, meeting: Meeting, segment: Segment) -> ValidatedSegment:
    items, drops, accepted = [], [], []
    has_transcript_dependent_drop = False
    has_permanent_drop = False
    utterances, originals = _utterances(meeting)
    for index, raw in enumerate(note["items"], 1):
        try:
            item = validate_item(raw, meeting.meeting_id, segment.segment_id, utterances, meeting.date,
                                 originals=originals)
        except ItemRejected as exc:
            drops.append(f"{segment.segment_id} item {index}: {exc}")
            if exc.permanent:
                has_permanent_drop = True
            else:
                has_transcript_dependent_drop = True
        else:
            items.append(item)
            accepted.append({"type": item.type, "first_utterance": item.first,
                             "last_utterance": item.last, **item.fields})
    return ValidatedSegment({**note, "items": accepted}, items, drops,
                            has_transcript_dependent_drop, has_permanent_drop)


@dataclass(frozen=True)
class SegmentWork:
    segment: Segment
    prompt: dict[str, str]
    key: CacheKey
    filtered_key: CacheKey
    collision_key: CacheKey
    normalized_key: CacheKey
    legacy_key: CacheKey
    note: dict | None
    promote_cached_note: bool
    preserve_shared: bool


@dataclass(frozen=True)
class MeetingWork:
    language: MeetingLanguage
    segments: list[SegmentWork]
    calls: int
    tokens: int


def _read_summary(cache: EnrichCache, prompt: dict, meeting_input: str, legacy_input: str) -> tuple[CacheKey, dict | None]:
    key = cache.key(digest(prompt), prompt, MEETING_SCHEMA)
    reply = cache.read(key, MEETING_SCHEMA, meeting_check)
    if reply is None:
        # Older stores addressed the same prompt by its transcript as well.
        for source in dict.fromkeys((meeting_input, legacy_input)):
            reply = cache.read(cache.key(source, prompt, MEETING_SCHEMA), MEETING_SCHEMA, meeting_check)
            if reply is not None:
                break
    return key, reply


def plan_meeting(cache: EnrichCache, meeting: Meeting) -> MeetingWork:
    """Estimate uncached work without writing anything or calling a provider."""
    segments = []
    language = MeetingLanguage.infer(meeting)
    meeting_input = meeting_source(meeting)
    legacy_input = meeting_source(meeting, legacy=True)
    for segment in meeting.segments:
        prompt = segment_prompt(meeting, segment)
        key = cache.key(digest(prompt), prompt, SEGMENT_SCHEMA)
        normalized_key = cache.key(segment_source(meeting, segment), prompt, SEGMENT_SCHEMA)
        filtered_key = cache.key(meeting_input, prompt, SEGMENT_SCHEMA)
        collision_key = cache.key(_collision_source(meeting, key.source), prompt, SEGMENT_SCHEMA)

        legacy_key = cache.key(segment_source(meeting, segment, legacy=True), prompt, SEGMENT_SCHEMA)
        legacy_filtered = cache.key(legacy_input, prompt, SEGMENT_SCHEMA)
        preserve_shared = False
        note = None
        # Prefer the exact transcript, then the original prompt reply. An alternate
        # may still validate after a revert while describing different items.
        for candidate in dict.fromkeys((filtered_key, legacy_filtered, key, collision_key, normalized_key, legacy_key)):
            reply, multi_segment = cache.read_with_context(candidate, SEGMENT_SCHEMA, _segment_lengths_valid)
            if reply is None:
                continue
            validated = _validated_segment(reply, meeting, segment)
            if validated.has_permanent_drop or (not validated.drops and validated.note != reply):
                continue
            if not validated.drops and _segment_language_valid(reply, language):
                note = reply
                break
            # Older entries lack writer context. Only replace the shared reply
            # when both meetings are known to contain a single segment.
            if candidate == key and (validated.drops or multi_segment is not False or len(meeting.segments) > 1):
                preserve_shared = True
        promote = note is not None and candidate in (collision_key, normalized_key, legacy_key)
        segments.append(SegmentWork(segment, prompt, key, filtered_key, collision_key, normalized_key, legacy_key,
                                    note, promote, preserve_shared))
    missing = [work for work in segments if work.note is None]
    summary = None
    if not missing:
        prompt = meeting_prompt(meeting, [work.note for work in segments])
        _, summary = _read_summary(cache, prompt, meeting_input, legacy_input)
    return MeetingWork(
        language, segments, len(missing) + int(summary is None),
        sum(token_count(work.prompt["content"]) for work in missing)
        + (92 * len(segments) if summary is None else 0),
    )


def meeting_sources(meeting: Meeting) -> set[str]:
    """Cache ownership keys for this meeting, including legacy and collision keys."""
    prompts = [digest(segment_prompt(meeting, segment)) for segment in meeting.segments]
    sources = set(prompts)
    sources.update(_collision_source(meeting, source) for source in prompts)
    sources.add(digest(prompts))
    for legacy in (False, True):
        sources.add(meeting_source(meeting, legacy=legacy))
        sources.update(segment_source(meeting, segment, legacy=legacy) for segment in meeting.segments)
    return sources


def live_sources(config: Config, removed: dict[Path, set[str]] | None = None, *,
                 mode: str | None = None, errors: list[str] | None = None) -> set[str]:
    """Return the cache owners of every stored meeting except `removed` ones, by store folder.

    Collection configuration can be removed while its store remains on disk, so each
    store on disk counts. Without `errors`, a store that cannot be read stops the command.
    """
    live = set()
    for root in stored_folders(config):
        try:
            store = store_file(root)
            try:
                store.stat()
            except FileNotFoundError:
                continue
            gone = (removed or {}).get(root.resolve(), ())
            for meeting in read_meetings(store, include_duplicates=True, mode=mode):
                if meeting.meeting_id not in gone:
                    live.update(meeting_sources(meeting))
        except (StoreError, duckdb.Error, OSError) as exc:
            if errors is None:
                raise
            errors.append(Diagnostic("{}: {}", root.name, exc))
    return live


def _preview_or_prune(config: Config, collection: str | None, meeting_id: str | None,
                      *, prune: bool) -> BuildResult:
    cache = EnrichCache(child(config.data_dir, "enrich-cache"), config.models["summarize"])
    result = BuildResult()
    if prune:
        try:
            live = live_sources(config, mode=config.requested_mode, errors=result.errors)
        except PathError as exc:
            result.errors.append(Diagnostic("{}", exc))
        except OSError as exc:
            result.errors.append(Diagnostic("cannot enumerate collection stores: {}", exc))
        if not result.failed:
            try:
                removed = cache.prune(live)
            except OSError as exc:
                result.errors.append(Diagnostic("cannot prune enrichment cache: {}", exc))
            else:
                result.lines.append(f"Pruned {removed} cache entries")
        return result
    calls = tokens = 0
    names = sorted(config.collections) if collection is None else [collection]
    for name in names:
        store = store_file(child(config.index_dir, name))
        try:
            try:
                store.stat()
            except FileNotFoundError:
                continue
            meetings = read_meetings(
                store, meeting_id, mode=config.requested_mode, rebuild=rebuild_command(store.parent, name)
            )
            for meeting in meetings:
                work = plan_meeting(cache, meeting)
                calls += work.calls
                tokens += work.tokens
        except (StoreError, duckdb.Error, OSError) as exc:
            result.errors.append(Diagnostic("{}: {}", name, exc))
    result.lines.append(f"Planned {calls} calls, {tokens} input tokens")
    return result


def enrich(
    config: Config, collection: str | None = None, meeting_id: str | None = None,
    *, dry_run: bool = False, prune: bool = False,
) -> BuildResult:
    if config.models["summarize"].provider in (None, "off"):
        raise ConfigError(Diagnostic("mnv enrich requires the summarize role, which is off"))
    if collection is not None and collection not in config.collections:
        raise ConfigError(Diagnostic("unknown collection {}", collection))
    if dry_run or prune:
        # A preview of an unbuilt index must not create even a lock file.
        lock = (build_lock(config.index_dir) if prune or (child(config.index_dir, LOCK_FILE)).exists()
                else nullcontext())
        with lock:
            return _preview_or_prune(config, collection, meeting_id, prune=prune)
    role = config.models["embed"]
    try:
        alias, backend = select_embedder(embedder_name(config), role=role)
    except (ValueError, ProviderError) as exc:
        raise StoreError(Diagnostic("{}", exc)) from exc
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
            return Diagnostic(f"HTTP {provider.status_code}")
        if provider.exit_code == 75:
            return Diagnostic("command exit code 75")
    return None


@dataclass
class _Budget:
    settings: EnrichSettings
    calls: int = 0
    tokens: int = 0

    def check(self, calls: int, tokens: int) -> None:
        if self.settings.max_calls is not None and self.calls + calls > self.settings.max_calls:
            raise _ConfiguredLimit(Diagnostic("enrich.max_calls"))
        if self.settings.max_tokens is not None and self.tokens + tokens > self.settings.max_tokens:
            raise _ConfiguredLimit(Diagnostic("enrich.max_tokens"))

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
    cache = EnrichCache(child(config.data_dir, "enrich-cache"), config.models["summarize"])
    names = [collection] if collection is not None else sorted(config.collections)
    for name in names:
        store = store_file(child(config.index_dir, name))
        if not store.exists():
            continue
        try:
            width = store_width(
                store, embedders.backend, embedders.remote_role, rebuild_command(store.parent, name)
            )
            meetings = read_meetings(
                store, meeting_id, mode=config.requested_mode, rebuild=rebuild_command(store.parent, name)
            )
        except (StoreError, duckdb.Error, OSError) as exc:
            result.errors.append(Diagnostic("{}: {}", name, exc))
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
                            check = partial(segment_check, language=work.language)
                            note = _summarize(config, budget, prompt, SEGMENT_SCHEMA, check)
                    except ProviderError as exc:
                        raise StoreError(Diagnostic("{}: {}", segment.segment_id, exc)) from exc
                    validated = _validated_segment(note, meeting, segment)
                    note = validated.note
                    if not cached or segment_work.promote_cached_note:
                        if validated.has_transcript_dependent_drop:
                            cache.write(segment_work.filtered_key, note)
                        elif segment_work.preserve_shared:
                            # Keep each revision even when a later edit replaces the fallback.
                            cache.write(segment_work.filtered_key, note)
                            cache.write(segment_work.collision_key, note)
                        else:
                            cache.write(key, note, multi_segment=len(meeting.segments) > 1)
                    items.extend(validated.items)
                    drops.extend(validated.drops)
                    notes.append(note)
                    # Keep publication markers compatible with existing stores.
                    identities.append([segment_work.normalized_key.key, note])
                prompt = meeting_prompt(meeting, notes)
                meeting_input = meeting_source(meeting)
                legacy_input = meeting_source(meeting, legacy=True)
                key, reply = _read_summary(cache, prompt, meeting_input, legacy_input)
                if reply is None:
                    reply = _summarize(config, budget, prompt, MEETING_SCHEMA, meeting_check)
                cache.write(key, reply, owner=digest([part.key.source for part in work.segments]))
                publication = digest([identities, key.key, reply])
                if work.calls == 0 and meeting.published:
                    if meeting.published == publication:
                        continue
                    # Earlier releases used raw utterances for segment identity and
                    # either a shared or transcript-scoped summary cache key.
                    old_segments = [[part.legacy_key.key, note] for part, note in zip(work.segments, notes)]
                    old_summary = cache.key(legacy_input, prompt, MEETING_SCHEMA)
                    if meeting.published in (digest([old_segments, key.key, reply]),
                                             digest([old_segments, old_summary.key, reply])):
                        continue
                publish_notes(store, meeting, notes, reply["summary"], embedders.get(width), items, publication)
            except _ConfiguredLimit as exc:
                result.lines.append(f"{meeting.meeting_id}: stopped at configured limit {exc}")
                return budget.report(result)
            except (ProviderError, ModelLoadError, StoreError, duckdb.Error, OSError) as exc:
                limit = _usage_limit(exc)
                if limit:
                    result.errors.append(Diagnostic("{}: stopped at provider usage limit ({})", meeting.meeting_id, limit))
                    return budget.report(result)
                result.errors.append(Diagnostic("{}: {}", meeting.meeting_id, exc))
            else:
                result.lines.append(f"{meeting.meeting_id}: enriched")
            finally:
                if drops:
                    result.lines.append(f"{meeting.meeting_id}: {len(drops)} items dropped")
                    result.lines.extend(drops)
    return budget.report(result)
