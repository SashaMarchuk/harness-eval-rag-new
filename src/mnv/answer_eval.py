"""Score answers against the context actually sent to the answer role."""

from mnv import role_contracts
from mnv.answer import answer_result
from mnv.retrieval_eval import valid_query_row


def valid_row(row):
    return isinstance(row, dict) and valid_query_row(row) and isinstance(row.get("reference_answer", ""), str)


def _relevant(hit, positions, ranges):
    first, last = positions[hit.collection][hit.item_type, hit.item_id]
    return any(
        hit.meeting_id == item["meeting_id"] and first <= item["last"] and item["first"] <= last
        for item in ranges
    )


def score_row(row, config, stores, positions):
    result = answer_result(config, stores, row["query"])
    relevant = row["relevant"]
    sent = result.context.values()
    precision = sum(_relevant(hit, positions, relevant) for hit in sent) / len(sent) if sent else None
    abstained = result.public["abstained"]
    claims = result.public["claims"]
    faithfulness = None
    if not abstained:
        supported = sum(
            bool(texts) and role_contracts.judge("supported", claim["text"], texts, config=config)["verdict"] == 1
            for claim, texts in zip(claims, result.evidence, strict=True)
        )
        faithfulness = supported / len(claims)

    correctness = None
    if "reference_answer" in row:
        statement = result.public["message"] if abstained else "\n".join(claim["text"] for claim in claims)
        correctness = role_contracts.judge(
            "correct", statement, [row["reference_answer"]], config=config
        )["verdict"]
    return {
        "context_precision": precision,
        "faithfulness": faithfulness,
        "correctness": correctness,
        "abstention_accuracy": None if relevant else int(abstained),
        "false_abstention": int(abstained) if relevant else None,
    }


def calls(gold, config, stores):
    counts = {"answer": len(gold), "judge": "one per claim"}
    support = config.answer.support_check and config.models["classify"].provider != "off"
    if config.answer.rerank == "classify" or support:
        counts["classify"] = "depends on hits and claims"
    return counts
