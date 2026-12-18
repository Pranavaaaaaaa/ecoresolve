"""SYNTHETIC validation of recovery-timing methods (reports/synthetic_recovery_validation.md).

Methods compared (identical thresholds: impact z <= -1 for 2 months, recovery z >= -0.5 for 2 months):
  M0 threshold-crossing intervals on observed z (Phase-2 primary; mandatory baseline)
  M1 robust smoothing (running median of 3 valid observations) + M0
  M2 univariate AR(1) state-space model per index (ML on a synthetic non-drought reference), FFBS posterior
  M3 bivariate state-space model with correlated process and measurement errors, joint FFBS posterior
Lag classes: M0/M1 'definite' from interval bounds; M2/M3 'definite' if P(D >= k) >= 0.9 (posterior).
Observation masks are REAL per-pixel monthly validity masks from the pilot benchmark (cloud/SLC-off/monsoon gaps).

Usage: python scripts/synthetic_recovery_validation.py [--n 300] [--draws 100]
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import warnings
from dataclasses import asdict, replace
from pathlib import Path

import numpy as np
import pandas as pd

import ecoresolve  # noqa: F401
from ecoresolve.recovery.intervals import classify_lag, lag_bounds, recovery_interval
from ecoresolve.recovery.statespace import (ffbs, fit_ssm, kalman_filter, recovery_from_paths, robust_smooth,
                                            summarise_pair)
from ecoresolve.recovery.synthetic import FOLLOW_END, IMPACT_WINDOW, REL, Scenario, reference_series, trajectories

warnings.filterwarnings("ignore")
sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "data" / "intermediate" / "benchmark"
OUT = ROOT / "reports" / "synthetic"
FIG = ROOT / "figures"
LAGS = (-4, -2, -1, 0, 1, 2, 4)
KS = (1, 2)
IMPACTED = {"recovered", "right_censored"}
SEED = 20261218

BASE = Scenario()
SCENARIOS = [
    BASE,
    replace(BASE, name="shallow_depth1.5", depth=1.5),
    replace(BASE, name="deep_depth3.5", depth=3.5),
    replace(BASE, name="slow_recovery", tg_range=(6, 14)),
    replace(BASE, name="noise_ar0.5", noise_ar=0.5),
    replace(BASE, name="noise_corr_gm0.5", noise_rho_gm=0.5),
    replace(BASE, name="ndmi_sensor_bias-0.4", ndmi_bias=-0.4, bias_from_rel=0),
    replace(BASE, name="half_observations", thin=0.5),
    replace(BASE, name="noise_high0.8", noise_sd=(0.8, 0.8)),
    replace(BASE, name="noise_low0.3", noise_sd=(0.3, 0.3)),
    replace(BASE, name="repeated_disturbance", repeat_dip=True),
    replace(BASE, name="short_reversal", short_reversal=True),
    # added after the real-data fits (2026-12-19): median real M3 fits have phi ~0.3-0.4 and process correlation at
    # the 0.95 bound; this scenario tests identifiability under those conditions (truth phi 0.35, process rho 0.9,
    # NDVI process share ~0.4 of anomaly variance)
    replace(BASE, name="realistic_phi0.35_procrho0.9", proc_phi=0.35, proc_rho_gm=0.9, proc_sd=0.63, noise_sd=(0.77, 0.6)),
]


def load_masks():
    ms = []
    for f in sorted(CACHE.glob("valid_*.npz")):
        z = np.load(f)
        ms.append(z["ndvi"] & z["ndmi"])
    allm = np.concatenate(ms, axis=1)
    months = pd.date_range("1994-01-01", periods=allm.shape[0], freq="MS")
    # trajectory windows start 8 months before the month after a real pilot episode ended (rel -8);
    # t0 values = month after episode end for the five pilot episodes (dense and sparse eras)
    t0s = [int(np.flatnonzero(months == pd.Timestamp(x))[0]) for x in
           ("2004-03-01", "2007-06-01", "2010-03-01", "2017-06-01", "2019-08-01")]
    return allm, t0s


def sample_masks(rng, allm, t0s, P):
    T = len(REL)
    traj = np.zeros((T, P), bool)
    ref = np.zeros((96, P), bool)
    for p in range(P):
        px = rng.integers(allm.shape[1])
        t0 = t0s[rng.integers(len(t0s))]
        idx = t0 + REL
        traj[:, p] = allm[np.clip(idx, 0, allm.shape[0] - 1), px] & (idx < allm.shape[0])
        r0 = t0 - 8 - 96
        ref[:, p] = allm[max(r0, 0):max(r0, 0) + 96, px] if r0 >= 0 else allm[:96, px]
    return traj, ref


def threshold_method(y, smooth=False):
    """M0 / M1 per trajectory: returns list of dicts with intervals for G and M."""
    T, P, _ = y.shape
    yy = y.copy()
    if smooth:
        for j in range(2):
            yy[:, :, j] = robust_smooth(y[:, :, j])
    out = []
    for p in range(P):
        rec = {}
        for j, lab in enumerate("GM"):
            v = np.isfinite(yy[:, p, j])
            r = recovery_interval(REL[v], yy[v, p, j], IMPACT_WINDOW, FOLLOW_END, -1.0, -0.5, 2, 3, 2)
            rec[lab] = r
        out.append(rec)
    return out


def fit_params(ref):
    """Fit M2 (per index) and M3 (bivariate) on the synthetic non-drought reference (once per scenario)."""
    uni = [fit_ssm(ref[:, :, [j]], None, fit_alpha=False, max_pixels=400, seed=1) for j in range(2)]
    biv = fit_ssm(ref, None, fit_alpha=False, max_pixels=400, seed=1)
    return {"uni": uni, "biv": biv}


def ssm_method(y, fitted, draws, rng, bivariate):
    if bivariate:
        p, _ = fitted["biv"]
        d = ffbs(kalman_filter(y, None, p), p, draws, rng)  # (S, T, P, 2)
        impG, TG = recovery_from_paths(d[..., 0], REL, IMPACT_WINDOW, FOLLOW_END)
        impM, TM = recovery_from_paths(d[..., 1], REL, IMPACT_WINDOW, FOLLOW_END)
    else:
        res = []
        for j in range(2):
            p, _ = fitted["uni"][j]
            d = ffbs(kalman_filter(y[:, :, [j]], None, p), p, draws, rng)[..., 0]
            res.append(recovery_from_paths(d, REL, IMPACT_WINDOW, FOLLOW_END))
        (impG, TG), (impM, TM) = res
    return summarise_pair(TG, TM, impG, impM, ks=KS)


def run(n: int, draws: int) -> tuple[pd.DataFrame, dict]:
    rng = np.random.default_rng(SEED)
    allm, t0s = load_masks()
    rows, params = [], {}
    for sc in SCENARIOS:
        t_sc = time.time()
        traj_m, ref_m = sample_masks(rng, allm, t0s, n * len(LAGS))
        ref = reference_series(rng, sc, ref_m)
        fitted = fit_params(ref)
        params[sc.name] = {"M2": [fitted["uni"][j][0].to_dict() | fitted["uni"][j][1] for j in range(2)],
                           "M3": fitted["biv"][0].to_dict() | fitted["biv"][1]}
        for li, lag in enumerate(LAGS):
            sl = slice(li * n, (li + 1) * n)
            tr = trajectories(rng, sc, lag, traj_m[:, sl])
            y, x = tr["y"], tr["x"]
            tImpG, tTG = recovery_from_paths(x[None, :, :, 0], REL, IMPACT_WINDOW, FOLLOW_END)
            tImpM, tTM = recovery_from_paths(x[None, :, :, 1], REL, IMPACT_WINDOW, FOLLOW_END)
            res = {"M0": threshold_method(y), "M1": threshold_method(y, smooth=True)}
            s2 = ssm_method(y, fitted, draws, rng, False)
            s3 = ssm_method(y, fitted, draws, rng, True)
            for p in range(n):
                base = {"scenario": sc.name, "lag_nominal": lag, "n_valid": int(np.isfinite(y[:, p, 0]).sum()),
                        "true_impact_both": bool(tImpG[0, p] and tImpM[0, p]), "T_G_true": tTG[0, p], "T_M_true": tTM[0, p]}
                base["D_true"] = base["T_M_true"] - base["T_G_true"]
                for mname in ("M0", "M1"):
                    rG, rM = res[mname][p]["G"], res[mname][p]["M"]
                    r = dict(base, method=mname, impact_both=rG.status in IMPACTED and rM.status in IMPACTED)
                    for lab, rr in (("G", rG), ("M", rM)):
                        r[f"L_{lab}"], r[f"U_{lab}"] = rr.L, rr.U
                        r[f"T_{lab}_hat"] = (rr.L + rr.U) / 2 if np.isfinite(rr.U) else np.nan
                    dmin, dmax = lag_bounds([rG.L], [rG.U], [rM.L], [rM.U])
                    r["D_lo"], r["D_hi"] = dmin[0], dmax[0]
                    for k in KS:
                        cm, cg = classify_lag(dmin, dmax, k)[0], classify_lag(dmin, dmax, k, "greenness")[0]
                        r[f"def_Mlag{k}"] = r["impact_both"] and cm == "definite"
                        r[f"def_Glag{k}"] = r["impact_both"] and cg == "definite"
                        # bounds on the pixel's indicator: 1 if definite, 0 if ruled out, open otherwise
                        r[f"pM{k}_lo"] = float(cm == "definite") if r["impact_both"] else np.nan
                        r[f"pM{k}_hi"] = float(cm != "ruled_out") if r["impact_both"] else np.nan
                        r[f"pG{k}_lo"] = float(cg == "definite") if r["impact_both"] else np.nan
                        r[f"pG{k}_hi"] = float(cg != "ruled_out") if r["impact_both"] else np.nan
                    rows.append(r)
                for mname, s in (("M2", s2), ("M3", s3)):
                    ib = bool(s["p_impact_G"][p] >= 0.5 and s["p_impact_M"][p] >= 0.5)
                    r = dict(base, method=mname, impact_both=ib)
                    for lab in "GM":
                        r[f"L_{lab}"], r[f"U_{lab}"] = s[f"T_{lab}_q05"][p], s[f"T_{lab}_q95"][p]
                        r[f"T_{lab}_hat"] = s[f"T_{lab}_med"][p]
                        # a posterior with substantial censored mass has an open upper end
                        if s[f"p_recovered_{lab}"][p] < 0.95:
                            r[f"U_{lab}"] = np.inf
                    r["D_lo"], r["D_hi"] = s["D_q05"][p], s["D_q95"][p]
                    for k in KS:
                        r[f"def_Mlag{k}"] = ib and s[f"class_Mlag>={k}"][p] == "definite"
                        r[f"def_Glag{k}"] = ib and s[f"class_Glag>={k}"][p] == "definite"
                        r[f"pM{k}_lo"] = r[f"pM{k}_hi"] = float(s[f"P_Mlag>={k}"][p]) if ib else np.nan
                        r[f"pG{k}_lo"] = r[f"pG{k}_hi"] = float(s[f"P_Glag>={k}"][p]) if ib else np.nan
                    rows.append(r)
        print(f"{sc.name}: {time.time() - t_sc:.0f}s", flush=True)
    return pd.DataFrame(rows), params


def metrics(df: pd.DataFrame) -> pd.DataFrame:
    d = df[df.true_impact_both & np.isfinite(df.T_G_true) & np.isfinite(df.T_M_true)].copy()
    out = []
    for (sc, m, lag), g in d.groupby(["scenario", "method", "lag_nominal"]):
        r = {"scenario": sc, "method": m, "lag_nominal": lag, "n": len(g), "impact_detected": g.impact_both.mean()}
        for k in KS:
            r[f"call_Mlag>={k}"] = g[f"def_Mlag{k}"].mean()
            r[f"call_Glag>={k}"] = g[f"def_Glag{k}"].mean()
            # against realised truth
            r[f"FP_Mlag>={k}"] = g.loc[g.D_true < k, f"def_Mlag{k}"].mean()
            r[f"TP_Mlag>={k}"] = g.loc[g.D_true >= k, f"def_Mlag{k}"].mean()
            r[f"FP_Glag>={k}"] = g.loc[g.D_true > -k, f"def_Glag{k}"].mean()
            r[f"TP_Glag>={k}"] = g.loc[g.D_true <= -k, f"def_Glag{k}"].mean()
        for lab in "GM":
            e = g[f"T_{lab}_hat"] - g[f"T_{lab}_true"]
            r[f"T_{lab}_bias"] = e.mean()
            r[f"T_{lab}_mae"] = e.abs().mean()
            r[f"T_{lab}_estimable"] = e.notna().mean()
            cov = (g[f"L_{lab}"] <= g[f"T_{lab}_true"]) & (g[f"T_{lab}_true"] <= g[f"U_{lab}"])
            r[f"T_{lab}_coverage"] = cov.mean()
            w = (g[f"U_{lab}"] - g[f"L_{lab}"])
            r[f"T_{lab}_width_median"] = w[np.isfinite(w)].median()
        r["D_coverage"] = ((g.D_lo <= g.D_true) & (g.D_true <= g.D_hi)).mean()
        # POPULATION-level prevalence (the H1a quantity): true share vs estimate (SSM: mean posterior
        # probability; M0/M1: bounds from definite / not-ruled-out shares), among detected-impact pixels
        gi = g[g.impact_both]
        for k in KS:
            r[f"true_prev_Mlag>={k}"] = (gi.D_true >= k).mean()
            r[f"est_prev_Mlag>={k}_lo"] = gi[f"pM{k}_lo"].mean()
            r[f"est_prev_Mlag>={k}_hi"] = gi[f"pM{k}_hi"].mean()
            r[f"true_prev_Glag>={k}"] = (gi.D_true <= -k).mean()
            r[f"est_prev_Glag>={k}_lo"] = gi[f"pG{k}_lo"].mean()
            r[f"est_prev_Glag>={k}_hi"] = gi[f"pG{k}_hi"].mean()
        r["D_true_mean"] = g.D_true.mean()
        out.append(r)
    return pd.DataFrame(out)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=300)
    ap.add_argument("--draws", type=int, default=100)
    ap.add_argument("--only", default="", help="comma-separated scenario names; results are merged into existing outputs")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    global SCENARIOS
    if a.only:
        keep = a.only.split(",")
        SCENARIOS = [s_ for s_ in SCENARIOS if s_.name in keep]
        df, params = run(a.n, a.draws)
        mt = metrics(df)
        old = pd.read_csv(OUT / "synthetic_metrics_by_scenario_lag.csv")
        pd.concat([old[~old.scenario.isin(keep)], mt]).to_csv(OUT / "synthetic_metrics_by_scenario_lag.csv", index=False)
        oldp = json.loads((OUT / "synthetic_fitted_params.json").read_text(encoding="utf-8"))
        oldp.update(params)
        (OUT / "synthetic_fitted_params.json").write_text(json.dumps(oldp, indent=1, default=str), encoding="utf-8")
        olds = [x for x in json.loads((OUT / "scenarios.json").read_text(encoding="utf-8")) if x["name"] not in keep]
        (OUT / "scenarios.json").write_text(json.dumps(olds + [asdict(s_) for s_ in SCENARIOS], indent=1, default=str), encoding="utf-8")
        df.to_parquet(ROOT / "data" / "intermediate" / f"synthetic_recovery_validation_{'_'.join(keep)}.parquet")
        print(mt.round(3).to_string())
        return 0
    df, params = run(a.n, a.draws)
    df.to_parquet(ROOT / "data" / "intermediate" / "synthetic_recovery_validation.parquet")
    mt = metrics(df)
    mt.to_csv(OUT / "synthetic_metrics_by_scenario_lag.csv", index=False)
    (OUT / "synthetic_fitted_params.json").write_text(json.dumps(params, indent=1, default=str), encoding="utf-8")
    (OUT / "scenarios.json").write_text(json.dumps([asdict(s) for s in SCENARIOS], indent=1, default=str), encoding="utf-8")
    pd.set_option("display.width", 250)
    base = mt[mt.scenario == "base"]
    print(base[["method", "lag_nominal", "n", "impact_detected", "call_Mlag>=2", "call_Glag>=2", "FP_Mlag>=2", "TP_Mlag>=2",
                "T_M_mae", "T_M_coverage", "T_M_width_median", "D_coverage"]].round(3).to_string())
    lag0 = mt[mt.lag_nominal == 0][["scenario", "method", "call_Mlag>=2", "call_Glag>=2", "T_M_bias", "T_M_coverage", "D_coverage"]]
    print(lag0.round(3).to_string())
    return 0


if __name__ == "__main__":
    sys.exit(main())
