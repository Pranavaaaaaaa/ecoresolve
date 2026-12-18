"""Figure for reports/synthetic_recovery_validation.md (SYNTHETIC data only).

Panels: (a) per-pixel false-positive moisture-lag>=2 calls at nominal lag 0 by scenario;
(b) population prevalence of realised moisture lag >= 2 vs nominal lag (base): truth, M0 Manski bounds,
M3 posterior-mean prevalence; (c) asymmetry A_2 estimated (M3) vs true across all scenarios x lags.
Usage: python scripts/plot_synthetic_validation.py
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
m = pd.read_csv(ROOT / "reports/synthetic/synthetic_metrics_by_scenario_lag.csv")
BLUE, ORANGE, AQUA, VIOLET, INK, MUTED, GRID = "#257de0", "#f47230", "#00b894", "#6a4ce2", "#1f2328", "#6e7781", "#e6e8eb"
plt.rcParams.update({"font.size": 9, "axes.edgecolor": MUTED, "axes.labelcolor": INK, "xtick.color": MUTED,
                     "ytick.color": MUTED, "axes.spines.top": False, "axes.spines.right": False})
fig, ax = plt.subplots(1, 3, figsize=(15, 4.8), gridspec_kw={"width_ratios": [1.3, 1, 1]})

z = m[m.lag_nominal == 0].pivot_table(index="scenario", columns="method", values="FP_Mlag>=2").sort_values("M0")
y = range(len(z))
a = ax[0]
a.barh([i + 0.2 for i in y], z["M0"], height=0.36, color=BLUE, label="M0 threshold")
a.barh([i - 0.2 for i in y], z["M3"], height=0.36, color=ORANGE, label="M3 bivariate state-space")
a.set_yticks(list(y), z.index)
a.set_xlabel("share of truly non-lagged pixels called 'moisture lag >= 2'")
a.set_title("(a) per-pixel false-positive calls, nominal lag 0", loc="left", color=INK)
a.legend(frameon=False, loc="lower right")
a.grid(axis="x", color=GRID)

b = m[m.scenario == "base"]
a = ax[1]
t = b[b.method == "M3"].sort_values("lag_nominal")
m0 = b[b.method == "M0"].sort_values("lag_nominal")
a.fill_between(m0.lag_nominal, m0["est_prev_Mlag>=2_lo"], m0["est_prev_Mlag>=2_hi"], color=BLUE, alpha=0.25, lw=0,
               label="M0 identification bounds")
a.plot(t.lag_nominal, t["true_prev_Mlag>=2"], color=INK, lw=2, marker="o", ms=8, label="truth (realised)")
a.plot(t.lag_nominal, t["est_prev_Mlag>=2_lo"], color=ORANGE, lw=2, marker="s", ms=8, label="M3 posterior mean")
a.set_xlabel("nominal moisture lag (months; negative = greenness later)")
a.set_ylabel("prevalence of moisture lag >= 2 months")
a.set_title("(b) population prevalence, base scenario", loc="left", color=INK)
a.legend(frameon=False, loc="upper left")
a.grid(color=GRID)

a = ax[2]
m["A_true"] = m["true_prev_Mlag>=2"] - m["true_prev_Glag>=2"]
m["A_est"] = m["est_prev_Mlag>=2_lo"] - m["est_prev_Glag>=2_lo"]
REAL = "realistic_phi0.35_procrho0.9"
s = m[m.method == "M3"]
bias = s.scenario.str.startswith("ndmi_sensor_bias")
real = s.scenario == REAL
oth = ~bias & ~real
a.plot([-0.5, 0.6], [-0.5, 0.6], color=MUTED, lw=1, ls="--")
a.scatter(s.A_true[oth], s.A_est[oth], s=36, color=ORANGE, edgecolor="white", lw=1.5, label="M3, 11 scenarios (truth phi 0.7)")
a.scatter(s.A_true[bias], s.A_est[bias], s=48, color=AQUA, marker="D", edgecolor="white", lw=1.5,
          label="M3, uncorrected NDMI sensor bias (-0.4 z)")
a.scatter(s.A_true[real], s.A_est[real], s=60, color=VIOLET, marker="s", edgecolor="white", lw=1.5,
          label="M3, realistic (phi 0.35, process rho 0.9)")
r2 = m[(m.method == "M2") & (m.scenario == REAL)]
a.scatter(r2.A_true, r2.A_est, s=60, color=BLUE, marker="^", edgecolor="white", lw=1.5, label="M2, realistic")
a.set_xlabel("true asymmetry A2 = P(D >= 2) - P(D <= -2)")
a.set_ylabel("estimated asymmetry (posterior mean)")
a.set_title("(c) asymmetry A2: estimate vs truth", loc="left", color=INK)
a.legend(frameon=False, loc="upper left", fontsize=8)
a.grid(color=GRID)
fig.suptitle("SYNTHETIC validation: simulated trajectories on real Kolar/Chikkaballapura observation masks", color=INK, x=0.01,
             ha="left")
fig.tight_layout()
fig.savefig(ROOT / "figures/synthetic_recovery_validation.png", dpi=150)
print("ok")
