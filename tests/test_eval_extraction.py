"""Offline extraction evaluation checks."""

from fractions import Fraction

import pytest

from mnv import extraction_eval


def item(first, last, kind="commitment"):
    return {"type": kind, "first": first, "last": last}


def test_overlap_too_small():
    expected, actual = item(3, 6), item(5, 8)
    assert extraction_eval._overlap(expected, actual) == Fraction(2, 6)
    assert extraction_eval.match_counts([expected], [actual]) == {}


@pytest.mark.parametrize(("gold", "predicted", "count"), [
    ([item(1, 2)], [item(2, 2)], 1),
    ([item(1, 2)], [item(3, 4)], 0),
    ([item(1, 2)], [item(1, 2, "quote")], 0),
    ([item(1, 2)] * 2, [item(1, 2)], 1),
    ([item(1, 2)], [item(1, 2)] * 2, 1),
    ([item(1, 2), item(1, 1)], [item(1, 1), item(2, 2)], 2),
    ([item(1, 2), item(1, 1)], [item(1, 2), item(2, 2)], 1),
    ([item(1, 10**30)], [item(1, 10**30 // 2)], 1),
])
def test_competing_ranges(gold, predicted, count):
    assert extraction_eval.match_counts(gold, predicted)["commitment"] == count
