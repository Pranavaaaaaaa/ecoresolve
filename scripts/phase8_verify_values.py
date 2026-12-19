"""Phase 8: read-only verification of the research values shown and exported by the application.

Three independent sources are compared; nothing is written except the report:
  (1) the archived Phase-6 evidence (data/processed/phase6/partC_111_alternatives.csv, Phase-7 input audit),
  (2) a recomputation with the research library (ecoresolve.planning) from the per-block pixel counts in the app
      bundle that the browser reads, and
  (3) the app bundle itself and the CSV files actually downloaded by the browser tests.
A disagreement is reported as such; no reference value is adjusted to fit the application.
Usage: python scripts/phase8_verify_values.py <dir with downloaded CSVs> <output json>
"""
from __future__ import annotations

import csv
import io
import json
import sys
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from ecoresolve.planning import regret_bounds as RB  # noqa: E402
from ecoresolve.planning import replan as RP  # noqa: E402

APP = ROOT / "app/data"
CHECKS: list[dict] = []


def check(name: str, expected, observed, ok: bool | None = None, source: str = "") -> None:
    ok = (expected == observed) if ok is None else ok
    CHECKS.append({"check": name, "expected": expected, "observed": observed, "ok": bool(ok), "source": source})
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"  expected {expected!r} observed {observed!r}"))


def pct(x) -> float:
    return round(float(x) * 100, 4)


def load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def read_csv(p: Path):
    txt = p.read_text(encoding="utf-8")
    lines = txt.splitlines()
    meta = [l for l in lines if l.startswith("#")]
    rows = list(csv.DictReader(io.StringIO("\n".join(l for l in lines if l and not l.startswith("#")))))
    return meta, rows


def main(csv_dir: Path, out: Path) -> None:
    base = load(APP / "base.json")
    B = load(APP / "stages/B_wc2021.json")
    A = load(APP / "stages/A_design_maps.json")
    audit = load(ROOT / "data/processed/phase7/input_audit.json")
    d, dz = B["decision"], B["design"]
    # ------------------------------------------------------------------ 111 plans, recomputed with the research library
    U = d["universe"]
    design = {s: [dz["blocks"][b]["maps"][s]["px"] for b in U] for s in RP.DESIGN}
    lo = {s: [d["wc2021_blocks"][b][s]["lo_px"] for b in U] for s in RP.LATER}
    hi = {s: [d["wc2021_blocks"][b][s]["hi_px"] for b in U] for s in RP.LATER}
    rows = RP.evaluate(RP.candidates(d["kept_plan"], U), U, design, lo, hi, 5)
    arch = {int(r["rank"]): r for r in csv.DictReader(open(ROOT / "data/processed/phase6/partC_111_alternatives.csv", encoding="utf-8"))}
    app = {a["rank"]: a for a in d["alternatives"]}
    check("111 plans recomputed (keep + 110 single swaps)", 111, len(rows))
    check("swaps among the 110", 110, sum(1 for r in rows if r["out"] is not None))
    mism_arch, mism_app = [], []
    for r in rows:
        ar, ap = arch[r["rank"]], app[r["rank"]]
        same_a = (ar["blocks"] == " ".join(r["blocks"]) and ar["max_loss_exact"] == str(r["max_loss"])
                  and all(abs(float(ar[f"{s}_pct"]) - pct(r["losses"][s])) < 5e-5 for s in RP.DESIGN)
                  and all(abs(float(ar[f"{s}_{m}_pct"]) - pct(r["losses"][f"{s}_{m}"])) < 5e-5 for s in RP.LATER for m in ("min", "max")))
        F = Fraction  # compare fraction values ("0/1" in the bundle equals Fraction(0)), never rounded floats
        same_b = (ap["blocks"] == r["blocks"] and F(ap["max_loss"]["exact"]) == r["max_loss"]
                  and all(F(ap["design"][s]["exact"]) == r["losses"][s] for s in RP.DESIGN)
                  and all(F(ap["later"][s]["min"]["exact"]) == r["losses"][s + "_min"] and F(ap["later"][s]["max"]["exact"]) == r["losses"][s + "_max"] for s in RP.LATER))
        if not same_a:
            mism_arch.append(r["rank"])
        if not same_b:
            mism_app.append(r["rank"])
    check("ranks, blocks, six losses and worst case: recomputation = Phase-6 archive (111/111)", [], mism_arch)
    check("ranks, blocks, six exact losses and worst case: recomputation = app bundle (111/111)", [], mism_app)
    keep, best = rows[0], rows[1]
    check("keep worst case (exact)", "259/2074", str(keep["max_loss"]))
    check("keep worst case (%)", 12.49, round(float(keep["max_loss"]) * 100, 2))
    check("best conservative swap", "X05 -> X13", f"{best['out']} -> {best['in']}")
    check("best swap worst case (exact)", "31/199", str(best["max_loss"]))
    check("best swap worst case (%)", 15.58, round(float(best["max_loss"]) * 100, 2))
    check("difference (pp, 2 dp)", 3.09, round(float(best["max_loss"] - keep["max_loss"]) * 100, 2))
    tie = [r for r in rows[1:] if r["max_loss"] == best["max_loss"]]
    check("tie on the maximum: X05 -> X13 and X05 -> X14", ["X05 -> X13", "X05 -> X14"], [f"{r['out']} -> {r['in']}" for r in tie])
    check("tie broken by the mean (X13 lower mean than X14)", True, tie[0]["mean_loss"] < tie[1]["mean_loss"],
          ok=tie[0]["in"] == "X13" and tie[0]["mean_loss"] < tie[1]["mean_loss"])
    check("tie means (%), X13 vs X14", [9.58, 11.68], [round(float(t["mean_loss"]) * 100, 2) for t in tie])
    check("app decision.difference_pp", 3.0899, round(d["difference_pp"], 4))
    # ------------------------------------------------------------------ post-hoc separation bound
    def bounds(r):
        L = r["losses"]
        dsg = [L[s] for s in RP.DESIGN]
        return max(dsg + [L[s + "_min"] for s in RP.LATER]), max(dsg + [L[s + "_max"] for s in RP.LATER])
    kl, ku = bounds(keep)
    swaps = [(bounds(r)[0], r) for r in rows if r["out"] is not None]
    lmin, rmin = min(swaps, key=lambda x: (x[0], " ".join(x[1]["blocks"])))
    check("keep upper bound", "259/2074", str(ku))
    check("lowest one-swap lower bound", "649/4276", str(lmin))
    check("separation comparator", "X05 -> X16", f"{rmin['out']} -> {rmin['in']}")
    check("separation (pp, 2 dp)", 2.69, round(float(lmin - ku) * 100, 2))
    check("every swap's lower bound exceeds keep's upper bound", True, all(l > ku for l, _ in swaps))
    check("app separation values", ["649/4276", "259/2074"], [d["separation"]["smallest_swap_lower"]["exact"], d["separation"]["keep_upper"]["exact"]])
    # ------------------------------------------------------------------ latest-only and simulation
    okk, top, _ = RB.identified_topk(lo["wc2021_60m"], hi["wc2021_60m"], 5)
    check("2021-only top five (identified)", ["B03", "X06", "X07", "X13", "X17"], [U[i] for i in top], ok=okk and [U[i] for i in top] == ["B03", "X06", "X07", "X13", "X17"])
    check("app 2021-only top five", ["B03", "X06", "X07", "X13", "X17"], d["latest_map_only"]["top5"])
    sim = d["x05_unavailable"]
    check("X05 unavailable: feasible replacements", 22, len(sim))
    check("X05 unavailable: top two tie on 31/199, X13 first", ["X13", "X14", "31/199", "31/199"], [sim[0]["in"], sim[1]["in"], sim[0]["max_loss"]["exact"], sim[1]["max_loss"]["exact"]])
    # ------------------------------------------------------------------ stages, footprints, exclusions
    check("replay stages", 39, len(base["stages"]))
    check("stage order: archive, 36 months, A, B", ["S00_archive", "M2020-01", "M2022-12", "A_design_maps", "B_wc2021"],
          [base["stages"][i]["id"] for i in (0, 1, 36, 37, 38)])
    sq = [b for b in base["blocks"] if len(b["polygon_utm"]) >= 4 and abs(b["polygon_utm"][2][0] - b["polygon_utm"][0][0]) == 1920 and abs(b["polygon_utm"][2][1] - b["polygon_utm"][0][1]) == 1920]
    check("31 footprints, each a 1,920 m square", 31, len(sq))
    exc = {b: v["exclusion"] for b, v in dz["blocks"].items() if not v["eligible"]}
    check("four exclusions with codes", audit["ids"]["exclusions"], exc)
    check("27 eligible", 27, sum(1 for v in dz["blocks"].values() if v["eligible"]))
    hashes = {s["id"]: load(APP / f"stages/{s['id']}.json")["stage"]["snapshot_hash"] for s in base["stages"]}
    check("39 stage hashes = Phase-7 audit", audit["stages"]["hashes"], hashes)
    # ------------------------------------------------------------------ monitoring
    mon = B["monitoring"]
    allr = [r for rs in mon.values() for r in rs]
    st = {}
    for r in allr:
        st[r["status"]] = st.get(r["status"], 0) + 1
    check("monitoring rows", 1116, len(allr))
    check("reportable block-months", 822, st.get("reported"))
    check("below the cohort threshold", 180, st.get("unavailable_cohort_lt_min_n"))
    check("otherwise suppressed", 114, st.get("suppressed_valid_lt_min_n"))
    zero = sorted(b for b, rs in mon.items() if rs and rs[0]["n_cohort"] == 0)
    check("zero-cohort blocks", ["X04", "X13", "X14", "X15"], zero)
    check("X12 cohort pixels", 9, mon["X12"][0]["n_cohort"])
    sl = [r for b in d["kept_plan"] for r in mon[b]]
    check("shortlist reportable / visible", "160/180", f"{sum(r['status'] == 'reported' for r in sl)}/{len(sl)}")
    bad_age = [(b, r["month"]) for b, rs in mon.items() for r in rs
               if (r["status"] == "reported") != (r["age_of_latest_reportable"] == 0)
               or (r["status"] != "reported" and r["age_of_latest_reportable"] != r["months_since_previous_reportable"])]
    check("age fields: age 0 exactly when reportable; otherwise age = months since previous reportable", [], bad_age[:5])
    gaps = [r for r in allr if r["status"] != "reported" and (r["ndvi"] is not None or r["z_ndvi"] is not None)]
    check("gaps carry no values (non-reportable rows have no NDVI/anomaly)", 0, len(gaps))
    retro = B["retrospective"]
    check("retrospective labels (separate stream): total and reported", [37, 10], [len(retro), sum(r["status"] == "reported" for r in retro)])
    m5, m6 = load(APP / "stages/M2021-05.json"), load(APP / "stages/M2021-06.json")
    b03_5 = [r for r in m5["monitoring"].get("B03", []) if r["month"] == "2021-06"]
    b03_6 = [r for r in m6["monitoring"].get("B03", []) if r["month"] == "2021-06"]
    check("B03 June 2021: absent at M2021-05, present at M2021-06", [0, 1], [len(b03_5), len(b03_6)])
    check("late arrival record visible only from M2021-06", [False, True], ["late_arrival" in m5 and m5["late_arrival"] is not None, bool(m6.get("late_arrival"))])
    # ------------------------------------------------------------------ downloaded CSVs (browser)
    def find(pat):
        f = sorted(csv_dir.glob(pat))
        return f[0] if f else None
    f = find("*seq1_latest.csv")
    if f:
        meta, rws = read_csv(f)
        sel = [r["rank"] for r in rws if r["is_selected"] == "true"]
        check("CSV (rank 5 -> 2021-only): is_selected marks rank 2 only", ["2"], sel, source=f.name)
        bad = [r["rank"] for r in rws if r["worst_case_regret_exact"] != app[int(r["rank"])]["max_loss"]["exact"]]
        check("CSV % export: 111 rows, exact worst cases equal the bundle", [111, []], [len(rws), bad], source=f.name)
    f = find("*seq3_hectares.csv")
    if f:
        meta, rws = read_csv(f)
        PXHA = Fraction(9, 100)
        badha = []
        for r in rws:
            blocks = r["blocks"].split()
            for s in RP.DESIGN:
                v = sum(dz["blocks"][b]["maps"][s]["px"] for b in blocks) * PXHA
                if f"{float(v):.2f}" != r[f"{s}_plan_area_ha"]:
                    badha.append((r["rank"], s))
            for s in RP.LATER:
                vlo = sum(d["wc2021_blocks"][b][s]["lo_px"] for b in blocks) * PXHA
                vhi = sum(d["wc2021_blocks"][b][s]["hi_px"] for b in blocks) * PXHA
                if f"{float(vlo):.2f}" != r[f"{s}_plan_area_min_ha"] or f"{float(vhi):.2f}" != r[f"{s}_plan_area_max_ha"]:
                    badha.append((r["rank"], s))
        check("CSV hectare export: every plan area = pixel sum × 0.09 ha from the evidence", [], badha[:5], source=f.name)
        check("CSV hectare export: unit line present; percentage columns are named *_regret_pct", True,
              any("units: hectares" in m for m in meta) and all(c.endswith("_ha") or "regret" in c or c in ("rank", "blocks", "out", "in", "is_kept_plan", "is_selected", "limiting_scenario") for c in rws[0].keys()), source=f.name)
    rep = {"date": "2026-12-19", "nature": "read-only comparison; no reference value altered", "passed": sum(c["ok"] for c in CHECKS), "total": len(CHECKS), "checks": CHECKS}
    out.write_text(json.dumps(rep, indent=1, default=str), encoding="utf-8")
    print(f"{rep['passed']}/{rep['total']} value checks passed")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
