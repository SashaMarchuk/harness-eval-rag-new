"""Build a cited answer from the caller's selected stores."""

from collections.abc import Sequence
from dataclasses import dataclass

from mnv import rerank, role_contracts
from mnv.config import AnswerSettings, Config
from mnv.find import Filters, FindHit, StoreRef, find, search
from mnv.read_budget import current_budget
from mnv.search import format_time
from mnv.translation import Question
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

    if settings.rerank == "local":
        _check_deadline()
        scores = rerank.score(question, [hit.text for hit in hits])
        _check_deadline()
    else:
        prompt = f"Does this passage help answer: {question}?"
        scores = []
        for hit in hits:
            _check_deadline()
            scores.append(role_contracts.classify(prompt, hit.text, config=config))
    order = sorted(range(len(hits)), key=scores.__getitem__, reverse=True)
    relevant = settings.rerank == "local" or scores[order[0]] >= settings.min_relevance
    return [hits[i] for i in order], relevant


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
    citation = {
        "id": hit.item_id,
        "collection": hit.collection,
        "title": hit.title,
        "date": hit.date,
        "speakers": list(hit.speakers),
        "start_seconds": hit.start_seconds,
        "time": format_time(hit.start_seconds),
    }
    if hit.text_original is not None:
        citation.update(text=hit.text, text_original=hit.text_original, language=hit.language)
        if hit.source_text is not None:
            citation["source_text"] = hit.source_text
    return citation


@dataclass
class AnswerResult:
    public: dict
    context: dict[str, FindHit]
    evidence: list[list[str]]
    question: Question


def _claims(
    config: Config, question: Question, context: dict[str, FindHit]
) -> tuple[list[dict], list[list[str]]]:
    if not context:
        return [], []
    check_support = config.answer.support_check and config.models["classify"].provider != "off"
    passages = {key: hit.text for key, hit in context.items()}
    claims = []
    evidence = []
    _check_deadline()
    options = {"language": question.language} if question.language else {}
    for claim in role_contracts.answer(question.original, passages, config=config, **options):
        ids = dict.fromkeys(claim["citations"])
        cited = bool(ids) and all(key in context for key in ids)
        texts = [passages[key] for key in ids] if cited else []
        evidence.append(texts)
        result = {
            "text": claim["text"],
            "citations": [_citation(context[key]) for key in ids] if cited else [],
            "uncited": not cited,
        }
        if cited and check_support:
            prompt = f"Is this claim fully supported by the passage? Claim: {claim['text']}"
            _check_deadline()
            score = role_contracts.classify(prompt, "\n".join(texts), config=config)
            result["support_score"] = score
            result["unsupported"] = score < config.answer.support_threshold
        claims.append(result)
    return claims, evidence


def answer_result(config: Config, stores: Sequence[StoreRef], question: str) -> AnswerResult:
    """Resolve citations only against windows sent to the answer role."""
    role = config.models["embed"]
    if all(store.mode == "multilingual" for store in stores):
        hits = find(stores, question, Filters(), config.answer.retrieve_k, role=role, settings=config.search)
        prepared = Question(question, question, None, "multilingual")
    else:
        hits, prepared = search(stores, question, Filters(), config.answer.retrieve_k, role=role, config=config)
    hits, relevant = _rank(config, prepared.text, hits)
    context = _context(hits, config.answer) if relevant else {}
    claims, evidence = _claims(config, prepared, context)
    abstained = not any(not claim["uncited"] for claim in claims)
    public = {
        "abstained": abstained,
        "message": "The available meetings do not contain this information." if abstained else None,
        "claims": claims,
        "closest_hits": [{**_citation(hit), "text": hit.text} for hit in hits] if abstained else [],
    }
    if prepared.language is not None:
        public.update(prepared.payload())
    return AnswerResult(public, context, evidence, prepared)


def build_answer(config: Config, stores: Sequence[StoreRef], question: str) -> dict:
    return answer_result(config, stores, question).public
