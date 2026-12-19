"""Render reports/phase4_rain_sensitivity.md from reports/phase4/rain_sensitivity_summary.json (no hand-typed numbers)."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
S = json.loads((ROOT / "reports" / "phase4" / "rain_sensitivity_summary.json").read_text())
LABS = ("lab_lower", "lab_mid", "lab_upper")
MODELS = ["M0_intercept", "M1_climatology", "M2a_persistence", "M2b_observation", "M3_rain", "M4_full"]


def f(x, d=6):
    return f"{x:+.{d}f}" if x is not None else "n/a"


def block(name, s):
    out = [f"**{name}**: {s['records']} records, {s['cells']} cells, {s['periods']} periods. Strongest baseline (midpoint): "
           f"`{s['strongest_baseline']}`.", "",
           "| model | MAE lower | MAE mid | MAE upper |", "|---|---|---|---|"]
    for m in MODELS:
        out.append(f"| {m} | {s['scores']['lab_lower'][m]:.6f} | {s['scores']['lab_mid'][m]:.6f} | {s['scores']['lab_upper'][m]:.6f} |")
    out.append("")
    for k, v in s.items():
        if not k.startswith("M4_minus_"):
            continue
        bs = v["bootstrap95"]
        bs_txt = ", ".join(f"{kk} {vv:+.4f}" if isinstance(vv, float) else f"{kk} {vv}" for kk, vv in bs.items()) \
            if isinstance(bs, dict) else f"[{bs[0]:+.4f}, {bs[1]:+.4f}]"
        out += [f"*{k.replace('_', ' ')}*:",
                f"- difference lower / mid / upper: {f(v['diff']['lab_lower'])} / {f(v['diff']['lab_mid'])} / {f(v['diff']['lab_upper'])}",
                f"- worst-case paired label range: [{f(v['worst_case'][0])}, {f(v['worst_case'][1])}]",
                "- eras (mid): " + "; ".join(f"{e} {f(x['diff_mid'])} ({x['periods']} periods)" for e, x in v["eras"].items()),
                f"- period block bootstrap: {bs_txt}", ""]
    return out


def main():
    o, r = S["original"], S["chirps_for_fallback_cells"]
    cd = S["cluster_deletion_rainsens"]
    lines = [
        "# Phase 4 development rainfall sensitivity: CHIRPS for the 7 ERA5-fallback cells (2026-12-19)", "",
        "**What this is.** It is a development-only sensitivity analysis. It is not a confirmation, and it leaves the frozen",
        "Phase-3 result and decision unchanged.",
        "- **Trigger.** In Phase 3, seven international development cells used the pre-declared ERA5 fallback because the",
        "  CHIRPS server was down.",
        "- **Availability check.** Phase 4 allowed one bounded CHIRPS check (`reports/phase4/chirps_availability_check.json`).",
        "  It succeeded at the first attempt.",
        "- **Download.** Native CHIRPS v3 (0.05°, 1981–2022) was downloaded for those cells into a separate cache.",
        "- **What changed.** CHIRPS replaced ERA5 in two places only: the block SPI-3/SPI-6 features and the cells' SPI-6",
        "  episodes, which define the clusters.",
        "- **What did not change.** Everything else is unchanged and asserted: labels, risk sets, observation and spectral",
        "  features, models and weights. No held-out cell was read.", "",
        f"**Fallback cells:** {', '.join(S['fallback_cells'])}.", "",
        f"**Reproduction.** The original Phase-3 primary predictions were reproduced from code before the swap:",
        f"{S['original_reproduced_from_code']}.", "",
        "**Episodes and clusters.**",
        f"- Episodes in the 7 cells: ERA5 {S['episodes_fallback_cells']['phase3_era5']} → CHIRPS",
        f"  {S['episodes_fallback_cells']['chirps']}.",
        f"- Within-realm clusters: {S['clusters_within_realm']['phase3']} → {S['clusters_within_realm']['rainsens']}.",
        f"- Global-merge clusters: {S['clusters_global_merge']['phase3']} → {S['clusters_global_merge']['rainsens']}.", "",
        "## Scores (hierarchical MAE: blocks → cells → periods)", ""]
    lines += block("Original (Phase-3 frozen inputs)", o)
    lines += block("CHIRPS for the fallback cells", r)
    lines += [
        "## Cluster deletion under the CHIRPS clusters (M4 − strongest baseline, midpoint)",
        f"- **Clusters:** {cd['clusters']}.",
        f"- **Scored-record deletion:** all negative {cd['all_delete_negative']} (max {f(cd['max_delete'])}).",
        f"- **Refit with the cluster excluded:** all negative {cd['all_retrain_negative']} (max {f(cd['max_retrain'])}).",
        "- **Table:** `reports/phase4/rain_sensitivity_cluster_deletion.csv`.", "",
        "## Reading",
        "- **Purpose.** This checks whether the Phase-3 development ordering depends on the rainfall source in the 7",
        "  fallback cells.",
        "- **Not a rescue or a replacement.** It does not change the Phase-3 decision. It does not replace the frozen run, and",
        "  it does not change the Phase-4 verdict (INCONCLUSIVE, coverage failure).",
        "- **Not a geographic test.** All cells are development cells, already used to design and judge the model.",
        "- **Files.** Row-level predictions are in `reports/phase4/rain_sensitivity_predictions.csv`; the full summary is",
        "  `reports/phase4/rain_sensitivity_summary.json`.",
        "- **Command.** `python scripts/phase4_rain_sensitivity.py --stage all`.", ""]
    (ROOT / "reports" / "phase4_rain_sensitivity.md").write_text("\n".join(lines), encoding="utf-8")
    print("written")


if __name__ == "__main__":
    main()
