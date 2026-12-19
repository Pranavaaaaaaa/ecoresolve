"""Tests for the frozen hierarchical scoring used in the Phase-4 audit and decision (SYNTHETIC toy data only)."""
import itertools

import numpy as np
import pandas as pd

from ecoresolve.evaluation.hierarchical import hier_mae, hier_mean, hier_weights, paired_label_bounds, weighted_decomposition


def _toy(seed=0):
    rng = np.random.default_rng(seed)
    rows = []
    for p in ("2014-H1", "2014-H2", "2015-H1"):
        for c, nb in (("A", 1), ("B", 3), ("C", 2)):
            if p == "2015-H1" and c == "C":
                continue
            for k in range(nb):
                lo = rng.uniform(0, 0.4)
                up = lo + rng.uniform(0, 0.3)
                rows.append({"period": p, "cell_id": c, "block_id": f"{c}{k}", "lab_lower": lo, "lab_upper": up,
                             "lab_mid": (lo + up) / 2, "pa": rng.uniform(0, 0.6), "pb": rng.uniform(0, 0.6)})
    return pd.DataFrame(rows)


def test_weights_sum_to_one_and_match_nested_mean():
    d = _toy()
    w = hier_weights(d)
    assert np.isclose(w.sum(), 1.0)
    v = np.random.default_rng(1).normal(size=len(d))
    assert np.isclose((w * v).sum(), hier_mean(d, v))


def test_hier_mae_equals_manual_nested():
    d = _toy()
    e = (d.pa - d.lab_mid).abs()
    manual = np.mean([np.mean([e[(d.period == p) & (d.cell_id == c)].mean() for c in d[d.period == p].cell_id.unique()])
                      for p in d.period.unique()])
    assert np.isclose(hier_mae(d, "pa", "lab_mid"), manual)


def test_label_bounds_match_brute_force():
    d = _toy(3).head(6).reset_index(drop=True)
    w = hier_weights(d)
    grid = [np.linspace(r.lab_lower, r.lab_upper, 4) for r in d.itertuples()]
    pa, pb = d.pa.to_numpy(), d.pb.to_numpy()
    vals = [float((w * (np.abs(pa - np.array(ys)) - np.abs(pb - np.array(ys)))).sum()) for ys in itertools.product(*grid)]
    lo, hi = paired_label_bounds(d, "pa", "pb")
    assert np.isclose(lo, min(vals)) and np.isclose(hi, max(vals))


def test_label_bounds_point_labels_collapse():
    d = _toy(4)
    d["lab_upper"] = d.lab_lower
    lo, hi = paired_label_bounds(d, "pa", "pb")
    exact = hier_mae(d, "pa", "lab_lower") - hier_mae(d, "pb", "lab_lower")
    assert np.isclose(lo, exact) and np.isclose(hi, exact)


def test_decomposition_adds_up_without_renormalisation():
    d = _toy(5)
    m = d.lab_upper - d.lab_lower <= 0.1
    r = weighted_decomposition(d, "pa", "pb", m)
    assert np.isclose(r["contribution_in"] + r["contribution_out"], r["total"])
    assert np.isclose(r["total"], hier_mae(d, "pa", "lab_mid") - hier_mae(d, "pb", "lab_mid"))
