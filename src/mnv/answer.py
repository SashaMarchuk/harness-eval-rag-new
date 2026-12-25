"""Build a cited answer from the caller's selected stores."""

from collections.abc import Sequence

from mnv import role_contracts
from mnv.config import AnswerSettings, Config
from mnv.find import Filters, FindHit, StoreRef, find
from mnv.search import format_time
from mnv.windows import token_count


def _context(hits: list[FindHit], settings: AnswerSettings) -> dict[str, FindHit]:
    remaining = settings.max_context_tokens
    selected = []
    for hit in hits:
        if len(selected) == settings.context_k:
            break
        cost = token_count(hit.text)
        if cost <= remaining:
            selected.append(hit)
            remaining -= cost
    # A window ID is only unique inside its store. Use a separate key space
    # for the entire prompt when any two windows share an ID.
    ids = {hit.item_id for hit in selected}
    if len(ids) != len(selected) or any(not key.isprintable() for key in ids):
        return {f"hit-{i}": hit for i, hit in enumerate(selected, 1)}
    return {hit.item_id: hit for hit in selected}


def _citation(hit: FindHit) -> dict:
    return {
        "id": hit.item_id,
        "collection": hit.collection,
        "title": hit.title,
        "date": hit.date,
        "speakers": list(hit.speakers),
        "start_seconds": hit.start_seconds,
        "time": format_time(hit.start_seconds),
    }


def build_answer(config: Config, stores: Sequence[StoreRef], question: str) -> dict:
    """Resolve citations only against windows sent to the answer role."""
    hits = find(stores, question, Filters(), config.answer.retrieve_k, role=config.models["embed"])
    context = _context(hits, config.answer)
    claims = []
    if context:
        passages = {key: hit.text for key, hit in context.items()}
        for claim in role_contracts.answer(question, passages, config=config):
            ids = dict.fromkeys(claim["citations"])
            cited = bool(ids) and all(key in context for key in ids)
            claims.append({
                "text": claim["text"],
                "citations": [_citation(context[key]) for key in ids] if cited else [],
                "uncited": not cited,
            })
    abstained = not any(not claim["uncited"] for claim in claims)
    return {
        "abstained": abstained,
        "message": "The available meetings do not contain this information." if abstained else None,
        "claims": claims,
        "closest_hits": [{**_citation(hit), "text": hit.text} for hit in hits] if abstained else [],
    }
