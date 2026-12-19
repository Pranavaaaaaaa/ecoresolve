"""Phase 5 frozen run: mapped crop-tree proximity, exact minimax-regret survey selection, baselines, hashed lists,
WorldCover 2021 stress test, taluk rerun and monitoring context. Exploratory planning on development blocks only.

Stages (run in order; each later stage verifies the frozen-list hash first):
  python scripts/phase5_run.py design    -> scores, eligibility, selections, baselines, random, FROZEN lists + hash
  python scripts/phase5_run.py stress    -> WorldCover 2021 scoring of the frozen lists (bounds if incomplete)
  python scripts/phase5_run.py monitor   -> historical NDVI/NDMI joint flags for the selected blocks (context only)
Config: configs/phase5_config.json. Outputs: data/processed/phase5/, reports/phase5/.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
from ecoresolve.planning import monitoring as MO  # noqa: E402
from ecoresolve.planning import survey as SV  # noqa: E402
from ecoresolve.provenance import write_manifest  # noqa: E402

CFG = json.loads((ROOT / "configs" / "phase5_config.json").read_text(encoding="utf-8"))
INT = ROOT / "data" / "intermediate" / "phase5"
OUT = ROOT / "data" / "processed" / "phase5"
REP = ROOT / "reports" / "phase5"
SCEN = CFG["metric"]["scenarios"]
DESIGN = {"glcluc": "glcluc", "wc2020": "worldcover"}
KEYS = {"glcluc": "glcluc2020", "wc2020": "wc2020", "wc2021": "wc2021"}
BUDGETS = [3, 5, 8]
FROZEN = OUT / "frozen_shortlists.json"
FROZEN_HASH = OUT / "frozen_shortlists.sha256"


def blocks() -> pd.DataFrame:
    p = pd.read_csv(ROOT / "data/processed/benchmark/pilot_blocks.csv")
    e = pd.read_csv(ROOT / "data/processed/benchmark_v2/expansion_blocks.csv")
    p["region"] = "dev_eastern_dry"
    b = pd.concat([p[["block_id", "district", "region", "x0", "y1"]], e[["block_id", "district", "region", "x0", "y1"]]])
    return b.sort_values("block_id").reset_index(drop=True)


def ambiguous_taluk_blocks() -> list[str]:
    L = json.loads((ROOT / "data/processed/phase3/lock_lists.json").read_text(encoding="utf-8"))
    return sorted({b for e in L["taluk_working_assignments"] for b in e["blocks"]})


def grids(bid: str) -> dict:
    z = np.load(INT / f"grids_{bid}.npz")
    return {k: z[v] for k, v in KEYS.items()}


# ------------------------------------------------------------------------------------------------ design stage
def per_block_design(b: pd.DataFrame):
    inter = SV.interior_mask()
    n_int = int(inter.sum())
    rows, masks_out = [], {}
    for r in b.itertuples():
        g = grids(r.block_id)
        sc = SV.score_block(r.block_id, {"glcluc": g["glcluc"], "wc2020": g["wc2020"]}, DESIGN)
        sup = sc.support
        row = {"block_id": r.block_id, "district": r.district, "region": r.region,
               "interior_pixels": n_int, "support_pixels": int(sup.sum()),
               "support_ha": round(sup.sum() * SV.PIXEL_HA, 2), "support_frac": sup.sum() / n_int,
               "lost_ha": round((n_int - sup.sum()) * SV.PIXEL_HA, 2)}
        for s in SCEN:
            row[f"v_{s}_px"] = sc.pixels[s]
            row[f"v_{s}_ha"] = None if sc.pixels[s] is None else round(sc.pixels[s] * SV.PIXEL_HA, 2)
            row[f"share_{s}"] = None if not sup.any() else sc.pixels[s] / sup.sum()
        cg = SV.category(g["glcluc"], "glcluc")
        cw = SV.category(g["wc2020"], "worldcover")
        for name, cat in (("glcluc", cg), ("wc2020", cw)):
            row[f"crop_share_{name}"] = float((cat[sup] == "crop").mean()) if sup.any() else None
            row[f"tree_share_{name}"] = float((cat[sup] == "tree").mean()) if sup.any() else None
        for rad in (60, 120):
            i, u, j = SV.overlap(sc.opportunity[f"glcluc_{rad}m"], sc.opportunity[f"wc2020_{rad}m"])
            row[f"opp_both_{rad}m_px"], row[f"opp_union_{rad}m_px"] = i, u
            row[f"opp_jaccard_{rad}m"] = j if j is not None else "undefined_no_opportunity"
        cropG, cropW = (cg == "crop") & sup, (cw == "crop") & sup
        row["crop_agree_px"] = int((cropG & cropW).sum())
        for k in ("tree", "shrub", "grass", "built", "bare", "water", "wetland", "tie", "other"):
            row[f"cropG_as_W_{k}_px"] = int((cropG & (cw == k)).sum())
        for k in ("tree", "short_tree", "shortveg", "built", "water", "wetland", "other"):
            row[f"cropW_as_G_{k}_px"] = int((cropW & (cg == k)).sum())
        rows.append(row)
        masks_out[r.block_id] = sc
    return pd.DataFrame(rows), masks_out


def eligibility(t: pd.DataFrame) -> pd.DataFrame:
    rule = 0.90
    t = t.copy()
    vmax = t[[f"v_{s}_px" for s in SCEN]].fillna(0).max(axis=1)
    t["eligible"] = (t.support_frac >= rule) & (vmax > 0)
    t["exclusion"] = np.where(t.support_frac < rule, "X_SUPPORT_LT_0.90", np.where(vmax <= 0, "X_ZERO_ALL_SCENARIOS", ""))
    return t


def select_all(ids: list[str], V: np.ndarray, label: str) -> dict:
    out = {}
    for k in BUDGETS:
        sel = SV.minimax_select(ids, V, k)
        d = {"k": k, "n_eligible": len(ids), "status": sel.status}
        if sel.status in ("ok", "trivial"):
            obj, gap, x = SV.milp_minimax(V, k)
            d.update({"minimax": list(sel.ids), "max_regret": float(sel.max_regret), "mean_regret": float(sel.mean_regret),
                      "max_regret_exact": str(sel.max_regret), "exact_ties_at_optimum": sel.exact_ties_at_optimum,
                      "near_ties_within_tol": sel.near_ties_within_tol, "tol": sel.tol, "n_sets_enumerated": sel.n_sets,
                      "milp_objective": obj, "milp_gap": gap,
                      "milp_agrees_on_objective": abs(obj - float(sel.max_regret)) <= 1e-7,
                      "glcluc_only_60m": list(SV.topk(ids, V[:, SCEN.index("glcluc_60m")], k)),
                      "wc2020_only_60m": list(SV.topk(ids, V[:, SCEN.index("wc2020_60m")], k)),
                      "mean_normalised": list(SV.topk(ids, SV.mean_normalised(V), k))})
        else:
            d["zero_scenarios"] = [SCEN[i] for i in sel.zero_scenarios]
        out[str(k)] = d
    return {"universe": label, "eligible_ids": ids, "budgets": out}


def evaluate_lists(ids, V, sel: dict, scen_names) -> list[dict]:
    rows = []
    for k, d in sel["budgets"].items():
        if "minimax" not in d:
            continue
        for m in ("minimax", "glcluc_only_60m", "wc2020_only_60m", "mean_normalised"):
            r = SV.set_regrets(ids, V, tuple(d[m]), int(k))
            rows.append({"universe": sel["universe"], "k": int(k), "method": m, "blocks": " ".join(d[m]),
                         **{f"ha_{s}": h for s, h in zip(scen_names, r["hectares"])},
                         **{f"opt_ha_{s}": round(o * SV.PIXEL_HA, 2) for s, o in zip(scen_names, r["optimum_pixels"])},
                         **{f"regret_{s}": g for s, g in zip(scen_names, r["regret"])},
                         "max_regret": r["max_regret"], "mean_regret": r["mean_regret"]})
    return rows


def random_benchmark(ids, V, k, seed, draws):
    sets, how = SV.random_sets(len(ids), k, draws, seed)
    O = SV.optimum(V, k).astype(float)
    S = np.array([V[list(s)].sum(axis=0) for s in sets], dtype=float)
    R = 1 - S / O
    q = [0.05, 0.25, 0.5, 0.75, 0.95]
    out = {"k": k, "how": how, "n_sets": len(sets), "seed": seed,
           "max_regret_quantiles": dict(zip(map(str, q), np.quantile(R.max(axis=1), q).round(4).tolist())),
           "mean_regret_quantiles": dict(zip(map(str, q), np.quantile(R.mean(axis=1), q).round(4).tolist())),
           "ha_quantiles": {s: dict(zip(map(str, q), (np.quantile(S[:, i], q) * SV.PIXEL_HA).round(2).tolist()))
                            for i, s in enumerate(SCEN)}}
    return out, sets


def design_manifest() -> int:
    """Provenance manifest of the design outputs (also runnable alone; verifies the frozen hash, recomputes nothing).
    Deviation D-044: the first design run wrote every output, then failed here (outputs passed as dicts)."""
    fz = load_frozen()
    write_manifest(OUT / "phase5_design_manifest.json", artefact="phase5_design_selection",
                   sources=[{"name": "GLCLUC 2020 cached block grids", "path": "data/intermediate/benchmark"},
                            {"name": "WorldCover 2020 v100 aggregated grids", "path": "data/intermediate/phase5/grids_*.npz"}],
                   parameters={"config": "configs/phase5_config.json", "config_sha256": fz["config_sha256"],
                               "frozen_sha256": FROZEN_HASH.read_text().strip()},
                   outputs=[FROZEN, FROZEN_HASH, OUT / "per_block_design.csv", OUT / "per_scenario_design.csv",
                            OUT / "random_benchmark.json", OUT / "selection_summary.json"],
                   notes="EXPLORATORY planning on development blocks; mapped crop-tree proximity only; not agroforestry area.")
    return 0


def stage_design() -> int:
    if FROZEN.exists():
        print("frozen lists already exist; design stage is run once (delete nothing, re-run refused)")
        return 1
    b = blocks()
    t, _ = per_block_design(b)
    t = eligibility(t)
    amb = ambiguous_taluk_blocks()
    t["ambiguous_taluk"] = t.block_id.isin(amb)
    el = t[t.eligible].sort_values("block_id")
    ids = el.block_id.tolist()
    V = el[[f"v_{s}_px" for s in SCEN]].to_numpy(dtype=np.int64)
    main = select_all(ids, V, "eligible")
    ids_r = [i for i in ids if i not in amb]
    Vr = V[[ids.index(i) for i in ids_r]]
    red = select_all(ids_r, Vr, "eligible_minus_ambiguous_taluk")
    seed, draws = CFG["baselines"]["random"]["seed"], CFG["baselines"]["random"]["draws"]
    rnd, rnd_sets = {}, {}
    for k in BUDGETS:
        if len(ids) >= k:
            rnd[str(k)], sets = random_benchmark(ids, V, k, seed + k, draws)
            rnd_sets[str(k)] = [[ids[i] for i in s] for s in sets]
    frozen = {"config_sha256": SV.shortlist_hash(CFG), "scenarios": SCEN, "main": main, "taluk_rerun": red,
              "random_sets": rnd_sets}
    h = SV.shortlist_hash(frozen)
    FROZEN.write_text(json.dumps(frozen, sort_keys=True, separators=(",", ":"), default=str))
    FROZEN_HASH.write_text(h + "\n")
    # ---- reporting tables (design scenarios only)
    ranks = {s: el.set_index("block_id")[f"v_{s}_px"].rank(ascending=False, method="min").astype(int) for s in SCEN}
    for s in SCEN:
        t[f"rank_{s}"] = t.block_id.map(ranks[s])
    sel5 = set(main["budgets"]["5"].get("minimax", []))
    t["selected_k5_minimax"] = t.block_id.isin(sel5)
    t["reason_code"] = np.where(t.exclusion != "", t.exclusion,
                                np.where(t.selected_k5_minimax, "S_MINIMAX_K5", "N_ELIGIBLE_NOT_SELECTED_K5"))
    t.to_csv(OUT / "per_block_design.csv", index=False)
    ev = pd.DataFrame(evaluate_lists(ids, V, main, SCEN) + evaluate_lists(ids_r, Vr, red, SCEN))
    ev.to_csv(OUT / "per_scenario_design.csv", index=False)
    (OUT / "random_benchmark.json").write_text(json.dumps(rnd, indent=1))
    sel_summary = {"frozen_sha256": h, "main": {k: {kk: vv for kk, vv in d.items()} for k, d in main["budgets"].items()},
                   "taluk_rerun": red["budgets"], "n_eligible": len(ids), "n_eligible_taluk_rerun": len(ids_r),
                   "excluded": t.loc[~t.eligible, ["block_id", "exclusion", "support_frac"]].to_dict("records")}
    (OUT / "selection_summary.json").write_text(json.dumps(sel_summary, indent=1, default=str))
    design_manifest()
    print("frozen sha256", h)
    print(json.dumps({k: {kk: d.get(kk) for kk in ("status", "minimax", "max_regret", "exact_ties_at_optimum",
                                                     "milp_agrees_on_objective")} for k, d in main["budgets"].items()}, indent=1))
    return 0


# ------------------------------------------------------------------------------------------------ stress stage
def load_frozen() -> dict:
    obj = json.loads(FROZEN.read_text())
    SV.verify_shortlist(obj, FROZEN_HASH.read_text().strip())
    return obj


def stage_stress() -> int:
    fz = load_frozen()
    b = blocks().set_index("block_id")
    rows = []
    for bid in b.index:
        g = grids(bid)
        sc = SV.score_block(bid, {"glcluc": g["glcluc"], "wc2020": g["wc2020"]}, DESIGN)
        crop, tree, valid = SV.masks(g["wc2021"], "worldcover")
        r = {"block_id": bid}
        for rad in (60, 120):
            lo, hi, und = SV.opportunity_bounds(crop, tree, valid, rad, sc.support)
            r[f"wc2021_{rad}m_lo_px"], r[f"wc2021_{rad}m_hi_px"], r[f"wc2021_{rad}m_undetermined_px"] = lo, hi, und
        r["support_pixels"] = int(sc.support.sum())
        rows.append(r)
    st = pd.DataFrame(rows)
    st.to_csv(OUT / "per_block_stress_wc2021.csv", index=False)
    stress_scen = ["wc2021_60m", "wc2021_120m"]
    results = {"frozen_sha256": FROZEN_HASH.read_text().strip()}
    tab = []
    for uni_key in ("main", "taluk_rerun"):
        uni = fz[uni_key]
        ids = uni["eligible_ids"]
        s2 = st.set_index("block_id").loc[ids]
        und = int(s2[[f"wc2021_{r}m_undetermined_px" for r in (60, 120)]].to_numpy().sum())
        results[uni_key] = {"undetermined_px_60m": int(s2.wc2021_60m_undetermined_px.sum()),
                            "undetermined_px_120m": int(s2.wc2021_120m_undetermined_px.sum()),
                            "design_support_px": int(s2.support_pixels.sum()),
                            "status": "COMPLETE" if und == 0 else "INCOMPLETE (coverage described; bounds supplement only)"}
        for bound in ("lo", "hi"):
            V = s2[[f"wc2021_60m_{bound}_px", f"wc2021_120m_{bound}_px"]].to_numpy(dtype=np.int64)
            for k, d in uni["budgets"].items():
                if "minimax" not in d:
                    continue
                k = int(k)
                O = SV.optimum(V, k)
                best = SV.topk(ids, V[:, 0], k), SV.topk(ids, V[:, 1], k)
                for m in ("minimax", "glcluc_only_60m", "wc2020_only_60m", "mean_normalised"):
                    r = SV.set_regrets(ids, V, tuple(d[m]), k)
                    tab.append({"universe": uni_key, "bound": bound, "k": k, "method": m, "blocks": " ".join(d[m]),
                                **{f"ha_{s}": h for s, h in zip(stress_scen, r["hectares"])},
                                **{f"opt_ha_{s}": round(o * SV.PIXEL_HA, 2) for s, o in zip(stress_scen, O)},
                                **{f"regret_{s}": g for s, g in zip(stress_scen, r["regret"])},
                                "max_regret": r["max_regret"],
                                "overlap_with_2021_opt_60m": len(set(d[m]) & set(best[0])),
                                "overlap_with_2021_opt_120m": len(set(d[m]) & set(best[1]))})
                if uni_key == "main" and str(k) in fz["random_sets"]:
                    pos = {i: n for n, i in enumerate(ids)}
                    S = np.array([V[[pos[i] for i in s]].sum(axis=0) for s in fz["random_sets"][str(k)]], float)
                    R = 1 - S / np.where(O > 0, O, np.nan)
                    q = [0.05, 0.5, 0.95]
                    results.setdefault("random", {})[f"{bound}_k{k}"] = {
                        s: dict(zip(map(str, q), np.nanquantile(R[:, i], q).round(4).tolist())) for i, s in enumerate(stress_scen)}
    pd.DataFrame(tab).to_csv(OUT / "per_scenario_stress_wc2021.csv", index=False)
    (OUT / "stress_summary.json").write_text(json.dumps(results, indent=1))
    write_manifest(OUT / "phase5_stress_manifest.json", artefact="phase5_wc2021_stress",
                   sources=[{"name": "frozen shortlists", "path": "data/processed/phase5/frozen_shortlists.json",
                             "sha256_verified": results["frozen_sha256"]},
                            {"name": "WorldCover 2021 v200 aggregated grids", "path": "data/intermediate/phase5/grids_*.npz"}],
                   parameters={"config": "configs/phase5_config.json"},
                   outputs=[OUT / "per_block_stress_wc2021.csv", OUT / "per_scenario_stress_wc2021.csv",
                            OUT / "stress_summary.json"],
                   notes="Descriptive stress test with a later map of shared lineage; not validation; no p-values.")
    print(json.dumps(results, indent=1))
    return 0


# ------------------------------------------------------------------------------------------------ monitoring stage
def stage_monitor() -> int:
    fz = load_frozen()
    sel = sorted(set(fz["main"]["budgets"]["5"].get("minimax", [])))
    mc = CFG["monitoring_context"]
    d = pd.read_parquet(ROOT / "data/processed/benchmark_v2/outcomes_v2_primary.parquet",
                        columns=["block_id", "episode_id", "kind", "episode_class", "variant", "method", "stratum",
                                 "G_status", "M_status", "baseline_ok"])
    d = d[(d.variant == "jensen_offset") & (d.method == "M0") & (d.kind == "drought") & d.block_id.isin(sel)]
    ep = pd.read_csv(ROOT / "data/processed/expansion/regional_episodes_by_product.csv")
    ep = ep[ep["product"] == "chirps_ref1981_2010"]
    regions = blocks().set_index("block_id").region
    rows = []
    for bid in sel:
        sub = d[d.block_id == bid]
        eps = sorted(d.loc[d.block_id == bid, "episode_id"].unique())
        if not eps:
            rows.append({"block_id": bid, "episode_id": None, "status": "unavailable_no_episode_rows"})
            continue
        for e in eps:
            x = sub[(sub.episode_id == e) & (sub.stratum == "tree_tall")]
            info = ep[(ep.unit == regions[bid]) & (ep.episode_id == e)]
            f = MO.joint_flags(x, min_n=mc["min_n_for_shares"])
            fu = None
            if len(info):
                i = info.iloc[0]
                fu = str((pd.Timestamp(i["end"]) + pd.DateOffset(months=int(i.follow_up_months))).date())
            rows.append({"block_id": bid, "episode_id": e,
                         "episode_class": sub[sub.episode_id == e].episode_class.iloc[0],
                         "onset": None if not len(info) else info.iloc[0]["onset"],
                         "end": None if not len(info) else info.iloc[0]["end"], "follow_up_end": fu,
                         "cohort": "tree_tall (GLCLUC epoch <= onset-1, >= 5 m), thinned 32x32 sample",
                         "status": f["status"], "n_cohort": f["n_cohort"], "n_baseline_ok": f["n_baseline_ok"],
                         "n_impacted_both": f["n_impacted_both"], **{f"n_{k}": v for k, v in f["counts"].items()},
                         "n_unresolved": f["n_unresolved"],
                         **({f"share_{k}": round(v, 4) for k, v in f["shares"].items()} if f["shares"] else {})})
    m = pd.DataFrame(rows)
    assert (m.follow_up_end.dropna() <= "2022-12-31").all(), "outcome after 2022-12"
    m.to_csv(OUT / "monitoring_context_k5.csv", index=False)
    print(m.groupby("block_id").status.value_counts().to_string())
    return 0


if __name__ == "__main__":
    stage = sys.argv[1] if len(sys.argv) > 1 else ""
    sys.exit({"design": stage_design, "design_manifest": design_manifest, "stress": stage_stress,
              "monitor": stage_monitor}.get(stage, lambda: 2)())
