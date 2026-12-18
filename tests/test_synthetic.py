"""Tests for the SYNTHETIC truth generator used in the recovery-method validation."""
import numpy as np
import pytest

from ecoresolve.recovery.statespace import recovery_from_paths
from ecoresolve.recovery.synthetic import FOLLOW_END, IMPACT_WINDOW, REL, Scenario, reference_series, trajectories


def _quiet(**kw):
    return Scenario(proc_sd=1e-9, noise_sd=(1e-9, 1e-9), **kw)



@pytest.mark.parametrize("depth,lag", [(2.5, 2), (2.5, -4), (2.5, 4), (1.5, 4), (3.5, -2), (2.5, 0)])
def test_noise_free_truth_recovers_at_nominal_month(depth, lag):
    rng = np.random.default_rng(0)
    masks = np.ones((len(REL), 200), bool)
    out = trajectories(rng, _quiet(depth=depth), lag=lag, masks=masks)
    for j, key in enumerate(("TG_nominal", "TM_nominal")):
        imp, T = recovery_from_paths(out["x"][None, :, :, j], REL, IMPACT_WINDOW, FOLLOW_END, -1.0, -0.5, 2)
        assert imp.all()
        assert np.array_equal(T[0], np.maximum(out[key], 0))  # first month >= -0.5 is the nominal month
    assert np.all(out["TM_nominal"] - out["TG_nominal"] == lag)


def test_observation_mask_is_respected():
    rng = np.random.default_rng(1)
    masks = rng.random((len(REL), 50)) < 0.4
    out = trajectories(rng, Scenario(), lag=0, masks=masks)
    assert np.isnan(out["y"][~masks]).all()
    assert np.isfinite(out["y"][masks]).all()


def test_ndmi_sensor_bias_only_after_transition_and_only_ndmi():
    masks = np.ones((len(REL), 30), bool)
    a = trajectories(np.random.default_rng(2), Scenario(), lag=0, masks=masks)
    b = trajectories(np.random.default_rng(2), Scenario(ndmi_bias=-0.4, bias_from_rel=3), lag=0, masks=masks)
    d = b["y"] - a["y"]
    assert np.allclose(d[REL >= 3, :, 1], -0.4)
    assert np.allclose(d[REL < 3, :, 1], 0)
    assert np.allclose(d[..., 0], 0)


def test_cross_index_noise_correlation():
    rng = np.random.default_rng(3)
    masks = np.ones((400, 400), bool)
    y = reference_series(rng, Scenario(proc_sd=1e-9, noise_rho_gm=0.8), masks, n_months=400)
    r = np.corrcoef(y[..., 0].ravel(), y[..., 1].ravel())[0, 1]
    assert abs(r - 0.8) < 0.02


def test_cross_index_process_correlation():
    rng = np.random.default_rng(4)
    masks = np.ones((400, 400), bool)
    y = reference_series(rng, Scenario(proc_rho_gm=0.9, proc_phi=0.35, noise_sd=(1e-9, 1e-9)), masks, n_months=400)
    r = np.corrcoef(y[..., 0].ravel(), y[..., 1].ravel())[0, 1]
    assert abs(r - 0.9) < 0.02
