"""Phase-2C trajectory model: simulated truth, T* definition, comparator, fold isolation of the hindcast."""
import numpy as np

from ecoresolve.recovery.trajectory import (SCENARIOS, ar1_params, c0_block, curve, event_fit, fit_block, mean_path,
                                            simulate_block, tstar)


def test_tstar_definition():
    th = np.array([np.log(2.5), -50.0, np.log(3.0)])  # r ~ 0
    t = np.arange(0, 40)
    first = t[np.flatnonzero(curve(t, th) >= -0.5)[0]]
    assert tstar(th) == first
    th_nr = np.array([np.log(2.5), 0.0, np.log(3.0)])  # r = 0.475 -> r*A = 1.19 >= 0.5
    assert np.isinf(tstar(th_nr))


def test_mean_path_crossings():
    t = np.arange(0, 30)
    for shape in ("exp", "logistic", "linear"):
        for T in (2, 5, 8):
            x = mean_path(t, T, shape)
            assert t[np.flatnonzero(x >= -0.5)[0]] == T, (shape, T)
    assert (mean_path(t, 5, nonrec=True) < -0.5).all()


def test_simulated_truth_noise_free():
    """With noise switched off and full masks, the simulator truth equals the nominal lag and TM recovers it."""
    rng = np.random.default_rng(0)
    import ecoresolve.recovery.trajectory as T
    saved = dict(T.SIM)
    try:
        T.SIM.update(shared_sd=1e-6, pix_sd=1e-6, noise=(1e-6, 1e-6), jitter=0)
        mask = np.ones((24 + 60 + 1, 50), bool)
        for lag in (0, 2, -2, 4):
            sim = simulate_block(rng, mask, -6, 24, -60, dict(lag=lag, noise=(1e-6, 1e-6)), T_ref=4)
            assert sim["truth_D"] == lag
            post = sim["rel"] >= 0
            ar = {"G": (0.3, 0.05), "M": (0.3, 0.05), "rho": 0.5}
            ev = event_fit([(sim["rel"][post], sim["mG"][post], sim["mM"][post], sim["n"][post])], (0.05, 0.05))
            r = fit_block(sim["rel"][post], sim["mG"][post], sim["mM"][post], sim["n"][post], ev, ar, rng, B=20)
            assert r.status == "ok" and abs(r.D_point - lag) <= 1
            st, lo, hi, _ = c0_block(sim["rel"], sim["mG"], sim["mM"], -6, 24)
            assert st == "ok" and lo <= lag <= hi
    finally:
        T.SIM.clear()
        T.SIM.update(saved)


def test_ar1_params_recovers_phi():
    rng = np.random.default_rng(2)
    from ecoresolve.recovery.trajectory import sim_ar1_pair
    x = sim_ar1_pair(rng, 4000, 0.5, 0.7, 0.5, 0.7, 0.9)[0]
    p = ar1_params(x[:, 0], x[:, 1])
    assert abs(p["G"][0] - 0.5) < 0.06 and abs(p["G"][1] - 0.7) < 0.06 and abs(p["rho"] - 0.9) < 0.05


def test_scenarios_frozen():
    assert len(SCENARIOS) == 14 and SCENARIOS["Sm4"]["lag"] == -4 and SCENARIOS["S_uneq"]["noise"] == (1.0, 0.4)


def test_hindcast_fold_isolation():
    """Forward-chain folds: every training label is confirmed before the test issue month."""
    import json
    from pathlib import Path
    import sys
    root = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(root / "scripts"))
    import phase2c_hindcast as HC
    man = json.loads((root / "configs" / "phase2c_split_manifest.json").read_text(encoding="utf-8"))
    ev = HC.eligible_events(man)
    for fold in HC.forward_folds(ev):
        test_issue = min(ev[ev.cluster_id == fold["test"]].issue)
        train = ev[ev.cluster_id.isin(fold["train"])]
        assert (train.confirmation_last_month < test_issue).all()
        assert fold["test"] not in fold["train"]
    for fold in HC.loco_folds(ev):
        assert fold["test"] not in fold["train"]
