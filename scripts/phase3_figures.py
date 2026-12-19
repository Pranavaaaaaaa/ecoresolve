"""Figures for the Phase-3 international development hindcast (reports/phase3_hindcast_results.md), from saved outputs only.
Usage: python scripts/phase3_figures.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
REP = ROOT / "reports" / "phase3"
P3 = ROOT / "data" / "processed" / "phase3"
FIG = REP / "figures"
C = {"M0_intercept": "#666666", "M1_climatology": "#f2a600", "M2a_persistence": "#ee7fac", "M2b_observation": "#f47230",
     "M3_rain": "#00b894", "M4_full": "#257de0"}
INK, INK2, GRID = "#191919", "#666666", "#d9d9d9"
plt.rcParams.update({"font.size": 8.5, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
                     "grid.color": GRID, "grid.linewidth": 0.5, "axes.axisbelow": True, "savefig.dpi": 300,
                     "axes.edgecolor": INK2, "xtick.color": INK2, "ytick.color": INK2})


def main() -> int:
    FIG.mkdir(parents=True, exist_ok=True)
    s = json.loads((REP / "hindcast_summary.json").read_text())
    ps = pd.read_csv(REP / "period_scores_primary.csv", index_col=0)
    best = s["strongest_baseline"]
    # 1. per-period MAE, M4 vs strongest baseline vs intercept
    fig, ax = plt.subplots(figsize=(6.4, 2.6))
    for m in ("M0_intercept", best, "M4_full"):
        ax.plot(range(len(ps)), ps[m], "-o", ms=4, lw=2, color=C[m], label=m.replace("_", " "))
    ax.set_xticks(range(len(ps)), ps.index, rotation=60, ha="right", fontsize=7)
    ax.set_ylabel("block-fraction MAE (midpoint)\ncells equally weighted")
    ax.legend(frameon=False, fontsize=7, ncol=3)
    fig.savefig(FIG / "p3_period_mae.png", bbox_inches="tight")
    plt.close(fig)
    # 2. per-biome MAE by model
    bm = pd.DataFrame({k: {m: v[m] for m in C} for k, v in s["biome"].items()}).T
    fig, ax = plt.subplots(figsize=(6.4, 2.6))
    w = 0.13
    for i, m in enumerate(C):
        ax.bar(np.arange(len(bm)) + (i - 2.5) * w, bm[m], width=w, color=C[m], label=m.replace("_", " "))
    ax.set_xticks(range(len(bm)), [b.replace("_", "\n", 1).replace("_", " ") for b in bm.index], fontsize=7)
    ax.set_ylabel("MAE (midpoint)")
    ax.legend(frameon=False, fontsize=6.5, ncol=6, loc="lower center", bbox_to_anchor=(0.5, 1.0))
    fig.savefig(FIG / "p3_biome_mae.png", bbox_inches="tight")
    plt.close(fig)
    # 3. cluster and cell deletion
    cd = pd.read_csv(REP / "cluster_deletion.csv")
    ce = pd.read_csv(REP / "cell_deletion.csv")
    fig, ax = plt.subplots(1, 2, figsize=(7.0, 3.0), gridspec_kw={"wspace": 0.55})
    for a, d, lab in ((ax[0], cd, "cluster"), (ax[1], ce, "cell_id")):
        y = np.arange(len(d))
        a.plot(d.delete_scored_diff, y, "o", color=C["M4_full"], ms=4, label="scored records deleted")
        a.plot(d.retrain_diff, y, "s", color=C["M3_rain"], ms=4, mfc="none", label="retrained without")
        a.axvline(0, color=INK2, lw=0.8)
        a.axvline(s["paired_diff_M4_minus_best"]["lab_mid"], color=INK, lw=0.8, ls="--")
        ab = {"boreal": "BOR", "mediterranean": "MED", "savanna": "SAV", "temperate_forest": "TEMP", "tropical_dry_forest": "TDRY",
              "tropical_rainforest": "TRF"}
        names = [str(v) if lab == "cluster" else "{} {} {},{}".format(ab[v.split("|")[0]], v.split("|")[1][:4], *v.split("|")[2:])
                 for v in d[lab]]
        a.set_yticks(y, names, fontsize=5.5)
        a.set_xlabel(f"M4 minus {best} MAE")
    ax[0].legend(frameon=False, fontsize=6.5, loc="upper center", bbox_to_anchor=(1.1, -0.18), ncol=2)
    ax[0].set_title("leave one synchronized cluster out", loc="left", fontsize=8)
    ax[1].set_title("leave one cell out", loc="left", fontsize=8)
    fig.savefig(FIG / "p3_influence.png", bbox_inches="tight")
    plt.close(fig)
    # 4. calibration (only if supported)
    if (REP / "calibration_M4.csv").exists():
        cal = pd.read_csv(REP / "calibration_M4.csv")
        fig, ax = plt.subplots(figsize=(3.2, 3.0))
        ax.fill_between(cal.pred, cal.obs_lower, cal.obs_upper, color=C["M4_full"], alpha=0.2, lw=0, label="lower-upper")
        ax.plot(cal.pred, cal.obs_mid, "o-", color=C["M4_full"], ms=4, label="midpoint")
        lim = [0, max(cal.pred.max(), cal.obs_upper.max()) * 1.05]
        ax.plot(lim, lim, color=INK2, lw=0.8, ls=":")
        ax.set_xlabel("M4 predicted fraction (decile mean)")
        ax.set_ylabel("observed block fraction")
        ax.legend(frameon=False, fontsize=7)
        fig.savefig(FIG / "p3_calibration_M4.png", bbox_inches="tight")
        plt.close(fig)
    print("figures written to", FIG)
    return 0


if __name__ == "__main__":
    sys.exit(main())
