"""Phase 6 Part A: independent verification and correction of the Phase-5 regret interpretation.

No re-extraction, no refreeze: reads hash-verified Phase-5 tables only. Exact rational arithmetic.
Outputs (data/processed/phase6/):
  partA_enumeration.json          independent C(27,5) enumeration (+ k=3, k=8; taluk universe)
  partA_interval_regret.csv       universes x rules x k x radius: all-low / all-high SCENARIOS and exact box extremes
  partA_crosscheck_audit.csv      comparison with the strategist audit CSV (cross-check only, after computation)
  partA_dominance.csv             pairwise rule comparisons under a shared completion
  partA_topk_identification.csv   is the 2021 top-k identified (k = 5, 8; both radii; both universes)?
  partA_random_sets_wc2021.json   random-set regret summaries recomputed as box extremes (+ the published scenario values)
  partA_lineage.csv               per block x WorldCover version: the successful STAC item; GLCLUC source
  planning_record_v2.json         corrected lineage record (v1 preserved)
  partA_summary.json
"""
from __future__ import annotations

import hashlib
import itertools
import json
import zipfile
from fractions import Fraction
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
from ecoresolve.planning import regret_bounds as RB  # noqa: E402
from ecoresolve.provenance import write_manifest  # noqa: E402

P5 = ROOT / "data/processed/phase5"
OUT = ROOT / "data/processed/phase6"
SCEN = ["glcluc_60m", "glcluc_120m", "wc2020_60m", "wc2020_120m"]
RULES = ["minimax", "glcluc_only_60m", "wc2020_only_60m", "mean_normalised"]
RULE_AUDIT = {"minimax": "minimax", "glcluc_only_60m": "glcluc_only", "wc2020_only_60m": "wc2020_only",
              "mean_normalised": "mean_normalised"}


def pct(x):
    return None if x is None else round(float(x) * 100, 4)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    fz = json.loads((P5 / "frozen_shortlists.json").read_text())
    h = hashlib.sha256(json.dumps(fz, sort_keys=True, separators=(",", ":"), default=str).encode()).hexdigest()
    assert h == "86ad8e90e8a8a36be3e5de3ef8cfce86d4d275a2d6e378a436c5666d5c139fee"
    d = pd.read_csv(P5 / "per_block_design.csv").set_index("block_id")
    st = pd.read_csv(P5 / "per_block_stress_wc2021.csv").set_index("block_id")
    summary = {"frozen_sha256_verified": True}

    # ---- ZIP integrity
    with zipfile.ZipFile(ROOT / "reports/phase5/phase5_diagnostics.zip") as z:
        man = json.loads(z.read("MANIFEST.json"))
        names = set(z.namelist())
        ok = 0
        for r in man["files"]:
            arc = r["group"] + "/" + Path(r["path"]).name
            ok += hashlib.sha256(z.read(arc)).hexdigest() == r["sha256"]
        summary["zip"] = {"entries_in_manifest": len(man["files"]), "hash_matches": ok, "archive_members": len(names)}

    # ---- independent enumeration
    enum = {}
    for uni in ("main", "taluk_rerun"):
        ids = fz[uni]["eligible_ids"]
        V = [[int(d.loc[b, f"v_{s}_px"]) for s in SCEN] for b in ids]
        for k in (3, 5, 8):
            r = RB.exact_minimax(ids, V, k)
            fr = fz[uni]["budgets"][str(k)]
            enum[f"{uni}_k{k}"] = {**{x: (str(y) if isinstance(y, Fraction) else y) for x, y in r.items()},
                                   "max_regret_pct": pct(r["max_regret"]),
                                   "runner_up_max_regret_pct": pct(r["runner_up_max_regret"]),
                                   "frozen_minimax": fr["minimax"], "matches_frozen": r["winner"] == fr["minimax"],
                                   "frozen_max_regret_exact": fr["max_regret_exact"],
                                   "simpler_rules_equal_winner": [m for m in RULES[1:] if fr[m] == r["winner"]]}
    (OUT / "partA_enumeration.json").write_text(json.dumps(enum, indent=1))

    # ---- interval regret, all universes x rules x k x radius
    rows = []
    for uni in ("main", "taluk_rerun"):
        ids = fz[uni]["eligible_ids"]
        for k in (3, 5, 8):
            for rule in RULES:
                sel = fz[uni]["budgets"][str(k)][rule]
                idx = [ids.index(b) for b in sel]
                for rad in (60, 120):
                    L = [int(st.loc[b, f"wc2021_{rad}m_lo_px"]) for b in ids]
                    U = [int(st.loc[b, f"wc2021_{rad}m_hi_px"]) for b in ids]
                    e = RB.box_extremes(idx, L, U, k)
                    rows.append({"universe": uni, "k": k, "rule": rule, "radius_m": rad, "blocks": " ".join(sel),
                                 "scenario_all_low_pct": pct(e["all_low"]), "scenario_all_high_pct": pct(e["all_high"]),
                                 "published_interval_pct": f"{min(pct(e['all_low']), pct(e['all_high']))}–"
                                                           f"{max(pct(e['all_low']), pct(e['all_high']))}",
                                 "box_min_pct": pct(e["min"]), "box_max_pct": pct(e["max"]),
                                 "box_min_exact": str(e["min"]), "box_max_exact": str(e["max"]),
                                 "zero_denominator_possible": e["zero_denominator_possible"],
                                 "scenarios_inside_box": e["min"] <= min(e["all_low"], e["all_high"])
                                 and max(e["all_low"], e["all_high"]) <= e["max"]})
    ir = pd.DataFrame(rows)
    ir.to_csv(OUT / "partA_interval_regret.csv", index=False)

    # ---- cross-check with the strategist audit CSV (after computation)
    au = pd.read_csv(ROOT / "ECORESOLVE_Phase_5_regret_audit.csv")
    cx = []
    for r in au.itertuples():
        uni = "main" if r.universe == "main" else "taluk_rerun"
        rule = {v: k for k, v in RULE_AUDIT.items()}.get(r.method, r.method)
        m = ir[(ir.universe == uni) & (ir.k == r.budget) & (ir.rule == rule) & (ir.radius_m == r.radius_m)]
        if m.empty:
            cx.append({"universe": r.universe, "k": r.budget, "rule": r.method, "radius_m": r.radius_m, "status": "no match"})
            continue
        m = m.iloc[0]
        def eq(a, b):
            return (pd.isna(a) and b is None) or (not pd.isna(a) and b is not None and abs(float(a) - b) < 6e-5)
        cx.append({"universe": r.universe, "k": r.budget, "rule": r.method, "radius_m": r.radius_m,
                   "blocks_match": " ".join(sorted(str(r.block_ids).split())) == m.blocks,
                   "audit_min": r.outer_min_regret_pct, "ours_min": m.box_min_pct,
                   "audit_max": r.outer_max_regret_pct, "ours_max": m.box_max_pct,
                   "audit_all_low": r.all_unknown_low_pct, "ours_all_low": m.scenario_all_low_pct,
                   "audit_all_high": r.all_unknown_high_pct, "ours_all_high": m.scenario_all_high_pct,
                   "status": "agree" if all([eq(r.outer_min_regret_pct, m.box_min_pct), eq(r.outer_max_regret_pct, m.box_max_pct),
                                             eq(r.all_unknown_low_pct, m.scenario_all_low_pct) or pd.isna(r.all_unknown_low_pct),
                                             eq(r.all_unknown_high_pct, m.scenario_all_high_pct) or pd.isna(r.all_unknown_high_pct)])
                   else "DIFFER"})
    cxd = pd.DataFrame(cx)
    cxd.to_csv(OUT / "partA_crosscheck_audit.csv", index=False)
    summary["audit_crosscheck"] = {"rows": len(cxd), "agree": int((cxd.status == "agree").sum()),
                                   "differ": cxd[cxd.status != "agree"].to_dict("records")}

    # ---- pairwise dominance between rules (shared completion, equal k)
    dom = []
    for uni in ("main", "taluk_rerun"):
        ids = fz[uni]["eligible_ids"]
        for k in (3, 5, 8):
            lists = {r: fz[uni]["budgets"][str(k)][r] for r in RULES}
            for rad in (60, 120):
                L = [int(st.loc[b, f"wc2021_{rad}m_lo_px"]) for b in ids]
                U = [int(st.loc[b, f"wc2021_{rad}m_hi_px"]) for b in ids]
                for a, b in itertools.combinations(RULES, 2):
                    ia, ib = [ids.index(x) for x in lists[a]], [ids.index(x) for x in lists[b]]
                    res = RB.dominance(ia, ib, L, U)
                    A, B = set(lists[a]), set(lists[b])
                    dom.append({"universe": uni, "k": k, "radius_m": rad, "first": a, "second": b, "result": res,
                                "only_first": " ".join(sorted(A - B)), "only_second": " ".join(sorted(B - A)),
                                "sum_L_only_first": sum(L[ids.index(x)] for x in A - B),
                                "sum_U_only_first": sum(U[ids.index(x)] for x in A - B),
                                "sum_L_only_second": sum(L[ids.index(x)] for x in B - A),
                                "sum_U_only_second": sum(U[ids.index(x)] for x in B - A)})
    dd = pd.DataFrame(dom)
    dd.to_csv(OUT / "partA_dominance.csv", index=False)

    # ---- check the Phase-5 claims
    def res(uni, k, rad, a, b):
        x = dd[(dd.universe == uni) & (dd.k == k) & (dd.radius_m == rad) & (dd["first"] == a) & (dd.second == b)]
        return x.result.iloc[0]
    claims = {}
    claims["k8_wc2020_only_beats_minimax_main"] = {rad: res("main", 8, rad, "minimax", "wc2020_only_60m") for rad in (60, 120)}
    claims["k5_minimax_vs_wc2020_only_main"] = {rad: res("main", 5, rad, "minimax", "wc2020_only_60m") for rad in (60, 120)}
    claims["k3_minimax_vs_glcluc_only_main"] = {rad: res("main", 3, rad, "minimax", "glcluc_only_60m") for rad in (60, 120)}
    claims["k8_all_pairs_main"] = dd[(dd.universe == "main") & (dd.k == 8)][["radius_m", "first", "second", "result"]].to_dict("records")
    claims["taluk_k8_all_pairs"] = dd[(dd.universe == "taluk_rerun") & (dd.k == 8)][["radius_m", "first", "second", "result"]].to_dict("records")
    summary["phase5_claims"] = claims

    # ---- 2021 top-k identification
    tk = []
    for uni in ("main", "taluk_rerun"):
        ids = fz[uni]["eligible_ids"]
        for k in (5, 8):
            for rad in (60, 120):
                L = [int(st.loc[b, f"wc2021_{rad}m_lo_px"]) for b in ids]
                U = [int(st.loc[b, f"wc2021_{rad}m_hi_px"]) for b in ids]
                okk, top, info = RB.identified_topk(L, U, k)
                frozen = fz[uni]["budgets"][str(k)]["minimax"]
                tk.append({"universe": uni, "k": k, "radius_m": rad, "identified": okk,
                           "top_by_lower": " ".join(ids[i] for i in top), **info,
                           "overlap_with_frozen_minimax": len(set(frozen) & {ids[i] for i in top}),
                           "frozen_minimax_box_min_pct": pct(RB.box_extremes([ids.index(b) for b in frozen], L, U, k)["min"])})
    tkd = pd.DataFrame(tk)
    tkd.to_csv(OUT / "partA_topk_identification.csv", index=False)

    # ---- random sets (published scenario summaries kept; box extremes recomputed)
    rnd = {}
    ids = fz["main"]["eligible_ids"]
    for k in ("3", "5", "8"):
        sets = fz["random_sets"][k]
        for rad in (60, 120):
            L = [int(st.loc[b, f"wc2021_{rad}m_lo_px"]) for b in ids]
            U = [int(st.loc[b, f"wc2021_{rad}m_hi_px"]) for b in ids]
            mins, maxs = [], []
            for s in sets:
                e = RB.box_extremes([ids.index(b) for b in s], L, U, int(k))
                mins.append(float(e["min"]))
                maxs.append(float(e["max"]))
            q = lambda x: {str(p): round(float(pd.Series(x).quantile(p)), 4) for p in (0.05, 0.5, 0.95)}
            rnd[f"k{k}_wc2021_{rad}m"] = {"n_sets": len(sets), "box_min_quantiles": q(mins), "box_max_quantiles": q(maxs)}
    pub = json.loads((P5 / "stress_summary.json").read_text())["random"]
    (OUT / "partA_random_sets_wc2021.json").write_text(json.dumps(
        {"recomputed_box_extremes": rnd, "published_phase5_scenario_summaries": pub,
         "note": "published 'lo'/'hi' summaries are all-low / all-high SCENARIOS, kept as published"}, indent=1))

    # ---- lineage
    log = [json.loads(l) for l in (P5 / "acquisition_log.jsonl").read_text().splitlines()]
    lin = []
    for b in sorted({r["block"] for r in log if r.get("block") not in (None, "-")}):
        for prod in ("wc2020", "wc2021"):
            rd = [r for r in log if r.get("block") == b and r["product"] == prod and r.get("step") == "read" and r["status"] == "ok"]
            se = [r for r in log if r.get("block") == b and r["product"] == prod and r.get("step") == "search"]
            lin.append({"block_id": b, "product": prod, "searches": len(se), "reads": len(rd),
                        "item": rd[-1]["item"] if rd else None, "read_utc": rd[-1]["utc"] if rd else None})
        lin.append({"block_id": b, "product": "glcluc2020", "searches": 0,
                    "reads": sum(1 for r in log if r.get("block") == b and r["product"] == "glcluc2020"),
                    "item": "cached Phase-2 block grid (data/intermediate/benchmark/block_%s.npz, epoch 2020)" % b,
                    "read_utc": None})
    lind = pd.DataFrame(lin)
    lind.to_csv(OUT / "partA_lineage.csv", index=False)
    from collections import Counter
    cnt = Counter((r["product"], r.get("step")) for r in log)
    summary["lineage"] = {"log_entries": len(log), "by_product_step": {f"{a}:{b}": n for (a, b), n in sorted(cnt.items(), key=str)},
                          "distinct_wc2020_items": sorted(lind[lind["product"] == "wc2020"].item.unique()),
                          "distinct_wc2021_items": sorted(lind[lind["product"] == "wc2021"].item.unique()),
                          "glcluc_registration_reads": [r.get("block") for r in log if r["product"] == "glcluc2020"]}
    v1 = json.loads((P5 / "planning_record_v1.json").read_text())
    v2 = {"record": "planning_record_v2", "supersedes": "planning_record_v1 (kept unchanged)", "date": "2026-12-19",
          "corrections": ["per-block source lineage traced from acquisition_log.jsonl (v1 repeated a project-wide tile list per block)",
                          "GLCLUC opportunity comes from cached Phase-2 grids; the two GLCLUC reads (B00, X00) were registration checks",
                          "WorldCover 2021 'bounds' relabelled as all-low / all-high scenarios; exact box extremes added"],
          "shortlist": fz["main"]["budgets"]["5"]["minimax"], "frozen_sha256": h,
          "blocks": {b: {"wc2020_item": lind[(lind.block_id == b) & (lind["product"] == "wc2020")].item.iloc[0],
                         "wc2021_item": lind[(lind.block_id == b) & (lind["product"] == "wc2021")].item.iloc[0],
                         "glcluc_source": "cached grid, epoch 2020"} for b in sorted(lind.block_id.unique())},
          "wc2021_k5_minimax_regret": {f"{rad}m": {"scenario_all_low_pct": float(r.scenario_all_low_pct),
                                                   "scenario_all_high_pct": float(r.scenario_all_high_pct),
                                                   "box_min_pct": float(r.box_min_pct), "box_max_pct": float(r.box_max_pct)}
                                       for rad in (60, 120) for r in [ir[(ir.universe == "main") & (ir.k == 5) &
                                                                         (ir.rule == "minimax") & (ir.radius_m == rad)].iloc[0]]},
          "v1_keys": sorted(v1.keys())}
    (OUT / "planning_record_v2.json").write_text(json.dumps(v2, indent=1))

    # ---- taluk restriction: what actually happened
    tl = {}
    for k in ("3", "5", "8"):
        a, b = set(fz["main"]["budgets"][k]["minimax"]), set(fz["taluk_rerun"]["budgets"][k]["minimax"])
        amb = {"B01", "X11", "X12", "X15", "X16"}
        tl[k] = {"main": sorted(a), "taluk": sorted(b), "removed_ambiguous": sorted(a & amb),
                 "dropped_still_eligible": sorted((a - b) - amb), "added": sorted(b - a)}
    summary["taluk_restriction"] = tl
    summary["enumeration"] = {k: {x: v[x] for x in ("winner", "max_regret", "max_regret_pct", "runner_up",
                                                     "runner_up_max_regret_pct", "ties_at_optimum", "n_sets", "matches_frozen",
                                                     "simpler_rules_equal_winner")} for k, v in enum.items()}
    summary["topk"] = tk
    (OUT / "partA_summary.json").write_text(json.dumps(summary, indent=1, default=str))
    write_manifest(OUT / "partA_manifest.json", artefact="phase6_partA_regret_correction",
                   sources=[str(P5 / f) for f in ("frozen_shortlists.json", "per_block_design.csv", "per_block_stress_wc2021.csv",
                                                  "acquisition_log.jsonl", "planning_record_v1.json", "stress_summary.json")]
                   + [str(ROOT / "ECORESOLVE_Phase_5_regret_audit.csv")],
                   parameters={"exact": "fractions.Fraction", "budgets": [3, 5, 8], "radii": [60, 120]},
                   outputs=[OUT / f for f in ("partA_enumeration.json", "partA_interval_regret.csv", "partA_crosscheck_audit.csv",
                                              "partA_dominance.csv", "partA_topk_identification.csv",
                                              "partA_random_sets_wc2021.json", "partA_lineage.csv", "planning_record_v2.json",
                                              "partA_summary.json")],
                   notes="Phase 6 dated correction; Phase-5 run unchanged")
    print(json.dumps({k: summary[k] for k in ("zip", "audit_crosscheck")}, indent=1, default=str))
    print(json.dumps(summary["enumeration"], indent=1, default=str))


if __name__ == "__main__":
    main()
