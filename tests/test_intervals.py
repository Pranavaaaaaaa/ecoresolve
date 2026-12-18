import numpy as np
import pytest

from ecoresolve.recovery.intervals import (classify_lag, lag_bounds, prevalence_bounds,
                                           recovery_interval)

W = (-6, 6)


def test_fully_observed_trajectory_is_exact():
    t = np.arange(-6, 13)
    a = np.array([0, -0.5, -1.2, -1.5, -1.4, -1.1, -1.0, -0.8, -0.6, -0.3, -0.2, 0, 0.1, 0, 0, 0, 0, 0, 0], float)
    r = recovery_interval(t, a, W, follow_end=12)
    assert r.status == "recovered" and r.trough_t == -3
    assert r.L == r.U == 3 and r.exact  # first of two consecutive >= -0.5 at t=3
    assert not r.relapse


def test_gap_produces_interval_not_interpolated_date():
    t = np.array([-4, -2, 0, 5, 6, 7])  # months 1-4 unobserved (cloud)
    a = np.array([-1.6, -1.3, -0.9, 0.1, 0.2, 0.0])
    r = recovery_interval(t, a, W, follow_end=12)
    assert r.status == "recovered"
    assert (r.L, r.U) == (1, 5) and not r.exact  # recovery happened in months 1..5


def test_right_censored_is_not_non_recovery():
    t = np.array([-3, -1, 2, 4, 8])
    a = np.array([-1.5, -1.4, -1.0, -0.8, 0.2])  # last obs recovered but persistence unconfirmed
    r = recovery_interval(t, a, W, follow_end=9)
    assert r.status == "right_censored"
    assert r.L == 5 and np.isinf(r.U)


def test_not_impacted_and_no_data():
    t = np.arange(-6, 7)
    assert recovery_interval(t, np.full(13, -0.3), W, 12).status == "not_impacted"
    assert recovery_interval([8, 9], [0.0, 0.0], W, 12).status == "no_data"


def test_persistence_run_broken_by_long_gap():
    t = np.array([-2, 1, 6, 7])
    a = np.array([-1.5, 0.0, 0.0, 0.0])  # 1 and 6 are 4 missing months apart (> max_gap=3)
    r = recovery_interval(t, a, W, follow_end=12, max_gap=3)
    assert r.status == "recovered"
    # run confirmed only at t=6 (6,7); obs at t=1 was recovered, so the last NON-recovered obs is the trough
    assert (r.L, r.U) == (-1, 6)


def test_relapse_flags_contradictory_trajectory():
    t = np.arange(-3, 10)
    a = np.array([-1.5, -1.2, -0.6, 0.0, 0.1, -0.2, -1.4, -1.3, -0.4, 0, 0, 0, 0])
    r = recovery_interval(t, a, W, follow_end=12)
    assert r.status == "recovered" and r.U == 0 and r.relapse


def test_lag_bounds_and_classification():
    # greenness exact at 2; moisture in [5, 7] -> D in [3, 5]
    dmin, dmax = lag_bounds([2], [2], [5], [7])
    assert (dmin[0], dmax[0]) == (3, 5)
    assert classify_lag(dmin, dmax, 2)[0] == "definite"
    assert classify_lag(dmin, dmax, 3)[0] == "definite"
    assert classify_lag(dmin, dmax, 4)[0] == "indeterminate"
    assert classify_lag(dmin, dmax, 6)[0] == "ruled_out"
    assert classify_lag(dmin, dmax, 1, "greenness")[0] == "ruled_out"


def test_censored_pairs():
    # moisture right-censored from 6, greenness recovered by 2 -> D >= 4 : definite for k<=4
    dmin, dmax = lag_bounds([1], [2], [6], [np.inf])
    assert dmin[0] == 4 and np.isinf(dmax[0])
    assert classify_lag(dmin, dmax, 3)[0] == "definite"
    assert classify_lag(dmin, dmax, 5)[0] == "unresolved_censored"
    # greenness censored -> D_min = -inf ; moisture lag cannot be ruled in
    dmin, dmax = lag_bounds([4], [np.inf], [1], [3])
    assert np.isneginf(dmin[0]) and dmax[0] == -1
    assert classify_lag(dmin, dmax, 1)[0] == "ruled_out"  # D <= -1 < 1
    assert classify_lag(dmin, dmax, 1, "greenness")[0] == "definite"
    # not defined (one index not impacted)
    dmin, dmax = lag_bounds([np.nan], [np.nan], [1], [2])
    assert classify_lag(dmin, dmax, 1)[0] == "not_defined"


def test_prevalence_bounds_contain_truth_by_construction():
    c = np.array(["definite", "ruled_out", "indeterminate", "unresolved_censored", "ruled_out"], dtype=object)
    b = prevalence_bounds(c)
    assert b["lower"] == pytest.approx(0.2) and b["upper"] == pytest.approx(0.6)
    b2 = prevalence_bounds(c, denominator=10)  # 5 extra eligible units with undefined D count as open
    assert b2["lower"] == pytest.approx(0.1) and b2["upper"] == pytest.approx(0.8)


def test_interval_always_contains_true_recovery_time_under_masking():
    """SYNTHETIC: noise-free curves with known T; random observation masks never exclude the truth."""
    rng = np.random.default_rng(1)
    for _ in range(300):
        T = int(rng.integers(-2, 10))
        t = np.arange(-6, 19)
        a = np.where(t < T, -1.5, 0.0)
        a[t == -6] = -1.5
        keep = rng.random(len(t)) < 0.45
        keep[0] = True
        r = recovery_interval(t[keep], a[keep], W, follow_end=18, max_gap=30)
        if r.status == "recovered":
            assert r.L <= T <= r.U
        elif r.status == "right_censored":
            assert T >= r.L


def test_impact_persistence_rejects_single_noisy_low_value():
    t = np.arange(-6, 10)
    a = np.zeros(16)
    a[3] = -2.0  # one isolated low observation
    assert recovery_interval(t, a, W, 9, impact_persistence=1).status == "recovered"
    assert recovery_interval(t, a, W, 9, impact_persistence=2).status == "not_impacted"
    a[4] = -1.2  # now two consecutive
    r = recovery_interval(t, a, W, 9, impact_persistence=2)
    assert r.status == "recovered" and r.trough_t == -3 and r.U == -1


def test_persistent_relapse_needs_two_consecutive_low_observations():
    from ecoresolve.recovery.intervals import persistent_relapse
    t = np.arange(0, 12)
    single = np.zeros(12)
    single[7] = -2.0  # one noisy low observation after recovery at 3
    double = single.copy()
    double[8] = -1.5
    assert not persistent_relapse(t, single, 3, 11)
    assert persistent_relapse(t, double, 3, 11)
    assert not persistent_relapse(t, double, np.inf, 11)
    gap = np.full(12, np.nan)
    gap[[5, 10]] = -2.0  # two low values 5 months apart: gap > 3, not a run
    assert not persistent_relapse(t, gap, 3, 11)
