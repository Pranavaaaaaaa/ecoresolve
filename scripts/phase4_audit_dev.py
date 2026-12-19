"""Phase-4 section 1 audit of the Phase-3 development run, from saved row-level files only (no held-out data).

Reproduces the original scores at full precision, checks integrity (label counts, weights, unique keys, period
membership, deletion checks, train/feature cutoffs), builds aligned coverage tables for all scored records vs test
records, and computes two descriptive diagnostics (observation-model share; completeness decomposition).
Outputs: reports/phase4/dev_audit.json and reports/phase4/dev_audit_*.csv
Usage: python scripts/phase4_audit_dev.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from ecoresolve.evaluation.hierarchical import hier_mae, hier_weights, paired_label_bounds, weighted_decomposition  # noqa: E402
from ecoresolve.recovery.stress import period_of  # noqa: E402

P3 = ROOT / "data" / "processed" / "phase3"
CACHE = ROOT / "data" / "intermediate" / "phase3"
REP3 = ROOT / "reports" / "phase3"
OUT = ROOT / "reports" / "phase4"
MODELS = ["M0_intercept", "M1_climatology", "M2a_persistence", "M2b_observation", "M3_rain", "M4_full"]
EXPECT = {"records": 1304, "cells": 22, "blocks": 88, "periods": 18, "M3_mid": 0.150855, "M4_mid": 0.145698,
          "diff_mid": -0.005157, "wc_min": -0.015649, "wc_max": 0.005525}


def month_end(ym: str) -> pd.Timestamp:
    return pd.Timestamp(ym + "-01") + pd.offsets.MonthEnd(0)


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    pr = pd.read_csv(REP3 / "predictions_primary.csv", keep_default_na=False, na_values=[""])
    pr["clusters"] = pr["clusters"].fillna("").astype(str)
    rec = pd.read_parquet(CACHE / "records.parquet")
    res: dict = {"inputs": {"predictions": "reports/phase3/predictions_primary.csv", "records": "data/intermediate/phase3/records.parquet"}}
    chk: dict = {}
    # ---------------------------------------------------------------- counts
    c = {"records": len(pr), "cells": pr.cell_id.nunique(), "blocks": pr.block_id.nunique(), "periods": pr.period.nunique()}
    res["counts"] = c
    chk["counts_match"] = all(c[k] == EXPECT[k] for k in c)
    # ---------------------------------------------------------------- scores, full precision
    labs = ("lab_lower", "lab_mid", "lab_upper")
    sc = {m: {lab: hier_mae(pr, "p_" + m, lab) for lab in labs} for m in MODELS}
    res["scores_full_precision"] = sc
    d = {lab: sc["M4_full"][lab] - sc["M3_rain"][lab] for lab in labs}
    wc = paired_label_bounds(pr, "p_M4_full", "p_M3_rain")
    res["M4_minus_M3"] = d
    res["worst_case_M4_minus_M3"] = {"min": wc[0], "max": wc[1]}
    chk["scores_match_expected_6dp"] = (round(sc["M3_rain"]["lab_mid"], 6) == EXPECT["M3_mid"] and round(sc["M4_full"]["lab_mid"], 6) == EXPECT["M4_mid"]
                                       and round(d["lab_mid"], 6) == EXPECT["diff_mid"] and round(wc[0], 6) == EXPECT["wc_min"]
                                       and round(wc[1], 6) == EXPECT["wc_max"])
    s3 = json.loads((REP3 / "hindcast_summary.json").read_text())
    chk["scores_match_phase3_summary"] = all(abs(s3["scores"][lab][m] - round(sc[m][lab], 5)) < 1e-9 for m in MODELS for lab in labs)
    # ---------------------------------------------------------------- integrity
    chk["label_counts_sum_to_N"] = bool(((pr.lab_positive + pr.lab_negative + pr.lab_unresolved) == pr.lab_n).all())
    chk["lab_n_equals_risk_set"] = bool((pr.lab_n == pr.n_risk).all())
    chk["lower_upper_mid_consistent"] = bool(np.allclose(pr.lab_lower, pr.lab_positive / pr.lab_n)
                                             and np.allclose(pr.lab_upper, (pr.lab_positive + pr.lab_unresolved) / pr.lab_n)
                                             and np.allclose(pr.lab_mid, (pr.lab_lower + pr.lab_upper) / 2))
    w = hier_weights(pr)
    chk["weights_sum_to_one"] = bool(np.isclose(w.sum(), 1.0))
    chk["weighted_sum_equals_nested_mean"] = bool(np.isclose((w * (pr.p_M4_full - pr.lab_mid).abs()).sum(), sc["M4_full"]["lab_mid"]))
    chk["unique_block_issue_keys"] = bool(not pr.duplicated(["block_id", "issue"]).any())
    pm = pr.apply(lambda r: period_of(int(r.year), int(r.month)), axis=1)
    chk["period_assigned_by_fourth_target_month"] = bool((pm == pr.period).all())
    co = pd.to_datetime(pr.issue) - pd.DateOffset(months=2)
    chk["feature_cutoff_is_issue_minus_2"] = bool((co.dt.strftime("%Y-%m") == pr.cutoff).all())
    tmin = pr.groupby("period").cutoff.transform("min").map(month_end)
    chk["training_labels_end_by_earliest_period_cutoff"] = bool((pd.to_datetime(pr.train_end_max) + pd.offsets.MonthEnd(0) <= tmin).all())
    chk["no_target_beyond_2022_12"] = bool((pd.to_datetime(pr.target_end) <= "2022-12-31").all())
    # deletion checks reproduced from rows (scored-record deletion)
    cd = pd.read_csv(REP3 / "cluster_deletion.csv")
    best = s3["strongest_baseline"]
    ok = []
    for r in cd.itertuples():
        m = ~pr.clusters.apply(lambda s, k=r.cluster: k in s.split(";"))
        q = pr[m]
        ok.append(abs((hier_mae(q, "p_M4_full", "lab_mid") - hier_mae(q, "p_" + best, "lab_mid")) - r.delete_scored_diff) < 1e-12)
    chk["cluster_deletion_scored_reproduced"] = bool(all(ok))
    ce = pd.read_csv(REP3 / "cell_deletion.csv")
    ok = []
    for r in ce.itertuples():
        q = pr[pr.cell_id != r.cell_id]
        ok.append(abs((hier_mae(q, "p_M4_full", "lab_mid") - hier_mae(q, "p_" + best, "lab_mid")) - r.delete_scored_diff) < 1e-12)
    chk["cell_deletion_scored_reproduced"] = bool(all(ok))
    res["checks"] = chk
    # ---------------------------------------------------------------- coverage: all scored vs test
    tall = rec[(rec.design_stratum == "tall_tree")]
    scored = tall[tall.scored].copy()

    def cov(df, name):
        df = df.assign(unres_frac=df.lab_unresolved / df.lab_n)
        g = df.groupby("biome").agg(records=("block_id", "size"), cells=("cell_id", "nunique"), blocks=("block_id", "nunique"),
                                    mean_unresolved_row=("unres_frac", "mean"), unres_px=("lab_unresolved", "sum"), n_px=("lab_n", "sum"))
        g["pooled_unresolved"] = g.unres_px / g.n_px
        tot = pd.DataFrame([{"records": len(df), "cells": df.cell_id.nunique(), "blocks": df.block_id.nunique(),
                             "mean_unresolved_row": df.unres_frac.mean(), "unres_px": df.lab_unresolved.sum(), "n_px": df.lab_n.sum(),
                             "pooled_unresolved": df.lab_unresolved.sum() / df.lab_n.sum()}], index=["TOTAL"])
        out = pd.concat([g, tot])
        out.columns = [f"{name}_{c}" for c in out.columns]
        return out

    cv = cov(scored, "scored").join(cov(pr, "test"))
    cv.to_csv(OUT / "dev_audit_coverage_scored_vs_test.csv")
    res["coverage_totals"] = {k: (float(v) if isinstance(v, (float, np.floating)) else int(v)) for k, v in cv.loc["TOTAL"].items()}
    # calendars: 24 assignments vs 22 scored cells
    cal = pd.read_csv(P3 / "cell_calendar.csv")
    test_cal = pr.drop_duplicates("cell_id").calendar.value_counts().to_dict()
    res["calendars"] = {"assignments_all_dev_cells": cal.kind.value_counts().to_dict(), "test_cells_by_calendar": test_cal,
                        "cells_with_calendar_but_no_tall_tree_test_rows": sorted(set(cal.cell_id) - set(pr.cell_id))}
    # period labels vs actual issues
    pi = pr.groupby(["period", "calendar"]).issue.agg(lambda s: ";".join(sorted(set(s)))).unstack()
    pi.to_csv(OUT / "dev_audit_period_issue_map.csv")
    # era grouping as coded in phase3_hindcast.stage_evaluate
    era = np.where(pr.period < "2017", "2014-2016", np.where(pr.period < "2022", "2017-2021", "2022"))
    res["era_periods_as_coded"] = pr.assign(era=era).groupby("era").period.agg(lambda s: sorted(set(s))).to_dict()
    # rainfall counts by stratum
    blocks = pd.read_csv(P3 / "blocks_phase3.csv")
    src = {b: pd.read_csv(CACHE / f"rain_{b}.csv", nrows=1).source.iloc[0] for b in blocks.block_id}
    blocks["rain_source"] = blocks.block_id.map(src)
    res["rainfall_sources_by_stratum"] = blocks.groupby(["design_stratum", "rain_source"]).size().unstack(fill_value=0).to_dict(orient="index")
    # ---------------------------------------------------------------- observation-model share
    num = sc["M0_intercept"]["lab_mid"] - sc["M2b_observation"]["lab_mid"]
    den = sc["M0_intercept"]["lab_mid"] - sc["M4_full"]["lab_mid"]
    res["observation_model_share"] = {"numerator_M0_minus_M2b": num, "denominator_M0_minus_M4": den, "share": num / den,
                                      "note": "descriptive share of the intercept-to-M4 improvement reached by M2b; not a causal attribution"}
    # ---------------------------------------------------------------- completeness decomposition (retrospective)
    frac = pr.lab_unresolved / pr.lab_n
    dec = weighted_decomposition(pr, "p_M4_full", "p_M3_rain", frac <= 0.05)
    res["completeness_decomposition_unres_le_5pct"] = dec | {
        "note": "RETROSPECTIVE diagnostic: follow-up completeness is unknown at issue; not for eligibility, fitting, subgroup claims or decisions"}
    (OUT / "dev_audit.json").write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps({k: res[k] for k in ("counts", "checks", "M4_minus_M3", "worst_case_M4_minus_M3", "observation_model_share",
                                         "completeness_decomposition_unres_le_5pct", "calendars", "era_periods_as_coded",
                                         "rainfall_sources_by_stratum")}, indent=1, default=str))
    print(cv.round(4).to_string())
    return 0 if all(chk.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
