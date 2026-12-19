"""Phase-2C tests: row reconciliation, horizon status, gap handling, cutoff invariance (origin safety)."""
import numpy as np

from ecoresolve.recovery.baseline import episode_baseline
from ecoresolve.recovery.endpoints import (PAIRED_STATES, block_fractions, first_confirmed_run, horizon_label,
                                           horizon_status, issue_state, paired_final_state, paired_horizon_status, runs)
from ecoresolve.recovery.intervals import recovery_interval


def test_paired_states_partition_P1():
    rng = np.random.default_rng(0)
    opts = np.array(["recovered", "right_censored", "not_impacted", "no_data"], dtype=object)
    g, m = rng.choice(opts, 5000), rng.choice(opts, 5000)
    s = paired_final_state(g, m)
    p1 = np.isin(g, ["recovered", "right_censored"]) & np.isin(m, ["recovered", "right_censored"])
    counts = {k: int((s == k).sum()) for k in PAIRED_STATES}
    assert sum(counts.values()) == p1.sum()
    assert (s[~p1] == "not_P1").all()
    # censored-any within P1 equals P1 - P2
    cens_any = p1 & ((g == "right_censored") | (m == "right_censored"))
    assert cens_any.sum() == p1.sum() - counts["both_recovered"]


def test_horizon_status_exclusive_and_monotone():
    L = np.array([1, 1, 5, 2, 7, np.nan])
    U = np.array([1, 4, np.inf, np.inf, 9, np.nan])
    s3 = horizon_status(L, U, 3)
    assert list(s3) == ["recovered_by_h", "unresolved", "not_recovered_through_h", "unresolved", "not_recovered_through_h", "not_defined"]
    for h in range(0, 12):  # a unit recovered by h stays recovered by h+1; non-recovery through h implies through h-1
        a, b = horizon_status(L, U, h), horizon_status(L, U, h + 1)
        assert not ((a == "recovered_by_h") & (b != "recovered_by_h")).any()
        assert not ((b == "not_recovered_through_h") & (a != "not_recovered_through_h")).any()
    p = paired_horizon_status([1, 1], [2, 2], [1, 8], [3, 9], 4)
    assert list(p) == ["both_recovered_by_h", "not_both_through_h"]


def test_gap_handling_runs_and_intervals():
    t = np.array([0, 1, 2, 6, 7, 12, 13])
    f = np.array([1, 1, 0, 1, 1, 1, 1], bool)
    assert runs(t, f, 2, 3) == [(0, 1), (3, 4), (5, 6)]
    assert runs(t, f, 2, 4) == [(0, 1), (3, 6)]  # 7 -> 12 is 4 missing months: one run at max_gap 4, two at max_gap 3
    # a recovery 'run' split by a 4-month gap is not a run at max_gap 3
    s, c = first_confirmed_run([0, 5], [True, True], 2, 3)
    assert np.isnan(s) and np.isnan(c)
    s, c = first_confirmed_run([0, 4], [True, True], 2, 3)
    assert (s, c) == (0, 4)
    # interval across a long gap: L = last non-recovered + 1, U = first obs of the run -> wide, never zero width
    ri = recovery_interval([-3, -2, 0, 1, 9, 10], [-2, -2, -2, -1.5, 0, 0], (-3, 6), 20, impact_persistence=2)
    assert ri.status == "recovered" and (ri.L, ri.U) == (2, 9)
    # back-to-back months give zero width (exact) -- the bracketed quantity is the observed crossing, not the truth
    ri = recovery_interval([-3, -2, 0, 1, 2, 3], [-2, -2, -2, -1.5, 0, 0], (-3, 6), 20, impact_persistence=2)
    assert ri.L == ri.U == 2 and ri.exact


def _pixel(rng, n=60, rec_at=30):
    t = np.arange(n)
    zG = np.where(t < rec_at, -2.0, 0.5) + rng.normal(0, 0.05, n)
    zM = np.where(t < rec_at + 1, -2.0, 0.5) + rng.normal(0, 0.05, n)
    return t, zG, zM


def _same(a, b):
    return all((x == y) or (isinstance(x, float) and np.isnan(x) and np.isnan(y)) for x, y in zip(vars(a).values(), vars(b).values()))


def test_issue_state_cutoff_invariance():
    """Changing or deleting every observation at or after the issue month leaves the issue-time state unchanged."""
    rng = np.random.default_rng(1)
    for _ in range(200):
        t, zG, zM = _pixel(rng, rec_at=int(rng.integers(5, 50)))
        mask = rng.random(len(t)) < 0.3
        zG[mask] = np.nan
        issue = int(rng.integers(10, 55))
        a = issue_state(t, zG, zM, onset=0, issue=issue)
        zG2, zM2 = zG.copy(), zM.copy()
        fut = t >= issue
        zG2[fut] = rng.normal(0, 3, fut.sum())
        zM2[fut] = np.nan
        b = issue_state(t, zG2, zM2, onset=0, issue=issue)
        c = issue_state(t[~fut], zG[~fut], zM[~fut], onset=0, issue=issue)
        assert _same(a, b) and _same(a, c)


def test_issue_state_rules():
    t = np.arange(20)
    zG = np.r_[np.full(10, -2.0), np.full(10, 0.0)]
    zM = zG.copy()
    assert issue_state(t, zG, zM, 0, 8).in_risk_set
    assert issue_state(t, zG, zM, 0, 13).reason == "joint recovery already confirmed before issue"
    zM2 = np.full(20, 0.0)
    assert issue_state(t, zG, zM2, 0, 8).reason == "not impacted in both indices before issue"
    zG3 = zG.copy()
    zG3[3:8] = np.nan
    zM3 = zG3.copy()
    assert issue_state(t, zG3, zM3, 0, 8).reason == "no observation in the last months before issue"


def test_horizon_label_statuses():
    t = np.arange(30)
    z = np.r_[np.full(12, -2.0), np.full(18, 0.0)]
    st, L, U = horizon_label(t, z, z, issue=10, horizon=6)
    assert st == "confirmed_recovery" and L == U == 12
    z2 = np.r_[np.full(20, -2.0), np.full(10, 0.0)]
    st, L, U = horizon_label(t, z2, z2, issue=10, horizon=6)
    assert st == "observed_non_recovery" and L > 15
    z3 = z.copy()
    z3[11:16] = np.nan  # unobserved through the horizon
    st, L, U = horizon_label(t, z3, z3, issue=10, horizon=6)
    assert st == "unresolved"
    # joint: G recovered, M not -> not a joint recovery
    st, *_ = horizon_label(t, z, z2, issue=10, horizon=6)
    assert st == "observed_non_recovery"
    st, *_ = horizon_label(t, z, z2, issue=10, horizon=6, joint=False, index="G")
    assert st == "confirmed_recovery"
    # nothing beyond the confirmation limit (issue + horizon + max_gap) is used
    z4 = np.r_[np.full(16, -2.0), np.full(3, np.nan), np.full(11, 0.0)]
    a = horizon_label(t, z4, z4, issue=10, horizon=6)
    z5 = z4.copy()
    z5[20:] = -5
    assert a[0] == horizon_label(t, z5, z5, issue=10, horizon=6)[0]


def test_block_fractions_bounds():
    f = block_fractions(["confirmed_recovery"] * 3 + ["unresolved"] * 2 + ["observed_non_recovery"] * 5)
    assert (f["lower"], f["upper"], f["mid"]) == (0.3, 0.5, 0.4)


def test_baseline_dry_season_centre_is_pre_onset():
    """The dry-season NDVI used for H1a strata is the pre-onset baseline centre: altering post-onset data cannot change it."""
    months = __import__("pandas").date_range("1994-01-01", "2010-12-01", freq="MS")
    rng = np.random.default_rng(3)
    x = rng.normal(0.5, 0.05, (len(months), 7))
    onset = 150
    excl = np.zeros(len(months), bool)
    c1, s1, _ = episode_baseline(x, months, onset, 8, excl, 4, 0.02, False)
    x2 = x.copy()
    x2[onset:] = rng.normal(-5, 1, x2[onset:].shape)
    c2, s2, _ = episode_baseline(x2, months, onset, 8, excl, 4, 0.02, False)
    assert np.allclose(c1, c2, equal_nan=True) and np.allclose(s1, s2, equal_nan=True)
