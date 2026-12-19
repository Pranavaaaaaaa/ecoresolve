"""Phase-2C section-1 reconciliation (research/phase2c_protocol.md section 2). EXPLORATORY, development regions only.

Pass 1 (--recompute): recomputes the M0 threshold outcome for the PRIMARY variant (jensen_offset) with full interval
fields per index (status, trough, L, U, last valid month, number of valid observations), exactly as
scripts/revised_h1a_analysis.py does (same loader with the 2023-06 lock, same baselines, same windows), and stores:
  data/intermediate/phase2c/m0_full_records.parquet       one row per pixel x block x window (variant jensen_offset, M0)
  data/intermediate/phase2c/block_mean_series.parquet     block-mean z over P0 woody pixels (for the trajectory model)
  data/intermediate/phase2c/masks_<block>.npz              real valid masks of 120 random pixels (relative months)
Pass 2 (default): the reconciliation tables in reports/phase2c/ (see the report reports/phase2c_reconciliation.md).
Usage: python scripts/phase2c_reconcile.py --recompute ; python scripts/phase2c_reconcile.py
"""
from __future__ import annotations

import argparse
import json
import zlib
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import revised_h1a_analysis as H  # noqa: E402
import summarise_revised_h1a as S  # noqa: E402

from ecoresolve.recovery.endpoints import PAIRED_STATES, horizon_status, paired_final_state, paired_horizon_status, runs  # noqa: E402
from ecoresolve.recovery.intervals import lag_bounds  # noqa: E402

INT = ROOT / "data" / "intermediate" / "phase2c"
REP = ROOT / "reports" / "phase2c"
REL_LO, REL_HI = -108, 24  # relative-month axis for saved masks / block-mean series
WOODY = S.WOODY
RNG = np.random.default_rng(20261219)


def blocks_table():
    pilot = pd.read_csv(ROOT / "data/processed/benchmark/pilot_blocks.csv").assign(region="dev_eastern_dry")
    expn = pd.read_csv(ROOT / "data/processed/benchmark_v2/expansion_blocks.csv")
    return pd.concat([pilot[["block_id", "region", "district"]], expn[["block_id", "region", "district"]]], ignore_index=True)


def one_block(b):
    wins, allep = H.region_windows(b.region)
    dates, plat, d, gl = H.load_block(b.block_id)
    comp = H.composites(dates, plat, d)["jensen_offset"]
    rows, series, masks = [], [], {}
    pick = np.random.default_rng(zlib.crc32(b.block_id.encode())).choice(gl.shape[1], 120, replace=False)
    for _, e in wins.iterrows():
        w = H.window_arrays(comp, e, allep)
        m0 = H.m0_outcomes(w)
        yr = e.onset.year
        ci = max([i for i, y in enumerate(H.EPOCHS) if y <= max(yr - 1, 2000)])
        st = H.stratum_of(gl[ci])
        nxt = H.stratum_of(gl[min(ci + 1, len(H.EPOCHS) - 1)])
        conv = np.isin(st, list(H.STRATA)) & np.isin(nxt, ["cropland", "built"])
        valid = np.isfinite(w["zG"]) & np.isfinite(w["zM"])
        t0, on = w["t0"], w["onset"]
        n12 = valid[t0:min(t0 + 12, w["fu"] + 1)].sum(0)
        n_exp8 = valid[on:on + 8].sum(0)
        # joint impact under a FIXED 8-month exposure from onset (section 4.5 contrast)
        imp8 = np.zeros(gl.shape[1], bool)
        for j in range(gl.shape[1]):
            okj = valid[on:on + 8, j]
            if okj.sum() < 2:
                continue
            tt = np.arange(8)[okj]

            imp8[j] = bool(runs(tt, w["zG"][on:on + 8, j][okj] <= -1, 2, 3)) and bool(runs(tt, w["zM"][on:on + 8, j][okj] <= -1, 2, 3))
        base_years = np.isfinite(w["cenG"]).sum(0)
        for j in range(gl.shape[1]):
            g, m = m0[j]["G"], m0[j]["M"]
            rows.append({"block_id": b.block_id, "region": b.region, "episode_id": e.episode_id, "kind": e.kind, "pixel": j,
                         "variant": "jensen_offset", "method": "M0", "stratum": st[j], "converted_next_epoch": bool(conv[j]),
                         "cohort_epoch": H.EPOCHS[ci], "cohort_after_onset": bool(H.EPOCHS[ci] >= yr),
                         "baseline_months_defined": int(w["nb"][j]), "baseline_ok": bool(w["nb"][j] >= 9),
                         "baseline_centre_months_G": int(base_years[j]),
                         "G_status": g.status, "M_status": m.status, "G_trough_t": g.trough_t, "M_trough_t": m.trough_t,
                         "G_L": g.L, "G_U": g.U, "M_L": m.L, "M_U": m.U, "G_last_valid_t": g.last_valid_t, "M_last_valid_t": m.last_valid_t,
                         "G_nvalid": m0[j]["G_nvalid"], "M_nvalid": m0[j]["M_nvalid"], "n_valid_first12": int(n12[j]),
                         "n_valid_exposure8": int(n_exp8[j]), "impact_both_exposure8": bool(imp8[j]),
                         "fu_rel": int(w["fu"] - t0), "dry_season_ndvi": float(np.nanmean(w["cenG"][1:4, j]))})
        # block-mean series over P0 woody pixels with a baseline (all months from onset-108 to follow-up end)
        p0 = np.isin(st, WOODY) & (w["nb"] >= 9)
        lo = max(t0 + REL_LO, 0)
        for t in range(lo, w["fu"] + 1):
            v = valid[t] & p0
            series.append({"block_id": b.block_id, "region": b.region, "episode_id": e.episode_id, "kind": e.kind, "rel": t - t0,
                           "onset_rel": on - t0, "fu_rel": w["fu"] - t0, "n_p0": int(p0.sum()), "n_valid": int(v.sum()),
                           "mG": float(np.nanmean(w["zG"][t, v])) if v.any() else np.nan,
                           "mM": float(np.nanmean(w["zM"][t, v])) if v.any() else np.nan,
                           "excluded_ref": bool(w["excl"][t])})
        mk = np.zeros((REL_HI - REL_LO + 1, len(pick)), bool)
        for k, t in enumerate(range(t0 + REL_LO, t0 + REL_HI + 1)):
            if 0 <= t <= w["fu"]:
                mk[k] = valid[t, pick]
        masks[f"{e.episode_id}|{e.kind}|{on - t0}|{w['fu'] - t0}"] = mk
    np.savez_compressed(INT / f"masks_{b.block_id}.npz", **{k.replace("|", "__"): v for k, v in masks.items()})
    return rows, series


def recompute(jobs):
    INT.mkdir(parents=True, exist_ok=True)
    bl = blocks_table()
    rows, series = [], []
    with ProcessPoolExecutor(jobs) as ex:
        for r, s in ex.map(one_block, [b for _, b in bl.iterrows()]):
            rows += r
            series += s
    rec = pd.DataFrame(rows)
    rec.to_parquet(INT / "m0_full_records.parquet")
    pd.DataFrame(series).to_parquet(INT / "block_mean_series.parquet")
    print("records", len(rec), "series", len(series))


# ------------------------------------------------------------------------------------------- reconciliation
def load_full():
    rec = pd.read_parquet(INT / "m0_full_records.parquet")
    win = pd.read_csv(ROOT / "reports/benchmark_v2/analysed_windows.csv", parse_dates=["onset", "end", "follow_up_end"])
    win["fu_months"] = (win.follow_up_end.dt.year - win.end.dt.year) * 12 + win.follow_up_end.dt.month - win.end.dt.month
    rec = rec.merge(win[["region", "episode_id", "kind", "episode_class", "onset", "end", "fu_months"]], on=["region", "episode_id", "kind"], how="left")
    cl = pd.read_csv(ROOT / "data/processed/expansion/episode_clusters_chirps_ref1981_2010.csv")
    rec = rec.merge(cl[["region", "episode_id", "cluster_id"]], on=["region", "episode_id"], how="left")
    rec["cluster_id"] = np.where(rec.kind == "placebo", "P" + rec.episode_id.str[1:5], rec.cluster_id)
    rec["impact_G"] = rec.G_status.isin(S.IMPACTED if hasattr(S, "IMPACTED") else ["recovered", "right_censored"])
    rec["impact_M"] = rec.M_status.isin(["recovered", "right_censored"])
    rec["impact_both"] = rec.impact_G & rec.impact_M
    rec["paired_state"] = paired_final_state(rec.G_status, rec.M_status)
    rec["obs_stratum"] = S.observable_stratum(rec)
    rec["P0"] = rec.stratum.isin(WOODY) & rec.baseline_ok
    rec["analysis_window"] = rec.fu_months >= 12
    return rec


def check_consistency(rec, old):
    """The recomputed M0 must reproduce the Phase-2B primary outcomes row for row (same statuses and lag bounds)."""
    o = old[(old.method == "M0")][["block_id", "episode_id", "kind", "pixel", "G_status", "M_status", "D_lo", "D_hi"]]
    m = rec.merge(o, on=["block_id", "episode_id", "kind", "pixel"], how="outer", suffixes=("", "_2b"), indicator=True)
    dmin, dmax = lag_bounds(m.G_L, m.G_U, m.M_L, m.M_U)
    both = m._merge == "both"
    bl = m.baseline_ok.fillna(False).astype(bool) & both
    same_status = ((m.G_status == m.G_status_2b) & (m.M_status == m.M_status_2b))[bl]
    same_d = (np.isclose(dmin, m.D_lo, equal_nan=True) & np.isclose(dmax, m.D_hi, equal_nan=True))[bl]
    return {"rows_recomputed": int(len(rec)), "rows_phase2b": int(len(o)), "only_in_one": int((~both).sum()),
            "baseline_ok_rows_compared": int(bl.sum()), "status_mismatch": int((~same_status).sum()),
            "lag_bound_mismatch": int((~same_d).sum())}


def denominators(rec):
    out = []
    for (kind, scope), g in [((k, s), rec[(rec.kind == k) & (rec.analysis_window | (s == "all_windows"))])
                             for k in ("drought", "placebo") for s in ("all_windows", "analysis_windows")]:
        p0 = g[g.P0]
        p1 = p0[p0.impact_both]
        r = {"kind": kind, "scope": scope, "windows": g.groupby(["region", "episode_id"]).ngroups, "rows": len(g), "P0": len(p0),
             "impacted_G": int(p0.impact_G.sum()), "impacted_M": int(p0.impact_M.sum()), "P1": len(p1),
             "converted_next_epoch_P0": int(p0.converted_next_epoch.sum()), "converted_next_epoch_P1": int(p1.converted_next_epoch.sum())}
        for s in PAIRED_STATES:
            r[s] = int((p1.paired_state == s).sum())
        r["P2_both_recovered"] = r["both_recovered"]
        r["censored_any_within_P1"] = r["P1"] - r["P2_both_recovered"]
        r["censored_any_over_P0_(2B_field)"] = int(((p0.G_status == "right_censored") | (p0.M_status == "right_censored")).sum())
        r["sum_states_equals_P1"] = sum(r[s] for s in PAIRED_STATES) == r["P1"]
        out.append(r)
    return pd.DataFrame(out)


def endpoint_crosstabs(rec):
    p1 = rec[rec.P0 & rec.impact_both & rec.analysis_window]
    rows = []
    for h in (3, 6, 12, 24):
        for kind, g in p1.groupby("kind"):
            sg = horizon_status(g.G_L, g.G_U, h)
            sm = horizon_status(g.M_L, g.M_U, h)
            ps = paired_horizon_status(g.G_L, g.G_U, g.M_L, g.M_U, h)
            ct = pd.crosstab(pd.Series(sg, name="G"), pd.Series(sm, name="M"))
            for gi in ct.index:
                for mi in ct.columns:
                    rows.append({"kind": kind, "h": h, "table": "G x M", "G": gi, "M": mi, "n": int(ct.loc[gi, mi])})
            for s, n in pd.Series(ps).value_counts().items():
                rows.append({"kind": kind, "h": h, "table": "paired", "G": s, "M": "", "n": int(n)})
            # horizon beyond follow-up: how many P1 pixels have follow-up shorter than h
            rows.append({"kind": kind, "h": h, "table": "follow_up_shorter_than_h", "G": "", "M": "", "n": int((g.fu_rel < h).sum())})
    return pd.DataFrame(rows)


def cluster_reconciliation():
    ep = pd.read_csv(ROOT / "data/processed/expansion/regional_episodes_by_product.csv")
    ep = ep[(ep["product"] == "chirps_ref1981_2010") & ep.unit.str.startswith("dev_") & ~ep.locked]
    cl = pd.read_csv(ROOT / "data/processed/expansion/episode_clusters_chirps_ref1981_2010.csv")
    ep = ep.merge(cl[["region", "episode_id", "cluster_id"]], left_on=["unit", "episode_id"], right_on=["region", "episode_id"])
    win = pd.read_csv(ROOT / "reports/benchmark_v2/analysed_windows.csv", parse_dates=["end", "follow_up_end"])
    win = win[win.kind == "drought"]
    win["fu_analysis"] = (win.follow_up_end.dt.year - win.end.dt.year) * 12 + win.follow_up_end.dt.month - win.end.dt.month
    m = ep.merge(win[["region", "episode_id", "fu_analysis"]], on=["region", "episode_id"], how="left")
    m["usable_audit_rule"] = m.follow_up_months >= 12  # follow-up counted from end + merge_gap (cessation confirmed)
    m["usable_analysis_rule"] = m.fu_analysis >= 12  # follow-up counted from end + 1 (t0)
    return m[["region", "episode_id", "cluster_id", "onset", "end", "follow_up_months", "fu_analysis", "usable_audit_rule", "usable_analysis_rule"]]


def unit_A(d, k=2):
    d = d.copy()
    d["method"] = "M0"
    u = S.unit_table(d.assign(**{f"pM{k}": d[f"pM{k}"], f"pG{k}": d[f"pG{k}"]}), k)
    return u


def add_lag_probs(rec, k=2):
    from ecoresolve.recovery.intervals import classify_lag
    dmin, dmax = lag_bounds(rec.G_L, rec.G_U, rec.M_L, rec.M_U)
    cm = np.where(rec.impact_both, classify_lag(dmin, dmax, k), "not_defined")
    cg = np.where(rec.impact_both, classify_lag(dmin, dmax, k, "greenness"), "not_defined")
    rec[f"pM{k}"] = np.where(cm == "definite", 1.0, np.where(cm == "ruled_out", 0.0, np.nan))
    rec[f"pG{k}"] = np.where(cg == "definite", 1.0, np.where(cg == "ruled_out", 0.0, np.nan))
    rec["D_lo"], rec["D_hi"] = dmin, dmax
    return rec


def intersect_methods(old, rec):
    """A_2 on (a) native samples and (b) the common pixel-windows where M0, M2 and M3 all exist and all call P1."""
    e = S.eligible(old)
    key = ["block_id", "episode_id", "kind", "pixel"]
    have = {m: e[e.method == m][key + ["impact_both"]] for m in ("M0", "M2", "M3")}
    common = have["M0"].merge(have["M2"], on=key, suffixes=("", "_M2")).merge(have["M3"], on=key, suffixes=("", "_M3"))
    win_common = common[key]
    p1_common = common[common.impact_both & common.impact_both_M2 & common.impact_both_M3][key]
    rows = []
    for kind in ("drought", "placebo"):
        for samp, sel in (("native", None), ("common_windows_own_P1", win_common), ("common_P1_all_methods", p1_common)):
            for m in ("M0", "M2", "M3"):
                d = e[(e.method == m) & (e.kind == kind)]
                if sel is not None:
                    d = d.merge(sel, on=key)
                    if samp == "common_P1_all_methods":
                        d = d.assign(impact_both=True)
                u = S.unit_table(d, 2)
                if u.empty:
                    continue
                est = S.estimate(u)
                lo, hi = S.boot(u) if m != "M0" else (np.nan, np.nan)
                rows.append({"kind": kind, "sample": samp, "method": m, **est.to_dict(), "A_ci_pigeonhole": f"[{lo:+.3f}, {hi:+.3f}]" if m != "M0" else ""})
    excl = {"M0_P1_pixelwindows": int(have["M0"].impact_both.sum()), "M2_P1": int(have["M2"].impact_both.sum()), "M3_P1": int(have["M3"].impact_both.sum()),
            "pixelwindows_all_three_methods": len(win_common), "P1_under_all_three": len(p1_common),
            "M0_rows_without_M2_or_M3_window": int(len(have["M0"]) - len(win_common))}
    return pd.DataFrame(rows), excl


def matched_contrast(old, rec):
    """Drought minus matched placebo A_2 (same block, same sensor era, follow-up >= 12, valid-obs ratio <= 1.5)."""
    key = ["block_id", "episode_id", "kind"]
    obs = rec[rec.P0].groupby(key + ["region"]).agg(n12=("n_valid_first12", "median"), onset=("onset", "first"),
                                                     cluster_id=("cluster_id", "first"), fu=("fu_months", "first")).reset_index()
    obs["era"] = np.where(obs.onset < "2013-01-01", "TM/ETM+", "ETM+/OLI")
    res = {}
    for m in ("M0", "M2", "M3"):
        e = S.eligible(old)
        u = S.unit_table(e[e.method == m], 2).merge(obs, on=["block_id", "episode_id", "kind", "region", "cluster_id"], how="left")
        u["A"], u["A_lo"], u["A_hi"] = u.pp - u.pm, u.pp - u.pm_hi, u.pp_hi - u.pm
        dr, pl = u[u.kind == "drought"], u[u.kind == "placebo"]
        pairs = []
        for _, r in dr.iterrows():
            c = pl[(pl.block_id == r.block_id) & (pl.era == r.era)]
            c = c[(np.maximum(c.n12, 1) / max(r.n12, 1)).between(1 / 1.5, 1.5)]
            if c.empty:
                continue
            for _, p in c.iterrows():
                pairs.append({"block_id": r.block_id, "region": r.region, "drought": r.episode_id, "cluster_id": r.cluster_id,
                              "placebo": p.episode_id, "era": r.era, "A_d": r.A, "A_p": p.A, "Alo_d": r.A_lo, "Ahi_d": r.A_hi,
                              "Alo_p": p.A_lo, "Ahi_p": p.A_hi, "n12_d": r.n12, "n12_p": p.n12})
        res[m] = pd.DataFrame(pairs)
    return res, obs


def contrast_stats(pr, method, drop_event=None, drop_placebo=None):
    p = pr.copy()
    if drop_event is not None:
        p = p[~((p.region + "|" + p.drought) == drop_event)]
    if drop_placebo is not None:
        p = p[p.placebo != drop_placebo]
    if p.empty:
        return {}
    # unit = drought block-window; contrast = A_d - mean over its matched placebos
    u = p.groupby(["region", "drought", "block_id", "cluster_id"]).agg(A_d=("A_d", "first"), A_p=("A_p", "mean"),
                                                                       Alo_d=("Alo_d", "first"), Ahi_d=("Ahi_d", "first"),
                                                                       Alo_p=("Alo_p", "mean"), Ahi_p=("Ahi_p", "mean")).reset_index()
    u["c"] = u.A_d - u.A_p
    u["c_lo"] = u.Alo_d - u.Ahi_p  # identification range of the contrast (M0 only)
    u["c_hi"] = u.Ahi_d - u.Alo_p
    ev = u.groupby(["region", "drought"]).agg(c=("c", "mean"), c_lo=("c_lo", "mean"), c_hi=("c_hi", "mean"), blocks=("block_id", "nunique"),
                                              cluster_id=("cluster_id", "first")).reset_index()
    out = {"method": method, "pairs": len(p), "drought_units": len(u), "events": len(ev), "clusters": ev.cluster_id.nunique(),
           "contrast_event_balanced": ev.c.mean(), "contrast_unit_mean": u.c.mean()}
    if method == "M0":
        out["identification_range"] = f"[{ev.c_lo.mean():+.3f}, {ev.c_hi.mean():+.3f}]"
    # cluster x block pigeonhole bootstrap on unit contrasts, event-balanced
    bl, cl = u.block_id.unique(), u.cluster_id.unique()
    bi, ci = u.block_id.map({b: i for i, b in enumerate(bl)}).to_numpy(), u.cluster_id.map({c: i for i, c in enumerate(cl)}).to_numpy()
    evi = (u.region + "|" + u.drought).astype("category").cat.codes.to_numpy()
    vals = []
    for _ in range(2000):
        w = np.bincount(RNG.integers(0, len(bl), len(bl)), minlength=len(bl))[bi] * np.bincount(RNG.integers(0, len(cl), len(cl)), minlength=len(cl))[ci]
        if w.sum() == 0:
            continue
        num = np.bincount(evi, w * u.c.to_numpy(), minlength=evi.max() + 1)
        den = np.bincount(evi, w, minlength=evi.max() + 1)
        ok = den > 0
        vals.append(np.mean(num[ok] / den[ok]))
    lo, hi = np.percentile(vals, [2.5, 97.5])
    out["ci95_pigeonhole"] = f"[{lo:+.3f}, {hi:+.3f}]"
    return out, ev


def antecedent(obs):
    spi = pd.read_parquet(ROOT / "data/processed/expansion/mean_spi6_by_unit.parquet")
    ser = pd.read_parquet(INT / "block_mean_series.parquet")
    rows = []
    for (reg, ep, kind), g in obs.groupby(["region", "episode_id", "kind"]):
        on = pd.Timestamp(g.onset.iloc[0])
        r = {"region": reg, "episode_id": ep, "kind": kind}
        for prod in ("chirps_ref1981_2010", "imd_ref1951_2000"):
            col = f"{prod}|{reg}"
            if col in spi:
                r[f"spi6_{prod}_pre6"] = float(spi[col].loc[on - pd.DateOffset(months=6):on - pd.DateOffset(months=1)].mean())
                r[f"spi6_{prod}_at_onset"] = float(spi[col].get(on, np.nan))
        s = ser[(ser.region == reg) & (ser.episode_id == ep) & (ser.kind == kind)]
        pre = s[(s.rel >= s.onset_rel - 6) & (s.rel < s.onset_rel) & (s.n_valid >= 0.3 * s.n_p0)]
        r["pre_window_mean_zG"] = float(pre.mG.mean()) if len(pre) else np.nan
        r["pre_window_mean_zM"] = float(pre.mM.mean()) if len(pre) else np.nan
        rows.append(r)
    return pd.DataFrame(rows)


def m0_interval_checks(rec):
    p1 = rec[rec.P0 & rec.impact_both & rec.analysis_window]
    out = {}
    for lab in "GM":
        rcv = p1[p1[f"{lab}_status"] == "recovered"]
        w = rcv[f"{lab}_U"] - rcv[f"{lab}_L"]
        out[f"{lab}_recovered"] = len(rcv)
        out[f"{lab}_zero_width_share"] = float((w == 0).mean())
        out[f"{lab}_width_median"] = float(w.median())
        out[f"{lab}_width_p90"] = float(w.quantile(0.9))
        out[f"{lab}_width_gt3_share"] = float((w > 3).mean())  # L-1 and U separated by a gap longer than max_gap
        out[f"{lab}_negative_width"] = int((w < 0).sum())
    return out


def synthetic_checks():
    s = pd.read_parquet(ROOT / "data/intermediate/synthetic_recovery_validation.parquet")
    s = s[s.true_impact_both & s.impact_both]
    rows = []
    for (sc, m), g in s.groupby(["scenario", "method"]):
        rec = g[np.isfinite(g.U_G) & np.isfinite(g.U_M)]
        covG = ((rec.L_G <= rec.T_G_true) & (rec.T_G_true <= rec.U_G)).mean() if m in ("M0", "M1") else np.nan
        covM = ((rec.L_M <= rec.T_M_true) & (rec.T_M_true <= rec.U_M)).mean() if m in ("M0", "M1") else np.nan
        zero_w = ((rec.U_G == rec.L_G) & (rec.U_M == rec.L_M)).mean() if m in ("M0", "M1") else np.nan
        cov0 = ((rec.U_G == rec.L_G) & (rec.U_M == rec.L_M) & (rec.L_G == rec.T_G_true) & (rec.L_M == rec.T_M_true))
        zw = (rec.U_G == rec.L_G) & (rec.U_M == rec.L_M)
        for lagn, gg in g.groupby("lag_nominal"):
            realised_zero = gg.D_true == 0
            realised_lt2 = gg.D_true.abs() < 2
            calls = gg.def_Mlag2 | gg.def_Glag2
            wrong = (gg.def_Mlag2 & (gg.D_true < 2)) | (gg.def_Glag2 & (gg.D_true > -2))
            rows.append({"scenario": sc, "method": m, "lag_nominal": lagn, "P1_pixels": len(gg),
                         "share_realised_D_zero": realised_zero.mean(), "share_realised_absD_lt2": realised_lt2.mean(),
                         "FPR_among_realised_absD_lt2": (calls[realised_lt2]).mean() if realised_lt2.any() else np.nan,
                         "call_rate_k2": calls.mean(),
                         "false_discovery_proportion_k2": (wrong[calls]).mean() if calls.any() else np.nan,
                         "M0_interval_coverage_G": covG, "M0_interval_coverage_M": covM,
                         "zero_width_share": zero_w, "zero_width_and_exact": (cov0[zw].mean() if (m in ("M0", "M1") and zw.any()) else np.nan)})
    return pd.DataFrame(rows)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--recompute", action="store_true")
    ap.add_argument("--jobs", type=int, default=8)
    a = ap.parse_args()
    if a.recompute:
        recompute(a.jobs)
        return 0
    REP.mkdir(parents=True, exist_ok=True)
    rec = add_lag_probs(load_full())
    old = S.load()
    old = old[old.variant == "jensen_offset"]
    log = {"consistency_with_phase2b": check_consistency(rec, old)}
    # unique-record check
    key = ["block_id", "episode_id", "kind", "pixel", "variant", "method"]
    log["unique_records"] = bool(not rec.duplicated(key).any())
    log["unique_records_phase2b_all_methods"] = bool(not old.duplicated(["block_id", "episode_id", "kind", "pixel", "variant", "method"]).any())
    den = denominators(rec)
    den.to_csv(REP / "denominators_reconciled.csv", index=False)
    old_den = pd.read_csv(ROOT / "reports/benchmark_v2/denominators_by_window.csv")
    before = old_den.groupby("kind")[["P0_eligible_woody_baseline", "P1_impacted_both", "P2_both_recovered", "right_censored_any"]].sum()
    before.to_csv(REP / "denominators_phase2b_as_published.csv")
    endpoint_crosstabs(rec).to_csv(REP / "endpoint_horizon_crosstabs.csv", index=False)
    clu = cluster_reconciliation()
    clu.to_csv(REP / "cluster_reconciliation.csv", index=False)
    # baseline years and cohort sources per window
    bw = rec[rec.stratum.isin(WOODY)].groupby(["region", "episode_id", "kind"]).agg(
        onset=("onset", "first"), cohort_epoch=("cohort_epoch", "first"), cohort_after_onset=("cohort_after_onset", "first"),
        baseline_ok_share=("baseline_ok", "mean"), baseline_months_median=("baseline_months_defined", "median"),
        fu_months=("fu_months", "first")).reset_index()
    bw["baseline_first_year"] = pd.to_datetime(bw.onset).dt.year - 8
    # actual Landsat record per block (scene dates < 2023-06 only; metadata)
    lr = []
    for bid in rec.block_id.unique():
        sc = pd.read_csv(H.CACHE / f"scenes_{bid}.csv", usecols=["datetime", "platform"])
        dt = pd.to_datetime(sc.datetime, utc=True).dt.tz_localize(None)
        sc = sc[dt < "2023-06-01"]
        dt = dt[dt < "2023-06-01"]
        lr.append({"block_id": bid, "first_scene": dt.min().date().isoformat(), "scenes_before_2000": int((dt < "2000-01-01").sum()),
                   "scenes_1994_1999_per_year": round(float(((dt >= "1994-01-01") & (dt < "2000-01-01")).sum()) / 6, 1),
                   "scenes_2000_2012_per_year": round(float(((dt >= "2000-01-01") & (dt < "2013-01-01")).sum()) / 13, 1)})
    lr = pd.DataFrame(lr).merge(blocks_table(), on="block_id")
    lr.to_csv(REP / "landsat_record_by_block.csv", index=False)
    bw = bw.merge(lr.groupby("region").agg(region_first_scene=("first_scene", "min"), median_scenes_before_2000=("scenes_before_2000", "median")).reset_index(), on="region")
    bw.to_csv(REP / "baseline_and_cohort_by_window.csv", index=False)
    # strata totals (analysis windows), all rows including omitted ones
    an = rec[rec.analysis_window]
    st = an.groupby(["kind", "stratum"]).agg(rows=("pixel", "size"), baseline_ok=("baseline_ok", "sum"), P1=("impact_both", lambda x: int((x & an.loc[x.index, "baseline_ok"]).sum()))).reset_index()
    st2 = an[an.P0].groupby(["kind", "obs_stratum"]).agg(P0=("pixel", "size"), P1=("impact_both", "sum")).reset_index()
    st.to_csv(REP / "strata_totals_glcluc.csv", index=False)
    st2.to_csv(REP / "strata_totals_observable.csv", index=False)
    inter, excl = intersect_methods(old, rec)
    inter.to_csv(REP / "methods_on_common_sample.csv", index=False)
    log["common_sample"] = excl
    pairs, obs = matched_contrast(old, rec)
    crow, evrows = [], []
    for m, pr in pairs.items():
        if pr.empty:
            continue
        pr.to_csv(REP / f"matched_pairs_{m}.csv", index=False)
        base, ev = contrast_stats(pr, m)
        crow.append({"analysis": "primary (all events, all placebos incl. P200409)", **base})
        ev.assign(method=m).to_csv(REP / f"matched_contrast_by_event_{m}.csv", index=False)
        for e in sorted((pr.region + "|" + pr.drought).unique()):
            r, _ = contrast_stats(pr, m, drop_event=e)
            if r:
                crow.append({"analysis": f"leave out event {e}", **r})
        for p in sorted(pr.placebo.unique()):
            r, _ = contrast_stats(pr, m, drop_placebo=p)
            if r:
                crow.append({"analysis": f"leave out placebo {p}", **r})
    pd.DataFrame(crow).to_csv(REP / "matched_drought_minus_placebo.csv", index=False)
    antecedent(obs).to_csv(REP / "antecedent_rainfall_and_prewindow.csv", index=False)
    log["m0_interval_checks_real"] = m0_interval_checks(rec)
    synthetic_checks().to_csv(REP / "synthetic_fpr_fdp_realised_lag.csv", index=False)
    # impact contrast under comparable exposure (section 4.5)
    ic = []
    p0 = rec[rec.P0]
    for kind, g in p0.groupby("kind"):
        ic.append({"kind": kind, "definition": "2B published (impact window onset..end+6, all windows)", "rate": g.impact_both.mean(), "n": len(g)})
        ic.append({"kind": kind, "definition": "fixed 8-month exposure from onset", "rate": g.impact_both_exposure8.mean(), "n": len(g)})
        gg = g[g.n_valid_exposure8.between(4, 8)]
        ic.append({"kind": kind, "definition": "fixed 8 months, 4-8 valid obs", "rate": gg.impact_both_exposure8.mean(), "n": len(gg)})
        ev = g.groupby(["region", "episode_id"]).impact_both_exposure8.mean()
        ic.append({"kind": kind, "definition": "fixed 8 months, event-balanced (mean of window rates)", "rate": ev.mean(), "n": len(ev)})
    # placebo reweighted to drought valid-obs distribution
    d8 = p0[(p0.kind == "drought") & p0.n_valid_exposure8.between(4, 8)]
    p8 = p0[(p0.kind == "placebo") & p0.n_valid_exposure8.between(4, 8)]
    wd = d8.n_valid_exposure8.value_counts(normalize=True)
    rp = p8.groupby("n_valid_exposure8").impact_both_exposure8.mean()
    ic.append({"kind": "placebo", "definition": "fixed 8 months, 4-8 valid obs, reweighted to drought obs-count distribution",
               "rate": float((rp * wd).sum() / wd[rp.index].sum()), "n": len(p8)})
    # event-balanced with obs matching
    for kind, g in p0[p0.n_valid_exposure8.between(4, 8)].groupby("kind"):
        ev = g.groupby(["region", "episode_id"]).impact_both_exposure8.mean()
        ic.append({"kind": kind, "definition": "fixed 8 months, 4-8 valid obs, event-balanced", "rate": ev.mean(), "n": len(ev),
                   "event_min": ev.min(), "event_max": ev.max()})
    pd.DataFrame(ic).to_csv(REP / "impact_contrast_comparable_exposure.csv", index=False)
    # placebo obs-count by kind (opportunity)
    log["valid_obs_exposure8_median"] = p0.groupby("kind").n_valid_exposure8.median().to_dict()
    (REP / "reconciliation_log.json").write_text(json.dumps(log, indent=1, default=float), encoding="utf-8")
    print(json.dumps(log, indent=1, default=float))
    print(den.to_string())
    return 0


if __name__ == "__main__":
    sys.exit(main())
