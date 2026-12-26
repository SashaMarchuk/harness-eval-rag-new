from lexical_search import Adapter as Search

from mnv.find import ranked_ids

PACKAGES = {}


def normalized(scores):
    values = {key: scores[key] for key in ranked_ids(scores)}
    if not values:
        return {}
    low, high = min(values.values()), max(values.values())
    if high == low:
        return dict.fromkeys(values, 1.0)
    return {key: (value - low) / (high - low) for key, value in values.items()}


class Adapter(Search):
    weight = 0.0

    def rank(self, lexical, vector):
        words = normalized({key: value for key, value in lexical.items() if value > 0})
        dense = normalized(vector)
        scores = {
            key: self.weight * words.get(key, 0) + (1 - self.weight) * dense.get(key, 0)
            for key in words.keys() | dense.keys()
        }
        return ranked_ids(scores, 10)
