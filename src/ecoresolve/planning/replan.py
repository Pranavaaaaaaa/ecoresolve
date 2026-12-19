"""Bounded survey replanning after a new map (Phase 6, part C). Exact arithmetic; planning preference only.

Six losses for a k-set S on a fixed universe:
  * four design scenarios (GLCLUC 2020 and WorldCover 2020 at 60/120 m): exact regret against each scenario's top-k sum;
  * two WorldCover 2021 scenarios (60/120 m) with unknown pixels: the CONSERVATIVE (maximum) regret over the per-block
    interval box (selected blocks at their lower count, all others at their upper count; see regret_bounds).
Candidates: the frozen list and every list with exactly one replacement (k * (n - k) + 1 sets).
Ranking: largest of the six losses, then fewer swaps, then lower mean of the six losses, then sorted block ids.
This is a conservative planning preference, not a calibrated probability or a cost model.
"""
from __future__ import annotations

from fractions import Fraction
from typing import Sequence

from ecoresolve.planning import regret_bounds as RB

DESIGN = ("glcluc_60m", "glcluc_120m", "wc2020_60m", "wc2020_120m")
LATER = ("wc2021_60m", "wc2021_120m")


def six_losses(sel_idx: Sequence[int], design: dict[str, list[int]], later_lo: dict[str, list[int]],
               later_hi: dict[str, list[int]], k: int) -> dict:
    out = {}
    for s in DESIGN:
        out[s] = RB.regret(sel_idx, design[s], k)
    for s in LATER:
        e = RB.box_extremes(sel_idx, later_lo[s], later_hi[s], k)
        out[s + "_max"] = e["max"]
        out[s + "_min"] = e["min"]
        out[s + "_zero_denominator_possible"] = e["zero_denominator_possible"]
    return out


def candidates(frozen: Sequence[str], universe: Sequence[str], unavailable: Sequence[str] = ()) -> list[dict]:
    """The frozen list plus every single replacement; sets containing an unavailable block are removed."""
    fz = sorted(frozen)
    outs = [b for b in universe if b not in fz]
    sets = [{"blocks": fz, "swaps": 0, "out": None, "in": None}]
    for o in fz:
        for i in outs:
            sets.append({"blocks": sorted([b for b in fz if b != o] + [i]), "swaps": 1, "out": o, "in": i})
    bad = set(unavailable)
    return [c for c in sets if not bad & set(c["blocks"])]


def evaluate(cands: list[dict], universe: Sequence[str], design, later_lo, later_hi, k: int) -> list[dict]:
    pos = {b: n for n, b in enumerate(universe)}
    rows = []
    for c in cands:
        L = six_losses([pos[b] for b in c["blocks"]], design, later_lo, later_hi, k)
        six = [L[s] for s in DESIGN] + [L[s + "_max"] for s in LATER]
        assert all(x is not None for x in six), "zero denominator: rank undefined"
        rows.append({**c, "losses": L, "max_loss": max(six), "mean_loss": sum(six, Fraction(0)) / 6,
                     "design_max": max(L[s] for s in DESIGN)})
    rows.sort(key=lambda r: (r["max_loss"], r["swaps"], r["mean_loss"], tuple(r["blocks"])))
    for n, r in enumerate(rows, 1):
        r["rank"] = n
    return rows
