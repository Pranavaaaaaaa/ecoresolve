"""Phase-2C conditional block-level hindcast (research/phase2c_protocol.md section 4). EXPLORATORY, development only.

Question: among pre-existing tall-tree pixels (GLCLUC epoch <= onset-1), impacted in both indices and under observation
without confirmed JOINT spectral recovery at issue time, what fraction first meets a sustained joint recovery criterion
within 6 months (target months issue .. issue+5)? Issue = IMD (1951-2000 reference) regional episode end + 4 months.

Steps: (1) preconditions P-a..P-f (any failure -> stop, write the failed checks, no forecasting); (2) block x event
labels with lower/upper/mid fractions and selection losses; (3) H0 (training-only event-balanced rate) and H1 (ridge
binomial logistic, lambda = 1, 3 standardised features) under forward chaining by cluster; LOCO as a separate
diagnostic; (4) ranking stability under lower/upper/mid labels and leave-one-test-event-out.
Sensitivity: data variant 'jensen' (published coefficients, no locally fitted offset: the local offset was estimated
from 2013-2022 pairs, i.e. partly after early issue dates).
Outputs: reports/phase2c/hindcast_*.csv, hindcast_summary.json
Usage: python scripts/phase2c_hindcast.py [--variant jensen_offset|jensen] [--jobs 8]
"""
from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
REP = ROOT / "reports" / "phase2c"
MAN = json.loads((ROOT / "configs" / "phase2c_split_manifest.json").read_text(encoding="utf-8"))
LOCK = pd.Timestamp(MAN["temporal_lock"]["vegetation_outcomes_sealed_from"])
HC = MAN["hindcast"]
MIN_N = 10
STRATA_RUN = {"tall_tree": "tree_tall", "mixed_shortveg_dense": "shortveg_dense"}


def eligible_events(man=MAN) -> pd.DataFrame:
    ev = pd.DataFrame(man["hindcast"]["episodes"])
    ev = ev[ev.status == "eligible"].copy()
    for c in ("onset", "end", "issue", "horizon_last_month", "confirmation_last_month"):
        ev[c] = pd.to_datetime(ev[c])
    return ev.reset_index(drop=True)


def forward_folds(ev):
    order = list(ev.groupby("cluster_id").issue.min().sort_values().index)
    folds = []
    for c in order[1:]:
        t_issue = ev[ev.cluster_id == c].issue.min()
        tr = ev[(ev.cluster_id != c) & (ev.confirmation_last_month < t_issue)]
        folds.append({"test": c, "train": sorted(tr.cluster_id.unique()), "train_events": list(tr.region + "|" + tr.episode_id)})
    return folds


def loco_folds(ev):
    return [{"test": c, "train": sorted(set(ev.cluster_id) - {c})} for c in sorted(ev.cluster_id.unique())]


def preconditions(ev):
    import subprocess
    chk = {}
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "tests/test_endpoints.py", "tests/test_trajectory.py", "-p", "no:cacheprovider"],
                       cwd=ROOT, capture_output=True, text=True)
    chk["P-a/P-c row reconciliation + gap-handling + cutoff tests pass"] = r.returncode == 0
    chk["P-d no confirmation month >= lock"] = bool((ev.confirmation_last_month < LOCK).all())
    chk["P-e trigger IMD 1951-2000 and all issues >= 2001-01"] = bool(HC["trigger_product"].startswith("imd_ref1951_2000") and (ev.issue >= "2001-01-01").all())
    ok = True
    for f in forward_folds(ev):
        t_issue = ev[ev.cluster_id == f["test"]].issue.min()
        ok &= bool((ev[ev.region.add("|").add(ev.episode_id).isin(f["train_events"])].confirmation_last_month < t_issue).all())
    chk["P-f fold isolation (training labels confirmed before test issue)"] = ok
    return chk


# --------------------------------------------------------------------------------------------- labels
def block_event(args):
    import revised_h1a_analysis as H
    from ecoresolve.drought.regional import episodes_from_fraction
    from ecoresolve.recovery.baseline import anomalies, episode_baseline
    from ecoresolve.recovery.endpoints import horizon_label, issue_state

    bid, region, evs, variant, check_cutoff = args
    frac = pd.read_parquet(ROOT / "data/processed/expansion/drought_fraction_by_unit.parquet")[f"imd_ref1951_2000|{region}"]
    allep = episodes_from_fraction(frac.loc["1990":], 0.5, 2, 2)
    dates, plat, d, gl = H.load_block(bid)
    comp_all = H.composites(dates, plat, d)[variant]
    out, cut = [], []
    for e in evs:
        onset, issue = H.midx(e["onset"]), H.midx(e["issue"])
        conf = H.midx(e["confirmation_last_month"])
        assert conf < len(H.MONTHS)
        excl = np.zeros(len(H.MONTHS), bool)
        for _, a in allep.iterrows():
            if a.onset < pd.Timestamp(e["onset"]):
                excl[max(H.midx(a.onset), 0):max(min(H.midx(a.end) + 13, len(H.MONTHS)), 0)] = True

        def zs(comp):
            g, m, n = comp
            res = []
            for x in (g, m):
                c, s, _ = episode_baseline(x, H.MONTHS, onset, 8, excl, 4, 0.02, False)
                res.append((anomalies(x, H.MONTHS, c, s), np.isfinite(c).sum(0)))
            return res[0][0], res[1][0], np.minimum(res[0][1], res[1][1])

        zG, zM, nb = zs(comp_all)
        yr = pd.Timestamp(e["onset"]).year
        ci = max([i for i, y in enumerate(H.EPOCHS) if y <= max(yr - 1, 2000)])
        st = H.stratum_of(gl[ci])
        nxt = H.stratum_of(gl[min(ci + 1, len(H.EPOCHS) - 1)])
        competing = np.isin(nxt, ["cropland", "built"])
        t = np.arange(len(H.MONTHS))
        # cutoff-invariance check: rebuild everything from scenes dated before the issue month only
        if check_cutoff:
            keep = dates < H.MONTHS[issue]
            cG, cM, cnb = zs(H.composites(dates[keep], plat[keep], d[keep])[variant])
        for sname, scode in STRATA_RUN.items():
            px = np.flatnonzero((st == scode) & (nb >= 9))
            loss = {"P0_stratum_pixels": int((st == scode).sum()), "baseline_ok": len(px)}
            reasons, labels, feats = {}, [], []
            for j in px:
                s = issue_state(t, zG[:, j], zM[:, j], onset, issue)
                if check_cutoff and sname == "tall_tree":
                    s2 = issue_state(t[:issue], cG[:issue, j], cM[:issue, j], onset, issue)
                    same = (s.in_risk_set == s2.in_risk_set) and (not s.in_risk_set or (np.isclose(s.zG_last, s2.zG_last) and np.isclose(s.zM_last, s2.zM_last)))
                    cut.append(bool(same and cnb[j] == nb[j]))
                if not s.in_risk_set:
                    reasons[s.reason] = reasons.get(s.reason, 0) + 1
                    continue
                if competing[j]:
                    reasons["competing change (next-epoch cropland/built)"] = reasons.get("competing change (next-epoch cropland/built)", 0) + 1
                    continue
                lim = conf + 1
                lab = horizon_label(t[:lim], zG[:lim, j], zM[:lim, j], issue, HC["horizon_months"], persistence=HC["persistence"], max_gap=HC["max_gap_months"])
                lg = horizon_label(t[:lim], zG[:lim, j], zM[:lim, j], issue, HC["horizon_months"], joint=False, index="G")
                lm = horizon_label(t[:lim], zG[:lim, j], zM[:lim, j], issue, HC["horizon_months"], joint=False, index="M")
                labels.append((lab[0], lg[0], lm[0]))
                feats.append((s.zG_last, s.zM_last))
            row = {"block_id": bid, "region": region, "episode_id": e["episode_id"], "cluster_id": e["cluster_id"], "stratum": sname,
                   "issue": str(pd.Timestamp(e["issue"]).date()), **loss, **{f"lost: {k}": v for k, v in reasons.items()}}
            from ecoresolve.recovery.endpoints import block_fractions
            for k, nm in enumerate(("joint", "G_only", "M_only")):
                f = block_fractions([lb[k] for lb in labels])
                row.update({f"{nm}_{kk}": vv for kk, vv in f.items()})
            row["feat_zG"] = float(np.mean([f_[0] for f_ in feats])) if feats else np.nan
            row["feat_zM"] = float(np.mean([f_[1] for f_ in feats])) if feats else np.nan
            out.append(row)
    return out, cut


# --------------------------------------------------------------------------------------------- models
def h0(train):
    return train.groupby(["region", "episode_id"]).joint_mid.mean().mean()


def fit_h1(train, feats, lam=1.0):
    X = train[feats].to_numpy(float)
    mu, sd = X.mean(0), X.std(0)
    sd[sd == 0] = 1
    Z = (X - mu) / sd
    y, w = train.joint_mid.to_numpy(float), train.joint_n.to_numpy(float)
    w = w / w.mean()

    def nll(b):
        eta = b[0] + Z @ b[1:]
        p = 1 / (1 + np.exp(-eta))
        p = np.clip(p, 1e-9, 1 - 1e-9)
        return -np.sum(w * (y * np.log(p) + (1 - y) * np.log(1 - p))) + lam * np.sum(b[1:] ** 2)

    b0 = np.zeros(Z.shape[1] + 1)
    m = np.clip(np.average(y, weights=w), 1e-3, 1 - 1e-3)
    b0[0] = np.log(m / (1 - m))
    r = minimize(nll, b0, method="L-BFGS-B")
    return {"b": r.x, "mu": mu, "sd": sd}


def pred_h1(m, test, feats):
    Z = (test[feats].to_numpy(float) - m["mu"]) / m["sd"]
    return 1 / (1 + np.exp(-(m["b"][0] + Z @ m["b"][1:])))


def score(test, p):
    t = test.copy()
    t["p"] = p
    for lab in ("lower", "upper", "mid"):
        t[f"ae_{lab}"] = (t.p - t[f"joint_{lab}"]).abs()
    t["dist_interval"] = np.maximum(0, np.maximum(t.joint_lower - t.p, t.p - t.joint_upper))
    return t


def ranking(sc):
    """Event-balanced mean AE per model under each label; returns winners and stability."""
    out = {}
    for lab in ("lower", "upper", "mid", "dist_interval"):
        col = f"ae_{lab}" if lab != "dist_interval" else "dist_interval"
        ev = sc.groupby(["model", "region", "episode_id"])[col].mean().groupby("model").mean()
        out[lab] = ev.to_dict()
    return out


def evaluate(be, folds, kind, feats):
    rows = []
    for f in folds:
        tr = be[be.cluster_id.isin(f["train"])]
        te = be[be.cluster_id == f["test"]]
        if te.empty or tr.empty:
            continue
        rows.append(score(te, np.full(len(te), h0(tr))).assign(model="H0", fold=f["test"], scheme=kind))
        if tr.cluster_id.nunique() >= 2 and len(tr) >= 8:
            m = fit_h1(tr, feats)
            rows.append(score(te, pred_h1(m, te, feats)).assign(model="H1", fold=f["test"], scheme=kind,
                                                                 coef=json.dumps(np.round(m["b"], 3).tolist())))
    return pd.concat(rows, ignore_index=True) if rows else pd.DataFrame()


def stability(sc):
    """Inconclusive if the H0/H1 ordering differs across labels or flips when any single test event is removed."""
    both = sc[sc.model.isin(["H0", "H1"])]
    # compare only on block-events scored by both models
    keys = both.groupby(["block_id", "episode_id", "region"]).model.nunique()
    keys = keys[keys == 2].reset_index()[["block_id", "episode_id", "region"]]
    b = both.merge(keys, on=["block_id", "episode_id", "region"])
    if b.empty:
        return {"comparable_block_events": 0, "verdict": "H1 not scorable"}
    res = {"comparable_block_events": int(len(b) / 2), "comparable_events": int(b.groupby(["region", "episode_id"]).ngroups)}
    orders = {}
    for lab in ("ae_lower", "ae_upper", "ae_mid", "dist_interval"):
        m = b.groupby(["model", "region", "episode_id"])[lab].mean().groupby("model").mean()
        orders[lab] = "H1" if m["H1"] < m["H0"] else "H0"
        res[f"{lab}_H0"], res[f"{lab}_H1"] = float(m["H0"]), float(m["H1"])
    res["winner_by_label"] = orders
    flips = []
    evs = b.groupby(["region", "episode_id"]).size().index
    base = orders["ae_mid"]
    for r_, e_ in evs:
        bb = b[~((b.region == r_) & (b.episode_id == e_))]
        if bb.empty:
            continue
        m = bb.groupby(["model", "region", "episode_id"]).ae_mid.mean().groupby("model").mean()
        if ("H1" if m["H1"] < m["H0"] else "H0") != base:
            flips.append(f"{r_}|{e_}")
    res["flips_when_dropping_event"] = flips
    res["verdict"] = "inconclusive" if (len(set(orders.values())) > 1 or flips) else f"stable: {base} better"
    # per-event H1 - H0 difference (mid)
    pe = b.groupby(["region", "episode_id", "model"]).ae_mid.mean().unstack()
    res["per_event_H1_minus_H0_ae_mid"] = {f"{k[0]}|{k[1]}": float(v) for k, v in (pe["H1"] - pe["H0"]).round(3).items()}
    return res


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", default="jensen_offset")
    ap.add_argument("--jobs", type=int, default=8)
    a = ap.parse_args()
    REP.mkdir(parents=True, exist_ok=True)
    sfx = "" if a.variant == "jensen_offset" else f"_{a.variant}"
    ev = eligible_events()
    pre = preconditions(ev)
    summ = {"variant": a.variant, "preconditions": pre, "events": len(ev), "clusters": int(ev.cluster_id.nunique())}
    if not all(pre.values()):
        summ["status"] = "STOPPED: precondition failed; no forecasting run"
        (REP / f"hindcast_summary{sfx}.json").write_text(json.dumps(summ, indent=1), encoding="utf-8")
        print(json.dumps(summ, indent=1))
        return 1
    import revised_h1a_analysis as H  # noqa: F401
    pilot = pd.read_csv(ROOT / "data/processed/benchmark/pilot_blocks.csv").assign(region="dev_eastern_dry")
    expn = pd.read_csv(ROOT / "data/processed/benchmark_v2/expansion_blocks.csv")
    bl = pd.concat([pilot[["block_id", "region"]], expn[["block_id", "region"]]])
    tasks = []
    for _, b in bl.iterrows():
        evs = ev[ev.region == b.region].to_dict("records")
        if evs:
            tasks.append((b.block_id, b.region, evs, a.variant, a.variant == "jensen_offset"))
    rows, cut = [], []
    with ProcessPoolExecutor(a.jobs) as ex:
        for r_, c_ in ex.map(block_event, tasks):
            rows += r_
            cut += c_
    be_all = pd.DataFrame(rows)
    be_all.to_csv(REP / f"hindcast_block_events{sfx}.csv", index=False)
    if a.variant == "jensen_offset":
        summ["P-b cutoff invariance (full pipeline rebuilt from pre-issue scenes)"] = {"pixels_checked": len(cut), "identical": int(sum(cut))}
        if len(cut) and sum(cut) != len(cut):
            summ["status"] = "STOPPED: cutoff invariance failed"
            (REP / f"hindcast_summary{sfx}.json").write_text(json.dumps(summ, indent=1, default=str), encoding="utf-8")
            print(json.dumps(summ, indent=1, default=str))
            return 1
    spi = pd.read_parquet(ROOT / "data/processed/expansion/mean_spi6_by_unit.parquet")
    be_all["feat_spi6_imd"] = [float(spi[f"imd_ref1951_2000|{r.region}"].loc[pd.Timestamp(r.issue) - pd.DateOffset(months=1)]) for r in be_all.itertuples()]
    feats = ["feat_zG", "feat_zM", "feat_spi6_imd"]
    out = {}
    for sname in STRATA_RUN:
        be = be_all[(be_all.stratum == sname)]
        cand = len(be)
        be = be[be.joint_n >= MIN_N].dropna(subset=feats)
        info = {"candidate_block_events": cand, "usable_block_events_N_ge_10": len(be), "events_with_usable": int(be.groupby(["region", "episode_id"]).ngroups),
                "clusters_with_usable": int(be.cluster_id.nunique()), "risk_pixels": int(be.joint_n.sum()),
                "confirmed": int(be.joint_confirmed.sum()), "unresolved": int(be.joint_unresolved.sum()), "non_recovery": int(be.joint_non_recovery.sum())}
        if len(be) < 10:
            info["feasibility"] = "INFEASIBLE: fewer than 10 usable block-events"
            out[sname] = info
            continue
        fw = evaluate(be, forward_folds(ev), "forward", feats)
        lo = evaluate(be, loco_folds(ev), "loco", feats)
        sc = pd.concat([fw, lo], ignore_index=True)
        sc.to_csv(REP / f"hindcast_scores_{sname}{sfx}.csv", index=False)
        info["forward"] = {"ranking": ranking(fw), "stability": stability(fw), "coverage_scored_over_candidates": round(fw[fw.model == "H0"].shape[0] / cand, 3)}
        info["loco"] = {"ranking": ranking(lo), "stability": stability(lo)}
        info["calibration"] = "supported (>= 30 scored)" if fw[fw.model == "H1"].shape[0] >= 30 else "not supported (< 30 scored H1 block-events)"
        ep = fw.groupby(["model", "fold", "region", "episode_id"]).agg(block_events=("block_id", "size"), p_mean=("p", "mean"),
                                                                       lower=("joint_lower", "mean"), upper=("joint_upper", "mean"),
                                                                       mid=("joint_mid", "mean"), ae_mid=("ae_mid", "mean"),
                                                                       dist_interval=("dist_interval", "mean")).reset_index()
        ep.to_csv(REP / f"hindcast_event_scores_{sname}{sfx}.csv", index=False)
        out[sname] = info
    # selection losses per episode
    lc = [c for c in be_all.columns if c.startswith("lost: ")]
    be_all.groupby(["stratum", "region", "episode_id"])[["P0_stratum_pixels", "baseline_ok", *lc, "joint_n", "joint_confirmed", "joint_unresolved", "joint_non_recovery"]].sum().to_csv(REP / f"hindcast_selection_losses{sfx}.csv")
    summ["results"] = out
    summ["status"] = "run"
    (REP / f"hindcast_summary{sfx}.json").write_text(json.dumps(summ, indent=1, default=str), encoding="utf-8")
    print(json.dumps(summ, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
