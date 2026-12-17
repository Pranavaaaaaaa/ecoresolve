import numpy as np
import pandas as pd
import pytest

from ecoresolve.evaluation import spatial_block_folds, temporal_split
from ecoresolve.models import cumulative_from_hazards, expand_person_period, horizon_probabilities


def test_person_period_expansion_rules():
    df = pd.DataFrame({
        "event_id": ["a", "b", "c", "d"],
        "event_observed": [True, False, True, True],
        "time": [3, None, 5, 0],
        "lower": [2, None, 1, -1],
        "censor_time": [None, 2, None, None],
    })
    pp = expand_person_period(df)
    a = pp[pp.event_id == "a"]
    assert list(a.k) == [1, 2, 3] and list(a.y) == [0, 0, 1]
    b = pp[pp.event_id == "b"]
    assert list(b.k) == [1, 2] and b.y.sum() == 0
    c = pp[pp.event_id == "c"]  # interval censored (1, 5]: only k=1 retained, no event row
    assert list(c.k) == [1] and c.y.sum() == 0
    assert (pp.event_id == "d").sum() == 0  # immediate recovery has no at-risk rows


def test_cumulative_probabilities_are_monotone_across_horizons():
    rng = np.random.default_rng(0)
    h = rng.uniform(0, 1, size=(200, 12))
    F = cumulative_from_hazards(h)
    assert np.all(np.diff(F, axis=1) >= -1e-12)
    hp = horizon_probabilities(h)
    assert (hp.p_recover_3m <= hp.p_recover_6m + 1e-12).all()
    assert (hp.p_recover_6m <= hp.p_recover_12m + 1e-12).all()
    with pytest.raises(ValueError):
        cumulative_from_hazards(np.array([[1.2]]))


def test_constant_hazard_matches_geometric():
    F = cumulative_from_hazards(np.full((1, 6), 0.2))
    assert F[0, -1] == pytest.approx(1 - 0.8 ** 6)


def test_spatial_folds_buffer_and_disjointness():
    rng = np.random.default_rng(1)
    x, y = rng.uniform(0, 50_000, 500), rng.uniform(0, 50_000, 500)
    seen = np.zeros(500, int)
    for tr, te in spatial_block_folds(x, y, block_size_m=10_000, n_folds=5, buffer_m=2_000):
        assert len(np.intersect1d(tr, te)) == 0
        d = np.sqrt((x[tr, None] - x[None, te]) ** 2 + (y[tr, None] - y[None, te]) ** 2)
        assert d.min() > 2_000
        seen[te] += 1
    assert (seen == 1).all()  # every sample tested exactly once


def test_groups_never_straddle_folds():
    x = np.array([0, 15_000, 30_000, 45_000] * 5, float)
    y = np.zeros(20)
    groups = np.repeat(np.arange(5), 4)  # each group spans 4 blocks
    for tr, te in spatial_block_folds(x, y, 10_000, n_folds=3, groups=groups):
        assert not set(groups[tr]) & set(groups[te])


def test_temporal_split_excludes_straddling_trajectories():
    df = pd.DataFrame({"t0": ["2016-01-01", "2019-06-01", "2021-03-01"],
                       "followup_end": ["2017-12-01", "2021-05-01", "2022-12-01"]})
    tr, te, st = temporal_split(df, "2021-01-01")
    assert list(tr) == [0] and list(te) == [2] and list(st) == [1]
