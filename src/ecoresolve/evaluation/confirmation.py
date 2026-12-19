"""Phase-4 frozen decision rule for the single geographic confirmation (configs/phase4_manifest.json decision_rule_phase4).

Inputs are scored prediction tables with columns block_id, cell_id, period, biome, clusters (';'-joined), lab_lower,
lab_mid, lab_upper and p_<model> for every model in MODELS. All aggregates use the frozen hierarchy (blocks within cell,
cells within period, periods equally) at full precision.
"""
from __future__ import annotations

import math

import numpy as np
import pandas as pd

from .hierarchical import hier_mae, paired_label_bounds

MODELS = ["M0_intercept", "M1_climatology", "M2a_persistence", "M2b_observation", "M3_rain", "M4_full"]
BASELINES = MODELS[:-1]
TARGET = "M4_full"
SCIENTIFIC_COMPARATOR = "M3_rain"
LABELS = ("lab_lower", "lab_mid", "lab_upper")
BIOMES = ("boreal", "mediterranean", "savanna", "temperate_forest", "tropical_dry_forest", "tropical_rainforest")
PERIODS = tuple(f"{y}-H{h}" for y in range(2014, 2023) for h in (1, 2))


def era_of(period: str) -> str:
    """Era grouping exactly as coded in Phase 3 (by period label)."""
    return "2014-2016" if period < "2017" else ("2017-2021" if period < "2022" else "2022")


def strongest_baseline(mid_scores: dict) -> str:
    """Lowest midpoint MAE among the baselines; ties resolved by model order (first wins)."""
    best = BASELINES[0]
    for m in BASELINES[1:]:
        if mid_scores[m] < mid_scores[best]:
            best = m
    return best


def _in_cluster(clusters: pd.Series, k: str) -> pd.Series:
    return clusters.fillna("").astype(str).apply(lambda s: k in s.split(";") if s else False)


def scored_clusters(pr: pd.DataFrame) -> list[str]:
    return sorted(set(";".join(pr.clusters.fillna("").astype(str)).split(";")) - {""})


def _diff(pr, comp, lab="lab_mid") -> float:
    if len(pr) == 0:
        return float("nan")
    return hier_mae(pr, "p_" + TARGET, lab) - hier_mae(pr, "p_" + comp, lab)


def _finite_neg(v) -> bool:
    return v is not None and math.isfinite(v) and v < 0


def comparator_checks(pr: pd.DataFrame, comp: str, cluster_refits: dict[str, pd.DataFrame]) -> dict:
    """Checks 2-4 for one comparator. cluster_refits[k]: predictions refitted without cluster k in development training,
    for the held-out records not in k (labels joined)."""
    out: dict = {"comparator": comp}
    d = {lab: _diff(pr, comp, lab) for lab in LABELS}
    out["diff"] = d
    out["check2_labels"] = all(_finite_neg(v) for v in d.values())
    eras = {}
    for e in ("2014-2016", "2017-2021", "2022"):
        q = pr[pr.period.map(era_of) == e]
        eras[e] = {"periods": int(q.period.nunique()), "diff_mid": _diff(q, comp)}
    elig = {e: v for e, v in eras.items() if v["periods"] >= 3}
    out["eras"] = eras
    out["check2_eras_evaluable"] = len(elig) > 0
    out["check2_eras"] = bool(elig) and all(_finite_neg(v["diff_mid"]) for v in elig.values())
    rows = []
    for k in scored_clusters(pr):
        ink = _in_cluster(pr.clusters, k)
        rf = cluster_refits.get(k)
        rd = _diff(rf, comp) if rf is not None else float("nan")
        rows.append({"cluster": k, "scored_records_in_cluster": int(ink.sum()), "delete_scored_diff": _diff(pr[~ink], comp),
                     "refit_diff": rd})
    cd = pd.DataFrame(rows, columns=["cluster", "scored_records_in_cluster", "delete_scored_diff", "refit_diff"])
    out["cluster_table"] = cd
    out["check3_evaluable"] = len(cd) > 0 and bool(np.isfinite(cd[["delete_scored_diff", "refit_diff"]].to_numpy(float)).all())
    out["check3"] = out["check3_evaluable"] and bool((cd.delete_scored_diff < 0).all() and (cd.refit_diff < 0).all())
    lo, hi = paired_label_bounds(pr, "p_" + TARGET, "p_" + comp)
    out["worst_case"] = {"min": lo, "max": hi}
    out["check4"] = _finite_neg(hi)
    return out


def decide(pr: pd.DataFrame, cluster_refits: dict[str, pd.DataFrame], integrity: dict[str, bool],
           biomes=BIOMES, periods=PERIODS) -> dict:
    scores = {lab: {m: hier_mae(pr, "p_" + m, lab) for m in MODELS} for lab in LABELS} if len(pr) else {}
    res: dict = {"scores": scores, "integrity": dict(integrity), "integrity_ok": bool(integrity) and all(integrity.values())}
    cov = {"biomes_scored": sorted(set(pr.biome)) if len(pr) else [], "periods_scored": sorted(set(pr.period)) if len(pr) else []}
    cov["all_biomes"] = set(biomes) <= set(cov["biomes_scored"])
    cov["all_periods"] = set(periods) <= set(cov["periods_scored"])
    res["coverage"] = cov
    if not len(pr):
        res.update({"strongest_baseline": None, "check1": False, "comparators": {}, "evaluable": False, "coverage_ok": False})
        res["verdict"] = "INVALID (integrity failure)" if not res["integrity_ok"] else "INCONCLUSIVE (coverage failure)"
        return res
    mid = scores["lab_mid"]
    best = strongest_baseline(mid)
    res["strongest_baseline"] = best
    res["check1"] = all(math.isfinite(mid[m]) and mid[TARGET] < mid[m] for m in BASELINES)
    comps = [SCIENTIFIC_COMPARATOR] + ([best] if best != SCIENTIFIC_COMPARATOR else [])
    res["comparators"] = {c: comparator_checks(pr, c, cluster_refits) for c in comps}
    evaluable = all(math.isfinite(v) for v in mid.values()) and all(
        c["check2_eras_evaluable"] and c["check3_evaluable"] and all(math.isfinite(x) for x in c["diff"].values())
        and math.isfinite(c["worst_case"]["max"]) for c in res["comparators"].values())
    res["evaluable"] = bool(evaluable)
    res["coverage_ok"] = bool(cov["all_biomes"] and cov["all_periods"] and evaluable)
    passes = res["check1"] and all(c["check2_labels"] and c["check2_eras"] and c["check3"] and c["check4"]
                                   for c in res["comparators"].values())
    if not res["integrity_ok"]:
        v = "INVALID (integrity failure)"
    elif not res["coverage_ok"]:
        v = "INCONCLUSIVE (coverage failure)"
    elif not (mid[TARGET] < mid[best]):
        v = "NEGATIVE"
    elif passes:
        v = "POSITIVE (limited geographic support)"
    else:
        v = "INCONCLUSIVE"
    res["verdict"] = v
    return res
