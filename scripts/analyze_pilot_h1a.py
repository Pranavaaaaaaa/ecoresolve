"""Tier-A pilot benchmark, stage 2: monthly composites, origin-safe baselines, paired interval-censored
recovery outcomes, preliminary (EXPLORATORY) H1a summaries and diagnostics.

Inputs: data/intermediate/benchmark/block_*.npz (+ scenes_*.csv) from build_pilot_benchmark.py,
        data/processed/drought/pilot_regional_episodes.csv and regional_drought_fraction.parquet.
Episodes analysed: all pilot regional episodes EXCEPT the reserved E202311 (DECISIONS D-013).

Outputs
  data/processed/benchmark/pilot_outcomes_primary.parquet   pixel x episode benchmark records (primary variant)
  data/intermediate/benchmark/pilot_outcomes_all_variants.parquet
  reports/benchmark/*.csv|json                              summaries used by reports/*.md
  figures/h1a_*.png, figures/benchmark_*.png
Usage: python scripts/analyze_pilot_h1a.py [--boot 1000]
"""
from __future__ import annotations

import argparse
import json
import sys
import warnings
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

import ecoresolve  # noqa: F401
from ecoresolve.drought.regional import episodes_from_fraction
from ecoresolve.provenance import write_manifest
from ecoresolve.recovery.baseline import anomalies, episode_baseline, monthly_composite
from ecoresolve.recovery.intervals import classify_lag, lag_bounds, recovery_interval

warnings.filterwarnings("ignore", category=RuntimeWarning)
sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "data" / "intermediate" / "benchmark"
PROC = ROOT / "data" / "processed" / "benchmark"
REP = ROOT / "reports" / "benchmark"
FIG = ROOT / "figures"
MONTHS = pd.date_range("1994-01-01", "2023-10-01", freq="MS")
DATA_END = len(MONTHS) - 1
THIN = 2  # analyse every 2nd pixel in each direction (60 m spacing)
RESERVED = {"E202311"}
STRATA = ["tree_tall", "tree_short", "shortveg_open", "shortveg_dense", "sparse", "cropland", "built",
          "water", "wetland_veg", "other"]
WOODY = {"tree_tall", "tree_short", "shortveg_open"}
EPOCHS = [2000, 2005, 2010, 2015, 2020]
KS = (1, 2, 3)
TRAJ: list = []

PRIMARY = dict(data="harm", ref_years=8, impact_thr=-1.0, rec_thr=-0.5, persistence=2, max_gap=3,
               min_spread=0.02, detrend=False, impact_persistence=2)
VARIANTS = {
    "primary": {},
    "no_harmonisation": {"data": "raw"},
    "baseline_expanding": {"ref_years": None},
    "baseline_rolling5": {"ref_years": 5},
    "baseline_detrended": {"detrend": True},
    "recovery_thr_-1.0": {"rec_thr": -1.0, "impact_thr": -1.5},
    "recovery_thr_0.0": {"rec_thr": 0.0},
    "persistence_1": {"persistence": 1},
    "persistence_3": {"persistence": 3},
    "spread_floor_0.05": {"min_spread": 0.05},
    "impact_thr_-1.5": {"impact_thr": -1.5},
    "impact_single_obs": {"impact_persistence": 1},
}


def stratum_index(codes: np.ndarray) -> np.ndarray:
    s = np.full(codes.shape, STRATA.index("other"), np.uint8)
    s[(codes >= 27) & (codes <= 48)] = 0
    s[(codes >= 25) & (codes <= 26)] = 1
    s[(codes >= 2) & (codes <= 18)] = 2
    s[(codes >= 19) & (codes <= 24)] = 3
    s[codes <= 1] = 4
    s[codes == 244] = 5
    s[codes == 250] = 6
    s[(codes >= 200) & (codes <= 207)] = 7
    s[(codes >= 100) & (codes <= 148)] = 8
    return s


def midx(ts, clip: bool = False) -> int:
    t = pd.Timestamp(ts)
    i = (t.year - MONTHS[0].year) * 12 + t.month - MONTHS[0].month
    return int(np.clip(i, 0, len(MONTHS) - 1)) if clip else i


def load_episodes():
    ep = pd.read_csv(ROOT / "data" / "processed" / "drought" / "pilot_regional_episodes.csv",
                     parse_dates=["onset", "end", "follow_up_end", "forecast_origin", "next_onset"])
    frac = pd.read_parquet(ROOT / "data" / "processed" / "drought" / "regional_drought_fraction.parquet")
    # all regional episodes since 1990 with the same rule, for baseline exclusion (known before each onset)
    allep = episodes_from_fraction(frac.spi6_frac_lt_m1.loc["1990":], 0.5, 2, 2)
    real = ep[~ep.episode_id.isin(RESERVED)].copy()
    real["kind"] = "drought"
    # placebo windows (pre-specified rule): onset Oct(y), end Mar(y+1); regional SPI-6 dry fraction <= 0.15 in
    # Oct(y)..Sep(y+1); onset >= 12 months after the previous real episode ended; >= 12 months follow-up
    # before the next real onset. Follow-up is truncated at the next real onset.
    pl = []
    for y in range(1997, 2021):
        on, en = pd.Timestamp(f"{y}-10-01"), pd.Timestamp(f"{y + 1}-03-01")
        w = frac.loc[on:en + pd.DateOffset(months=6)]
        if w.spi6_frac_lt_m1.max() > 0.15:
            continue
        prev = allep.end[allep.end < on]
        if len(prev) and prev.max() + pd.DateOffset(months=12) > on:
            continue
        nxt = allep.onset[allep.onset > en]
        nxt_on = nxt.min() if len(nxt) else MONTHS[-1] + pd.DateOffset(months=1)
        if nxt_on - pd.DateOffset(months=13) < en:
            continue
        fu = min(en + pd.DateOffset(months=24), nxt_on - pd.DateOffset(months=1), MONTHS[-1])
        pl.append({"episode_id": f"P{y}10", "onset": on, "end": en, "follow_up_end": fu, "kind": "placebo"})
    placebo = pd.DataFrame(pl)
    cols = ["episode_id", "onset", "end", "follow_up_end", "kind"]
    return pd.concat([real[cols], placebo[cols]], ignore_index=True), allep


def worldcover_labels(x0, y1, n):
    """ESA WorldCover 2021 class per 30 m pixel (mode of 10 m cells) - DESCRIPTIVE ONLY (contemporary map)."""
    try:
        import planetary_computer as pc
        import pystac_client
        import rasterio
        from rasterio.enums import Resampling
        from rasterio.transform import from_origin
        from rasterio.vrt import WarpedVRT
        from pyproj import Transformer
        tl = Transformer.from_crs("EPSG:32643", "EPSG:4326", always_xy=True)
        lo, la = tl.transform([x0, x0 + n * 30], [y1 - n * 30, y1])
        cl = pystac_client.Client.open("https://planetarycomputer.microsoft.com/api/stac/v1", modifier=pc.sign_inplace)
        items = list(cl.search(collections=["esa-worldcover"], bbox=[min(lo), min(la), max(lo), max(la)],
                               query={"esa_worldcover:product_version": {"eq": "2.0.0"}}).items())
        out = np.zeros((n, n), np.uint8)
        for it in items:
            with rasterio.open(it.assets["map"].href) as src, WarpedVRT(
                    src, crs="EPSG:32643", transform=from_origin(x0, y1, 30, 30), width=n, height=n,
                    resampling=Resampling.mode, nodata=0) as v:
                a = v.read(1)
                out = np.where(out == 0, a, out)
        return out
    except Exception as exc:  # descriptive layer only; never blocks the benchmark
        print("WorldCover read failed:", repr(exc)[:200])
        return np.zeros((n, n), np.uint8)


def load_block(bid):
    z = np.load(CACHE / f"block_{bid}.npz")
    sc = pd.read_csv(CACHE / f"scenes_{bid}.csv").set_index("item_id")
    ids = z["item_ids"]
    dates = pd.DatetimeIndex(pd.to_datetime(sc.loc[ids, "datetime"], utc=True).dt.tz_localize(None))
    plat = sc.loc[ids, "platform"].to_numpy()
    d = z["data"][:, :, ::THIN, ::THIN].astype("float32")  # (n_sc, 4, h, w)
    n_sc, _, h, w = d.shape
    d = d.reshape(n_sc, 4, h * w)
    gl = z["glcluc"][:, ::THIN, ::THIN].reshape(len(EPOCHS), -1)
    return dates, plat, d, gl, (float(z["x0"]), float(z["y1"]))


def sensor_pair_diag(dates, plat, d) -> list[dict]:
    """Same-month L7 vs L8 composites (2013-04..2022-12): harmonised and raw differences per pixel-month."""
    rows = []
    sel = (dates >= "2013-04-01") & (dates < "2023-01-01")
    for name, k in (("ndvi", 0), ("ndmi", 1), ("ndvi_raw", 2), ("ndmi_raw", 3)):
        m7 = sel & (plat == "landsat-7")
        m8 = sel & np.isin(plat, ["landsat-8"])
        if m7.sum() == 0 or m8.sum() == 0:
            continue
        c7, n7 = monthly_composite(dates[m7], d[m7, k], MONTHS)
        c8, n8 = monthly_composite(dates[m8], d[m8, k], MONTHS)
        diff = c8 - c7
        mon = MONTHS.month.to_numpy()[:, None].repeat(diff.shape[1], 1)
        f = np.isfinite(diff)
        rows.append({"index": name, "n_pixel_months": int(f.sum()), "median_diff_L8_minus_L7": float(np.median(diff[f])),
                     "mean_diff": float(diff[f].mean()),
                     "median_dry_JanMay": float(np.median(diff[f & (mon <= 5)])) if (f & (mon <= 5)).any() else np.nan,
                     "median_wet_JunNov": float(np.median(diff[f & (mon >= 6) & (mon <= 11)])) if (f & (mon >= 6) & (mon <= 11)).any() else np.nan})
    return rows


def noise_estimate(comp, allep, block_id) -> list[dict]:
    """Empirical month-to-month noise of z-anomalies (primary baseline) in the non-drought reference window
    preceding the 2018 onset: robust SD of first differences of consecutive valid months / sqrt(2).
    Used to calibrate the SYNTHETIC gap experiment."""
    onset = midx("2018-09-01")
    excl = np.zeros(len(MONTHS), bool)
    for _, e in allep.iterrows():
        if e.onset < pd.Timestamp("2018-09-01") and e.end + pd.DateOffset(months=12) >= MONTHS[0]:
            excl[midx(e.onset, True):max(midx(e.end) + 13, 0)] = True
    out = []
    for ix in ("ndvi", "ndmi"):
        x = comp["harm"][ix]
        c, s_, _ = episode_baseline(x, MONTHS, onset, 8, excl, 4, 0.02, False)
        z = anomalies(x, MONTHS, c, s_)
        lo = onset - 96
        zz = z[lo:onset].copy()
        zz[excl[lo:onset]] = np.nan
        dz = np.diff(zz, axis=0)
        med = np.nanmedian(dz, axis=0)
        rsd = 1.4826 * np.nanmedian(np.abs(dz - med), axis=0) / np.sqrt(2)
        zsd = 1.4826 * np.nanmedian(np.abs(zz - np.nanmedian(zz, axis=0)), axis=0)
        out.append({"block_id": block_id, "index": ix, "noise_sd_median": float(np.nanmedian(rsd)),
                    "noise_sd_q25": float(np.nanquantile(rsd, 0.25)), "noise_sd_q75": float(np.nanquantile(rsd, 0.75)),
                    "z_robust_sd_median": float(np.nanmedian(zsd)), "n_pixels": int(np.isfinite(rsd).sum())})
    return out


def outcomes_for(block_id, comp, cnt, gl, wc, ep_row, allep, cfg, vname, base_cache):
    onset, end = midx(ep_row.onset), midx(ep_row.end)
    t0 = end + 1
    fu = min(midx(ep_row.follow_up_end), DATA_END)
    rel = np.arange(len(MONTHS)) - t0
    imp_win = (onset - t0, 6)
    follow_rel = fu - t0
    excl = np.zeros(len(MONTHS), bool)
    for _, e in allep.iterrows():
        if e.onset < ep_row.onset and e.end + pd.DateOffset(months=12) >= MONTHS[0]:
            excl[midx(e.onset, True):max(midx(e.end) + 13, 0)] = True
    cohort_epoch_i = max([i for i, y in enumerate(EPOCHS) if y <= max(ep_row.onset.year - 1, 2000)])
    strat = stratum_index(gl[cohort_epoch_i])
    next_i = min(cohort_epoch_i + 1, len(EPOCHS) - 1)
    later = stratum_index(gl[next_i])
    conv = np.isin(strat, [0, 1, 2, 3]) & np.isin(later, [5, 6, 7])
    conv2020 = np.isin(strat, [0, 1, 2, 3]) & np.isin(stratum_index(gl[-1]), [5, 6, 7])
    sl = slice(max(onset - 1, 0), fu + 1)
    res = {}
    traj = []
    for ix in ("ndvi", "ndmi"):
        x = comp[cfg["data"]][ix]
        key = (cfg["data"], ix, cfg["ref_years"], cfg["min_spread"], cfg["detrend"], ep_row.episode_id)
        if key not in base_cache:
            base_cache[key] = episode_baseline(x, MONTHS, onset, cfg["ref_years"], excl, 4, cfg["min_spread"], cfg["detrend"])
        c, s, tr = base_cache[key]
        z = anomalies(x, MONTHS, c, s, tr)
        n_base_months = np.isfinite(c).sum(axis=0)
        res[ix] = (z[sl], n_base_months, c)
        if vname == "primary":
            woody = np.isin(strat, [0, 1, 2])
            for t_ in range(max(onset - 12, 0), min(fu + 1, len(MONTHS))):
                v = z[t_, woody]
                if np.isfinite(v).sum() >= 20:
                    traj.append({"block_id": block_id, "episode_id": ep_row.episode_id, "index": ix,
                                 "rel_month": int(rel[t_]), "median_z": float(np.nanmedian(v)),
                                 "q25_z": float(np.nanquantile(v, 0.25)), "q75_z": float(np.nanquantile(v, 0.75)),
                                 "n": int(np.isfinite(v).sum())})
    TRAJ.extend(traj)
    tt = rel[sl]
    rows = []
    for j in range(gl.shape[1]):
        rec = {"variant": vname, "block_id": block_id, "pixel": j, "episode_id": ep_row.episode_id, "kind": ep_row.kind,
               "stratum": STRATA[strat[j]], "cohort_epoch": EPOCHS[cohort_epoch_i],
               "converted_next_epoch": bool(conv[j]), "converted_by_2020": bool(conv2020[j]),
               "worldcover2021": int(wc[j]), "t0": str(MONTHS[t0].date()), "impact_start": imp_win[0],
               "follow_up_rel": follow_rel}
        for ix, p in (("ndvi", "G_"), ("ndmi", "M_")):
            z, nb, cen = res[ix]
            rec[p + "baseline_months"] = int(nb[j])
            if nb[j] < 9:
                rec[p + "status"] = "no_baseline"
                continue
            r = recovery_interval(tt, z[:, j], imp_win, follow_rel, cfg["impact_thr"], cfg["rec_thr"],
                                  cfg["persistence"], cfg["max_gap"], cfg["impact_persistence"])
            rec.update(r.to_dict(p))
            if ix == "ndvi":
                rec["dry_season_baseline_ndvi"] = float(np.nanmean(cen[1:4, j]))  # Feb-Apr
        rows.append(rec)
    return rows


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--boot", type=int, default=1000)
    ap.add_argument("--variants", default="all")
    ap.add_argument("--blocks", default="all", help="comma list for a quick test run")
    a = ap.parse_args()
    for d in (PROC, REP, FIG):
        d.mkdir(parents=True, exist_ok=True)
    blocks = pd.read_csv(PROC / "pilot_blocks.csv")
    if a.blocks != "all":
        blocks = blocks[blocks.block_id.isin(a.blocks.split(","))]
    episodes, allep = load_episodes()
    episodes.to_csv(REP / "analysed_episodes.csv", index=False)
    print(episodes.to_string())
    variants = VARIANTS if a.variants == "all" else {k: VARIANTS[k] for k in a.variants.split(",")}
    rows, diag, obs_rows, noise_rows = [], [], [], []
    for _, b in blocks.iterrows():
        dates, plat, d, gl, (x0, y1) = load_block(b.block_id)
        wc = worldcover_labels(x0, y1, 64)[::THIN, ::THIN].reshape(-1)
        comp, cnt = {"harm": {}, "raw": {}}, {}
        for name, k, grp, ix in (("ndvi", 0, "harm", "ndvi"), ("ndmi", 1, "harm", "ndmi"),
                                 ("ndvi_raw", 2, "raw", "ndvi"), ("ndmi_raw", 3, "raw", "ndmi")):
            comp[grp][ix], cnt[name] = monthly_composite(dates, d[:, k], MONTHS)
        # observation availability per month (block mean share of pixels with a valid composite)
        obs_rows.append(pd.DataFrame({"block_id": b.block_id, "month": MONTHS,
                                      "valid_share": (cnt["ndvi"] > 0).mean(axis=1),
                                      "n_scenes": pd.Series(dates.to_period("M")).value_counts().reindex(MONTHS.to_period("M")).fillna(0).to_numpy(),
                                      "sensors": [",".join(sorted(set(plat[(dates.to_period('M') == m.to_period('M'))]))) for m in MONTHS]}))
        np.savez_compressed(CACHE / f"valid_{b.block_id}.npz", ndvi=cnt["ndvi"] > 0, ndmi=cnt["ndmi"] > 0)
        noise_rows += noise_estimate(comp, allep, b.block_id)
        for r in sensor_pair_diag(dates, plat, d):
            diag.append(r | {"block_id": b.block_id})
        base_cache = {}
        for vname, ov in variants.items():
            cfg = PRIMARY | ov
            for _, e in episodes.iterrows():
                if vname != "primary" and e.kind == "placebo" and vname not in ("no_harmonisation", "impact_single_obs"):
                    continue
                rows += outcomes_for(b.block_id, comp, cnt, gl, wc, e, allep, cfg, vname, base_cache)
        print("done", b.block_id, len(rows), flush=True)
    out = pd.DataFrame(rows)
    out["design_stratum"] = out.block_id.map(blocks.set_index("block_id").design_stratum)
    out["district"] = out.block_id.map(blocks.set_index("block_id").district)
    out.to_parquet(CACHE / "pilot_outcomes_all_variants.parquet")
    prim = out[out.variant == "primary"].drop(columns="variant")
    prim.to_parquet(PROC / "pilot_outcomes_primary.parquet")
    pd.DataFrame(diag).to_csv(REP / "sensor_same_month_L8_vs_L7.csv", index=False)
    pd.DataFrame(noise_rows).to_csv(REP / "anomaly_noise_estimates.csv", index=False)
    pd.DataFrame(TRAJ).to_csv(REP / "block_episode_median_anomaly.csv", index=False)
    pd.concat(obs_rows).to_parquet(REP / "observation_availability.parquet")
    write_manifest(PROC / "pilot_outcomes_manifest.json", artefact="tierA_pilot_outcomes",
                   sources=[{"name": "pilot extraction", "path": "data/intermediate/benchmark"},
                            {"name": "ESA WorldCover 2021 v200 (descriptive label only)", "licence": "CC BY 4.0",
                             "access_date": str(date.today())}],
                   parameters={"primary": PRIMARY, "variants": VARIANTS, "thin": THIN, "reserved": sorted(RESERVED),
                               "months": [str(MONTHS[0].date()), str(MONTHS[-1].date())]},
                   outputs=[PROC / "pilot_outcomes_primary.parquet"],
                   notes="EXPLORATORY pilot. Recovery = spectral recovery of NDVI (greenness) / NDMI (moisture index).")
    print("rows", len(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
