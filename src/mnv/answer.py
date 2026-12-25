"""Build a cited answer from the caller's selected stores."""

from collections.abc import Sequence

from mnv import role_contracts
from mnv.config import AnswerSettings, Config
from mnv.find import Filters, FindHit, StoreRef, find
from mnv.read_budget import current_budget
from mnv.search import format_time
from mnv.windows import token_count


def _check_deadline() -> None:
    # The HTTP worker can still be running after its caller times out.
    budget = current_budget.get()
    if budget is not None:
        budget.remaining()


def _rank(config: Config, question: str, hits: list[FindHit]) -> tuple[list[FindHit], bool]:
    """Return the ordered hits and whether to ask the answer role."""
    settings = config.answer
    if not hits:
        return hits, False
    if (
        settings.min_similarity is not None
        and not any(hit.keyword_matched for hit in hits)
        and max(hit.vector_score for hit in hits) < settings.min_similarity
    ):
        return hits, False
    if settings.rerank == "off":
        return hits, True

    prompt = f"Does this passage help answer: {question}?"
    scores = []
    for hit in hits:
        _check_deadline()
        scores.append(role_contracts.classify(prompt, hit.text, config=config))
    order = sorted(range(len(hits)), key=scores.__getitem__, reverse=True)
    return [hits[i] for i in order], scores[order[0]] >= settings.min_relevance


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


def _claims(config: Config, question: str, context: dict[str, FindHit]) -> list[dict]:
    if not context:
        return []
    check_support = config.answer.support_check and config.models["classify"].provider != "off"
    passages = {key: hit.text for key, hit in context.items()}
    claims = []
    _check_deadline()
    for claim in role_contracts.answer(question, passages, config=config):
        ids = dict.fromkeys(claim["citations"])
        cited = bool(ids) and all(key in context for key in ids)
        result = {
            "text": claim["text"],
            "citations": [_citation(context[key]) for key in ids] if cited else [],
            "uncited": not cited,
        }
        if cited and check_support:
            prompt = f"Is this claim fully supported by the passage? Claim: {claim['text']}"
            evidence = "\n".join(passages[key] for key in ids)
            _check_deadline()
            score = role_contracts.classify(prompt, evidence, config=config)
            result["support_score"] = score
            result["unsupported"] = score < config.answer.support_threshold
        claims.append(result)
    return claims


def build_answer(config: Config, stores: Sequence[StoreRef], question: str) -> dict:
    """Resolve citations only against windows sent to the answer role."""
    hits = find(stores, question, Filters(), config.answer.retrieve_k, role=config.models["embed"])
    hits, relevant = _rank(config, question, hits)
    context = _context(hits, config.answer) if relevant else {}
    claims = _claims(config, question, context)
    abstained = not any(not claim["uncited"] for claim in claims)
    return {
        "abstained": abstained,
        "message": "The available meetings do not contain this information." if abstained else None,
        "claims": claims,
        "closest_hits": [{**_citation(hit), "text": hit.text} for hit in hits] if abstained else [],
    }
