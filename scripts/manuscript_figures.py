"""Figures and linked tables for manuscripts/landsat_recovery_limits.md, generated ONLY from saved, committed result files
(Phase 2B/2C). Each table carries its source file and the commit that produced it (manuscripts/tables/provenance.csv).
Usage: python scripts/manuscript_figures.py
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]
R2 = ROOT / "reports" / "phase2c"
FIG = ROOT / "manuscripts" / "figures"
TAB = ROOT / "manuscripts" / "tables"
# validated default categorical slots 1-3 (dataviz reference palette, light mode) + neutral greys for text/context
C1, C2, C3 = "#257de0", "#f47230", "#00b894"
INK, INK2, GRID = "#191919", "#666666", "#d9d9d9"
plt.rcParams.update({"font.size": 8.5, "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID,
                     "grid.linewidth": 0.5, "axes.axisbelow": True, "font.family": "DejaVu Sans", "savefig.dpi": 300})
PROV = []


def commit_of(path: Path) -> str:
    r = subprocess.run(["git", "log", "-1", "--format=%h", "--", str(path.relative_to(ROOT))], capture_output=True, text=True, cwd=ROOT)
    return r.stdout.strip() or "uncommitted"


def save_table(df: pd.DataFrame, name: str, src: list[Path]):
    TAB.mkdir(parents=True, exist_ok=True)
    df.to_csv(TAB / f"{name}.csv", index=False)
    for s in src:
        PROV.append({"table_or_figure": name, "source": s.relative_to(ROOT).as_posix(), "source_commit": commit_of(s)})


def save_fig(fig, name: str, src: list[Path]):
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / f"{name}.png", bbox_inches="tight")
    fig.savefig(FIG / f"{name}.pdf", bbox_inches="tight")
    plt.close(fig)
    for s in src:
        PROV.append({"table_or_figure": name, "source": s.relative_to(ROOT).as_posix(), "source_commit": commit_of(s)})


def fig1_synthetic():
    src = R2 / "synthetic_fpr_fdp_realised_lag.csv"
    d = pd.read_csv(src)
    d = d[(d.scenario == "base") & d.method.isin(["M0", "M2", "M3"])]
    save_table(d[["method", "lag_nominal", "P1_pixels", "share_realised_absD_lt2", "FPR_among_realised_absD_lt2", "call_rate_k2",
                  "false_discovery_proportion_k2"]], "table4_synthetic_base", [src])
    fig, ax = plt.subplots(1, 2, figsize=(7.4, 2.6), sharex=True, gridspec_kw={"wspace": 0.5})
    for m, c in zip(("M0", "M2", "M3"), (C1, C2, C3)):
        q = d[d.method == m].sort_values("lag_nominal")
        ax[0].plot(q.lag_nominal, q.FPR_among_realised_absD_lt2, "-o", color=c, lw=2, ms=4, label=m)
        ax[1].plot(q.lag_nominal, q.false_discovery_proportion_k2, "-o", color=c, lw=2, ms=4, label=m)
    ax[0].set_ylabel("false-call rate among pixels\nwith realised |D| < 2 months")
    ax[1].set_ylabel("false-discovery proportion\nof calls with |D| >= 2")
    for a in ax:
        a.set_xlabel("nominal NDMI-minus-NDVI lag (months)")
        a.set_ylim(-0.02, 0.8)
    ax[0].legend(frameon=False, loc="center right", bbox_to_anchor=(1.0, 0.42))
    ax[0].set_title("a  SYNTHETIC, base scenario, real masks", loc="left", fontsize=8.5, color=INK)
    ax[1].set_title("b", loc="left", fontsize=8.5, color=INK)
    save_fig(fig, "fig1_synthetic_identifiability", [src])


def fig2_matched():
    src = R2 / "matched_drought_minus_placebo.csv"
    d = pd.read_csv(src)
    prim = d[d.analysis.str.startswith("primary")]
    rows = []
    fig, ax = plt.subplots(figsize=(4.6, 2.3))
    for y, (m, c) in enumerate(zip(("M0", "M2", "M3"), (C1, C2, C3))):
        p = prim[prim.method == m].iloc[0]
        lo, hi = [float(v) for v in p.ci95_pigeonhole.strip("[]").split(",")]
        loo = d[(d.method == m) & ~d.analysis.str.startswith("primary")].contrast_event_balanced
        rows.append({"method": m, "pairs": p.pairs, "drought_units": p.drought_units, "events": p.events, "clusters": p.clusters,
                     "contrast_event_balanced": p.contrast_event_balanced, "bootstrap95_lo": lo, "bootstrap95_hi": hi,
                     "identification_range": p.identification_range if isinstance(p.identification_range, str) else "",
                     "leave_one_out_min": loo.min(), "leave_one_out_max": loo.max()})
        if m == "M0":
            ilo, ihi = [float(v) for v in p.identification_range.strip("[]").split(",")]
            ax.plot([ilo, ihi], [y + 0.18, y + 0.18], color=INK2, lw=1, ls=":")
            ax.text(ihi, y + 0.18, "  identification range", va="center", fontsize=7, color=INK2)
        ax.plot([lo, hi], [y, y], color=c, lw=2.5, solid_capstyle="round")
        ax.plot([loo.min(), loo.max()], [y - 0.18, y - 0.18], color=c, lw=1, alpha=0.7)
        ax.plot(p.contrast_event_balanced, y, "o", color=c, ms=7, mec="white", mew=1.5)
    ax.axvline(0, color=INK2, lw=0.8)
    ax.set_yticks(range(3), ["M0 threshold", "M2 univariate state space", "M3 bivariate state space"])
    ax.invert_yaxis()
    ax.set_xlabel("drought minus matched non-drought share with NDMI later by >= 2 months\n(point, bootstrap 95%; thin line: leave-one-event/placebo-out range)")
    save_table(pd.DataFrame(rows), "table5_matched_contrast", [src])
    save_fig(fig, "fig2_matched_drought_minus_placebo", [src])


def fig3_impact():
    src = R2 / "impact_contrast_comparable_exposure.csv"
    d = pd.read_csv(src)
    save_table(d, "table6_impact_occurrence", [src])
    keep = ["2B published (impact window onset..end+6, all windows)", "fixed 8 months, 4-8 valid obs",
            "fixed 8 months, 4-8 valid obs, event-balanced"]
    lab = ["Phase 2B as published\n(onset..end+6, pixel-pooled)", "fixed 8 months,\n4-8 valid observations", "fixed 8 months, 4-8 obs,\nevent-balanced"]
    fig, ax = plt.subplots(figsize=(4.8, 2.4))
    x = np.arange(len(keep))
    for k, (kind, c, off) in enumerate((("drought", C1, -0.18), ("placebo", INK2, 0.18))):
        v = [d[(d.kind == kind) & (d.definition == q)].rate.iloc[0] for q in keep]
        ax.bar(x + off, v, width=0.34, color=c, label="drought windows" if kind == "drought" else "matched non-drought windows")
        for xi, vi in zip(x + off, v):
            ax.text(xi, vi + 0.008, f"{vi:.3f}", ha="center", fontsize=7, color=INK)
    ax.set_xticks(x, lab)
    ax.set_ylabel("share of pixels with joint\nNDVI + NDMI impact flag")
    ax.legend(frameon=False, fontsize=7)
    save_fig(fig, "fig3_impact_occurrence", [src])


def fig4_trajectory():
    s1, s2 = R2 / "trajectory_scorecard.csv", R2 / "trajectory_real_calls.csv"
    c = pd.read_csv(s1)
    r = pd.read_csv(s2)
    order = ["S0", "S_uneq", "S_delay", "S_linear", "S_recur", "S_offset", "Sp2", "Sm2", "Sp4", "Sm4", "S_logistic", "S_delayM"]
    save_table(c, "table7_trajectory_scorecard", [s1])
    fig, ax = plt.subplots(1, 2, figsize=(7.2, 2.8), gridspec_kw={"width_ratios": [1.6, 1]})
    for m, col, off in (("TM", C1, -0.15), ("C0", C2, 0.15)):
        q = c[c.method == m].set_index("scenario").reindex(order)
        null_type = np.arange(len(order)) <= 5   # S0..S_offset: no true lag -> false alarm; others -> sensitivity
        val = np.where(null_type, q.false_alarm, q.sensitivity)
        ax[0].plot(np.arange(len(order)) + off, val, "o", color=col, ms=5, label=f"{m}")
    ax[0].axvline(5.5, color=INK2, lw=0.8, ls=":")
    ax[0].text(2.5, 0.92, "false-alarm rate (no true lag)", ha="center", fontsize=7, color=INK2)
    ax[0].text(8.5, 0.92, "sensitivity (true lag >= 2)", ha="center", fontsize=7, color=INK2)
    ax[0].set_xticks(range(len(order)), order, rotation=45, ha="right")
    ax[0].set_ylim(0, 1)
    ax[0].set_ylabel("rate over all blocks\n(abstention = no call)")
    ax[0].legend(frameon=False, loc="center left")
    ax[0].set_title("a  SYNTHETIC frozen scorecard", loc="left", fontsize=8.5, color=INK)
    dr = r[r.kind == "drought"]
    bins = np.linspace(0, 3, 25)
    ax[1].hist(dr.A_G.dropna().clip(upper=3), bins=bins, color=C1, alpha=0.85, label="NDVI")
    ax[1].hist(dr.A_M.dropna().clip(upper=3), bins=bins, color=C3, alpha=0.7, label="NDMI")
    ax[1].axvline(2.5, color=INK, lw=1, ls="--")
    ax[1].text(2.45, ax[1].get_ylim()[1] * 0.9, "simulator\namplitude", ha="right", fontsize=7, color=INK)
    ax[1].axvline(0.75, color=INK2, lw=0.8, ls=":")
    ax[1].set_xlabel("fitted block-mean deficit A (z), real drought windows")
    ax[1].set_ylabel("block-windows")
    ax[1].legend(frameon=False, fontsize=7, loc="center right")
    ax[1].set_title("b  real development data", loc="left", fontsize=8.5, color=INK)
    save_fig(fig, "fig4_trajectory_scorecard", [s1, s2])


def fig5_hindcast():
    src = R2 / "hindcast_event_scores_tall_tree.csv"
    d = pd.read_csv(src)
    pv = d.pivot_table(index=["fold", "region", "episode_id"], columns="model", values="ae_mid").dropna().reset_index()
    pv["H1_minus_H0"] = pv.H1 - pv.H0
    save_table(pv, "table8_pilot_hindcast_events", [src])
    fig, ax = plt.subplots(figsize=(4.6, 2.4))
    lab = [f"{r.region.replace('dev_', '').replace('_dry', '')} {r.episode_id} ({r.fold})" for r in pv.itertuples()]
    ax.barh(range(len(pv)), pv.H1_minus_H0, color=[C1 if v < 0 else C2 for v in pv.H1_minus_H0], height=0.6)
    ax.axvline(0, color=INK2, lw=0.8)
    ax.set_yticks(range(len(pv)), lab, fontsize=7)
    ax.invert_yaxis()
    ax.set_xlabel("H1 minus H0 absolute error (midpoint label)\n< 0: ridge model better than training rate")
    save_fig(fig, "fig5_pilot_hindcast_events", [src])


def tables_counts():
    src = R2 / "denominators_reconciled.csv"
    save_table(pd.read_csv(src), "table2_denominators", [src])
    src = R2 / "methods_on_common_sample.csv"
    save_table(pd.read_csv(src), "table3_methods_common_sample", [src])
    src = R2 / "cluster_reconciliation.csv"
    save_table(pd.read_csv(src), "table1b_clusters", [src])
    src = R2 / "hindcast_summary.json"
    h = json.loads(src.read_text())
    save_table(pd.json_normalize(h, sep=".").T.reset_index().rename(columns={"index": "key", 0: "value"}), "table8b_pilot_hindcast_summary", [src])


def main() -> int:
    fig1_synthetic()
    fig2_matched()
    fig3_impact()
    fig4_trajectory()
    fig5_hindcast()
    tables_counts()
    pd.DataFrame(PROV).drop_duplicates().to_csv(TAB / "provenance.csv", index=False)
    print(pd.DataFrame(PROV).drop_duplicates().to_string())
    return 0


if __name__ == "__main__":
    sys.exit(main())
