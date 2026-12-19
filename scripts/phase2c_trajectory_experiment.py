"""Phase-2C bounded trajectory experiment (research/phase2c_protocol.md section 3): ONE model family (TM), ONE pass.

Stage 1 (SYNTHETIC scorecard): 14 frozen scenarios x 5 independent repetitions x 60 simulated blocks, on REAL valid
masks drawn from all three development groups (data/intermediate/phase2c/masks_*.npz). Seeds 20261219 + 1000*s + rep.
Blocks are grouped into 10 events of 6 (event-level T_ref ~ U{2..8}, block T_ref = event T_ref + U{-1,0,1}, >= 1).
Stage 2 (REAL, development only, run once after stage 1): TM and C0 on every block x analysis window (drought and placebo).
Acceptance / failure rules: protocol section 3.3 (evaluated here mechanically, written to the scorecard).
Outputs: reports/phase2c/trajectory_scorecard.csv, trajectory_acceptance.json, trajectory_real_calls.csv,
         data/intermediate/phase2c/trajectory_sim_blocks.parquet
Usage: python scripts/phase2c_trajectory_experiment.py [--stage sim|real|all] [--jobs 8]
"""
from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from ecoresolve.recovery.trajectory import SCENARIOS, ar1_params, c0_block, event_fit, fit_block, simulate_block

ROOT = Path(__file__).resolve().parents[1]
INT = ROOT / "data" / "intermediate" / "phase2c"
REP = ROOT / "reports" / "phase2c"
MAN = json.loads((ROOT / "configs" / "phase2c_split_manifest.json").read_text(encoding="utf-8"))["trajectory_experiment"]
REL_LO = -108
REQUIRED_NULL = ["S0", "S_uneq", "S_delay", "S_linear", "S_recur"]
CORE = ["S0", "Sp2", "Sm2", "Sp4", "Sm4", "S_uneq"]


def load_masks():
    blocks = pd.concat([pd.read_csv(ROOT / "data/processed/benchmark/pilot_blocks.csv").assign(region="dev_eastern_dry")[["block_id", "region"]],
                        pd.read_csv(ROOT / "data/processed/benchmark_v2/expansion_blocks.csv")[["block_id", "region"]]])
    out = {r: [] for r in blocks.region.unique()}
    for _, b in blocks.iterrows():
        z = np.load(INT / f"masks_{b.block_id}.npz")
        for k in z.files:
            ep, kind, on, fu = k.split("__")
            on, fu = int(on), int(fu)
            if fu < 12:
                continue
            m = z[k][: fu - REL_LO + 1]
            if m[-(fu + 1):].mean() < 0.05:
                continue
            out[b.region].append((m, on, fu))
    return out


MASKS = None


def ref_ar(rel, mG, mM, onset_rel, excl=None):
    sel = (rel < onset_rel) & (rel >= onset_rel - 96)
    if excl is not None:
        sel &= ~excl
    return ar1_params(np.where(sel, mG, np.nan)[sel], np.where(sel, mM, np.nan)[sel])


def run_blocks(blocks, rng, B):
    """blocks: list of dict(event, rel, mG, mM, n, onset_rel, fu_rel, [excl]). Returns list of result dicts."""
    out = []
    by_ev = {}
    for b in blocks:
        by_ev.setdefault(b["event"], []).append(b)
    for ev, bl in by_ev.items():
        ars = [ref_ar(b["rel"], b["mG"], b["mM"], b["onset_rel"], b.get("excl")) for b in bl]
        sig = (float(np.median([a["G"][1] for a in ars])), float(np.median([a["M"][1] for a in ars])))
        posts = []
        for b in bl:
            p = b["rel"] >= 0
            posts.append((b["rel"][p].astype(float), b["mG"][p], b["mM"][p], b["n"][p].astype(float)))
        ok = [s for s in posts if np.isfinite(s[1]).sum() >= 4 and np.isfinite(s[2]).sum() >= 4]
        evt = event_fit(ok, sig) if ok else None
        for b, a, s in zip(bl, ars, posts):
            r = {k: b[k] for k in b if k not in ("rel", "mG", "mM", "n", "excl")}
            if evt is None:
                r.update(status="abstain_fit_failed", call="none")
            else:
                res = fit_block(*s, evt, a, rng, B=B)
                r.update(status=res.status, call=res.call, D_point=res.D_point, D_med=res.D_med, D_q05=res.D_q05, D_q95=res.D_q95,
                         share_inf=res.share_inf, T_G=res.T_G, T_M=res.T_M,
                         A_G=res.theta.get("G", {}).get("A", np.nan), A_M=res.theta.get("M", {}).get("A", np.nan))
            st, lo, hi, call = c0_block(b["rel"], b["mG"], b["mM"], b["onset_rel"], b["fu_rel"])
            r.update(c0_status=st, c0_lo=lo, c0_hi=hi, c0_call=call)
            out.append(r)
    return out


def sim_task(args):
    s_idx, name, rep = args
    global MASKS
    if MASKS is None:
        MASKS = load_masks()
    rng = np.random.default_rng(MAN["simulator_seed_base"] + 1000 * s_idx + rep)
    regions = sorted(MASKS)
    blocks = []
    nb = MAN["blocks_per_scenario_per_rep"]
    for e in range(nb // 6):
        T_ev = int(rng.integers(2, 9))
        for k in range(6):
            reg = regions[(e * 6 + k) % len(regions)]
            m, on, fu = MASKS[reg][int(rng.integers(len(MASKS[reg])))]
            pix = rng.choice(m.shape[1], MAN["pixels_per_sim_block"], replace=m.shape[1] < MAN["pixels_per_sim_block"])
            T_b = max(1, T_ev + int(rng.integers(-1, 2)))
            sim = simulate_block(rng, m[:, pix], on, fu, REL_LO, SCENARIOS[name], T_b)
            blocks.append(dict(event=f"{name}|{rep}|{e}", scenario=name, rep=rep, region=reg, onset_rel=on, fu_rel=fu, T_ref=T_b,
                               truth_D=sim["truth_D"], truth_TG=sim["truth_TG"], truth_TM=sim["truth_TM"],
                               rel=sim["rel"], mG=sim["mG"], mM=sim["mM"], n=sim["n"]))
    return run_blocks(blocks, rng, MAN["bootstrap_reps"])


def metrics(d, method):
    """Per-rep metrics for one scenario and method (TM or C0); rates over ALL blocks (abstention = no call)."""
    if method == "TM":
        call, abst = d.call, ~d.status.eq("ok")
        lo, hi, pt = d.D_q05, d.D_q95, d.D_point
    else:
        call, abst = d.c0_call, ~d.c0_status.eq("ok")
        lo, hi, pt = d.c0_lo, d.c0_hi, (d.c0_lo + d.c0_hi) / 2
    D = d.truth_D
    small = D.abs() < 2  # NaN (both non-recovering) -> False here, handled below
    null_like = small | D.isna()
    pos, neg = D >= 2, D <= -2
    called = call.ne("none")
    fin = np.isfinite(D) & ~abst & np.isfinite(lo) & np.isfinite(hi)
    return {
        "blocks": len(d), "abstention": abst.mean(),
        "false_alarm": called[null_like].mean() if null_like.any() else np.nan,
        "sensitivity": (((call == "moisture_later") & pos) | ((call == "greenness_later") & neg))[pos | neg].mean() if (pos | neg).any() else np.nan,
        "wrong_direction": (((call == "greenness_later") & pos) | ((call == "moisture_later") & neg))[pos | neg].mean() if (pos | neg).any() else np.nan,
        "coverage": ((lo <= D) & (D <= hi))[fin].mean() if fin.any() else np.nan,
        "width": (hi - lo)[fin].median() if fin.any() else np.nan,
        "bias": (pt - D)[fin].mean() if fin.any() else np.nan,
        "truth_absD_lt2_share": small.mean(), "truth_D_mean": D[np.isfinite(D)].mean() if np.isfinite(D).any() else np.nan,
    }


def scorecard(sim):
    rows = []
    for (sc, m), g in [((s, m), sim[sim.scenario == s]) for s in SCENARIOS for m in ("TM", "C0")]:
        per = pd.DataFrame([metrics(gg, m) for _, gg in g.groupby("rep")])
        r = {"scenario": sc, "method": m, "reps": len(per)}
        for c in per.columns:
            r[c] = per[c].mean()
            r[c + "_mcse"] = per[c].std(ddof=1) / np.sqrt(len(per)) if len(per) > 1 else np.nan
        rows.append(r)
    return pd.DataFrame(rows)


def acceptance(card, real_placebo_rate, method="TM"):
    c = card[card.method == method].set_index("scenario")
    rules = {
        "1 false alarm <= 0.10 in S0, S_uneq, S_delay, S_linear, S_recur": {s: round(c.loc[s, "false_alarm"], 3) for s in REQUIRED_NULL},
        "2 sensitivity >= 0.50 (Sp4, Sm4) and >= 0.25 (Sp2, Sm2)": {s: round(c.loc[s, "sensitivity"], 3) for s in ("Sp4", "Sm4", "Sp2", "Sm2")},
        "3 coverage >= 0.80 (core)": {s: round(c.loc[s, "coverage"], 3) for s in CORE},
        "4 abstention <= 0.40 (core)": {s: round(c.loc[s, "abstention"], 3) for s in CORE},
        "5 |bias| <= 1 month (core)": {s: round(c.loc[s, "bias"], 3) for s in CORE},
        "6 real matched-placebo call rate <= 0.10": real_placebo_rate,
    }
    passed = {
        "1": all(v <= 0.10 for v in rules[list(rules)[0]].values()),
        "2": all(rules[list(rules)[1]][s] >= 0.5 for s in ("Sp4", "Sm4")) and all(rules[list(rules)[1]][s] >= 0.25 for s in ("Sp2", "Sm2")),
        "3": all((v >= 0.80) for v in rules[list(rules)[2]].values() if np.isfinite(v)) and all(np.isfinite(v) for v in rules[list(rules)[2]].values()),
        "4": all(v <= 0.40 for v in rules[list(rules)[3]].values()),
        "5": all(np.isfinite(v) and abs(v) <= 1 for v in rules[list(rules)[4]].values()),
        "6": (real_placebo_rate is not None) and real_placebo_rate <= 0.10,
    }
    return {"method": method, "rules": rules, "passed": passed, "verdict": "ACCEPTED for a future phase" if all(passed.values()) else "FAILED (archived)"}


def real_stage(jobs):
    ser = pd.read_parquet(INT / "block_mean_series.parquet")
    ser = ser[ser.fu_rel >= 12]
    rng = np.random.default_rng(MAN["simulator_seed_base"] + 999_999)
    blocks = []
    for (bid, reg, ep, kind), g in ser.groupby(["block_id", "region", "episode_id", "kind"]):
        g = g.sort_values("rel")
        ok = g.n_valid >= 0.3 * g.n_p0
        if g.n_p0.iloc[0] < 50:
            continue
        blocks.append(dict(event=f"{reg}|{ep}|{kind}", block_id=bid, region=reg, episode_id=ep, kind=kind,
                           onset_rel=int(g.onset_rel.iloc[0]), fu_rel=int(g.fu_rel.iloc[0]), rel=g.rel.to_numpy(),
                           mG=np.where(ok, g.mG, np.nan), mM=np.where(ok, g.mM, np.nan), n=g.n_valid.to_numpy(),
                           excl=g.excluded_ref.to_numpy()))
    res = pd.DataFrame(run_blocks(blocks, rng, MAN["bootstrap_reps"]))
    pairs = pd.read_csv(REP / "matched_pairs_M0.csv")
    matched = set(zip(pairs.block_id, pairs.placebo))
    res["matched_placebo"] = [(r.kind == "placebo") and ((r.block_id, r.episode_id) in matched) for r in res.itertuples()]
    res.to_csv(REP / "trajectory_real_calls.csv", index=False)
    summ = {}
    for lab, sel in (("drought", res.kind == "drought"), ("placebo_all", res.kind == "placebo"), ("placebo_matched", res.matched_placebo)):
        d = res[sel]
        summ[lab] = {"blocks": int(len(d)), "TM_abstain": float((d.status != "ok").mean()), "TM_call_rate": float((d.call != "none").mean()),
                     "TM_moisture_later": int((d.call == "moisture_later").sum()), "TM_greenness_later": int((d.call == "greenness_later").sum()),
                     "C0_abstain": float((d.c0_status != "ok").mean()), "C0_call_rate": float((d.c0_call != "none").mean()),
                     "TM_abstain_reasons": d.status.value_counts().to_dict()}
    return res, summ


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", default="all")
    ap.add_argument("--jobs", type=int, default=8)
    a = ap.parse_args()
    if a.stage in ("sim", "all"):
        tasks = [(i, s, r) for i, s in enumerate(SCENARIOS) for r in range(MAN["repetitions"])]
        rows = []
        with ProcessPoolExecutor(a.jobs) as ex:
            for out in ex.map(sim_task, tasks):
                rows += out
        sim = pd.DataFrame(rows)
        sim.to_parquet(INT / "trajectory_sim_blocks.parquet")
        card = scorecard(sim)
        card.to_csv(REP / "trajectory_scorecard.csv", index=False)
        print(card.round(3).to_string())
    if a.stage in ("real", "all"):
        card = pd.read_csv(REP / "trajectory_scorecard.csv")
        res, summ = real_stage(a.jobs)
        acc = {"TM": acceptance(card, summ["placebo_matched"]["TM_call_rate"], "TM"),
               "C0": acceptance(card, summ["placebo_matched"]["C0_call_rate"], "C0"), "real": summ}
        (REP / "trajectory_acceptance.json").write_text(json.dumps(acc, indent=1, default=float), encoding="utf-8")
        print(json.dumps(acc, indent=1, default=float))
    return 0


if __name__ == "__main__":
    sys.exit(main())
