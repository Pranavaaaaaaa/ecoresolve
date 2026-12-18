"""Summaries for reports/revised_h1a_results.md and reports/measurement_model_comparison.md (EXPLORATORY, real data).

Input: data/intermediate/revised_h1a_outcomes.parquet (scripts/revised_h1a_analysis.py).
Analysis set (pre-specified in research/revised_research_hypothesis.md section 4, stated before this script was run):
  * eligible pixels: woody GLCLUC strata (tree_tall, tree_short, shortveg_open, shortveg_dense) at the epoch <= onset-1,
    baseline defined in >= 9 calendar months;
  * windows with follow-up >= 12 months after episode end (drought) -- placebos satisfy this by construction;
  * P1 denominator: impacted in both indices (M0: impacted status; SSM: posterior P(impact) >= 0.5 in both).
Estimands per block x window unit (pixels averaged within the unit; units weighted equally):
  pi_plus_k = share with moisture lag >= k; pi_minus_k = share with greenness lag >= k (D <= -k);
  A_k = pi_plus_k - pi_minus_k. SSM: posterior means; M0: Manski bounds [definite, definite + undetermined].
Uncertainty: (i) block bootstrap, (ii) episode-cluster bootstrap, (iii) pigeonhole block x cluster bootstrap; 2000 reps.
Outputs: reports/benchmark_v2/*.csv and figures/revised_h1a_*.png
Usage: python scripts/summarise_revised_h1a.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
REP = ROOT / "reports" / "benchmark_v2"
EXP = ROOT / "data" / "processed" / "expansion"
WOODY = ["tree_tall", "tree_short", "shortveg_open", "shortveg_dense"]
KS = (1, 2, 3)
RNG = np.random.default_rng(20261218)
NB = 2000
DSG = 0.5


def observable_stratum(df):
    g = df.stratum
    dsg = g.isin(["tree_tall", "tree_short", "shortveg_open"]) & (df.dry_season_ndvi >= DSG)
    return np.select([dsg, g == "tree_tall", g == "tree_short", g == "shortveg_open", g == "shortveg_dense"],
                     ["dry_season_green_woody", "tall_tree", "other_tree", "probable_short_woody", "uncertain_mixed"], "other")


def load(path=None):
    o = pd.read_parquet(path or ROOT / "data" / "intermediate" / "revised_h1a_outcomes.parquet")
    win = pd.read_csv(REP / "analysed_windows.csv", parse_dates=["onset", "end", "follow_up_end"])
    win["fu_months"] = (win.follow_up_end.dt.year - win.end.dt.year) * 12 + win.follow_up_end.dt.month - win.end.dt.month
    o = o.merge(win[["region", "episode_id", "fu_months", "onset"]], on=["region", "episode_id"], how="left")
    cl = pd.read_csv(EXP / "episode_clusters_chirps_ref1981_2010.csv")
    o = o.merge(cl[["region", "episode_id", "cluster_id"]], on=["region", "episode_id"], how="left")
    o["cluster_id"] = np.where(o.kind == "placebo", "P" + o.episode_id.str[1:5], o.cluster_id)  # placebo: calendar-year cluster
    o["obs_stratum"] = observable_stratum(o)
    return o


def eligible(o):
    return o[o.stratum.isin(WOODY) & o.baseline_ok & (o.fu_months >= 12)]


def unit_table(d, k=2):
    """Per block x window unit: n eligible, n P1, prevalence estimates."""
    d = d.copy()
    d["P1"] = d.impact_both.astype(bool)
    if d.method.iloc[0] in ("M2", "M3"):
        d["pp"], d["pm"] = d[f"pM{k}"], d[f"pG{k}"]
        d["pp_hi"], d["pm_hi"] = d.pp, d.pm
    else:  # Manski: definite = 1, ruled out = 0, undetermined = nan
        d["pp"], d["pm"] = d[f"pM{k}"].fillna(0), d[f"pG{k}"].fillna(0)
        d["pp_hi"], d["pm_hi"] = d[f"pM{k}"].fillna(1), d[f"pG{k}"].fillna(1)
    g = d.groupby(["block_id", "region", "episode_id", "cluster_id", "kind", "episode_class"], dropna=False)
    u = g.agg(n_P0=("pixel", "size"), n_P1=("P1", "sum")).reset_index()
    p1 = d[d.P1].groupby(["block_id", "episode_id"])[["pp", "pm", "pp_hi", "pm_hi"]].mean().reset_index()
    u = u.merge(p1, on=["block_id", "episode_id"], how="left")
    return u[u.n_P1 >= 10]  # a unit needs >= 10 jointly impacted pixels


def estimate(u):
    return pd.Series({"units": len(u), "blocks": u.block_id.nunique(), "clusters": u.cluster_id.nunique(),
                      "P1_pixels": int(u.n_P1.sum()), "pi_plus": u.pp.mean(), "pi_minus": u.pm.mean(),
                      "pi_plus_hi": u.pp_hi.mean(), "pi_minus_hi": u.pm_hi.mean(),
                      "A": u.pp.mean() - u.pm.mean(), "A_lo": u.pp.mean() - u.pm_hi.mean(), "A_hi": u.pp_hi.mean() - u.pm.mean()})


def boot(u, stat=lambda x: x.pp.mean() - x.pm.mean(), how="pigeonhole"):
    if len(u) < 3:
        return np.nan, np.nan
    bl, cl = u.block_id.unique(), u.cluster_id.unique()
    bi = {b: i for i, b in enumerate(bl)}
    ci = {c: i for i, c in enumerate(cl)}
    ub, uc = u.block_id.map(bi).to_numpy(), u.cluster_id.map(ci).to_numpy()
    pp, pm = u.pp.to_numpy(), u.pm.to_numpy()
    out = []
    for _ in range(NB):
        wb = np.bincount(RNG.integers(0, len(bl), len(bl)), minlength=len(bl)) if how in ("block", "pigeonhole") else np.ones(len(bl))
        wc = np.bincount(RNG.integers(0, len(cl), len(cl)), minlength=len(cl)) if how in ("cluster", "pigeonhole") else np.ones(len(cl))
        w = wb[ub] * wc[uc]
        if w.sum() == 0:
            continue
        out.append(np.sum(w * pp) / w.sum() - np.sum(w * pm) / w.sum())
    return tuple(np.nanpercentile(out, [2.5, 97.5]))


def table(o, by, methods=("M0", "M1", "M2", "M3"), variants=("jensen_offset",), k=2, kinds=("drought", "placebo")):
    rows = []
    e = eligible(o)
    for m in methods:
        for v in variants:
            d = e[(e.method == m) & (e.variant == v) & e.kind.isin(kinds)]
            if d.empty:
                continue
            for key, g in (d.groupby(by) if by else [("all", d)]):
                u = unit_table(g, k)
                if u.empty:
                    continue
                r = {"method": m, "variant": v, "k": k, **dict(zip(by if by else ["subset"], key if isinstance(key, tuple) else (key,)))}
                r.update(estimate(u).to_dict())
                if m in ("M2", "M3"):
                    for how in ("block", "cluster", "pigeonhole"):
                        lo, hi = boot(u, how=how)
                        r[f"A_ci_{how}"] = f"[{lo:+.3f}, {hi:+.3f}]"
                rows.append(r)
    return pd.DataFrame(rows)


def denominators(o):
    d = o[(o.method == "M0") & (o.variant == "jensen_offset")]
    rows = []
    for (kind, ep, reg), g in d.groupby(["kind", "episode_id", "region"]):
        el = g[g.stratum.isin(WOODY) & g.baseline_ok]
        rows.append({"kind": kind, "region": reg, "episode_id": ep, "fu_months": g.fu_months.iloc[0], "all_pixels": len(g),
                     "P0_eligible_woody_baseline": len(el), "converted_next_epoch": int(el.converted_next_epoch.sum()),
                     "impacted_G": int(el.G_status.isin(["recovered", "right_censored"]).sum()),
                     "impacted_M": int(el.M_status.isin(["recovered", "right_censored"]).sum()),
                     "P1_impacted_both": int(el.impact_both.sum()),
                     "P2_both_recovered": int(((el.G_status == "recovered") & (el.M_status == "recovered")).sum()),
                     "right_censored_any": int(((el.G_status == "right_censored") | (el.M_status == "right_censored")).sum() * 1)})
    return pd.DataFrame(rows)


def loco(o, method="M3", variant="jensen_offset", k=2):
    e = eligible(o)
    d = e[(e.method == method) & (e.variant == variant) & (e.kind == "drought")]
    u = unit_table(d, k)
    rows = [{"left_out": "none", **estimate(u).to_dict()}]
    for c in sorted(u.cluster_id.dropna().unique()):
        rows.append({"left_out": c, **estimate(u[u.cluster_id != c]).to_dict()})
    return pd.DataFrame(rows)


def relapse(o):
    e = eligible(o)
    rows = []
    m0 = e[(e.method == "M0") & (e.variant == "jensen_offset")]
    for kind, g in m0.groupby("kind"):
        for ix in "GM":
            rec = g[f"{ix}_status"] == "recovered"
            rows.append({"kind": kind, "index": ix, "method": "M0", "recovered": int(rec.sum()),
                         "relapse_single_obs": g.loc[rec, f"{ix}_relapse_single"].mean(),
                         "relapse_persistent": g.loc[rec, f"{ix}_relapse_persistent"].mean()})
    m3 = e[(e.method == "M3") & (e.variant == "jensen_offset")]
    for kind, g in m3.groupby("kind"):
        for ix in "GM":
            rows.append({"kind": kind, "index": ix, "method": "M3", "recovered": float(g[f"p_recovered_{ix}"].sum()),
                         "relapse_persistent": g[f"P_relapse_{ix}"].mean()})
    return pd.DataFrame(rows)


def main() -> int:
    o = load(sys.argv[1] if len(sys.argv) > 1 else None)
    REP.mkdir(parents=True, exist_ok=True)
    den = denominators(o)
    den.to_csv(REP / "denominators_by_window.csv", index=False)
    print(den.groupby("kind")[["P0_eligible_woody_baseline", "P1_impacted_both", "P2_both_recovered", "converted_next_epoch"]].sum())
    out = {}
    out["overall"] = pd.concat([table(o, ["kind"], k=k) for k in KS])
    out["by_variant"] = table(o, ["kind"], methods=("M0", "M3"),
                              variants=("jensen_offset", "jensen", "raw", "etm_only", "oli_only", "etm_only_matched", "oli_only_matched"))
    # sensor contrast restricted to the windows where single-sensor variants exist (common support)
    e2016 = o[o.onset >= "2016-01-01"]
    out["sensor_common_support_2016plus"] = table(e2016, ["kind"], methods=("M0", "M3"),
                                                  variants=("jensen_offset", "jensen", "raw", "oli_only", "etm_only", "oli_only_matched", "etm_only_matched"))
    out["by_episode_class"] = table(o, ["episode_class"], methods=("M0", "M2", "M3"))
    out["by_region"] = table(o, ["kind", "region"], methods=("M0", "M2", "M3"))
    out["by_obs_stratum"] = table(o, ["kind", "obs_stratum"], methods=("M0", "M2", "M3"))
    out["by_episode"] = table(o, ["kind", "region", "episode_id"], methods=("M0", "M2", "M3"))
    for k_, v_ in out.items():
        v_.to_csv(REP / f"h1a_v2_{k_}.csv", index=False)
    pd.concat([loco(o, method=m_).assign(method=m_) for m_ in ("M2", "M3")]).to_csv(REP / "h1a_v2_leave_one_cluster_out.csv", index=False)
    relapse(o).to_csv(REP / "h1a_v2_relapse_old_vs_new.csv", index=False)
    # SSM skipped windows and method agreement (pixel-level)
    e = eligible(o)
    piv = e[e.variant == "jensen_offset"].pivot_table(index=["block_id", "episode_id", "pixel"], columns="method", values="Mlag2", aggfunc="first")
    agree = {f"{a}_vs_{b}": float((piv[a] == piv[b]).mean()) for a, b in (("M0", "M1"), ("M0", "M3"), ("M2", "M3")) if a in piv and b in piv}
    pd.Series(agree).to_csv(REP / "h1a_v2_method_class_agreement.csv", header=["share_identical_Mlag2_class"])
    print(out["overall"].round(3).to_string())
    print(out["sensor_common_support_2016plus"].round(3).to_string())
    fig_plot(out)
    return 0


def fig_plot(out):
    BLUE, ORANGE, VIOLET, INK, MUTED, GRID = "#257de0", "#f47230", "#6a4ce2", "#1f2328", "#6e7781", "#e6e8eb"
    t = out["overall"]
    t = t[t.k == 2]
    r = out["by_region"]
    fig, ax = plt.subplots(1, 2, figsize=(13, 4.8), gridspec_kw={"width_ratios": [1, 1.4]})
    a = ax[0]
    for j, kind in enumerate(("drought", "placebo")):
        s = t[t.kind == kind].set_index("method")
        y0 = j * 4
        if "M0" in s.index:
            a.plot([s.loc["M0", "A_lo"], s.loc["M0", "A_hi"]], [y0, y0], color=BLUE, lw=6, alpha=0.5, solid_capstyle="butt")
        for i, (m_, col) in enumerate((("M2", ORANGE), ("M3", VIOLET)), start=1):
            if m_ in s.index:
                lo = float(s.loc[m_, "A_ci_pigeonhole"].split(",")[0][1:])
                hi = float(s.loc[m_, "A_ci_pigeonhole"].split(",")[1][:-1])
                a.errorbar(s.loc[m_, "A"], y0 + i, xerr=[[s.loc[m_, "A"] - lo], [hi - s.loc[m_, "A"]]], fmt="o", ms=8, color=col,
                           ecolor=MUTED, capsize=3)
    a.set_yticks([0, 1, 2, 4, 5, 6], ["drought: M0 bounds", "drought: M2", "drought: M3", "placebo: M0 bounds", "placebo: M2", "placebo: M3"])
    a.axvline(0, color=MUTED, lw=1)
    a.set_xlabel("A2 = P(moisture lag >= 2) - P(greenness lag >= 2)")
    a.set_title("(a) all development regions, primary variant", loc="left", color=INK)
    b = ax[1]
    rr = r[(r.k == 2) & (r.kind == "drought")]
    regs = sorted(rr.region.unique())
    for i, reg in enumerate(regs):
        s = rr[rr.region == reg].set_index("method")
        if "M0" in s.index:
            b.plot([s.loc["M0", "A_lo"], s.loc["M0", "A_hi"]], [i * 3, i * 3], color=BLUE, lw=6, alpha=0.5, solid_capstyle="butt",
                   label="M0 identification bounds" if i == 0 else None)
        for k_, (m_, col) in enumerate((("M2", ORANGE), ("M3", VIOLET)), start=1):
            if m_ in s.index:
                lo = float(s.loc[m_, "A_ci_pigeonhole"].split(",")[0][1:])
                hi = float(s.loc[m_, "A_ci_pigeonhole"].split(",")[1][:-1])
                b.errorbar(s.loc[m_, "A"], i * 3 + k_ * 0.8, xerr=[[s.loc[m_, "A"] - lo], [hi - s.loc[m_, "A"]]], fmt="o", ms=8,
                           color=col, ecolor=MUTED, capsize=3, label=f"{m_} posterior mean, 95% block x cluster CI" if i == 0 else None)
    b.set_yticks([i * 3 + 0.8 for i in range(len(regs))], regs)
    b.axvline(0, color=MUTED, lw=1)
    b.set_xlabel("A2 (drought windows)")
    b.set_title("(b) by development region", loc="left", color=INK)
    fig.legend(*b.get_legend_handles_labels(), frameon=False, fontsize=9, loc="lower center", ncol=3)
    for x in ax:
        x.grid(axis="x", color=GRID)
        for sp in ("top", "right"):
            x.spines[sp].set_visible(False)
    fig.suptitle("EXPLORATORY real Landsat data (development regions; Jensen + offset variant): paired recovery asymmetry",
                 x=0.01, ha="left", color=INK)
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    fig.savefig(ROOT / "figures" / "revised_h1a_asymmetry.png", dpi=150)


if __name__ == "__main__":
    sys.exit(main())
