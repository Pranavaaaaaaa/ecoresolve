"""Preliminary, EXPLORATORY H1a summaries from the Tier-A pilot benchmark (no hypothesis is confirmed here).

D = T_NDMI - T_NDVI (months), from paired interval-censored recovery times (ecoresolve.recovery.intervals).
Populations (denominators are always reported):
  P0 eligible   : drought pixel-episodes with both baselines and impact-window data
  P1 both impacted (paired D defined, possibly censored)
  P2 both recovered (complete cases: finite intervals)
  P3 both exact (L == U for both)
Uncertainty: cluster bootstrap over spatial blocks, and over blocks x regional episodes (two-way).
Also: sensitivity variants, placebo windows, stratum/episode/WorldCover/evergreen splits, monsoon effects,
selection-bias comparison, and a SYNTHETIC missing-observation experiment using real observation masks.
Usage: python scripts/h1a_summaries.py [--boot 1000]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import ecoresolve  # noqa: F401
from ecoresolve.recovery.intervals import classify_lag, lag_bounds, recovery_interval

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "data" / "intermediate" / "benchmark"
REP = ROOT / "reports" / "benchmark"
FIG = ROOT / "figures"
KS = (1, 2, 3)
WOODY = ["tree_tall", "tree_short", "shortveg_open"]
IMPACTED = ["recovered", "right_censored"]
WC = {10: "tree", 20: "shrub", 30: "grass", 40: "crop", 50: "built", 60: "bare", 80: "water", 90: "wetland"}
RNG = np.random.default_rng(20261217)


def add_pair_fields(o: pd.DataFrame) -> pd.DataFrame:
    o = o.copy()
    elig = o.G_status.isin(IMPACTED + ["not_impacted"]) & o.M_status.isin(IMPACTED + ["not_impacted"])
    o["eligible"] = elig
    o["both_impacted"] = o.G_status.isin(IMPACTED) & o.M_status.isin(IMPACTED)
    o["both_recovered"] = (o.G_status == "recovered") & (o.M_status == "recovered")
    o["both_exact"] = o.both_recovered & (o.G_exact == True) & (o.M_exact == True)
    gL, gU, mL, mU = (o[c].where(o.both_impacted) for c in ("G_L", "G_U", "M_L", "M_U"))
    o["D_min"], o["D_max"] = lag_bounds(gL, gU, mL, mU)
    for k in KS:
        o[f"mlag{k}"] = classify_lag(o.D_min, o.D_max, k, "moisture")
        o[f"glag{k}"] = classify_lag(o.D_min, o.D_max, k, "greenness")
    o["impact_pattern"] = np.select(
        [o.both_impacted, o.G_status.isin(IMPACTED) & ~o.M_status.isin(IMPACTED),
         ~o.G_status.isin(IMPACTED) & o.M_status.isin(IMPACTED)],
        ["both", "greenness_only", "moisture_only"], "neither")
    o["sign"] = np.select([o.D_min >= 1, o.D_max <= -1, (o.D_min == 0) & (o.D_max == 0)],
                          ["moisture_later", "greenness_later", "simultaneous"], "ambiguous")
    o.loc[~o.both_impacted, "sign"] = "not_defined"
    o["wc2021"] = o.worldcover2021.map(WC).fillna("unknown")
    o["evergreen_like"] = o.dry_season_baseline_ndvi >= 0.5
    return o


def bounds(df: pd.DataFrame, col: str, pop: str) -> dict:
    """Identification bounds for share with col == 'definite' within population pop (P0 or P1)."""
    d = df[df.eligible] if pop == "P0" else df[df.both_impacted]
    n = len(d)
    if n == 0:
        return {"n": 0, "lower": np.nan, "upper": np.nan, "definite": 0, "open": 0}
    c = d[col]
    definite = int((c == "definite").sum())
    open_ = int(c.isin(["indeterminate", "unresolved_censored"]).sum())
    return {"n": n, "definite": definite, "open": open_, "lower": definite / n, "upper": (definite + open_) / n}


def quantile_bounds(df: pd.DataFrame) -> dict:
    d = df[df.both_impacted]
    if len(d) == 0:
        return {}
    out = {}
    for q in (0.25, 0.5, 0.75):
        out[f"q{int(q * 100)}_lower"] = float(np.quantile(d.D_min, q))
        out[f"q{int(q * 100)}_upper"] = float(np.quantile(d.D_max, q))
    return out


def summary_table(o: pd.DataFrame, by: list[str]) -> pd.DataFrame:
    rows = []
    for key, g in o.groupby(by, dropna=False):
        key = key if isinstance(key, tuple) else (key,)
        r = dict(zip(by, key))
        r.update({"N_eligible_P0": int(g.eligible.sum()), "N_both_impacted_P1": int(g.both_impacted.sum()),
                  "N_both_recovered_P2": int(g.both_recovered.sum()), "N_both_exact_P3": int(g.both_exact.sum()),
                  "share_greenness_only_impact": float((g[g.eligible].impact_pattern == "greenness_only").mean()) if g.eligible.any() else np.nan,
                  "share_moisture_only_impact": float((g[g.eligible].impact_pattern == "moisture_only").mean()) if g.eligible.any() else np.nan,
                  "share_neither_impacted": float((g[g.eligible].impact_pattern == "neither").mean()) if g.eligible.any() else np.nan,
                  "n_blocks": g.block_id.nunique(), "n_episodes": g.episode_id.nunique()})
        for k in KS:
            for dname, col in (("M", f"mlag{k}"), ("G", f"glag{k}")):
                for pop in ("P1", "P0"):
                    b = bounds(g, col, pop)
                    r[f"{dname}lag>={k}_{pop}_lower"] = b["lower"]
                    r[f"{dname}lag>={k}_{pop}_upper"] = b["upper"]
                p1 = g[g.both_impacted][col]
                r[f"{dname}lag>={k}_P1_indeterminate"] = int((p1 == "indeterminate").sum())
                r[f"{dname}lag>={k}_P1_unresolved"] = int((p1 == "unresolved_censored").sum())
        p2 = g[g.both_recovered]
        p3 = g[g.both_exact]
        r["P2_complete_case_share_Mlag>=2_lower"] = float((p2.mlag2 == "definite").mean()) if len(p2) else np.nan
        r["P2_complete_case_share_Mlag>=2_upper"] = float(p2.mlag2.isin(["definite", "indeterminate"]).mean()) if len(p2) else np.nan
        r["P3_exact_D_median"] = float(p3.D_min.median()) if len(p3) else np.nan
        r["P3_exact_D_q25"] = float(p3.D_min.quantile(0.25)) if len(p3) else np.nan
        r["P3_exact_D_q75"] = float(p3.D_min.quantile(0.75)) if len(p3) else np.nan
        r.update({f"D_{k}": v for k, v in quantile_bounds(g).items()})
        for s in ("moisture_later", "greenness_later", "simultaneous", "ambiguous"):
            r[f"P1_share_{s}"] = float((g[g.both_impacted].sign == s).mean()) if g.both_impacted.any() else np.nan
        rows.append(r)
    return pd.DataFrame(rows)


def cluster_boot(o: pd.DataFrame, n_boot: int, two_way: bool) -> pd.DataFrame:
    """Percentile CIs for pooled bounds, resampling blocks (and episodes if two_way)."""
    blocks = o.block_id.unique()
    eps = o.episode_id.unique()
    gb = {b: g for b, g in o.groupby("block_id")}
    stats = []
    for _ in range(n_boot):
        bs = RNG.choice(blocks, len(blocks), replace=True)
        parts = [gb[b] for b in bs]
        d = pd.concat(parts, ignore_index=True)
        if two_way:
            es = RNG.choice(eps, len(eps), replace=True)
            d = pd.concat([d[d.episode_id == e] for e in es], ignore_index=True)
        rec = {}
        for k in KS:
            for dname, col in (("M", f"mlag{k}"), ("G", f"glag{k}")):
                for pop in ("P1", "P0"):
                    b = bounds(d, col, pop)
                    rec[f"{dname}lag>={k}_{pop}_lower"] = b["lower"]
                    rec[f"{dname}lag>={k}_{pop}_upper"] = b["upper"]
        rec["P1_rate"] = d.both_impacted.sum() / max(d.eligible.sum(), 1)
        stats.append(rec)
    s = pd.DataFrame(stats)
    return pd.DataFrame({"ci2.5": s.quantile(0.025), "ci97.5": s.quantile(0.975)})


def synthetic_experiment(n: int = 4000, extra_sigmas=()) -> pd.DataFrame:
    """SYNTHETIC: D_true = 0 by construction; real per-pixel observation masks from the pilot.

    Both indices recover at the same month T (step from -2 to 0 in z units) with independent noise.
    Compares the interval method (definite lag) with a naive method that takes the first valid
    observation >= threshold as the exact recovery month.
    """
    masks = []
    for f in sorted(CACHE.glob("valid_*.npz")):
        z = np.load(f)
        masks.append(z["ndvi"] & z["ndmi"])
    if not masks:
        return pd.DataFrame()
    allm = np.concatenate(masks, axis=1)  # (months, px)
    months = pd.date_range("1994-01-01", periods=allm.shape[0], freq="MS")
    t0_choices = [int(np.flatnonzero(months == pd.Timestamp(x))[0]) for x in
                  ("2003-03-01", "2007-04-01", "2010-04-01", "2017-04-01", "2019-04-01")]
    rows = []
    for sigma_g, sigma_m in ((0.3, 0.3), (0.6, 0.6), (0.6, 1.0), (1.0, 1.0)) + tuple(extra_sigmas):
        for i in range(n):
            px = RNG.integers(allm.shape[1])
            t0 = t0_choices[RNG.integers(len(t0_choices))]
            rel = np.arange(-6, 25)
            idx = t0 + rel
            ok = (idx >= 0) & (idx < allm.shape[0])
            rel, idx = rel[ok], idx[ok]
            valid = allm[idx, px]
            T = int(RNG.integers(-3, 13))
            sig = np.where(rel < T, -2.0, 0.0)
            g = sig + RNG.normal(0, sigma_g, len(rel))
            m = sig + RNG.normal(0, sigma_m, len(rel))
            tt = rel[valid]
            rg = recovery_interval(tt, g[valid], (-6, 6), 24, -1.0, -0.5, 2, 3, 2)
            rm = recovery_interval(tt, m[valid], (-6, 6), 24, -1.0, -0.5, 2, 3, 2)
            rec = {"sigma_g": sigma_g, "sigma_m": sigma_m, "n_valid": int(valid.sum()), "T": T,
                   "G_status": rg.status, "M_status": rm.status}
            if rg.status in IMPACTED and rm.status in IMPACTED:
                dmin, dmax = lag_bounds([rg.L], [rg.U], [rm.L], [rm.U])
                rec.update({"D_min": dmin[0], "D_max": dmax[0], "covers_zero": bool(dmin[0] <= 0 <= dmax[0])})
                for k in KS:
                    rec[f"interval_def_mlag{k}"] = classify_lag(dmin, dmax, k)[0] == "definite"
                    rec[f"interval_def_glag{k}"] = classify_lag(dmin, dmax, k, "greenness")[0] == "definite"
                # naive: first valid obs at/after trough with value >= -0.5 taken as the exact date
                def naive(x, r):
                    after = (tt > r.trough_t) & (x[valid] >= -0.5)
                    return tt[after][0] if after.any() else np.nan
                dn = naive(m, rm) - naive(g, rg)
                rec["naive_D"] = dn
                for k in KS:
                    rec[f"naive_mlag{k}"] = bool(dn >= k) if np.isfinite(dn) else False
                    rec[f"naive_glag{k}"] = bool(dn <= -k) if np.isfinite(dn) else False
            rows.append(rec)
    return pd.DataFrame(rows)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--boot", type=int, default=1000)
    a = ap.parse_args()
    REP.mkdir(parents=True, exist_ok=True)
    allv = pd.read_parquet(CACHE / "pilot_outcomes_all_variants.parquet")
    allv = add_pair_fields(allv)
    prim = allv[allv.variant == "primary"]
    drought = prim[prim.kind == "drought"]
    woody = drought[drought.stratum.isin(WOODY)]
    out = {}

    # 1. population flow (denominators)
    flow = drought.assign(woody=drought.stratum.isin(WOODY)).groupby(["episode_id", "stratum"]).agg(
        pixels=("pixel", "size"), no_baseline=("G_status", lambda s: int((s == "no_baseline").sum())),
        no_data=("G_status", lambda s: int((s == "no_data").sum())), eligible=("eligible", "sum"),
        both_impacted=("both_impacted", "sum"), both_recovered=("both_recovered", "sum"),
        both_exact=("both_exact", "sum"), converted_next_epoch=("converted_next_epoch", "sum")).reset_index()
    flow.to_csv(REP / "population_flow.csv", index=False)

    # 2. main tables
    t_stratum = summary_table(drought, ["stratum"])
    t_woody = summary_table(woody.assign(pool="woody(tree+open short veg)"), ["pool"])
    t_episode = summary_table(woody, ["episode_id"])
    t_ep_str = summary_table(drought, ["episode_id", "stratum"])
    t_wc = summary_table(woody, ["wc2021"])
    t_ever = summary_table(woody, ["evergreen_like"])
    t_conv = summary_table(woody, ["converted_next_epoch"])
    t_design = summary_table(drought, ["design_stratum"])
    t_dist = summary_table(woody, ["district"])
    for name, t in (("by_stratum", t_stratum), ("woody_pooled", t_woody), ("woody_by_episode", t_episode),
                    ("by_episode_stratum", t_ep_str), ("woody_by_worldcover2021", t_wc),
                    ("woody_by_evergreen_like", t_ever), ("woody_by_conversion", t_conv),
                    ("by_design_stratum", t_design), ("woody_by_district", t_dist)):
        t.to_csv(REP / f"h1a_{name}.csv", index=False)

    # 3. leave-one-episode-out (event influence)
    lo = pd.concat([summary_table(woody[woody.episode_id != e].assign(left_out=e), ["left_out"]) for e in woody.episode_id.unique()])
    lo.to_csv(REP / "h1a_woody_leave_one_episode_out.csv", index=False)

    # 4. cluster bootstrap
    if a.boot > 0:
        cb = cluster_boot(woody, a.boot, two_way=False)
        cb2 = cluster_boot(woody, a.boot, two_way=True)
        pd.concat([cb.add_prefix("block_"), cb2.add_prefix("block_x_episode_")], axis=1).to_csv(REP / "h1a_woody_bootstrap_ci.csv")

    # 5. exact-D distribution and bound distributions
    p1 = woody[woody.both_impacted]
    hist = pd.DataFrame({"D": np.arange(-24, 25)})
    hist["exact_P3"] = hist.D.map(woody[woody.both_exact].D_min.value_counts()).fillna(0).astype(int)
    hist["D_min_P1"] = hist.D.map(p1.D_min.clip(-24, 24).value_counts()).fillna(0).astype(int)
    hist["D_max_P1"] = hist.D.map(p1.D_max.clip(-24, 24).value_counts()).fillna(0).astype(int)
    hist.to_csv(REP / "h1a_woody_D_histogram.csv", index=False)

    # 6. sensitivity variants (woody pooled, drought episodes)
    sens = []
    for v, g in allv[(allv.kind == "drought") & allv.stratum.isin(WOODY)].groupby("variant"):
        t = summary_table(g.assign(variant=v), ["variant"])
        sens.append(t)
    sens = pd.concat(sens)
    sens.to_csv(REP / "h1a_sensitivity_variants.csv", index=False)

    # 7. placebo
    pl = allv[allv.stratum.isin(WOODY + ["shortveg_dense"]) & allv.variant.isin(["primary", "impact_single_obs", "no_harmonisation"])]
    plac = pl.groupby(["variant", "kind", "episode_id"]).agg(
        eligible=("eligible", "sum"), G_impact_rate=("G_status", lambda s: s.isin(IMPACTED).mean()),
        M_impact_rate=("M_status", lambda s: s.isin(IMPACTED).mean()), both_impacted=("both_impacted", "sum"),
        mlag2_definite=("mlag2", lambda s: int((s == "definite").sum())),
        glag2_definite=("glag2", lambda s: int((s == "definite").sum()))).reset_index()
    plac.to_csv(REP / "h1a_placebo_vs_drought.csv", index=False)

    # 8. monsoon / observation effects
    mon = []
    for p, lab in (("G_", "NDVI"), ("M_", "NDMI")):
        r = woody[woody[p + "status"] == "recovered"]
        t0 = pd.to_datetime(r.t0)
        Umonth = (t0 + pd.to_timedelta(0, "D")).dt.month  # placeholder for vector add below
        Ucal = [((ts.month - 1 + int(u)) % 12) + 1 for ts, u in zip(t0, r[p + "U"])]
        width = r[p + "U"] - r[p + "L"]
        wet_span = []
        for ts, lo_, up in zip(t0, r[p + "L"], r[p + "U"]):
            months = [((ts.month - 1 + int(x)) % 12) + 1 for x in range(int(lo_), int(up) + 1)]
            wet_span.append(any(mm in (6, 7, 8, 9) for mm in months))
        mon.append(pd.DataFrame({"index": lab, "U_calendar_month": Ucal, "interval_width": width.to_numpy(),
                                 "interval_touches_JunSep": wet_span, "episode_id": r.episode_id.to_numpy()}))
    mon = pd.concat(mon)
    mon_s = mon.groupby(["index", "U_calendar_month"]).agg(n=("interval_width", "size"),
                                                           median_width=("interval_width", "median"),
                                                           exact_share=("interval_width", lambda w: (w == 0).mean())).reset_index()
    mon_s.to_csv(REP / "h1a_recovery_month_and_interval_width.csv", index=False)
    out["interval_width"] = mon.groupby(["index", "interval_touches_JunSep"]).interval_width.describe().round(2).reset_index().to_dict("records")
    # D bound width vs observation density
    p1w = p1.assign(width=(p1.D_max - p1.D_min).replace([np.inf, -np.inf], np.nan),
                    nobs=p1[["G_n_valid_followup", "M_n_valid_followup"]].min(axis=1))
    p1w["nobs_bin"] = pd.cut(p1w.nobs, [0, 8, 12, 16, 100])
    obs_eff = p1w.groupby("nobs_bin", observed=True).agg(n=("width", "size"), median_D_width=("width", "median"),
                                                          share_mlag2_definite=("mlag2", lambda s: (s == "definite").mean()),
                                                          share_mlag2_open=("mlag2", lambda s: s.isin(["indeterminate", "unresolved_censored"]).mean())).reset_index()
    obs_eff.to_csv(REP / "h1a_observation_density_effect.csv", index=False)

    # 9. selection bias: complete cases vs all both-impacted
    sel = []
    for lab, g in (("P1_both_impacted", p1), ("P2_complete_cases", p1[p1.both_recovered]), ("P3_exact", p1[p1.both_exact]),
                   ("P1_minus_P2_incomplete", p1[~p1.both_recovered])):
        sel.append({"population": lab, "n": len(g), "share_tree_tall": (g.stratum == "tree_tall").mean(),
                    "mean_G_trough": g.G_trough_value.mean(), "mean_M_trough": g.M_trough_value.mean(),
                    "mean_dry_baseline_ndvi": g.dry_season_baseline_ndvi.mean(),
                    "mean_valid_obs": g[["G_n_valid_followup", "M_n_valid_followup"]].min(axis=1).mean(),
                    "share_episode_E200208": (g.episode_id == "E200208").mean(),
                    "share_episode_E201809": (g.episode_id == "E201809").mean(),
                    "share_G_relapse": g.G_relapse.astype(float).mean(), "share_M_relapse": g.M_relapse.astype(float).mean()})
    pd.DataFrame(sel).to_csv(REP / "h1a_selection_bias.csv", index=False)

    # 10. synthetic experiment (clearly labelled)
    noise = pd.read_csv(REP / "anomaly_noise_estimates.csv")
    nm = noise.groupby("index").noise_sd_median.median()
    emp = (round(float(nm["ndvi"]), 2), round(float(nm["ndmi"]), 2))
    out["empirical_noise_sd"] = {"ndvi": emp[0], "ndmi": emp[1], "per_block": noise.to_dict("records")}
    print("empirical noise SD (z units):", emp)
    syn = synthetic_experiment(extra_sigmas=(emp,))
    if len(syn):
        syn.to_parquet(CACHE / "synthetic_gap_experiment.parquet")
        both = syn[syn.D_min.notna()]
        ss = both.groupby(["sigma_g", "sigma_m"]).agg(
            n_pairs=("T", "size"), interval_covers_true_D0=("covers_zero", "mean"),
            **{f"interval_false_mlag{k}": (f"interval_def_mlag{k}", "mean") for k in KS},
            **{f"interval_false_glag{k}": (f"interval_def_glag{k}", "mean") for k in KS},
            **{f"naive_false_mlag{k}": (f"naive_mlag{k}", "mean") for k in KS},
            **{f"naive_false_glag{k}": (f"naive_glag{k}", "mean") for k in KS}).reset_index()
        ss.insert(0, "label", "SYNTHETIC (D_true = 0)")
        ss.to_csv(REP / "SYNTHETIC_gap_experiment_summary.csv", index=False)
        print(ss.round(3).to_string())

    # 11. headline json
    out["woody_pooled"] = t_woody.iloc[0].to_dict()
    out["populations"] = {k: int(v) for k, v in drought.agg({"eligible": "sum", "both_impacted": "sum", "both_recovered": "sum", "both_exact": "sum"}).items()}
    out["woody_populations"] = {k: int(v) for k, v in woody.agg({"eligible": "sum", "both_impacted": "sum", "both_recovered": "sum", "both_exact": "sum"}).items()}
    (REP / "h1a_headline.json").write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")

    # 12. figures
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(12.5, 4.4))
    tt = t_episode.set_index("episode_id")
    tt.loc["pooled"] = t_woody.iloc[0]
    x = np.arange(len(tt))
    for off, d, c, lab in ((-0.17, "M", "tab:blue", "moisture-index lag >= 2 mo (D >= 2)"),
                           (0.17, "G", "tab:green", "greenness lag >= 2 mo (D <= -2)")):
        lo_, up_ = tt[f"{d}lag>=2_P1_lower"], tt[f"{d}lag>=2_P1_upper"]
        ax[0].bar(x + off, up_ - lo_, 0.3, bottom=lo_, color=c, alpha=0.75, label=lab)
    if len(syn):
        emp_row = ss[(ss.sigma_g == emp[0]) & (ss.sigma_m == emp[1])]
        if len(emp_row):
            ax[0].axhline(float(emp_row.interval_false_mlag2.iloc[0]), color="k", ls="--", lw=0.8,
                          label=f"SYNTHETIC noise-only rate (D=0, sd {emp[0]}/{emp[1]})")
    ax[0].set_xticks(x)
    ax[0].set_xticklabels(tt.index, fontsize=8)
    ax[0].set_ylim(bottom=0)
    ax[0].set_ylabel("share of both-impacted pixels (P1): bounds")
    ax[0].set_title("Lag >= 2 months: identification bounds by regional episode (woody strata)", fontsize=9)
    ax[0].legend(fontsize=7)
    h = hist.set_index("D")
    ax[1].bar(h.index, h.exact_P3, color="grey", label="exactly identified D (P3)")
    ax[1].step(h.index, h.D_min_P1, where="mid", color="tab:blue", lw=1, label="D_min (P1)")
    ax[1].step(h.index, h.D_max_P1, where="mid", color="tab:red", lw=1, label="D_max (P1, clipped at ±24)")
    ax[1].axvline(0, color="k", lw=0.5)
    ax[1].set_xlabel("D = T_NDMI - T_NDVI (months)")
    ax[1].legend(fontsize=7)
    ax[1].set_title("Recovery-lag distribution and bounds (woody, pooled episodes)", fontsize=9)
    fig.suptitle("EXPLORATORY pilot, Kolar-Chikkaballapura (spectral recovery proxy, not ecological recovery)", fontsize=9)
    fig.tight_layout()
    fig.savefig(FIG / "h1a_pilot_bounds.png", dpi=170)
    tr = pd.read_csv(REP / "block_episode_median_anomaly.csv")
    eps = sorted(tr.episode_id.unique())
    fig, axes = plt.subplots(2, (len(eps) + 1) // 2, figsize=(14, 6), sharey=True)
    for ax, e in zip(axes.ravel(), eps):
        for ix, c in (("ndvi", "tab:green"), ("ndmi", "tab:blue")):
            g = tr[(tr.episode_id == e) & (tr["index"] == ix)]
            for _, gb in g.groupby("block_id"):
                ax.plot(gb.rel_month, gb.median_z, color=c, lw=0.4, alpha=0.35)
            m = g.groupby("rel_month").median_z.median()
            ax.plot(m.index, m.values, color=c, lw=2, label=ix.upper() + " (median of block medians)")
        ax.axhline(-1, color="k", lw=0.5, ls=":")
        ax.axhline(-0.5, color="grey", lw=0.5, ls="--")
        ax.axvline(0, color="red", lw=0.6)
        ax.set_title(e + (" (placebo)" if e.startswith("P") else ""), fontsize=9)
        ax.set_xlim(-30, 25)
        ax.set_ylim(-6, 6)
        ax.set_xlabel("months relative to t0 (episode end + 1)")
    axes.ravel()[0].legend(fontsize=7)
    for ax in axes.ravel()[len(eps):]:
        ax.axis("off")
    fig.suptitle("Woody-pixel z-anomalies per block (thin) and across blocks (thick); EXPLORATORY pilot", fontsize=9)
    fig.tight_layout()
    fig.savefig(FIG / "benchmark_episode_trajectories.png", dpi=160)
    print(t_woody.T.to_string())
    print(t_stratum[["stratum", "N_eligible_P0", "N_both_impacted_P1", "Mlag>=2_P1_lower", "Mlag>=2_P1_upper",
                     "Glag>=2_P1_lower", "Glag>=2_P1_upper", "P3_exact_D_median"]].to_string())
    print(plac.to_string())
    return 0


if __name__ == "__main__":
    sys.exit(main())
