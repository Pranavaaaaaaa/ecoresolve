"""Phase 6: exact interval-regret extremes vs brute force (SYNTHETIC small examples only)."""
from __future__ import annotations

import itertools
from fractions import Fraction

import numpy as np
import pytest

from ecoresolve.planning import regret_bounds as RB


@pytest.mark.parametrize("seed", range(12))
def test_extremes_match_brute_force_random_boxes(seed):
    rng = np.random.default_rng(seed)
    n, k = 5, 2
    L = rng.integers(0, 5, n).tolist()
    U = [lo + int(w) for lo, w in zip(L, rng.integers(0, 3, n))]
    for sel in itertools.combinations(range(n), k):
        e = RB.box_extremes(sel, L, U, k)
        bmin, bmax, zero = RB.brute_extremes(sel, L, U, k)
        assert e["min"] == bmin and e["max"] == bmax
        assert e["zero_denominator_possible"] == zero


def test_ties_and_overlapping_optima():
    L, U = [3, 3, 3, 1], [3, 3, 3, 4]          # three tied blocks; a fourth that may overtake
    for sel in itertools.combinations(range(4), 2):
        e = RB.box_extremes(sel, L, U, 2)
        assert (e["min"], e["max"]) == RB.brute_extremes(sel, L, U, 2)[:2]


def test_zero_width_equals_point_value():
    L = U = [5, 2, 7, 1]
    e = RB.box_extremes((0, 1), L, U, 2)
    assert e["min"] == e["max"] == e["all_low"] == e["all_high"] == Fraction(12 - 7, 12)


def test_zero_denominator_flagged():
    L, U = [0, 0, 0], [1, 0, 2]
    e = RB.box_extremes((1,), L, U, 1)
    assert e["zero_denominator_possible"] is True
    assert e["all_low"] is None          # undefined, not 0
    assert e["max"] == 1                  # selected block stuck at 0 while another is positive


def test_all_low_all_high_do_not_bracket():
    # selected block A wide, outside block B wide: the extremes are mixed completions
    L, U = [4, 4, 0], [10, 10, 0]
    sel = (0,)
    e = RB.box_extremes(sel, L, U, 1)
    assert e["all_low"] == e["all_high"] == 0          # A ties B at both all-low and all-high
    assert e["min"] == 0 and e["max"] == Fraction(10 - 4, 10)   # mixed completion (A low, B high) differs
    assert (e["min"], e["max"]) == RB.brute_extremes(sel, L, U, 1)[:2]


def test_dominance_shared_denominator():
    L, U = [10, 5, 3, 0], [12, 6, 4, 9]
    assert RB.dominance((0, 1), (0, 2), L, U) == "first_never_worse_strict"
    assert RB.dominance((0, 2), (0, 1), L, U) == "second_never_worse_strict"
    assert RB.dominance((0, 1), (0, 3), L, U) == "undetermined"
    assert RB.dominance((0, 1), (1, 0), L, U) == "identical"
    # verify by brute force that 'never worse' holds for every completion
    for v in itertools.product(*[range(a, b + 1) for a, b in zip(L, U)]):
        r1, r2 = RB.regret((0, 1), v, 2), RB.regret((0, 2), v, 2)
        assert r1 <= r2


def test_identified_topk():
    ok, top, info = RB.identified_topk([9, 8, 3, 1], [9, 9, 4, 2], 2)
    assert ok and top == [0, 1] and info["max_upper_outside"] == 4
    ok, _, _ = RB.identified_topk([9, 3, 3], [9, 5, 4], 2)
    assert not ok


def test_exact_minimax_brute():
    ids = list("ABCDEF")
    V = [[5, 1], [4, 4], [1, 5], [3, 3], [0, 0], [2, 2]]
    r = RB.exact_minimax(ids, V, 2)
    assert r["n_sets"] == 15 and r["winner"] == ["B", "D"]
    assert r["max_regret"] == max(Fraction(9 - 7, 9), Fraction(9 - 7, 9))
