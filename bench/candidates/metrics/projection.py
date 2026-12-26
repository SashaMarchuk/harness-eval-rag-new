def project(relevant, hits):
    """Give each range to its first overlapping hit. Keep misses in the ideal ranking."""
    judgments = {}
    ranking = {str(rank): -float(rank) for rank in range(1, len(hits) + 1)}
    for index, item in enumerate(relevant):
        document = f"missing-{index}"
        for rank, (meeting, first, last) in enumerate(hits, 1):
            if (meeting == item["meeting_id"]
                    and first <= item["last"] and item["first"] <= last):
                document = str(rank)
                break
        judgments[document] = max(judgments.get(document, 0), item.get("grade", 1))
    return {"q": judgments}, {"q": ranking}
