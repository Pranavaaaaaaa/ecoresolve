"""Phase-3 impact-occurrence hindcast on international DEVELOPMENT cells (frozen: research/phase3_protocol.md,
configs/phase3_manifest.json). One benchmark run; no model search.

Stages
  calendar    cell calendars from pre-issue masks (2002-12..2010-11) -> data/processed/phase3/cell_calendar.csv
  records     block x issue records (risk set, features <= cutoff, labels in the target window), primary + sensitivity
              variants (OLI-only windows) -> data/intermediate/phase3/records*.parquet (+ summary CSVs)
  clusters    synchronized drought clusters from rainfall only -> data/processed/phase3/cell_episodes.csv, clusters.csv
  evaluate    models M0..M4, forward evaluation, sensitivities, decision -> reports/phase3/*
  invariance  real-data cutoff invariance (truncate / perturb every post-cutoff input) -> reports/phase3/cutoff_invariance.csv
  karnataka   DEBUG ONLY: run the record builder on the 31 Karnataka development blocks (never scored with the international set)
Usage: python scripts/phase3_hindcast.py --stage calendar|records|clusters|evaluate|invariance|karnataka|all [--jobs 8]
"""
from __future__ import annotations

import argparse
import json
import sys
import warnings
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize

import ecoresolve  # noqa: F401
from ecoresolve.drought.spi import spi
from ecoresolve.provenance import write_manifest
from ecoresolve.recovery.baseline import monthly_composite
from ecoresolve.recovery.stress import (HORIZON, ISSUE_KEYS, BlockArrays, cell_calendar, issue_record,
                                        observable_months)

warnings.filterwarnings("ignore")
sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]
MAN = json.loads((ROOT / "configs" / "phase3_manifest.json").read_text(encoding="utf-8"))
P3 = ROOT / "data" / "processed" / "phase3"
CACHE = ROOT / "data" / "intermediate" / "phase3"
REP = ROOT / "reports" / "phase3"
MONTHS = pd.date_range("2002-06-01", MAN["temporal"]["extraction_end"], freq="MS")
YM = [(d.year, d.month) for d in MONTHS]
THIN = MAN["sampling"]["analysis_thinning"]
EPOCHS = [2000, 2005, 2010, 2015, 2020]
OBS_F = MAN["features"]["observation"]
RAIN_F = MAN["features"]["rainfall"]
SPEC_F = MAN["features"]["spectral"]
LAMBDA = MAN["models"]["ridge"]["lambda"]
SEED = MAN["sampling"]["seed"]
LOCK = pd.Timestamp(MAN["temporal"]["lock_from"])


# ------------------------------------------------------------------------------------------------ loading
def load_arrays(npz_path: Path, rain_csv: Path | None, fire_npz: Path | None) -> BlockArrays:
    z = np.load(npz_path, allow_pickle=False)
    ids = z["item_ids"]
    dates = pd.to_datetime([i.split("_")[3] for i in ids], format="%Y%m%d")
    keep = (dates >= MONTHS[0]) & (dates <= pd.Timestamp(MAN["temporal"]["extraction_end"]) + pd.offsets.MonthEnd(0))
    assert (dates[keep] < LOCK).all()
    data = z["data"][keep][:, :, ::THIN, ::THIN].astype("float32")
    ids, dates = ids[keep], dates[keep]
    P = data.shape[2] * data.shape[3]
    ndvi = data[:, 0].reshape(len(ids), P)
    ndmi = data[:, 1].reshape(len(ids), P)
    G, cnt = monthly_composite(pd.DatetimeIndex(dates), ndvi, MONTHS)
    M, _ = monthly_composite(pd.DatetimeIndex(dates), ndmi, MONTHS)
    joint = np.isfinite(G) & np.isfinite(M)
    G[~joint] = np.nan
    M[~joint] = np.nan
    oli = np.array([i.startswith(("LC08", "LC09")) for i in ids])
    key = pd.Index(MONTHS.to_period("M")).get_indexer(pd.DatetimeIndex(dates).to_period("M"))
    v = np.isfinite(ndvi) & np.isfinite(ndmi)
    n_oli = np.zeros((len(MONTHS), P), np.int16)
    n_other = np.zeros((len(MONTHS), P), np.int16)
    for k in range(len(ids)):
        if key[k] >= 0:
            (n_oli if oli[k] else n_other)[key[k]] += v[k]
    gl = z["glcluc"][:, ::THIN, ::THIN].reshape(len(EPOCHS), P)
    tall = {e: (gl[i] >= 27) & (gl[i] <= 48) for i, e in enumerate(EPOCHS)}
    fire = np.full((len(MONTHS), P), np.nan, np.float32)
    if fire_npz is not None and fire_npz.exists():
        f = np.load(fire_npz, allow_pickle=False)
        fm = pd.to_datetime(f["months"]).to_period("M")
        idx = pd.Index(MONTHS.to_period("M")).get_indexer(fm)
        fire[idx[idx >= 0]] = f["fire"][idx >= 0]
    spi3 = np.full(len(MONTHS), np.nan)
    spi6 = np.full(len(MONTHS), np.nan)
    if rain_csv is not None and rain_csv.exists():
        r = pd.read_csv(rain_csv, parse_dates=["month"]).set_index("month").precip_mm.astype(float)
        if r.notna().sum() > 360:
            spi3 = spi(r, 3, *MAN["rainfall"]["spi_reference"]).reindex(MONTHS).to_numpy()
            spi6 = spi(r, 6, *MAN["rainfall"]["spi_reference"]).reindex(MONTHS).to_numpy()
    return BlockArrays(G=G, M=M, n_oli=n_oli, n_other=n_other, tall=tall, fire=fire, spi3=spi3, spi6=spi6, months=YM,
                       extra={"valid_share": joint.mean(axis=1)})


def intl_arrays(block_id: str) -> BlockArrays:
    return load_arrays(CACHE / f"block_{block_id}.npz", CACHE / f"rain_{block_id}.csv", CACHE / f"fire_{block_id}.npz")


# ------------------------------------------------------------------------------------------------ calendar
def block_observable(b: BlockArrays) -> np.ndarray:
    i0, i1 = MONTHS.get_loc(pd.Timestamp("2002-12-01")), MONTHS.get_loc(pd.Timestamp("2010-11-01"))
    vs = b.extra["valid_share"][i0:i1 + 1]
    moy = MONTHS.month.to_numpy()[i0:i1 + 1]
    out = np.zeros(12)
    for m in range(12):
        s = vs[moy == m + 1]
        out[m] = np.mean(s >= 0.30) if len(s) else 0.0
    return out


def stage_calendar() -> pd.DataFrame:
    blocks = available_blocks()
    rows = []
    for cid, g in blocks.groupby("cell_id"):
        fy = np.stack([block_observable(intl_arrays(b)) for b in g.block_id])
        med = np.median(fy, axis=0)
        obs = med >= 0.5
        cal = cell_calendar(obs)
        rows.append({"cell_id": cid, "biome": g.biome.iloc[0], "n_blocks": len(g), "kind": cal["kind"],
                     "start_months": ";".join(map(str, cal["start_months"])), "h1_observable": cal["h1"], "h2_observable": cal["h2"],
                     "observable_months": "".join("1" if o else "0" for o in obs),
                     **{f"yearshare_m{m + 1:02d}": round(float(med[m]), 3) for m in range(12)}})
    c = pd.DataFrame(rows)
    c.to_csv(P3 / "cell_calendar.csv", index=False)
    print(c[["cell_id", "kind", "start_months", "observable_months"]].to_string())
    return c


def available_blocks() -> pd.DataFrame:
    sel = pd.read_csv(P3 / "blocks_phase3.csv")
    ok = [(CACHE / f"block_{b}.npz").exists() for b in sel.block_id]
    return sel[ok]


def issues_for(cal_row) -> list[tuple[int, int]]:
    out = []
    for s in [int(x) for x in str(cal_row.start_months).split(";") if x and x != "nan"]:
        for y in range(2011, 2023):
            end = pd.Timestamp(year=y, month=s, day=1) + pd.DateOffset(months=HORIZON - 1)
            if end <= pd.Timestamp(MAN["temporal"]["extraction_end"]):
                out.append((y, s))
    return sorted(out)


# ------------------------------------------------------------------------------------------------ records
def _records_for_block(args):
    block_id, meta, cal_row, sensor_filter = args
    b = intl_arrays(block_id) if not block_id.startswith(("B", "X")) else karnataka_arrays(block_id)
    gs = cal_row["kind"] == "growing_season"
    rows = []
    for (y, m) in issues_for(pd.Series(cal_row)):
        i = YM.index((y, m))
        r = issue_record(b, i, growing_season=gs, min_risk=MAN["risk_set"]["min_risk_pixels"], sensor_filter=sensor_filter)
        rows.append({**meta, "calendar": cal_row["kind"], **r})
    return rows


def build_records(blocks: pd.DataFrame, cal: pd.DataFrame, sensor_filter, jobs) -> pd.DataFrame:
    cal = cal.set_index("cell_id")
    tasks = []
    for _, b in blocks.iterrows():
        if b.cell_id not in cal.index:
            continue
        meta = {k: b[k] for k in ("block_id", "cell_id", "biome", "realm", "design_stratum")}
        tasks.append((b.block_id, meta, cal.loc[b.cell_id].to_dict(), sensor_filter))
    with ProcessPoolExecutor(jobs) as ex:
        rows = [r for rs in ex.map(_records_for_block, tasks) for r in rs]
    d = pd.DataFrame(rows)
    d["target_end"] = (pd.to_datetime(d.issue) + pd.DateOffset(months=HORIZON - 1)).dt.strftime("%Y-%m-%d")
    assert (pd.to_datetime(d.target_end) < LOCK).all()
    return d


def stage_records(jobs) -> None:
    blocks = available_blocks()
    cal = pd.read_csv(P3 / "cell_calendar.csv")
    for name, sf in (("records", None), ("records_oli_only", "oli_only")):
        d = build_records(blocks, cal, sf, jobs)
        d.to_parquet(CACHE / f"{name}.parquet", index=False)
        print(name, len(d), "records,", int(d.scored.sum()), "scored", flush=True)
    d = pd.read_parquet(CACHE / "records.parquet")
    att = d.groupby(["biome", "cell_id", "design_stratum"]).agg(
        blocks=("block_id", "nunique"), issues=("issue", "size"), scored=("scored", "sum"),
        tall_px=("n_tall", "sum"), baseline_ok_px=("n_baseline_ok", "sum"), no_recent_px=("n_no_recent", "sum"),
        active_px=("n_active", "sum"), risk_px=("n_risk", "sum")).reset_index()
    att.to_csv(P3 / "attrition_records.csv", index=False)


# ------------------------------------------------------------------------------------------------ Karnataka (debug only)
def karnataka_arrays(block_id: str) -> BlockArrays:
    p = ROOT / "data" / "intermediate" / "benchmark" / f"block_{block_id}.npz"
    return load_arrays(p, None, None)


def stage_karnataka(jobs) -> None:
    ids = sorted(f.stem.split("_")[1] for f in (ROOT / "data" / "intermediate" / "benchmark").glob("block_*.npz"))
    blocks = pd.DataFrame({"block_id": ids, "cell_id": "KARNATAKA_DEBUG", "biome": "karnataka_debug", "realm": "Indomalayan",
                           "design_stratum": "debug"})
    cal = pd.DataFrame([{"cell_id": "KARNATAKA_DEBUG", "kind": "half_years", "start_months": "1;7"}])
    d = build_records(blocks, cal, None, jobs)
    d.to_parquet(CACHE / "records_karnataka_debug.parquet", index=False)
    s = {"blocks": int(d.block_id.nunique()), "records": len(d), "scored": int(d.scored.sum()),
         "median_risk_px": float(d.n_risk.median()), "mean_mid_scored": float(d[d.scored].lab_mid.mean()),
         "note": "DEBUG ONLY: code-path check on development blocks; rainfall features absent (NaN); never pooled with the international score"}
    REP.mkdir(parents=True, exist_ok=True)
    (REP / "karnataka_debug_summary.json").write_text(json.dumps(s, indent=1))
    print(s)


# ------------------------------------------------------------------------------------------------ clusters
def stage_clusters() -> None:
    sys.path.insert(0, str(ROOT / "scripts"))
    import phase2c_global_rescreen as rs
    cl = pd.read_csv(P3 / "cells_phase3.csv")
    cl = cl[cl.role == "development"]
    rows = []
    for _, c in cl.iterrows():
        chirps_files = [ROOT / "data" / "intermediate" / "global_design" / "phase2c" / f"chirps_native_{c.lon:+.1f}_{c.lat:+.1f}.npy",
                        CACHE / f"chirps_native_{c.lon:+.1f}_{c.lat:+.1f}.npy"]
        if c.biome == "boreal":
            sub = rs.era5_cell(c.lon, c.lat)
            source = "era5"
        elif not any(f.exists() for f in chirps_files):   # pre-declared CHIRPS-outage fallback (protocol section 8 item 6)
            sub = rs.era5_cell(c.lon, c.lat)
            source = "era5_fallback"
        else:
            st = np.load(ROOT / "data" / "intermediate" / "global_design" / "phase2c" / f"chirps_native_{c.lon:+.1f}_{c.lat:+.1f}.npy") \
                if (ROOT / "data" / "intermediate" / "global_design" / "phase2c" / f"chirps_native_{c.lon:+.1f}_{c.lat:+.1f}.npy").exists() \
                else np.load(CACHE / f"chirps_native_{c.lon:+.1f}_{c.lat:+.1f}.npy")
            ser, _ = rs.aggregate_native(st)
            sub = pd.DataFrame(ser, index=rs.MONTHS[: len(ser)])
            source = "chirps_native"
        sub = sub.loc[:"2022-12-01"]
        from ecoresolve.drought.regional import drought_fraction, episodes_from_fraction
        ok = sub.notna().all() & (sub.mean() > 0)
        sub = sub.loc[:, ok]
        sp = pd.DataFrame({k: spi(sub[k], 6, *MAN["rainfall"]["spi_reference"]) for k in sub})
        ep = episodes_from_fraction(drought_fraction(sp, -1.0), 0.5, 2, 2)
        ep = ep[(ep.end >= "2008-01-01")]
        for _, e in ep.iterrows():
            rows.append({"cell_id": c.cell_id, "biome": c.biome, "realm": c.realm, "source": source,
                         "onset": f"{e.onset:%Y-%m-%d}", "end": f"{e.end:%Y-%m-%d}"})
    ep = pd.DataFrame(rows).reset_index(drop=True)
    on = pd.to_datetime(ep.onset).dt.to_period("M").astype(int)
    en = pd.to_datetime(ep.end).dt.to_period("M").astype(int)
    parent = list(range(len(ep)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    cross = 0
    for i in range(len(ep)):
        for j in range(i + 1, len(ep)):
            ov = (on[i] - 2 <= en[j] + 2) and (on[j] - 2 <= en[i] + 2)
            if not ov:
                continue
            if ep.realm[i] == ep.realm[j]:
                parent[find(i)] = find(j)
            else:
                cross += 1
    roots = [find(i) for i in range(len(ep))]
    lab = {r: f"K{k:02d}" for k, r in enumerate(sorted(set(roots), key=lambda r: on[roots.index(r)]))}
    ep["cluster"] = [lab[r] for r in roots]
    # global-merge sensitivity
    parent = list(range(len(ep)))
    for i in range(len(ep)):
        for j in range(i + 1, len(ep)):
            if (on[i] - 2 <= en[j] + 2) and (on[j] - 2 <= en[i] + 2):
                parent[find(i)] = find(j)
    roots = [find(i) for i in range(len(ep))]
    glab = {r: f"GK{k:02d}" for k, r in enumerate(sorted(set(roots), key=lambda r: on[roots.index(r)]))}
    ep["cluster_global_merge"] = [glab[r] for r in roots]
    ep.to_csv(P3 / "cell_episodes.csv", index=False)
    cs = ep.groupby("cluster").agg(realm=("realm", "first"), cells=("cell_id", "nunique"), episodes=("onset", "size"),
                                   start=("onset", "min"), end=("end", "max")).reset_index()
    cs.to_csv(P3 / "clusters.csv", index=False)
    summ = {"episodes": len(ep), "clusters_within_realm": int(ep.cluster.nunique()),
            "clusters_global_merge": int(ep.cluster_global_merge.nunique()), "cross_realm_overlapping_episode_pairs": cross,
            "note": "climate only (SPI-6 1981-2010, retrospective event definition); no vegetation outcome used"}
    (P3 / "clusters_summary.json").write_text(json.dumps(summ, indent=1))
    print(summ)


def attach_clusters(d: pd.DataFrame, col="cluster") -> pd.DataFrame:
    ep = pd.read_csv(P3 / "cell_episodes.csv")
    s = pd.to_datetime(d.issue).dt.to_period("M").astype(int)
    e = s + HORIZON - 1
    out = []
    by = {k: g for k, g in ep.groupby("cell_id")}
    for i, (cid, a, b) in enumerate(zip(d.cell_id, s, e)):
        g = by.get(cid)
        if g is None:
            out.append("")
            continue
        o = pd.to_datetime(g.onset).dt.to_period("M").astype(int).to_numpy()
        n = pd.to_datetime(g.end).dt.to_period("M").astype(int).to_numpy()
        hit = g[col].to_numpy()[(o <= b) & (n >= a)]
        out.append(";".join(sorted(set(hit))))
    d = d.copy()
    d[col + "s"] = out
    return d


# ------------------------------------------------------------------------------------------------ models
def ridge_logit(X, y, w, lam=LAMBDA):
    n, k = X.shape
    w = w / w.mean()

    def f(b):
        eta = b[0] + X @ b[1:]
        p = 1 / (1 + np.exp(-np.clip(eta, -30, 30)))
        p = np.clip(p, 1e-9, 1 - 1e-9)
        ll = -(w * (y * np.log(p) + (1 - y) * np.log(1 - p))).sum()
        g0 = (w * (p - y))
        grad = np.r_[g0.sum(), X.T @ g0 + lam * b[1:]]
        return ll + 0.5 * lam * (b[1:] ** 2).sum(), grad

    b0 = np.zeros(k + 1)
    m = np.clip(np.average(y, weights=w), 1e-4, 1 - 1e-4)
    b0[0] = np.log(m / (1 - m))
    r = minimize(f, b0, jac=True, method="L-BFGS-B")
    return r.x


def fit_predict(train, test, feats, ycol, wcol="w"):
    Xtr = train[feats].to_numpy(float) if feats else np.zeros((len(train), 0))
    Xte = test[feats].to_numpy(float) if feats else np.zeros((len(test), 0))
    if feats:
        mu = np.nanmean(Xtr, axis=0)
        mu = np.where(np.isfinite(mu), mu, 0.0)
        Xtr = np.where(np.isfinite(Xtr), Xtr, mu)
        Xte = np.where(np.isfinite(Xte), Xte, mu)
        sd = Xtr.std(axis=0)
        sd = np.where(sd > 0, sd, 1.0)
        Xtr = (Xtr - mu) / sd
        Xte = (Xte - mu) / sd
    b = ridge_logit(Xtr, train[ycol].to_numpy(float), train[wcol].to_numpy(float))
    return 1 / (1 + np.exp(-(b[0] + Xte @ b[1:]))), b


def climatology(train, test, ycol):
    out = np.full(len(test), np.nan)
    keys = [("cell_id", "window"), ("biome", "window"), ("window",)]
    for i, (_, r) in enumerate(test.iterrows()):
        for k in keys:
            m = np.ones(len(train), bool)
            for kk in k:
                m &= train[kk].to_numpy() == r[kk]
            if m.sum() >= 2:
                out[i] = np.average(train[ycol][m], weights=train.w[m])
                break
        else:
            out[i] = np.average(train[ycol], weights=train.w)
    return out


def persistence(all_rec, test, ycol, fallback):
    out = fallback.copy()
    for i, (_, r) in enumerate(test.iterrows()):
        h = all_rec[(all_rec.block_id == r.block_id) & (pd.to_datetime(all_rec.target_end) <= pd.Timestamp(r.cutoff + "-01") + pd.offsets.MonthEnd(0))
                    & all_rec.scored]
        if len(h):
            out[i] = h.sort_values("issue")[ycol].iloc[-1]
    return out


def add_weights(d):
    d = d.copy()
    nb = d.groupby(["period", "cell_id"]).block_id.transform("size")
    nc = d.groupby("period").cell_id.transform("nunique")
    d["w"] = 1.0 / (nb * nc)
    return d


MODELS = ["M0_intercept", "M1_climatology", "M2a_persistence", "M2b_observation", "M3_rain", "M4_full"]


def run_forward(d, ycol="lab_mid", cluster_block=True, drop_train=None, cluster_col="clusters"):
    """d: scored tall-tree records. Returns predictions for test periods."""
    d = d.copy()
    d["window"] = np.where(d.calendar == "growing_season", "GS", np.where(d.month == 1, "H1", "H2"))
    d["season_H2"] = (d.window == "H2").astype(float)
    d["season_GS"] = (d.window == "GS").astype(float)
    tests = [p for p in sorted(d.period.unique()) if p >= "2014-H1"]
    preds = []
    for p in tests:
        te = d[d.period == p].copy()
        if te.empty:
            continue
        cmin = pd.Timestamp(min(te.cutoff) + "-01") + pd.offsets.MonthEnd(0)
        tr = d[pd.to_datetime(d.target_end) + pd.offsets.MonthEnd(0) <= cmin]
        assert (pd.to_datetime(tr.target_end) + pd.offsets.MonthEnd(0) <= cmin).all()  # every training label available
        if cluster_block:
            tc = set(";".join(te[cluster_col]).split(";")) - {""}
            if tc:
                tr = tr[~tr[cluster_col].apply(lambda s: bool(set(s.split(";")) & tc) if s else False)]
        if drop_train is not None:
            tr = tr[~drop_train(tr)]
        if len(tr) < 20:
            continue
        tr = add_weights(tr)
        te = te.copy()
        te["p_M0_intercept"], _ = fit_predict(tr, te, [], ycol)
        te["p_M1_climatology"] = climatology(tr, te, ycol)
        te["p_M2a_persistence"] = persistence(d, te, ycol, te["p_M1_climatology"].to_numpy())
        te["p_M2b_observation"], _ = fit_predict(tr, te, OBS_F, ycol)
        te["p_M3_rain"], _ = fit_predict(tr, te, OBS_F + RAIN_F, ycol)
        te["p_M4_full"], b4 = fit_predict(tr, te, OBS_F + RAIN_F + SPEC_F, ycol)
        te["n_train"] = len(tr)
        te["train_end_max"] = tr.target_end.max()
        preds.append(te)
    return pd.concat(preds, ignore_index=True) if preds else pd.DataFrame()


def score(pr, lab="lab_mid", models=MODELS, mask=None):
    """Blocks within cell, cells within period, periods equally."""
    q = pr if mask is None else pr[mask]
    out = {}
    for m in models:
        e = (q["p_" + m] - q[lab]).abs()
        t = q.assign(e=e).groupby(["period", "cell_id"]).e.mean().groupby("period").mean()
        out[m] = float(t.mean()) if len(t) else np.nan
    return out


def period_scores(pr, lab="lab_mid", models=MODELS):
    rows = []
    for m in models:
        e = (pr["p_" + m] - pr[lab]).abs()
        t = pr.assign(e=e).groupby(["period", "cell_id"]).e.mean().groupby("period").mean()
        rows.append(t.rename(m))
    return pd.concat(rows, axis=1)


def paired_worst_case(pr, a="M4_full", b="M3_rain"):
    """Range of the aggregated paired loss difference over admissible labels y in [lower, upper] per block."""
    res = {}
    for sign, name in ((1, "max"), (-1, "min")):
        vals = []
        for y in ("lab_lower", "lab_upper"):
            vals.append((pr["p_" + a] - pr[y]).abs() - (pr["p_" + b] - pr[y]).abs())
        v = np.maximum(*vals) if sign == 1 else np.minimum(*vals)
        t = pr.assign(v=v).groupby(["period", "cell_id"]).v.mean().groupby("period").mean()
        res[name] = float(t.mean())
    return res


def block_bootstrap(ps: pd.DataFrame, a: str, b: str, reps=2000, L=2, seed=SEED):
    d = (ps[a] - ps[b]).dropna().to_numpy()
    n = len(d)
    rng = np.random.default_rng(seed)
    st = []
    for _ in range(reps):
        idx = np.concatenate([np.arange(s, s + L) % n for s in rng.integers(0, n, int(np.ceil(n / L)))])[:n]
        st.append(d[idx].mean())
    return float(np.percentile(st, 2.5)), float(np.percentile(st, 97.5))


def stage_evaluate() -> None:
    REP.mkdir(parents=True, exist_ok=True)
    rec = pd.read_parquet(CACHE / "records.parquet")
    rec = attach_clusters(attach_clusters(rec, "cluster"), "cluster_global_merge")
    prim = rec[(rec.design_stratum == "tall_tree") & rec.scored].reset_index(drop=True)
    # ---------------- primary run
    pr = run_forward(prim)
    pr.to_csv(REP / "predictions_primary.csv", index=False)
    labs = ("lab_lower", "lab_mid", "lab_upper")
    tab = pd.DataFrame({lab: score(pr, lab) for lab in labs})
    base = [m for m in MODELS if m != "M4_full"]
    best = min(base, key=lambda m: tab.loc[m, "lab_mid"])
    ps = period_scores(pr)
    ps.to_csv(REP / "period_scores_primary.csv")
    res = {"test_periods": int(pr.period.nunique()), "test_records": len(pr), "cells_scored": int(pr.cell_id.nunique()),
           "blocks_scored": int(pr.block_id.nunique()), "scores": tab.round(5).to_dict(), "strongest_baseline": best}
    diff = {lab: tab.loc["M4_full", lab] - tab.loc[best, lab] for lab in labs}
    res["paired_diff_M4_minus_best"] = diff
    res["worst_case_range_M4_minus_best"] = paired_worst_case(pr, "M4_full", best)
    res["bootstrap95_M4_minus_best"] = block_bootstrap(ps, "M4_full", best)
    res["M4_minus_M2b_mid"] = tab.loc["M4_full", "lab_mid"] - tab.loc["M2b_observation", "lab_mid"]
    res["unresolved_share_mean"] = float((pr.lab_upper - pr.lab_lower).mean())
    # ---------------- eras
    era = {"2014-2016": pr.period < "2017", "2017-2021": (pr.period >= "2017") & (pr.period < "2022"), "2022": pr.period >= "2022"}
    res["era"] = {k: {"periods": int(pr[m].period.nunique()), **{mm: v for mm, v in score(pr, "lab_mid", [ "M4_full", best], m).items()}}
                  for k, m in era.items()}
    # ---------------- per biome
    res["biome"] = {bm: score(pr, "lab_mid", MODELS, pr.biome == bm) | {"records": int((pr.biome == bm).sum())}
                    for bm in sorted(pr.biome.unique())}
    # ---------------- well-observed subset
    wo = pr.median_joint_valid_target >= 4
    res["well_observed"] = score(pr, "lab_mid", ["M4_full", best], wo) | {"records": int(wo.sum())}
    # ---------------- cluster deletion (scored records / retraining)
    cl = sorted(set(";".join(prim.clusters).split(";")) - {""})
    rows = []
    for k in cl:
        inK = pr.clusters.apply(lambda s, k=k: k in s.split(";"))
        if inK.sum() == 0:
            continue
        s_del = score(pr, "lab_mid", ["M4_full", best], ~inK)
        pr2 = run_forward(prim[~prim.clusters.apply(lambda s, k=k: k in s.split(";"))])
        s_rt = score(pr2, "lab_mid", ["M4_full", best]) if len(pr2) else {"M4_full": np.nan, best: np.nan}
        rows.append({"cluster": k, "scored_records_in_cluster": int(inK.sum()), "delete_scored_diff": s_del["M4_full"] - s_del[best],
                     "retrain_diff": s_rt["M4_full"] - s_rt[best]})
    cdel = pd.DataFrame(rows)
    cdel.to_csv(REP / "cluster_deletion.csv", index=False)
    # non-event windows
    res["records_in_any_cluster"] = int((pr.clusters != "").sum())
    res["non_event_records"] = int((pr.clusters == "").sum())
    res["clusters_with_test_records"] = int(len(cdel))
    # ---------------- leave-one-cell-out
    rows = []
    for c in sorted(pr.cell_id.unique()):
        s_del = score(pr, "lab_mid", ["M4_full", best], pr.cell_id != c)
        pr2 = run_forward(prim[prim.cell_id != c])
        s_rt = score(pr2, "lab_mid", ["M4_full", best]) if len(pr2) else {"M4_full": np.nan, best: np.nan}
        rows.append({"cell_id": c, "delete_scored_diff": s_del["M4_full"] - s_del[best], "retrain_diff": s_rt["M4_full"] - s_rt[best]})
    pd.DataFrame(rows).to_csv(REP / "cell_deletion.csv", index=False)
    # ---------------- sensitivities (each refits the whole frozen comparison)
    sens = []

    def add(name, prx, lab="lab_mid"):
        if len(prx) == 0:
            sens.append({"sensitivity": name, "records": 0})
            return
        t = score(prx, lab)
        bb = min(base, key=lambda m: t[m])
        sens.append({"sensitivity": name, "records": len(prx), "periods": int(prx.period.nunique()), **{k: round(v, 5) for k, v in t.items()},
                     "strongest_baseline": bb, "M4_minus_best": t["M4_full"] - t[bb]})

    add("primary (midpoint)", pr)
    add("primary scored on lower", pr, "lab_lower")
    add("primary scored on upper", pr, "lab_upper")
    add("no cluster blocking (real-time training)", run_forward(prim, cluster_block=False))
    gm = prim.copy()
    add("clusters merged globally", run_forward(gm, cluster_col="cluster_global_merges"))
    fr = prim.copy()
    fr["lab_mid"], fr["lab_lower"], fr["lab_upper"] = fr.fire_mid, fr.fire_lower, fr.fire_upper
    add("fire-competing labels", run_forward(fr))
    sm = prim.copy()
    sm["lab_mid"], sm["lab_lower"], sm["lab_upper"] = sm.sim_mid, sm.sim_lower, sm.sim_upper
    add("simultaneous joint rule", run_forward(sm))
    ol = pd.read_parquet(CACHE / "records_oli_only.parquet")
    ol = attach_clusters(attach_clusters(ol, "cluster"), "cluster_global_merge")
    ol = ol[(ol.design_stratum == "tall_tree") & ol.scored & (ol.period >= "2013-H1")].reset_index(drop=True)
    add("OLI-only target and feature windows (2013+)", run_forward(ol))
    add("well-observed subset (scoring)", pr[wo])
    fb = set()
    for b in prim.drop_duplicates("block_id").itertuples():
        rf = CACHE / f"rain_{b.block_id}.csv"
        if rf.exists() and "fallback" in str(pd.read_csv(rf, nrows=1).source.iloc[0]):
            fb.add(b.cell_id)
    res["rain_fallback_cells"] = sorted(fb)
    if fb:
        add("frozen rainfall source only (fallback cells removed, refit)", run_forward(prim[~prim.cell_id.isin(fb)]))
    pd.DataFrame(sens).to_csv(REP / "sensitivity_table.csv", index=False)
    # ---------------- decision (frozen rule)
    era_ok = all((v["M4_full"] - v[best]) < 0 for k, v in res["era"].items() if v["periods"] >= 3)
    lab_ok = all(v < 0 for v in diff.values())
    cl_ok = bool(len(cdel)) and (cdel.delete_scored_diff < 0).all() and (cdel.retrain_diff.dropna() < 0).all()
    better = diff["lab_mid"] < 0
    res["decision_components"] = {"M4_beats_strongest_baseline": bool(better), "negative_under_lower_mid_upper": bool(lab_ok),
                                  "negative_in_every_era_ge3_periods": bool(era_ok), "survives_every_cluster_deletion": bool(cl_ok)}
    res["decision"] = ("ADVANCE (positive)" if better and lab_ok and era_ok and cl_ok else
                       "NEGATIVE" if not better else "MIXED / INCONCLUSIVE")
    # calibration (only if supported)
    res["calibration_supported"] = bool(len(pr) >= 200)
    if res["calibration_supported"]:
        q = pd.qcut(pr.p_M4_full, 10, duplicates="drop")
        pr.groupby(q, observed=True).agg(pred=("p_M4_full", "mean"), obs_mid=("lab_mid", "mean"), obs_lower=("lab_lower", "mean"),
                                         obs_upper=("lab_upper", "mean"), n=("lab_mid", "size")).to_csv(REP / "calibration_M4.csv")
    (REP / "hindcast_summary.json").write_text(json.dumps(res, indent=1, default=float))
    print(json.dumps(res, indent=1, default=float))
    write_manifest(REP / "hindcast_manifest.json", artefact="phase3_hindcast",
                   sources=[{"name": "Phase-3 records", "path": "data/intermediate/phase3/records.parquet"}],
                   parameters={"manifest": "configs/phase3_manifest.json", "models": MODELS, "lambda": LAMBDA},
                   outputs=[REP / "hindcast_summary.json", REP / "predictions_primary.csv", REP / "sensitivity_table.csv",
                            REP / "cluster_deletion.csv", REP / "cell_deletion.csv", REP / "period_scores_primary.csv"],
                   notes="Single frozen benchmark run on development cells; held-out cells never read.")


# ------------------------------------------------------------------------------------------------ invariance
def stage_invariance(n=40) -> None:
    sys.path.insert(0, str(ROOT / "tests"))
    rng = np.random.default_rng(SEED)
    blocks = available_blocks()
    blocks = blocks[blocks.design_stratum == "tall_tree"]
    cal = pd.read_csv(P3 / "cell_calendar.csv").set_index("cell_id")
    rows = []
    picks = blocks.sample(min(n, len(blocks)), random_state=SEED)
    for _, b in picks.iterrows():
        if b.cell_id not in cal.index or cal.loc[b.cell_id, "kind"] == "unobservable":
            continue
        iss = issues_for(cal.loc[b.cell_id])
        y, m = iss[rng.integers(0, len(iss))]
        i = YM.index((y, m))
        gs = cal.loc[b.cell_id, "kind"] == "growing_season"
        arr = intl_arrays(b.block_id)
        ref = issue_record(arr, i, gs)
        for mode in ("truncate", "perturb"):
            from test_stress import _perturb_after
            alt = issue_record(_perturb_after(arr, i - 2, mode), i, gs)
            same = all((ref.get(k) == alt.get(k)) or (isinstance(ref.get(k), float) and np.isnan(ref.get(k)) and np.isnan(alt.get(k)))
                       for k in ISSUE_KEYS)
            rows.append({"block_id": b.block_id, "issue": ref["issue"], "mode": mode, "identical_issue_time_quantities": same,
                         "n_risk": ref["n_risk"]})
    d = pd.DataFrame(rows)
    REP.mkdir(parents=True, exist_ok=True)
    d.to_csv(REP / "cutoff_invariance.csv", index=False)
    print(d.identical_issue_time_quantities.value_counts())


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", required=True)
    ap.add_argument("--jobs", type=int, default=8)
    a = ap.parse_args()
    REP.mkdir(parents=True, exist_ok=True)
    st = a.stage
    if st in ("calendar", "all"):
        stage_calendar()
    if st in ("records", "all"):
        stage_records(a.jobs)
    if st in ("clusters", "all"):
        stage_clusters()
    if st in ("evaluate", "all"):
        stage_evaluate()
    if st in ("invariance", "all"):
        stage_invariance()
    if st == "karnataka":
        stage_karnataka(a.jobs)
    return 0


if __name__ == "__main__":
    sys.exit(main())
