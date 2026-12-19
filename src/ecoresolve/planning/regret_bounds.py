"""Exact regret arithmetic under per-block interval uncertainty (Phase 6 correction of the Phase-5 stress supplement).

Setting. Universe of n blocks; a fixed set S of size k; each block's opportunity v_i is an unknown integer in [L_i, U_i]
(pixel counts). Regret R(S, v) = 1 - sum_{i in S} v_i / T_k(v), where T_k(v) is the sum of the k largest entries of v.

Extremes over the box (exact for the box of block totals):
  min R = R(S, v*) with v*_i = U_i for i in S and L_i otherwise;
  max R = R(S, v_*) with v_*_i = L_i for i in S and U_i otherwise.
Proof sketch (T_k > 0). Write R = (T - N)/T with N = sum_S v and N <= T. Raising v_j (j in S) by d raises N by d and T by
some e in [0, d]; (T + e - N - d)/(T + e) <= (T - N)/T because d >= e and N <= T. Raising v_j (j not in S) leaves N and
cannot lower T, so R cannot fall. Hence R is non-increasing in v_S and non-decreasing in v_{not S}.
A zero denominator (T_k = 0) is flagged separately, never silently treated as 0 regret.
These bounds can be conservative for real land-cover completions, because neighbouring blocks' unknown pixels are not
independent of each other's labels inside a block (block totals share pixels' neighbourhoods).

The all-low (v = L) and all-high (v = U) completions are SCENARIOS; their min/max do not bracket regret in general.
"""
from __future__ import annotations

import itertools
from fractions import Fraction
from typing import Sequence


def topk_sum(v: Sequence[int], k: int) -> int:
    return sum(sorted(v, reverse=True)[:k])


def regret(sel: Sequence[int], v: Sequence[int], k: int):
    """Exact regret of index set `sel` under completion v; None if the denominator is 0."""
    t = topk_sum(v, k)
    if t == 0:
        return None
    return Fraction(t - sum(v[i] for i in sel), t)


def box_extremes(sel: Sequence[int], L: Sequence[int], U: Sequence[int], k: int) -> dict:
    """Exact min and max regret of `sel` over the integer box prod [L_i, U_i]."""
    s = set(sel)
    assert all(lo <= hi for lo, hi in zip(L, U)) and len(s) == k
    vmin = [U[i] if i in s else L[i] for i in range(len(L))]
    vmax = [L[i] if i in s else U[i] for i in range(len(L))]
    zero_possible = topk_sum(L, k) == 0
    return {"min": regret(sel, vmin, k), "max": regret(sel, vmax, k),
            "all_low": regret(sel, list(L), k), "all_high": regret(sel, list(U), k),
            "zero_denominator_possible": zero_possible}


def brute_extremes(sel, L, U, k):
    """Brute force over every integer completion (tests only; small boxes)."""
    vals = [r for v in itertools.product(*[range(lo, hi + 1) for lo, hi in zip(L, U)]) if (r := regret(sel, v, k)) is not None]
    zero = any(topk_sum(v, k) == 0 for v in itertools.product(*[range(lo, hi + 1) for lo, hi in zip(L, U)]))
    return (min(vals) if vals else None), (max(vals) if vals else None), zero


def dominance(a: Sequence[int], b: Sequence[int], L, U) -> str:
    """Pairwise comparison of two equal-size sets under a SHARED completion (shared denominator).
    'a>=b always' if sum_{a\\b} L >= sum_{b\\a} U (a's regret never exceeds b's); symmetric; else 'undetermined'.
    'identical' if the sets are equal. Strictness is reported separately."""
    A, B = set(a), set(b)
    if A == B:
        return "identical"
    da, db = A - B, B - A
    if sum(L[i] for i in da) >= sum(U[i] for i in db):
        return "first_never_worse" + ("_strict" if sum(L[i] for i in da) > sum(U[i] for i in db) else "")
    if sum(L[i] for i in db) >= sum(U[i] for i in da):
        return "second_never_worse" + ("_strict" if sum(L[i] for i in db) > sum(U[i] for i in da) else "")
    return "undetermined"


def identified_topk(L, U, k) -> tuple[bool, list[int], dict]:
    """Is the top-k set the same for every completion? Candidate = top-k by L (ties by index); identified iff
    min L inside > max U outside (strict; ties make the set non-unique)."""
    order = sorted(range(len(L)), key=lambda i: (-L[i], i))
    inside, outside = order[:k], order[k:]
    lo_in = min(L[i] for i in inside)
    hi_out = max((U[i] for i in outside), default=-1)
    return lo_in > hi_out, sorted(inside), {"min_lower_inside": lo_in, "max_upper_outside": hi_out}


def exact_minimax(ids: Sequence[str], V: Sequence[Sequence[int]], k: int) -> dict:
    """Independent exact enumeration (integer cross-multiplication; no floats).
    V: rows = blocks, cols = scenarios. Returns winner, its max regret, runner-up and tie counts."""
    n, m = len(V), len(V[0])
    O = [topk_sum([V[i][s] for i in range(n)], k) for s in range(m)]
    assert all(o > 0 for o in O)

    def key(c):
        R = [Fraction(O[s] - sum(V[i][s] for i in c), O[s]) for s in range(m)]
        return (max(R), sum(R) / m, tuple(sorted(ids[i] for i in c)))
    best = []
    count = 0
    for c in itertools.combinations(range(n), k):
        count += 1
        best.append(key(c))
    best.sort()
    top = best[0]
    ties = sum(1 for b in best if b[0] == top[0])
    runner = next(b for b in best if b[0] > top[0])
    return {"n_sets": count, "winner": list(top[2]), "max_regret": top[0], "mean_regret": top[1],
            "ties_at_optimum": ties, "runner_up": list(runner[2]), "runner_up_max_regret": runner[0]}
