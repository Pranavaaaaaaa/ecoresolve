"""Phase 6 Parts B-C: build the real local state store, run the replay demonstrations, the bounded replanning
demonstration and the SYNTHETIC sandbox. Offline. Usage: python scripts/phase6_replay.py

Real store:    data/intermediate/phase6/state.db           (git-ignored; regenerated)
Order-test:    data/intermediate/phase6/state_shuffled.db  (same records, different arrival order)
Withheld:      data/intermediate/phase6/state_withheld.db  (only inputs visible up to M2021-06, later ones perturbed)
Sandbox:       data/intermediate/phase6/sandbox.db         (SYNTHETIC constraint and field records; never exported)
Outputs:       data/processed/phase6/replay_*.json|csv, partC_*.csv|json, export/
"""
from __future__ import annotations

import json
import random
import shutil
from fractions import Fraction
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
from ecoresolve.planning import regret_bounds as RB  # noqa: E402
from ecoresolve.planning import replan as RP  # noqa: E402
from ecoresolve.provenance import write_manifest  # noqa: E402
from ecoresolve.state import cli as CLI  # noqa: E402
from ecoresolve.state import store as ST  # noqa: E402
from ecoresolve.state import views as VW  # noqa: E402

EV = ROOT / "data/processed/phase6/evidence"
OUT = ROOT / "data/processed/phase6"
TMP = ROOT / "data/intermediate/phase6"
ORDER = ["retrospective.jsonl", "monitoring.jsonl", "map.jsonl", "decisions.jsonl", "corrections.jsonl", "late.jsonl"]
RT = "2026-12-19T00:00:00+00:00"          # fixed recorded_time so reruns are byte-identical


def load(name):
    return [json.loads(l) for l in (EV / name).read_text(encoding="utf-8").splitlines() if l.strip()]


def fresh(name, sandbox=False):
    TMP.mkdir(parents=True, exist_ok=True)
    p = TMP / name
    if p.exists():
        p.unlink()
    return CLI.open_db(p, sandbox=sandbox)


def maxseq(con):
    return con.execute("SELECT COALESCE(MAX(seq),0) FROM arrivals").fetchone()[0]


def F(x):
    return None if x is None else float(x)


def main() -> None:
    res = {"nature": "retrospective historical replay; exploratory; not an operational digital twin"}
    # ------------------------------------------------------------------ real store, intended arrival order
    con = fresh("state.db")
    seq_after = {}
    for f in ORDER:
        res.setdefault("imports", {})[f] = ST.ingest(con, load(f), recorded_time=RT)
        seq_after[f] = maxseq(con)
    # duplicate import (idempotent) and quarantine demonstration
    res["imports"]["map.jsonl (re-import)"] = ST.ingest(con, load("map.jsonl"), recorded_time=RT)
    good = load("map.jsonl")[0]
    bad = [
        {**good, "block_id": "H000"},                                                       # international holdout style id
        {**good, "block_id": "RAICHUR_LOCKED"},                                             # locked district
        {**load("monitoring.jsonl")[0], "obs_start": "2023-03-01", "obs_end": "2023-03-31",
         "available_stage": "B_wc2021"},                                                     # outcome after 2022-12
        {**good, "synthetic": 1, "label": "SYNTHETIC"},                                     # synthetic into real store
        {**good, "stream": "field", "variable": "field_verification", "value": 1.0},        # field record (not authorised)
        {k: v for k, v in good.items() if k != "provenance"},                               # malformed: missing field
        {**good, "value": "37 px"},                                                          # malformed: non-numeric
        {**good, "value": None, "missing_reason": None},                                    # unknown without reason
    ]
    res["imports"]["quarantine_demo"] = ST.ingest(con, bad, recorded_time=RT)
    res["quarantine_reasons"] = [r["reason"] for r in con.execute(
        "SELECT reason FROM arrivals WHERE outcome='quarantined' ORDER BY seq")]
    # snapshots at key stages (as of all arrivals)
    stages = ["S00_archive", "M2020-01", "M2020-12", "M2021-06", "M2021-12", "M2022-12", "A_design_maps", "B_wc2021"]
    snaps = {s: ST.snapshot(con, s) for s in stages}
    res["snapshots"] = {s: {"snapshot_id": v["snapshot_id"], "content_hash": v["content_hash"],
                            "n_evidence_visible": v["state"]["n_evidence_visible"], "n_facts": len(v["state"]["facts"]),
                            "n_conflicts": sum(f["status"] == "conflict" for f in v["state"]["facts"])}
                        for s, v in snaps.items()}
    # before / after a new map
    dA = ST.compare(snaps["M2022-12"]["state"], snaps["A_design_maps"]["state"])
    dB = ST.compare(snaps["A_design_maps"]["state"], snaps["B_wc2021"]["state"])
    res["compare"] = {"M2022-12->A_design_maps": {"added": len(dA["added"]), "changed": len(dA["changed"]), "removed": len(dA["removed"])},
                      "A_design_maps->B_wc2021": {"added": len(dB["added"]), "changed": len(dB["changed"]),
                                                  "removed": len(dB["removed"]),
                                                  "added_variables": sorted({f"{f['stream']}:{f['variable']}:{f['scenario']}"
                                                                             for f in dB["added"]})}}
    # correction: stage-B view as known before vs after the corrections import (bitemporal)
    before = ST.derive(ST.visible(con, "B_wc2021", seq_after["decisions.jsonl"]))
    after = ST.derive(ST.visible(con, "B_wc2021", seq_after["corrections.jsonl"]))
    dc = ST.compare(before, after)
    res["correction"] = {"note": "the corrected record has a different source key, so it appears as removed + added",
                         "removed_published": [{"scenario": f["scenario"], "source": f["source"], "lo": f["value_lo"],
                                                "hi": f["value_hi"], "quality_flag": f["quality_flag"], "label": f["label"]}
                                               for f in dc["removed"]],
                         "added_corrected": [{"scenario": f["scenario"], "source": f["source"], "lo": f["value_lo"],
                                              "hi": f["value_hi"], "quality_flag": f["quality_flag"], "label": f["label"]}
                                             for f in dc["added"]],
                         "n_changed_other": len(dc["changed"])}
    sb_before = ST.snapshot(con, "B_wc2021", seq_after["decisions.jsonl"])
    stored = con.execute("SELECT body FROM snapshots WHERE snapshot_id=?", (sb_before["snapshot_id"],)).fetchone()[0]
    res["correction"]["stored_pre_correction_snapshot_has_published_values"] = '"quality_flag":"as_published"' in stored
    # late arrival: B03 2021-06 view as known before and after the late import
    v_before = VW.block_view(ST.derive(ST.visible(con, "M2021-06", seq_after["corrections.jsonl"])), "B03")
    v_after = VW.block_view(ST.derive(ST.visible(con, "M2021-06")), "B03")
    jun = lambda v: [x for x in v["streams"].get("monitoring", []) if (x["obs_start"] or "").startswith("2021-06")]
    res["late_arrival"] = {"block": "B03", "month": "2021-06", "rows_visible_before_late_import": len(jun(v_before)),
                           "rows_visible_after_late_import": len(jun(v_after))}
    # ------------------------------------------------------------------ order invariance
    allrecs = [r for f in ORDER for r in load(f)]
    shuf = allrecs[:]
    random.Random(20261219).shuffle(shuf)
    con2 = fresh("state_shuffled.db")
    ST.ingest(con2, shuf, recorded_time=RT)
    inv = {s: ST.state_hash(ST.derive(ST.visible(con2, s))) == snaps[s]["content_hash"] for s in stages}
    res["order_invariance"] = {"stages_equal": inv, "all_equal": all(inv.values()),
                               "audit_trails_differ": [a["evidence_id"] for a in ST.audit_trail(con2)][:5]
                               != [a["evidence_id"] for a in ST.audit_trail(con)][:5]}
    # ------------------------------------------------------------------ withholding / perturbing later inputs
    order = ST.stage_order(con)
    cut = order["M2021-06"]
    early = [r for r in allrecs if order[r["available_stage"]] <= cut]
    later = [r for r in allrecs if order[r["available_stage"]] > cut]
    pert = [{**r, "value": (r["value"] + 1.0 if isinstance(r.get("value"), (int, float)) else 1.0),
             "missing_reason": None} for r in later]
    con3 = fresh("state_withheld.db")
    ST.ingest(con3, early, recorded_time=RT)
    con4 = fresh("state_perturbed.db")
    ST.ingest(con4, early + pert, recorded_time=RT)
    chk = {}
    for s in ("S00_archive", "M2020-12", "M2021-06"):
        h = snaps[s]["content_hash"]
        chk[s] = {"withheld_equal": ST.state_hash(ST.derive(ST.visible(con3, s))) == h,
                  "perturbed_equal": ST.state_hash(ST.derive(ST.visible(con4, s))) == h}
    res["earlier_views_protected"] = chk
    # ------------------------------------------------------------------ Part C stage A
    sA = snaps["A_design_maps"]["state"]
    piA = VW.planning_inputs(sA)
    vis = [v for v in piA["variables_visible"] if "wc2021" in v[2] or "2021" in v[1]]
    assert not piA["later_lo"] and not vis, "2021 evidence visible at stage A"
    assert len(piA["universe"]) == 27
    V = [[piA["design"][s][i] for s in RP.DESIGN] for i in range(27)]
    eA = RB.exact_minimax(piA["universe"], V, 5)
    res["stage_A"] = {"universe_n": len(piA["universe"]), "solver_winner": eA["winner"], "max_regret": str(eA["max_regret"]),
                      "max_regret_pct": round(float(eA["max_regret"]) * 100, 4), "ties": eA["ties_at_optimum"],
                      "runner_up": eA["runner_up"], "runner_up_pct": round(float(eA["runner_up_max_regret"]) * 100, 4),
                      "recorded_plan": piA["planned_k5"], "reproduces_recorded_plan": eA["winner"] == piA["planned_k5"],
                      "wc2021_fields_visible": vis}
    # ------------------------------------------------------------------ Part C stage B
    sB = snaps["B_wc2021"]["state"]
    piB = VW.planning_inputs(sB)
    rows = RP.evaluate(RP.candidates(piB["planned_k5"], piB["universe"]), piB["universe"], piB["design"],
                       piB["later_lo"], piB["later_hi"], 5)
    assert len(rows) == 111
    tab = []
    for r in rows:
        L = r["losses"]
        tab.append({"rank": r["rank"], "blocks": " ".join(r["blocks"]), "swaps": r["swaps"], "out": r["out"], "in": r["in"],
                    **{f"{s}_pct": round(float(L[s]) * 100, 4) for s in RP.DESIGN},
                    **{f"{s}_max_pct": round(float(L[s + '_max']) * 100, 4) for s in RP.LATER},
                    **{f"{s}_min_pct": round(float(L[s + '_min']) * 100, 4) for s in RP.LATER},
                    "max_loss_pct": round(float(r["max_loss"]) * 100, 4), "max_loss_exact": str(r["max_loss"]),
                    "mean_loss_pct": round(float(r["mean_loss"]) * 100, 4),
                    "design_max_pct": round(float(r["design_max"]) * 100, 4),
                    "binding": max([*RP.DESIGN, *[s + "_max" for s in RP.LATER]],
                                   key=lambda s: (L[s], s))})
    tdf = pd.DataFrame(tab)
    tdf.to_csv(OUT / "partC_111_alternatives.csv", index=False)
    best = rows[0]
    frozen_row = next(r for r in rows if r["swaps"] == 0)
    ids = piB["universe"]
    pos = {b: i for i, b in enumerate(ids)}
    ha = lambda blocks, vec: round(sum(vec[pos[b]] for b in blocks) * 0.09, 2)
    latest = {}
    for s in RP.LATER:
        okk, top, info = RB.identified_topk(piB["later_lo"][s], piB["later_hi"][s], 5)
        tb = [ids[i] for i in top]
        dl = {d: RB.regret([pos[b] for b in tb], piB["design"][d], 5) for d in RP.DESIGN}
        latest[s] = {"identified": okk, "top5": tb, **info,
                     "original_map_regrets_pct": {d: round(float(v) * 100, 4) for d, v in dl.items()},
                     "original_map_max_regret_pct": round(float(max(dl.values())) * 100, 4),
                     "in_111": any(r["blocks"] == sorted(tb) for r in rows),
                     "rank_in_111": next((r["rank"] for r in rows if r["blocks"] == sorted(tb)), None),
                     "own_2021_regret_box_pct": [round(float(x) * 100, 4) for x in
                                                 (lambda e: (e["min"], e["max"]))(RB.box_extremes([pos[b] for b in tb],
                                                                                                  piB["later_lo"][s],
                                                                                                  piB["later_hi"][s], 5))]}
    res["stage_B"] = {
        "n_candidates": len(rows),
        "hedged_choice": {"blocks": best["blocks"], "swaps": best["swaps"], "out": best["out"], "in": best["in"],
                          "max_loss_pct": round(float(best["max_loss"]) * 100, 4), "max_loss_exact": str(best["max_loss"]),
                          "mean_loss_pct": round(float(best["mean_loss"]) * 100, 4),
                          "losses_pct": {k: round(float(v) * 100, 4) for k, v in best["losses"].items() if isinstance(v, Fraction)}},
        "frozen_list": {"rank": frozen_row["rank"], "max_loss_pct": round(float(frozen_row["max_loss"]) * 100, 4),
                        "mean_loss_pct": round(float(frozen_row["mean_loss"]) * 100, 4),
                        "losses_pct": {k: round(float(v) * 100, 4) for k, v in frozen_row["losses"].items() if isinstance(v, Fraction)}},
        "ties_at_best_max_loss": sum(1 for r in rows if r["max_loss"] == best["max_loss"]),
        "top10": tdf.head(10)[["rank", "blocks", "out", "in", "max_loss_pct", "mean_loss_pct", "binding"]].to_dict("records"),
        "latest_map": latest,
        "hectares": {"frozen": {s: ha(frozen_row["blocks"], piB["design"][s]) for s in RP.DESIGN},
                     "hedged": {s: ha(best["blocks"], piB["design"][s]) for s in RP.DESIGN},
                     "frozen_wc2021_interval": {s: [ha(frozen_row["blocks"], piB["later_lo"][s]), ha(frozen_row["blocks"], piB["later_hi"][s])] for s in RP.LATER},
                     "hedged_wc2021_interval": {s: [ha(best["blocks"], piB["later_lo"][s]), ha(best["blocks"], piB["later_hi"][s])] for s in RP.LATER}},
    }
    # ------------------------------------------------------------------ SYNTHETIC sandbox
    sbx = fresh("sandbox.db", sandbox=True)
    ST.ingest(sbx, allrecs, recorded_time=RT)
    base_rank = CLI.simulate(sbx, "B_wc2021")
    unav = {"stream": "decision", "block_id": "X05", "grid_ref": "sandbox", "source": "SYNTHETIC mock constraint",
            "source_version": "sandbox", "available_stage": "B_wc2021", "availability_known": 0,
            "variable": "available_for_visit", "value": 0.0, "unit": "indicator", "quality_flag": "synthetic",
            "provenance": "SYNTHETIC sandbox demonstration", "synthetic": 1, "label": "SYNTHETIC"}
    ST.ingest(sbx, [unav], recorded_time=RT)
    con_rank = CLI.simulate(sbx, "B_wc2021")
    retract = {**unav, "value": 1.0, "supersedes": ST.evidence_id(unav), "label": "SYNTHETIC retraction"}
    ST.ingest(sbx, [retract], recorded_time=RT)
    restored = CLI.simulate(sbx, "B_wc2021")
    field = {"stream": "field", "block_id": "X06", "grid_ref": "sandbox", "source": "SYNTHETIC mock field form",
             "source_version": "sandbox", "available_stage": "B_wc2021", "availability_known": 0,
             "variable": "field_verification", "value": 1.0, "unit": "indicator", "quality_flag": "synthetic",
             "provenance": "SYNTHETIC sandbox demonstration", "synthetic": 1, "label": "SYNTHETIC"}
    ST.ingest(sbx, [field], recorded_time=RT)
    after_field = CLI.simulate(sbx, "B_wc2021")
    res["sandbox_SYNTHETIC"] = {
        "x05_unavailable": {"n_feasible": len(con_rank), "best": con_rank[0]["blocks"], "best_in": con_rank[0]["in"],
                            "best_max_loss_pct": round(con_rank[0]["max_loss_f"] * 100, 4),
                            "top5": [(r["blocks"], round(r["max_loss_f"] * 100, 4)) for r in con_rank[:5]],
                            "denominators": "original 27-block benchmark (X05 kept in the top-k denominators)"},
        "retraction_restores_exactly": [(r["blocks"], r["max_loss"]) for r in restored] == [(r["blocks"], r["max_loss"]) for r in base_rank],
        "field_status_sandbox_X06": VW.field_status(ST.derive(ST.visible(sbx, "B_wc2021")), "X06"),
        "field_status_real_X06": VW.field_status(sB, "X06"),
        "field_record_changes_ranking": [(r["blocks"], r["max_loss"]) for r in after_field] != [(r["blocks"], r["max_loss"]) for r in restored],
        "real_store_synthetic_rows": con.execute("SELECT COUNT(*) FROM evidence WHERE synthetic=1").fetchone()[0]}
    # ------------------------------------------------------------------ exports (real store only)
    exp = OUT / "export"
    if exp.exists():
        shutil.rmtree(exp)
    res["exports"] = {s: CLI.export(con, s, exp)["state_sha256"] for s in ("A_design_maps", "B_wc2021")}
    shutil.copy(ROOT / "configs/phase6_evidence_schema.json", exp / "evidence_record.schema.json")
    # example timeline for B03 (stage-by-stage)
    tl = []
    for s in ["S00_archive", "M2020-01", "M2020-06", "M2021-06", "M2022-12", "A_design_maps", "B_wc2021"]:
        bv = VW.block_view(ST.derive(ST.visible(con, s)), "B03")
        mon = [x for x in bv["streams"].get("monitoring", []) if x["variable"] == "ndvi_median"]
        last = max(mon, key=lambda x: x["obs_start"]) if mon else None
        maps = [x for x in bv["streams"].get("map", []) if x["variable"] == "crop_tree_proximity_px"]
        tl.append({"stage": s, "retrospective_labels": len(bv["streams"].get("retrospective_label", [])),
                   "monitoring_months": len(mon), "latest_month": last["obs_start"][:7] if last else None,
                   "latest_ndvi_median": last["value"] if last else None,
                   "latest_status": (last["missing_reason"] or "reported") if last else None,
                   "map_scenarios": ",".join(sorted(x["scenario"] for x in maps)) or None,
                   "planned_visit": next((x["value"] for x in bv["streams"].get("decision", [])
                                          if x["variable"] == "planned_visit_k5"), None),
                   "field_verification": bv["field_verification"]})
    pd.DataFrame(tl).to_csv(OUT / "replay_timeline_B03.csv", index=False)
    (OUT / "replay_results.json").write_text(json.dumps(res, indent=1, default=str))
    write_manifest(OUT / "replay_manifest.json", artefact="phase6_replay_and_replanning",
                   sources=[str(EV / f) for f in ORDER] + [str(ROOT / "configs/phase6_config.json")],
                   parameters={"recorded_time": RT, "shuffle_seed": 20261219, "k": 5},
                   outputs=[OUT / "replay_results.json", OUT / "partC_111_alternatives.csv", OUT / "replay_timeline_B03.csv",
                            exp / "state_A_design_maps.json", exp / "state_B_wc2021.json",
                            exp / "blocks_A_design_maps.geojson", exp / "blocks_B_wc2021.geojson",
                            exp / "evidence_record.schema.json"],
                   notes="Retrospective replay; SYNTHETIC records only in sandbox.db (never exported)")
    print(json.dumps({k: res[k] for k in ("imports", "order_invariance", "earlier_views_protected", "stage_A", "late_arrival",
                                          "correction")}, indent=1, default=str))
    print(json.dumps(res["stage_B"], indent=1, default=str)[:6000])
    print(json.dumps(res["sandbox_SYNTHETIC"], indent=1, default=str))


if __name__ == "__main__":
    main()
