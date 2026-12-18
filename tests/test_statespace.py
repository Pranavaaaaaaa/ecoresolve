"""Tests for the measurement-aware latent-state model (synthetic inputs only)."""
import numpy as np
import pytest
from scipy.stats import multivariate_normal

from ecoresolve.recovery.statespace import (SSMParams, ffbs, fit_ssm, kalman_filter, recovery_from_paths,
                                            robust_smooth, rts_smoother, summarise_pair)


def _ar1_cov(T, phi, q, r):
    v = q / (1 - phi ** 2)
    i = np.arange(T)
    return v * phi ** np.abs(i[:, None] - i[None, :]) + r * np.eye(T)


def test_loglik_matches_dense_gaussian_with_missing():
    rng = np.random.default_rng(1)
    T, phi, q, r = 15, 0.7, 0.3, 0.5
    cov = _ar1_cov(T, phi, q, r)
    y = rng.multivariate_normal(np.zeros(T), cov)
    y[[2, 3, 9]] = np.nan
    obs = np.isfinite(y)
    dense = multivariate_normal(np.zeros(obs.sum()), cov[np.ix_(obs, obs)]).logpdf(y[obs])
    kf = kalman_filter(y[:, None, None], None, SSMParams(np.array([phi]), np.array([q]), np.array([r])))
    assert kf["loglik"][0] == pytest.approx(dense, rel=1e-8)


def test_filter_is_origin_safe_smoother_is_not():
    rng = np.random.default_rng(2)
    p = SSMParams(np.array([0.8]), np.array([0.2]), np.array([0.4]))
    y = rng.normal(size=(30, 5, 1))
    y2 = y.copy()
    y2[20:] += 5.0  # change only the "future" after t = 19
    a, b = kalman_filter(y, None, p), kalman_filter(y2, None, p)
    np.testing.assert_allclose(a["m"][:20], b["m"][:20])
    sa, _ = rts_smoother(a, p)
    sb, _ = rts_smoother(b, p)
    assert not np.allclose(sa[:20], sb[:20])  # smoothing uses the future: retrospective labels only


def test_ffbs_draws_match_smoother_moments():
    rng = np.random.default_rng(3)
    p = SSMParams(np.array([0.6]), np.array([0.3]), np.array([0.5]))
    y = rng.normal(size=(25, 3, 1))
    y[5:9] = np.nan
    kf = kalman_filter(y, None, p)
    ms, Cs = rts_smoother(kf, p)
    d = ffbs(kf, p, 4000, np.random.default_rng(4))
    np.testing.assert_allclose(d.mean(0)[..., 0], ms[..., 0], atol=0.05)
    np.testing.assert_allclose(d.var(0)[..., 0], Cs[..., 0, 0], rtol=0.12)


def test_bivariate_without_correlation_equals_two_univariate():
    rng = np.random.default_rng(5)
    y = rng.normal(size=(20, 4, 2))
    y[3, 1, 0] = np.nan  # partial missingness
    pb = SSMParams(np.array([0.5, 0.8]), np.array([0.2, 0.1]), np.array([0.6, 0.3]))
    kb = kalman_filter(y, None, pb)
    for j in range(2):
        pu = SSMParams(pb.phi[[j]], pb.q[[j]], pb.r[[j]])
        ku = kalman_filter(y[:, :, [j]], None, pu)
        np.testing.assert_allclose(kb["m"][..., j], ku["m"][..., 0], atol=1e-8)
    total_u = sum(kalman_filter(y[:, :, [j]], None, SSMParams(pb.phi[[j]], pb.q[[j]], pb.r[[j]]))["loglik"] for j in range(2))
    np.testing.assert_allclose(kb["loglik"], total_u, rtol=1e-8)


def test_quality_weight_reduces_measurement_variance():
    p = SSMParams(np.array([0.7]), np.array([0.2]), np.array([1.0]), alpha=1.0)
    y = np.zeros((5, 2, 1))
    y[2] = 2.0
    n = np.ones((5, 2))
    n[:, 1] = 4.0  # four scenes in each composite of pixel 1
    kf = kalman_filter(y, n, p)
    assert kf["m"][2, 1, 0] > kf["m"][2, 0, 0]  # better composites pull the state harder


def test_fit_recovers_parameters_roughly():
    rng = np.random.default_rng(6)
    T, P, phi, q, r = 96, 300, 0.75, 0.25, 0.4
    x = np.zeros((T, P))
    x[0] = rng.normal(0, np.sqrt(q / (1 - phi ** 2)), P)
    for t in range(1, T):
        x[t] = phi * x[t - 1] + rng.normal(0, np.sqrt(q), P)
    y = x + rng.normal(0, np.sqrt(r), (T, P))
    y[rng.random((T, P)) < 0.4] = np.nan
    p, info = fit_ssm(y[:, :, None], fit_alpha=False, max_pixels=300)
    assert info["converged"]
    assert p.phi[0] == pytest.approx(phi, abs=0.1)
    assert p.r[0] == pytest.approx(r, rel=0.25)
    assert p.q[0] == pytest.approx(q, rel=0.35)


def test_recovery_from_paths_known_crossing_censoring_and_no_impact():
    rel = np.arange(-8, 13)
    base = np.zeros(len(rel))
    rec = base.copy()
    rec[(rel >= -6) & (rel <= 2)] = -2.0  # impacted, recovers (>= -0.5) from rel 3 on
    cens = base.copy()
    cens[rel >= -6] = -2.0  # never recovers
    none = base - 0.2  # never impacted
    paths = np.stack([rec, cens, none], axis=1)[None]  # (1, T, 3)
    imp, T = recovery_from_paths(paths, rel, (-8, 6), 12)
    assert imp[0].tolist() == [True, True, False]
    assert T[0, 0] == 3 and np.isinf(T[0, 1]) and np.isnan(T[0, 2])


def test_summarise_pair_classes():
    S = 100
    TG = np.full((S, 3), 2.0)
    TM = np.stack([np.full(S, 5.0), np.full(S, 2.0), np.r_[np.full(50, 5.0), np.full(50, 2.0)]], 1)
    imp = np.ones((S, 3), bool)
    s = summarise_pair(TG, TM, imp, imp)
    assert list(s["class_Mlag>=2"]) == ["definite", "ruled_out", "indeterminate"]
    # censored moisture (inf) counts as a lag
    TMc = np.full((S, 1), np.inf)
    s2 = summarise_pair(TG[:, :1], TMc, imp[:, :1], imp[:, :1])
    assert s2["class_Mlag>=2"][0] == "definite"


def test_robust_smooth_removes_single_spike_only():
    z = np.array([0, 0, 5, 0, 0, np.nan, 0, 3, 3, 3], float)[:, None]
    out = robust_smooth(z)
    assert out[2, 0] == 0 and np.isnan(out[5, 0]) and out[8, 0] == 3
