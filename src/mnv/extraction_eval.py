"""Match stored extraction items to gold utterance ranges."""

from collections import Counter
from fractions import Fraction


def _overlap(a, b):
    first = max(a["first"], b["first"])
    last = min(a["last"], b["last"])
    intersection = max(0, last - first + 1)
    union = a["last"] - a["first"] + b["last"] - b["first"] + 2 - intersection
    return Fraction(intersection, union)


def match_counts(gold, predicted):
    pairs = []
    for i, expected in enumerate(gold):
        for j, actual in enumerate(predicted):
            if expected["type"] == actual["type"]:
                overlap = _overlap(expected, actual)
                if overlap >= Fraction(1, 2):
                    pairs.append((overlap, i, j))

    used_gold, used_predictions = set(), set()
    matches = Counter()
    for _, i, j in sorted(pairs, key=lambda pair: -pair[0]):
        if i not in used_gold and j not in used_predictions:
            used_gold.add(i)
            used_predictions.add(j)
            matches[gold[i]["type"]] += 1
    return matches
