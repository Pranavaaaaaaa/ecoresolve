"""Phase 7 input audit (read-only toward research data; isolated temporary stores only).

Verifies the Phase-6 inputs the application will display, reconciles the two reporting discrepancies identified by the
strategist, extends the order and cutoff checks to all 39 stages, and independently derives the decision-separation
statement. The optional strategist CSV is compared only after the derivation.
Output: data/processed/phase7/input_audit.json
Usage: python scripts/phase7_input_audit.py
"""
from __future__ import annotations

import hashlib
import json
import random
import shutil
import tempfile
import time
import zipfile
from fractions import Fraction
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
from ecoresolve.planning import regret_bounds as RB  # noqa: E402
from ecoresolve.planning import replan as RP  # noqa: E402
from ecoresolve.state import cli as CLI  # noqa: E402
from ecoresolve.state import store as ST  # noqa: E402
from ecoresolve.state import views as VW  # noqa: E402

P5 = ROOT / "data/processed/phase5"
P6 = ROOT / "data/processed/phase6"
EV = P6 / "evidence"
OUT = ROOT / "data/processed/phase7"
ORDER = ["retrospective.jsonl", "monitoring.jsonl", "map.jsonl", "decisions.jsonl", "corrections.jsonl", "late.jsonl"]
RT = "2026-12-19T00:00:00+00:00"


def sha_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def load(name):
    return [json.loads(l) for l in (EV / name).read_text(encoding="utf-8").splitlines() if l.strip()]


def pct(x):
    return round(float(x) * 100, 4)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    a: dict = {"date": "2026-12-19", "phase": "7", "nature": "input audit; read-only; isolated temporary stores"}
    t0 = time.time()

    # ---------------------------------------------------------------- 0. protected input hashes
    protected = sorted([*P6.glob("*.json"), *P6.glob("*.csv"), *EV.glob("*.jsonl"), *(P6 / "export").glob("*"),
                        ROOT / "reports/phase6/phase6_diagnostics.zip", *P5.glob("*.csv"), *P5.glob("*.json"),
                        ROOT / "configs/phase6_config.json", ROOT / "configs/phase6_evidence_schema.json"])
    a["protected_inputs"] = {str(p.relative_to(ROOT)).replace("\\", "/"): sha_file(p) for p in protected}

    # ---------------------------------------------------------------- 1. Phase-6 ZIP manifest
    with zipfile.ZipFile(ROOT / "reports/phase6/phase6_diagnostics.zip") as z:
        man = json.loads(z.read("MANIFEST.json"))
        ok = sum(hashlib.sha256(z.read(f["archive_path"])).hexdigest() == f["sha256"] for f in man["files"])
        a["phase6_zip"] = {"manifest_entries": len(man["files"]), "sha256_match": ok, "members": len(z.namelist())}
        ev_in_zip = {Path(f["archive_path"]).name: f for f in man["files"] if f["archive_path"].startswith("evidence/")}
        a["phase6_zip"]["evidence_files_match_repo"] = all(sha_file(EV / n) == f["sha256"] for n, f in ev_in_zip.items())

    # ---------------------------------------------------------------- 2. counts and reconciliation
    rows = {f: len(load(f)) for f in ORDER}
    a["evidence_rows"] = {"by_file": rows, "total": sum(rows.values()), "late_rows": rows["late.jsonl"]}
    rr = json.loads((P6 / "replay_results.json").read_text())
    imp = rr["imports"]
    attempts = sum(v["inserted"] + v["duplicate"] + v["quarantined"] for v in imp.values())
    a["reconciliation_8209"] = {
        "phase6_results_text": "seeded shuffle of all 8,209 records (reports/phase6_results.md)",
        "actual_records_shuffled": sum(rows.values()),
        "explanation": "phase6_replay.py shuffles the concatenation of the six evidence files (allrecs): 8,202 rows. "
                       "8,209 is a transcription error in the report; no code or result depends on it.",
        "real_store_import_attempts": attempts,
        "real_store_attempts_breakdown": {"inserted": sum(v["inserted"] for v in imp.values()),
                                          "duplicate": sum(v["duplicate"] for v in imp.values()),
                                          "quarantined": sum(v["quarantined"] for v in imp.values())},
        "stage_B_visible_evidence_rows": rr["snapshots"]["B_wc2021"]["n_evidence_visible"],
        "stage_B_active_facts": rr["snapshots"]["B_wc2021"]["n_facts"],
        "supersessions": rr["snapshots"]["B_wc2021"]["n_evidence_visible"] - rr["snapshots"]["B_wc2021"]["n_facts"]}

    # ---------------------------------------------------------------- 3. isolated stores: all 39 stages
    tmp = Path(tempfile.mkdtemp(prefix="p7audit_"))
    try:
        def store(name, recs):
            con = CLI.open_db(tmp / name)
            ST.ingest(con, recs, recorded_time=RT)
            return con
        allrecs = [r for f in ORDER for r in load(f)]
        con = store("intended.db", allrecs)
        order = ST.stage_order(con)
        stages = sorted(order, key=order.get)
        h_int = {s: ST.state_hash(ST.derive(ST.visible(con, s))) for s in stages}
        a["stages"] = {"n": len(stages), "first": stages[0], "last": stages[-1],
                       "months": sum(s.startswith("M") for s in stages),
                       "A_hash_matches_phase6": h_int["A_design_maps"] == rr["snapshots"]["A_design_maps"]["content_hash"],
                       "B_hash_matches_phase6": h_int["B_wc2021"] == rr["snapshots"]["B_wc2021"]["content_hash"],
                       "hashes": h_int}
        # order invariance at all 39 stages, three different seeded shuffles
        inv = {}
        for seed in (20261219, 7, 99):
            r2 = allrecs[:]
            random.Random(seed).shuffle(r2)
            c2 = store(f"shuf_{seed}.db", r2)
            inv[seed] = sum(ST.state_hash(ST.derive(ST.visible(c2, s))) == h_int[s] for s in stages)
            c2.close()
        a["order_invariance_all_stages"] = {"stages_checked": len(stages), "equal_per_seed": inv}
        # cutoff checks at every stage: withheld later inputs and perturbed later inputs
        cut = {"withheld_equal": 0, "perturbed_equal": 0, "checked": 0}
        for s in stages[:-1]:
            lim = order[s]
            early = [r for r in allrecs if order[r["available_stage"]] <= lim]
            later = [r for r in allrecs if order[r["available_stage"]] > lim]
            pert = [{**r, "value": (r["value"] + 1.0 if isinstance(r.get("value"), (int, float)) else 1.0),
                     "missing_reason": None} for r in later]
            cw = store(f"w_{lim}.db", early)
            cp = store(f"p_{lim}.db", early + pert)
            hw = ST.state_hash(ST.derive(ST.visible(cw, s)))
            hp = ST.state_hash(ST.derive(ST.visible(cp, s)))
            cut["checked"] += 1
            cut["withheld_equal"] += hw == h_int[s]
            cut["perturbed_equal"] += hp == h_int[s]
            cw.close()
            cp.close()
        cut["note"] = "every stage except the last (B_wc2021 has no later inputs)"
        a["cutoff_all_stages"] = cut
        # ---------------------------------------------------------------- 4. eligibility, ids, 111 x 6 losses
        sB = ST.derive(ST.visible(con, "B_wc2021"))
        pi = VW.planning_inputs(sB)
        blocks = sorted({f["block_id"] for f in sB["facts"] if f["block_id"] != "SET"})
        elig = {f["block_id"]: f for f in sB["facts"] if f["variable"] == "eligible"}
        a["ids"] = {"n_blocks": len(blocks), "blocks": blocks, "n_eligible": len(pi["universe"]),
                    "exclusions": {b: elig[b]["label"] for b in blocks if elig[b]["value"] != 1.0},
                    "planned_k5": pi["planned_k5"]}
        rows111 = RP.evaluate(RP.candidates(pi["planned_k5"], pi["universe"]), pi["universe"], pi["design"],
                              pi["later_lo"], pi["later_hi"], 5)
        arch = pd.read_csv(P6 / "partC_111_alternatives.csv")
        match = 0
        for r in rows111:
            ar = arch[arch["rank"] == r["rank"]].iloc[0]
            same = (ar["blocks"] == " ".join(r["blocks"]) and ar["max_loss_exact"] == str(r["max_loss"])
                    and all(abs(ar[f"{s}_pct"] - pct(r["losses"][s])) < 5e-5 for s in RP.DESIGN)
                    and all(abs(ar[f"{s}_max_pct"] - pct(r["losses"][s + "_max"])) < 5e-5 for s in RP.LATER)
                    and all(abs(ar[f"{s}_min_pct"] - pct(r["losses"][s + "_min"])) < 5e-5 for s in RP.LATER))
            match += same
        a["alternatives"] = {"n": len(rows111), "losses_per_set": 6, "rows_matching_archive": match}
        # ---------------------------------------------------------------- 5. separation statement (post hoc, new)
        sep = []
        for r in rows111:
            L = r["losses"]
            design = [L[s] for s in RP.DESIGN]
            lower = max(design + [L[s + "_min"] for s in RP.LATER])
            upper = max(design + [L[s + "_max"] for s in RP.LATER])
            sep.append({"rank": r["rank"], "blocks": " ".join(r["blocks"]), "out": r["out"], "in": r["in"],
                        "lower": lower, "upper": upper, "mean": r["mean_loss"]})
        keep = next(x for x in sep if x["out"] is None)
        swaps = [x for x in sep if x["out"] is not None]
        lo_min = min(swaps, key=lambda x: (x["lower"], x["blocks"]))
        best_cons = min(swaps, key=lambda x: (x["upper"], x["mean"], x["blocks"]))
        ties = [x for x in swaps if x["upper"] == best_cons["upper"]]
        a["separation"] = {
            "definition": "lower = max(4 exact design regrets, 2 WorldCover-2021 box-minimum regrets); "
                          "upper = max(4 exact design regrets, 2 WorldCover-2021 box-maximum regrets)",
            "keep_upper": str(keep["upper"]), "keep_upper_pct": pct(keep["upper"]),
            "keep_lower": str(keep["lower"]), "keep_lower_pct": pct(keep["lower"]),
            "smallest_swap_lower": str(lo_min["lower"]), "smallest_swap_lower_pct": pct(lo_min["lower"]),
            "smallest_swap_lower_set": lo_min["blocks"], "smallest_swap_lower_move": f"{lo_min['out']} -> {lo_min['in']}",
            "separation_pp": round((float(lo_min["lower"]) - float(keep["upper"])) * 100, 4),
            "separation_exact": str(lo_min["lower"] - keep["upper"]),
            "all_swaps_lower_exceed_keep_upper": all(x["lower"] > keep["upper"] for x in swaps),
            "best_conservative_swap": f"{best_cons['out']} -> {best_cons['in']}",
            "best_conservative_upper": str(best_cons["upper"]), "best_conservative_upper_pct": pct(best_cons["upper"]),
            "ties_on_conservative_max": [f"{x['out']} -> {x['in']}" for x in ties],
            "tie_means_pct": {f"{x['out']} -> {x['in']}": pct(x["mean"]) for x in ties},
            "worst_case_difference_pp": round((float(best_cons["upper"]) - float(keep["upper"])) * 100, 4)}
        # 2021-only preference: identified top five, its 2021 regret and original-map cost
        okk, top, info = RB.identified_topk(pi["later_lo"]["wc2021_60m"], pi["later_hi"]["wc2021_60m"], 5)
        ok2, top2, info2 = RB.identified_topk(pi["later_lo"]["wc2021_120m"], pi["later_hi"]["wc2021_120m"], 5)
        t5 = [pi["universe"][i] for i in top]
        pos = {b: i for i, b in enumerate(pi["universe"])}
        a["latest_map_only"] = {"identified_60m": okk, "identified_120m": ok2, "top5": t5,
                                "same_both_radii": top == top2,
                                "original_map_max_regret_pct": pct(max(RB.regret([pos[b] for b in t5], pi["design"][s], 5)
                                                                       for s in RP.DESIGN))}
        # ---------------------------------------------------------------- 6. X05-unavailable exercise via the engine
        sbx = tmp / "sandbox.db"
        shutil.copy(tmp / "intended.db", sbx)
        cs = ST.connect(sbx)
        unav = CLI.simulate(cs, "B_wc2021", ["X05"])
        a["x05_unavailable"] = {"n_feasible": len(unav), "top3": [(" ".join(r["blocks"]), r["max_loss"],
                                                                  round(r["mean_loss_f"] * 100, 4)) for r in unav[:3]],
                                "evidence_rows_unchanged": cs.execute("SELECT COUNT(*) FROM evidence").fetchone()[0]
                                == sum(rows.values())}
        cs.close()
        con.close()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    # ---------------------------------------------------------------- 7. 48 corrected comparisons
    ir = pd.read_csv(P6 / "partA_interval_regret.csv")
    cx = pd.read_csv(P6 / "partA_crosscheck_audit.csv")
    a["corrected_comparisons"] = {"rows": len(ir), "crosscheck_rows": len(cx), "crosscheck_agree": int((cx.status == "agree").sum())}

    # ---------------------------------------------------------------- 8. monitoring counts (from the evidence)
    mon = pd.read_csv(P6 / "monitoring_series_2020_2022.csv")
    cnt = mon.status.value_counts().to_dict()
    below = mon[mon.status == "unavailable_cohort_lt_min_n"]
    short = ["B03", "X05", "X06", "X07", "X17"]
    a["monitoring"] = {
        "block_months": len(mon), "status_counts": cnt,
        "below_cohort_threshold": len(below),
        "below_threshold_zero_cohort": int((below.n_cohort == 0).sum()),
        "below_threshold_X12": int((below.block_id == "X12").sum()),
        "zero_cohort_blocks": sorted(mon[mon.n_cohort == 0].block_id.unique()),
        "cohort_below_10_blocks": sorted(mon[mon.n_cohort < 10].block_id.unique()),
        "X12_cohort": int(mon[mon.block_id == "X12"].n_cohort.iloc[0]),
        "shortlist_reported": int(((mon.block_id.isin(short)) & (mon.status == "reported")).sum()),
        "shortlist_block_months": int(mon.block_id.isin(short).sum()),
        "X05": {"cohort": int(mon[mon.block_id == "X05"].n_cohort.iloc[0]),
                "reported": int(((mon.block_id == "X05") & (mon.status == "reported")).sum())},
        "X13": {"cohort": int(mon[mon.block_id == "X13"].n_cohort.iloc[0]),
                "rows": int((mon.block_id == "X13").sum()),
                "reported": int(((mon.block_id == "X13") & (mon.status == "reported")).sum())}}
    # months_since semantics: archived value counts back to the previous reportable month, excluding the current one
    sem = []
    for b, g in mon.groupby("block_id"):
        g = g.sort_values("month").reset_index(drop=True)
        for i in range(1, len(g)):
            if g.status[i - 1] == "reported" and pd.notna(g.months_since_last_reportable[i]):
                sem.append(int(g.months_since_last_reportable[i]) == 1)
    rep_rows = mon[mon.status == "reported"]
    a["months_since_semantics"] = {
        "rows_after_a_reportable_month_have_value_1": f"{sum(sem)}/{len(sem)}",
        "reportable_rows_with_value_0": int((rep_rows.months_since_last_reportable == 0).sum()),
        "reportable_rows_with_value_ge1": int((rep_rows.months_since_last_reportable >= 1).sum()),
        "never_reportable_rows_null": int(mon[mon.status == "unavailable_cohort_lt_min_n"].months_since_last_reportable.isna().sum()),
        "interpretation": "archived field = months back to the previous reportable month, not counting the current month; "
                          "inclusive age of the latest reportable value = 0 when the current month is reportable"}
    retro = pd.read_csv(P5 / "monitoring_context_k5.csv")
    a["retrospective"] = {"rows": len(retro), "status_counts": retro.status.value_counts().to_dict()}

    # ---------------------------------------------------------------- 9. dates metadata (strategist-supplied)
    a["source_dates"] = {
        "WorldCover 2020 v100": {"observation_period": "2020", "publication": "2021-10-20 (Zenodo record 5571936)",
                                 "publication_status": "strategist-supplied reference; not fetched offline",
                                 "project_acquisition": "2026-12-19 (Phase 5 acquisition log)", "replay_stage": "A_design_maps"},
        "WorldCover 2021 v200": {"observation_period": "2021", "publication": "2022-10-28 (Zenodo record 7254221)",
                                 "publication_status": "strategist-supplied reference; not fetched offline",
                                 "project_acquisition": "2026-12-19 (Phase 5 acquisition log)", "replay_stage": "B_wc2021"},
        "GLAD GLCLUC 2000-2020 v2": {"observation_period": "2020 map (cropland epoch 2016-2019); 2015 epoch for the cohort",
                                     "publication": "unverified", "replay_stage": "A_design_maps (2020); archive (2015 cohort)"},
        "note": "availability_known stays 0 for every record; frozen snapshots are not reordered; WorldCover year and "
                "algorithm changed together (v100 -> v200)"}

    # ---------------------------------------------------------------- 10. optional strategist CSV, compared last
    csvp = ROOT / "ECORESOLVE_Phase_6_decision_audit.csv"
    if csvp.exists():
        d = pd.read_csv(csvp)
        byset = {x["blocks"]: x for x in sep}
        agree = 0
        diffs = []
        for r in d.itertuples():
            x = byset.get(r.site_ids)
            ok = (x is not None and abs(r.six_loss_lower_bound_pct - pct(x["lower"])) < 5e-6 * 100
                  and abs(r.six_loss_upper_bound_pct - pct(x["upper"])) < 5e-6 * 100
                  and r.upper_exact_fraction == str(x["upper"]) and int(r.rank) == x["rank"])
            agree += ok
            if not ok:
                diffs.append(r.site_ids)
        a["strategist_csv_crosscheck"] = {"rows": len(d), "agree": agree, "differ": diffs,
                                          "used_by_application": False}
    a["seconds"] = round(time.time() - t0, 1)
    a["protected_inputs_unchanged"] = all(sha_file(ROOT / p) == h for p, h in a["protected_inputs"].items())
    (OUT / "input_audit.json").write_text(json.dumps(a, indent=1, default=str))
    show = {k: v for k, v in a.items() if k not in ("protected_inputs",)}
    show["stages"] = {k: v for k, v in a["stages"].items() if k != "hashes"}
    print(json.dumps(show, indent=1, default=str))


if __name__ == "__main__":
    main()
