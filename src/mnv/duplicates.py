"""Link duplicate recordings inside one collection and choose their primary (COL-004, COL-005).

Requirement text: openspec/changes/add-collections-and-hybrid-search/specs/collections/spec.md
Design: openspec/changes/add-collections-and-hybrid-search/design.md, decision D4.

Two meetings are linked when their normalized texts hash equally (D-10), or when their dates
are known and equal, their known durations differ by at most 10 percent and the Jaccard
similarity of their word 3-shingles reaches `duplicates.threshold` (D-11). A similarity in
the review band is kept as a pair for `mnv review` and never linked (D-12). Links are
transitive and never merge content; the build stores only `duplicate_of` (D-13). The
caller passes the members of one collection, so links never cross collections (COL-005).
"""

import datetime
import hashlib
import unicodedata
from dataclasses import dataclass
from itertools import combinations

from mnv.config import DuplicateSettings
from mnv.ingest import Transcript

# D-11, assumption A3: known durations may differ by at most this share of the longer one.
DURATION_TOLERANCE = 0.10


def normalized_text(transcript: Transcript) -> str:
    """D-10: utterance texts joined by spaces, then NFKC, case-folded, whitespace collapsed."""
    joined = " ".join(utterance.text for utterance in transcript.utterances)
    return " ".join(unicodedata.normalize("NFKC", joined).casefold().split())


def text_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def word_shingles(text: str) -> frozenset[tuple[str, str, str]]:
    words = text.split()
    return frozenset(zip(words, words[1:], words[2:], strict=False))


def jaccard(a: frozenset, b: frozenset) -> float:
    union = a | b
    return len(a & b) / len(union) if union else 0.0


def meeting_duration(transcript: Transcript) -> int | None:
    """The duration `mnv.layers` stores: the start of the last timed record.

    Records are sorted by start only when every nonblank utterance has a time; otherwise
    the source order is kept, so the last timed utterance in that order counts.
    """
    kept = [u for u in transcript.utterances if u.text.strip()]
    if kept and all(u.start_seconds is not None for u in kept):
        return max(u.start_seconds for u in kept)
    timed = [u.start_seconds for u in kept if u.start_seconds is not None]
    return timed[-1] if timed else None


@dataclass(frozen=True)
class DuplicateMember:
    meeting_id: str
    source: str
    first_sync: str
    transcript: Transcript


@dataclass
class Links:
    # The primary's meeting id for a non-primary, None for primaries and single meetings.
    duplicate_of: dict[str, str | None]
    # (meeting_a, meeting_b, similarity) with meeting_a < meeting_b, sorted.
    review_pairs: list[tuple[str, str, float]]


@dataclass(frozen=True)
class _Facts:
    member: DuplicateMember
    digest: str
    shingles: frozenset[tuple[str, str, str]]
    date: datetime.date | None
    duration: int | None


def _durations_close(a: int | None, b: int | None) -> bool:
    if a is None or b is None:
        return True
    return abs(a - b) <= DURATION_TOLERANCE * max(a, b)


def find_links(members: list[DuplicateMember], settings: DuplicateSettings) -> Links:
    """Group the members of one collection into duplicate groups and pick each primary."""
    facts = {}
    for member in members:
        text = normalized_text(member.transcript)
        facts[member.meeting_id] = _Facts(
            member=member,
            digest=text_hash(text),
            shingles=word_shingles(text),
            date=member.transcript.date,
            duration=meeting_duration(member.transcript),
        )
    parent = {meeting_id: meeting_id for meeting_id in facts}

    def find(meeting_id: str) -> str:
        while parent[meeting_id] != meeting_id:
            parent[meeting_id] = parent[parent[meeting_id]]
            meeting_id = parent[meeting_id]
        return meeting_id

    def union(a: str, b: str) -> None:
        parent[find(a)] = find(b)

    # The exact path has no date or duration guard; equal hashes share one bucket.
    by_hash: dict[str, list[str]] = {}
    by_date: dict[datetime.date, list[str]] = {}
    for meeting_id in sorted(facts):
        fact = facts[meeting_id]
        by_hash.setdefault(fact.digest, []).append(meeting_id)
        if fact.date is not None:
            by_date.setdefault(fact.date, []).append(meeting_id)
    for bucket in by_hash.values():
        for other in bucket[1:]:
            union(bucket[0], other)

    # The Jaccard path compares only meetings with one known date (D-11, Pitfall 11).
    candidates = []
    for bucket in by_date.values():
        for a, b in combinations(bucket, 2):
            if find(a) == find(b):
                continue
            if not _durations_close(facts[a].duration, facts[b].duration):
                continue
            similarity = jaccard(facts[a].shingles, facts[b].shingles)
            if similarity >= settings.threshold:
                union(a, b)
            elif similarity >= settings.review_threshold:
                candidates.append((a, b, similarity))
    # Assumption A9: filtered after every union, so a pair inside one group is never listed.
    review_pairs = sorted(pair for pair in candidates if find(pair[0]) != find(pair[1]))

    priority = {source: index for index, source in enumerate(settings.source_priority)}
    groups: dict[str, list[str]] = {}
    for meeting_id in facts:
        groups.setdefault(find(meeting_id), []).append(meeting_id)
    duplicate_of: dict[str, str | None] = {}
    for group in groups.values():
        # COL-005, Pitfall 10: source priority, then the earlier first sync, then the id.
        primary = min(
            group,
            key=lambda meeting_id: (
                priority.get(facts[meeting_id].member.source, len(priority)),
                facts[meeting_id].member.first_sync,
                meeting_id,
            ),
        )
        for meeting_id in group:
            duplicate_of[meeting_id] = None if meeting_id == primary else primary
    return Links(duplicate_of=duplicate_of, review_pairs=review_pairs)
