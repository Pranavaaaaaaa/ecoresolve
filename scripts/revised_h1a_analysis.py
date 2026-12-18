"""Phase-2B revised exploratory H1a analysis: measurement-aware recovery timing in all development regions.

For every block (pilot + expansion) x regional episode (CHIRPS primary rule, unlocked) x placebo window
(research/placebo_protocol.md), compute paired NDVI/NDMI recovery outcomes with
  M0 threshold intervals (Phase-2 primary method; mandatory baseline)          [all data variants]
  M1 robust smoothing + M0                                                     [primary data variant]
  M2 univariate AR(1) state-space, FFBS posterior                              [primary data variant]
  M3 bivariate state-space (correlated process and measurement errors)         [all data variants]
Data variants (cross-sensor handling; research/ndmi_harmonization_validation.md, DECISIONS D-018):
  jensen_offset (2B primary: Jensen 2026 + calibration-only ETM+/TM offset), jensen (Phase-2 primary), raw,
  etm_only / oli_only (single-sensor series; raw), and *_matched (both restricted to months observed by both sensors).
State-space parameters are fitted on each episode's own non-drought reference window (strictly before onset);
posterior paths use smoothing (all observations) because they define RETROSPECTIVE labels only.
All outcomes from 2023-06 onward are locked; held-out/external regions are not touched.

Usage: python scripts/revised_h1a_analysis.py [--blocks X00,B03] [--draws 100] [--variants all]
"""
from __future__ import annotations

import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):  # one BLAS thread per worker process
    os.environ.setdefault(_v, "1")

import argparse
import json
import sys
import time
import warnings
import zlib
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

import ecoresolve  # noqa: F401
from ecoresolve.drought.regional import episodes_from_fraction
from ecoresolve.provenance import write_manifest
from ecoresolve.recovery.baseline import anomalies, episode_baseline, monthly_composite
from ecoresolve.recovery.intervals import classify_lag, lag_bounds, persistent_relapse, recovery_interval
from ecoresolve.recovery.statespace import (ffbs, fit_ssm, kalman_filter, recovery_from_paths, robust_smooth,
                                            summarise_pair)

warnings.filterwarnings("ignore")
sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "data" / "intermediate" / "benchmark"
EXP = ROOT / "data" / "processed" / "expansion"
PROC = ROOT / "data" / "processed" / "benchmark_v2"
REP = ROOT / "reports" / "benchmark_v2"
MONTHS = pd.date_range("1994-01-01", "2023-05-01", freq="MS")
LOCK_END = len(MONTHS) - 1
THIN = 2
KS = (1, 2, 3)
FIT_PIXELS = 100  # pixels per ML fit (profiling: the fit is ~95% of runtime; 100 px x 96 months >> 8 parameters)
M3_VARIANTS = ("jensen_offset", "jensen", "etm_only", "oli_only", "etm_only_matched", "oli_only_matched")  # raw: M0 only
EPOCHS = [2000, 2005, 2010, 2015, 2020]
IMPACTED = {"recovered", "right_censored"}
CFG = dict(impact_thr=-1.0, rec_thr=-0.5, persistence=2, max_gap=3, impact_persistence=2, ref_years=8, min_spread=0.02)
OFFSETS = json.loads((ROOT / "data" / "processed" / "harmonization_v2" / "local_fits_calibration_only.json").read_text())
STRATA = {"tree_tall": (27, 48), "tree_short": (25, 26), "shortveg_open": (2, 18), "shortveg_dense": (19, 24)}
RNG = np.random.default_rng(20261218)


def stratum_of(codes):
    s = np.full(codes.shape, "other", object)
    for k, (lo, hi) in STRATA.items():
        s[(codes >= lo) & (codes <= hi)] = k
    s[codes == 244] = "cropland"
    s[codes == 250] = "built"
    s[codes <= 1] = "sparse"
    return s


def midx(ts) -> int:
    t = pd.Timestamp(ts)
    return (t.year - MONTHS[0].year) * 12 + t.month - MONTHS[0].month


# ------------------------------------------------------------------------------------- episodes and placebos
def region_windows(region: str):
    ep = pd.read_csv(EXP / "regional_episodes_by_product.csv", parse_dates=["onset", "end"])
    agree = pd.read_csv(EXP / "chirps_imd_agreement.csv")
    frac = pd.read_parquet(EXP / "drought_fraction_by_unit.parquet")[f"chirps_ref1981_2010|{region}"]
    allep = episodes_from_fraction(frac.loc["1990":], 0.5, 2, 2)  # all regional episodes since 1990, for exclusions
    real = ep[(ep["product"] == "chirps_ref1981_2010") & (ep.unit == region)].copy()
    cls = agree[(agree.region == region) & agree.chirps_episode.notna()].set_index("chirps_episode")["class"]
    real["episode_class"] = real.episode_id.map(cls).fillna("chirps_only")
    real = real[real.onset < MONTHS[-1] - pd.DateOffset(months=6)]
    real = real[~real.locked]
    nxt = list(allep.onset)
    rows = []
    for _, e in real.iterrows():
        later = [o for o in nxt if o > e.end]
        fu = min(e.end + pd.DateOffset(months=24), (min(later) - pd.DateOffset(months=1)) if later else MONTHS[-1], MONTHS[-1])
        rows.append({"episode_id": e.episode_id, "kind": "drought", "episode_class": e.episode_class, "onset": e.onset,
                     "end": e.end, "follow_up_end": fu})
    # placebo protocol (pre-specified, rainfall-only; research/placebo_protocol.md)
    dur = int(round(real.duration.median())) if len(real) else 6
    onset_months = set(real.onset.dt.month)
    last_pl_end = pd.Timestamp("1900-01-01")
    for d in pd.date_range("1997-01-01", "2021-12-01", freq="MS"):
        if d.month not in onset_months:
            continue
        en = d + pd.DateOffset(months=dur - 1)
        w = frac.loc[d:en + pd.DateOffset(months=6)]
        if len(w) == 0 or w.max() > 0.25:
            continue
        prev = allep.end[allep.end < d]
        if len(prev) and prev.max() + pd.DateOffset(months=6) > d:
            continue
        if ((allep.onset <= en + pd.DateOffset(months=12)) & (allep.end >= d - pd.DateOffset(months=6))).any():
            continue
        nx = allep.onset[allep.onset > en]
        nxt_on = nx.min() if len(nx) else MONTHS[-1] + pd.DateOffset(months=1)
        fu = min(en + pd.DateOffset(months=24), nxt_on - pd.DateOffset(months=1), MONTHS[-1])
        if (fu.year - en.year) * 12 + fu.month - en.month < 12 or d <= last_pl_end + pd.DateOffset(months=12):
            continue
        rows.append({"episode_id": f"P{d:%Y%m}", "kind": "placebo", "episode_class": "placebo", "onset": d, "end": en,
                     "follow_up_end": fu})
        last_pl_end = en
    return pd.DataFrame(rows), allep


# ------------------------------------------------------------------------------------- data variants
def load_block(bid):
    z = np.load(CACHE / f"block_{bid}.npz")
    sc = pd.read_csv(CACHE / f"scenes_{bid}.csv").set_index("item_id")
    ids = z["item_ids"]
    dates = pd.DatetimeIndex(pd.to_datetime(sc.loc[ids, "datetime"], utc=True).dt.tz_localize(None))
    plat = sc.loc[ids, "platform"].to_numpy()
    d = z["data"][:, :, ::THIN, ::THIN].astype("float32")
    d = d.reshape(d.shape[0], 4, -1)
    keep = dates < MONTHS[-1] + pd.DateOffset(months=1)  # lock: nothing from 2023-06 onward
    gl = z["glcluc"][:, ::THIN, ::THIN].reshape(len(EPOCHS), -1)
    return dates[keep], plat[keep], d[keep], gl


def composites(dates, plat, d):
    """Monthly composites (median) per data variant: dict variant -> (ndvi (T,P), ndmi (T,P), n_scenes (T,P))."""
    old = np.isin(plat, ["landsat-5", "landsat-7"])
    out = {}
    jo = d[:, :2].copy()
    jo[old, 0] += OFFSETS["local_offset_on_jensen_ndvi"]
    jo[old, 1] += OFFSETS["local_offset_on_jensen_ndmi"]
    for name, arr, sel in (("jensen_offset", jo, slice(None)), ("jensen", d[:, :2], slice(None)), ("raw", d[:, 2:], slice(None)),
                           ("etm_only", d[:, 2:], plat == "landsat-7"), ("oli_only", d[:, 2:], np.isin(plat, ["landsat-8", "landsat-9"]))):
        dd, aa = (dates, arr) if isinstance(sel, slice) else (dates[sel], arr[sel])
        g, n = monthly_composite(dd, aa[:, 0], MONTHS)
        m, _ = monthly_composite(dd, aa[:, 1], MONTHS)
        out[name] = (g, m, n)
    both = (out["etm_only"][2] > 0) & (out["oli_only"][2] > 0)
    for s in ("etm_only", "oli_only"):
        g, m, n = out[s]
        out[s + "_matched"] = (np.where(both, g, np.nan), np.where(both, m, np.nan), np.where(both, n, 0))
    return out


# ------------------------------------------------------------------------------------- per block x window
def window_arrays(comp, e, allep):
    onset, end = midx(e.onset), midx(e.end)
    t0 = end + 1
    fu = min(midx(e.follow_up_end), LOCK_END)
    excl = np.zeros(len(MONTHS), bool)
    for _, a in allep.iterrows():
        if a.onset < e.onset:
            excl[max(midx(a.onset), 0):max(min(midx(a.end) + 13, len(MONTHS)), 0)] = True
    g, m, n = comp
    zs, cens = [], []
    for x in (g, m):
        c, s, _ = episode_baseline(x, MONTHS, onset, CFG["ref_years"], excl, 4, CFG["min_spread"], False)
        zs.append(anomalies(x, MONTHS, c, s))
        cens.append(c)
    nb = np.minimum(np.isfinite(cens[0]).sum(0), np.isfinite(cens[1]).sum(0))
    return dict(onset=onset, t0=t0, fu=fu, excl=excl, zG=zs[0], zM=zs[1], n=n, nb=nb, cenG=cens[0])


def m0_outcomes(w, smooth=False):
    sl = slice(max(w["onset"] - 1, 0), w["fu"] + 1)
    rel = np.arange(len(MONTHS))[sl] - w["t0"]
    iw, fe = (w["onset"] - w["t0"], 6), w["fu"] - w["t0"]
    zG, zM = w["zG"][sl], w["zM"][sl]
    if smooth:
        zG, zM = robust_smooth(zG), robust_smooth(zM)
    res = []
    for j in range(zG.shape[1]):
        r = {}
        for lab, z in (("G", zG[:, j]), ("M", zM[:, j])):
            v = np.isfinite(z)
            ri = recovery_interval(rel[v], z[v], iw, fe, CFG["impact_thr"], CFG["rec_thr"], CFG["persistence"],
                                   CFG["max_gap"], CFG["impact_persistence"])
            r[lab] = ri
            r[lab + "_relapse_persistent"] = persistent_relapse(rel[v], z[v], ri.U, fe) if ri.status == "recovered" else False
            r[lab + "_nvalid"] = int(v.sum())
        res.append(r)
    return res


WARM: dict = {}


def ssm_outcomes(w, draws, bivariate=True, key=None):
    lo = max(w["onset"] - 96, 0)
    y = np.stack([w["zG"][lo:w["fu"] + 1], w["zM"][lo:w["fu"] + 1]], -1)
    n = w["n"][lo:w["fu"] + 1].astype(float)
    ref = y[: w["onset"] - lo].copy()
    ref[w["excl"][lo:w["onset"]]] = np.nan
    t_from = w["onset"] - 1 - lo
    rel = np.arange(lo, w["fu"] + 1)[t_from:] - w["t0"]
    iw, fe = (w["onset"] - w["t0"], 6), w["fu"] - w["t0"]
    out_par = {}
    if bivariate:
        p, info = fit_ssm(ref, n[: w["onset"] - lo], fit_alpha=True, max_pixels=FIT_PIXELS, init=WARM.get((key, "M3")), maxiter=150)
        WARM[(key, "M3")] = p
        d = ffbs(kalman_filter(y, n, p), p, draws, RNG, t_from=t_from)
        paths = [d[..., 0], d[..., 1]]
        out_par = {"M3": p.to_dict() | info}
    else:
        paths = []
        for j, lab in enumerate("GM"):
            p, info = fit_ssm(ref[..., [j]], n[: w["onset"] - lo], fit_alpha=True, max_pixels=FIT_PIXELS,
                              init=WARM.get((key, "M2" + lab)), maxiter=150)
            WARM[(key, "M2" + lab)] = p
            paths.append(ffbs(kalman_filter(y[..., [j]], n, p), p, draws, RNG, t_from=t_from)[..., 0])
            out_par["M2_" + lab] = p.to_dict() | info
    (iG, TG), (iM, TM) = [recovery_from_paths(pp, rel, iw, fe, CFG["impact_thr"], CFG["rec_thr"], CFG["persistence"]) for pp in paths]
    s = summarise_pair(TG, TM, iG, iM, ks=KS)
    # posterior probability of a PERSISTENT relapse (latent <= -1 for >= 2 months after recovery, within follow-up)
    for lab, pp, T_ in (("G", paths[0], TG), ("M", paths[1], TM)):
        low = pp <= -1.0
        run = np.zeros(low.shape[0:1] + low.shape[2:], int)
        rl = np.zeros_like(run, bool)
        for t in range(len(rel)):
            if rel[t] > fe:
                break
            act = np.isfinite(T_) & (rel[t] > T_)
            run = np.where(act & low[:, t], run + 1, 0)
            rl |= run >= 2
        s[f"P_relapse_{lab}"] = np.where(np.isfinite(T_), rl, np.nan).astype(float)
        with np.errstate(all="ignore"):
            s[f"P_relapse_{lab}"] = np.nanmean(s[f"P_relapse_{lab}"], axis=0)
    return s, out_par


def records(block, region, e, gl, w, m0, ssm, method, variant):
    yr = e.onset.year
    ci = max([i for i, y in enumerate(EPOCHS) if y <= max(yr - 1, 2000)])
    st = stratum_of(gl[ci])
    nxt = stratum_of(gl[min(ci + 1, len(EPOCHS) - 1)])
    conv = np.isin(st, list(STRATA)) & np.isin(nxt, ["cropland", "built"])
    dry_ndvi = np.nanmean(w["cenG"][1:4], axis=0)
    rows = []
    P = gl.shape[1]
    for j in range(P):
        r = {"block_id": block, "region": region, "episode_id": e.episode_id, "kind": e.kind, "episode_class": e.episode_class,
             "variant": variant, "method": method, "pixel": j, "stratum": st[j], "converted_next_epoch": bool(conv[j]),
             "dry_season_ndvi": float(dry_ndvi[j]), "baseline_ok": bool(w["nb"][j] >= 9)}
        if not r["baseline_ok"]:
            rows.append(r)
            continue
        if m0 is not None:
            g, m = m0[j]["G"], m0[j]["M"]
            r["impact_both"] = g.status in IMPACTED and m.status in IMPACTED
            r["G_status"], r["M_status"] = g.status, m.status
            r["G_relapse_single"], r["M_relapse_single"] = bool(g.relapse), bool(m.relapse)
            r["G_relapse_persistent"], r["M_relapse_persistent"] = m0[j]["G_relapse_persistent"], m0[j]["M_relapse_persistent"]
            r["n_valid"] = m0[j]["G_nvalid"]
            dmin, dmax = lag_bounds([g.L], [g.U], [m.L], [m.U])
            r["D_lo"], r["D_hi"] = float(dmin[0]), float(dmax[0])
            for k in KS:
                cm = classify_lag(dmin, dmax, k)[0] if r["impact_both"] else "not_defined"
                cg = classify_lag(dmin, dmax, k, "greenness")[0] if r["impact_both"] else "not_defined"
                r[f"Mlag{k}"] = cm
                r[f"Glag{k}"] = cg
                r[f"pM{k}"] = 1.0 if cm == "definite" else (0.0 if cm == "ruled_out" else np.nan)
                r[f"pG{k}"] = 1.0 if cg == "definite" else (0.0 if cg == "ruled_out" else np.nan)
        else:
            s = ssm
            r["impact_both"] = bool(s["p_impact_G"][j] >= 0.5 and s["p_impact_M"][j] >= 0.5)
            r["p_impact_G"], r["p_impact_M"] = float(s["p_impact_G"][j]), float(s["p_impact_M"][j])
            r["D_lo"], r["D_hi"], r["D_med"] = float(s["D_q05"][j]), float(s["D_q95"][j]), float(s["D_med"][j])
            r["T_G_med"], r["T_M_med"] = float(s["T_G_med"][j]), float(s["T_M_med"][j])
            r["p_recovered_G"], r["p_recovered_M"] = float(s["p_recovered_G"][j]), float(s["p_recovered_M"][j])
            r["P_relapse_G"], r["P_relapse_M"] = float(s["P_relapse_G"][j]), float(s["P_relapse_M"][j])
            for k in KS:
                r[f"Mlag{k}"] = s[f"class_Mlag>={k}"][j] if r["impact_both"] else "not_defined"
                r[f"Glag{k}"] = s[f"class_Glag>={k}"][j] if r["impact_both"] else "not_defined"
                r[f"pM{k}"] = float(s[f"P_Mlag>={k}"][j]) if r["impact_both"] else np.nan
                r[f"pG{k}"] = float(s[f"P_Glag>={k}"][j]) if r["impact_both"] else np.nan
        rows.append(r)
    return rows


def run_block(b, epw, allep, variants, draws, seed):
    """All windows x variants x methods for one block (run in a worker process)."""
    global RNG
    RNG = np.random.default_rng([seed, zlib.crc32(b.block_id.encode())])
    WARM.clear()
    rows, pars, skipped = [], [], []
    a = argparse.Namespace(draws=draws)
    tb = time.time()
    dates, plat, d, gl = load_block(b.block_id)
    comps = composites(dates, plat, d)
    for _, e in epw.iterrows():
        te = time.time()
        for v in variants:
            if v.startswith("oli") and e.onset < pd.Timestamp("2016-01-01"):
                continue  # OLI-only baselines need >= ~3 years of OLI before onset
            if v.startswith("etm") and e.onset < pd.Timestamp("2003-01-01"):
                continue
            w = window_arrays(comps[v], e, allep)
            rows += records(b.block_id, b.region, e, gl, w, m0_outcomes(w), None, "M0", v)
            if v == "jensen_offset":
                rows += records(b.block_id, b.region, e, gl, w, m0_outcomes(w, smooth=True), None, "M1", v)
                try:
                    s2, p2 = ssm_outcomes(w, a.draws, bivariate=False, key=(b.block_id, v))
                    rows += records(b.block_id, b.region, e, gl, w, None, s2, "M2", v)
                    pars.append({"block_id": b.block_id, "episode_id": e.episode_id, "variant": v, **{k_: json.dumps(v_) for k_, v_ in p2.items()}})
                except ValueError as exc:  # too few reference observations: SSM not estimable for this window
                    skipped.append({"block_id": b.block_id, "episode_id": e.episode_id, "variant": v, "method": "M2", "reason": str(exc)})
            if v in M3_VARIANTS:
                try:
                    s3, p3 = ssm_outcomes(w, a.draws, bivariate=True, key=(b.block_id, v))
                    rows += records(b.block_id, b.region, e, gl, w, None, s3, "M3", v)
                    pars.append({"block_id": b.block_id, "episode_id": e.episode_id, "variant": v, **{k_: json.dumps(v_) for k_, v_ in p3.items()}})
                except ValueError as exc:
                    skipped.append({"block_id": b.block_id, "episode_id": e.episode_id, "variant": v, "method": "M3", "reason": str(exc)})
        print(f"  {b.block_id} {e.episode_id}: {time.time() - te:.0f}s", flush=True)
    print(f"{b.block_id} ({b.region}): {len(rows)} rows, {len(skipped)} SSM windows skipped, {time.time() - tb:.0f}s", flush=True)
    return rows, pars, skipped


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--blocks", default="all")
    ap.add_argument("--draws", type=int, default=100)
    ap.add_argument("--variants", default="all")
    ap.add_argument("--jobs", type=int, default=10)
    ap.add_argument("--out-suffix", default="", help="e.g. _test: writes test outputs to data/intermediate only")
    a = ap.parse_args()
    sfx = a.out_suffix
    for d in (PROC, REP):
        d.mkdir(parents=True, exist_ok=True)
    pilot = pd.read_csv(ROOT / "data" / "processed" / "benchmark" / "pilot_blocks.csv").assign(region="dev_eastern_dry")
    expn = pd.read_csv(PROC / "expansion_blocks.csv")
    blocks = pd.concat([pilot[["block_id", "region", "district", "design_stratum"]], expn[["block_id", "region", "district", "design_stratum"]]])
    blocks = blocks[blocks.block_id.map(lambda b: (CACHE / f"block_{b}.npz").exists())]
    if a.blocks != "all":
        blocks = blocks[blocks.block_id.isin(a.blocks.split(","))]
    wins = {r: region_windows(r) for r in blocks.region.unique()}
    if not sfx:
        pd.concat([w.assign(region=r) for r, (w, _) in wins.items()]).to_csv(REP / "analysed_windows.csv", index=False)
    variants = ["jensen_offset", "jensen", "raw", "etm_only", "oli_only", "etm_only_matched", "oli_only_matched"]
    if a.variants != "all":
        variants = a.variants.split(",")
    rows, pars, skipped = [], [], []
    import os
    from concurrent.futures import ProcessPoolExecutor, as_completed
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
    os.environ.setdefault("MKL_NUM_THREADS", "1")
    bdir = ROOT / "data" / "intermediate" / f"h1a_blocks{sfx}"
    bdir.mkdir(parents=True, exist_ok=True)

    def save(bid, r_, p_, s_):
        pd.DataFrame(r_).to_parquet(bdir / f"{bid}_rows.parquet")
        (bdir / f"{bid}_meta.json").write_text(json.dumps({"pars": p_, "skipped": s_, "draws": a.draws, "variants": variants}))

    todo = []
    for _, b in blocks.iterrows():  # resumable: a block with saved outputs is not recomputed
        if (bdir / f"{b.block_id}_meta.json").exists():
            continue
        todo.append(b)
    print(f"{len(blocks)} blocks, {len(todo)} to compute", flush=True)
    with ProcessPoolExecutor(a.jobs) as ex:
        futs = {ex.submit(run_block, b, *wins[b.region], variants, a.draws, 20261218): b.block_id for b in todo}
        for f in as_completed(futs):
            r_, p_, s_ = f.result()
            save(futs[f], r_, p_, s_)
            print(f"done {futs[f]}", flush=True)
    for bid in blocks.block_id:
        rows += pd.read_parquet(bdir / f"{bid}_rows.parquet").to_dict("records")
        meta = json.loads((bdir / f"{bid}_meta.json").read_text())
        pars += meta["pars"]
        skipped += meta["skipped"]
    out = pd.DataFrame(rows)
    out["design_stratum"] = out.block_id.map(blocks.set_index("block_id").design_stratum)
    out["district"] = out.block_id.map(blocks.set_index("block_id").district)
    out.to_parquet(ROOT / "data" / "intermediate" / f"revised_h1a_outcomes{sfx}.parquet")
    if sfx:
        print("test run: outputs written to data/intermediate only")
        return 0
    prim = out[(out.variant == "jensen_offset")]
    prim.to_parquet(PROC / "outcomes_v2_primary.parquet")
    pd.DataFrame(pars).to_csv(REP / "ssm_fitted_parameters.csv", index=False)
    pd.DataFrame(skipped, columns=["block_id", "episode_id", "variant", "method", "reason"]).to_csv(REP / "ssm_skipped_windows.csv", index=False)
    write_manifest(PROC / "outcomes_v2_manifest.json", artefact="tierA_benchmark_v2_outcomes",
                   sources=[{"name": "pilot + expansion Landsat caches", "path": "data/intermediate/benchmark"},
                            {"name": "regional episodes", "path": "data/processed/expansion/regional_episodes_by_product.csv"},
                            {"name": "calibration-only NDMI/NDVI offsets", "path": "data/processed/harmonization_v2/local_fits_calibration_only.json"}],
                   parameters={"cfg": CFG, "variants": variants, "draws": a.draws, "thin": THIN, "lock_end": str(MONTHS[-1].date())},
                   outputs=[PROC / "outcomes_v2_primary.parquet"],
                   notes="EXPLORATORY. Spectral recovery only. Retrospective smoothing labels (M2/M3) are not forecast features.")
    print("rows", len(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
