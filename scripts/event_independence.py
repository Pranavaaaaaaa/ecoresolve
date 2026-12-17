"""Regional drought episodes 2000-2025 for the pilot (Kolar + Chikkaballapura) and their sensitivity.

Two explicitly separated uses (research/spi_reference_audit.md):
  A. RETROSPECTIVE characterisation: CHIRPS v3 0.05 deg, SPI reference 1981-2010 (fixed). Used to define
     drought episodes as the experimental units. Not a forecast predictor.
  B. ORIGIN-SAFE reference: IMD 0.25 deg gridded rainfall (Pai et al. 2014), SPI reference 1951-2000,
     which ends before every 2000-2025 forecast origin. Used here to check that the retrospective episode
     set is not an artefact of the CHIRPS reference period.

Outputs (data/processed/drought/): pilot_regional_episodes.csv (primary), episode_sensitivity.csv,
episode_district_footprint.csv, imd_vs_chirps_episodes.csv, regional_drought_fraction.parquet; figure;
manifest. Usage: python scripts/event_independence.py
"""
from __future__ import annotations

import itertools
import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio

import ecoresolve  # noqa: F401
from ecoresolve.drought import spi
from ecoresolve.drought.regional import drought_fraction, regional_episodes
from ecoresolve.geospatial import load_districts
from ecoresolve.geospatial.aoi import cell_centre_mask
from ecoresolve.provenance import write_manifest

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "processed" / "drought"
FIG = ROOT / "figures"
PILOT = ["Kolar", "Chikkaballapura"]
ALL = ["Kolar", "Chikkaballapura", "Tumkur", "Chitradurga", "Kodagu", "Chikmagalur", "Shimoga", "Uttara Kannada"]
PRIMARY = dict(scale=6, cell_threshold=-1.0, area_fraction=0.5, merge_gap=2, min_duration=2)
FOLLOW_UP_MAX = 24
END = pd.Timestamp("2025-12-01")


def chirps_cells():
    z = np.load(ROOT / "data" / "intermediate" / "chirps_v3_monthly_bbox.npz")
    stack, tr = z["stack"], rasterio.Affine(*z["transform"])
    idx = pd.date_range("1981-01-01", periods=stack.shape[0], freq="MS")
    return idx, stack, tr


def cell_spi(series_by_cell: dict, scale: int, ref: tuple[str, str]) -> pd.DataFrame:
    return pd.DataFrame({k: spi(s, scale, *ref) for k, s in series_by_cell.items()})


def district_cells(stack, tr, idx, names):
    geoms = load_districts(names)
    out = {}
    for n, g in geoms.items():
        m = cell_centre_mask(g, tr, stack.shape[1:])
        rr, cc = np.nonzero(m)
        out[n] = {f"{n}:{r}_{c}": pd.Series(stack[:, r, c].astype(float), index=idx) for r, c in zip(rr, cc)}
    return out


def add_windows(ep: pd.DataFrame, merge_gap: int) -> pd.DataFrame:
    if ep.empty:
        return ep
    ep = ep.copy()
    ep["termination"] = ep.end + pd.DateOffset(months=1)
    # an episode cannot be declared over until merge_gap further months stay below the area threshold;
    # then one month of data latency
    ep["forecast_origin"] = ep.end + pd.DateOffset(months=merge_gap + 2)
    nxt = ep.next_onset.fillna(END + pd.DateOffset(months=1))
    ep["follow_up_end"] = pd.concat([nxt - pd.DateOffset(months=1),
                                     ep.end + pd.DateOffset(months=FOLLOW_UP_MAX),
                                     pd.Series(END, index=ep.index)], axis=1).min(axis=1)
    ep["follow_up_months"] = ((ep.follow_up_end.dt.year - ep.end.dt.year) * 12 +
                              (ep.follow_up_end.dt.month - ep.end.dt.month)).clip(lower=0)
    return ep


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    idx, stack, tr = chirps_cells()
    cells_by_d = district_cells(stack, tr, idx, ALL)
    pilot_cells = {k: v for d in PILOT for k, v in cells_by_d[d].items()}
    print("CHIRPS cells: pilot", len(pilot_cells), {d: len(v) for d, v in cells_by_d.items()})

    spi_cache = {s: cell_spi(pilot_cells, s, ("1981-01-01", "2010-12-01")) for s in (3, 6, 12)}
    # sensitivity grid
    rows = []
    for s, thr, af, gap in itertools.product((3, 6, 12), (-1.0, -1.5), (0.25, 0.5, 0.75), (0, 2, 4)):
        ep = regional_episodes(spi_cache[s].loc["1999-07-01":], thr, af, gap, min_duration=2)
        ep = ep[ep.onset >= "2000-01-01"] if not ep.empty else ep
        ep = add_windows(ep, gap)
        rows.append({"scale": s, "cell_threshold": thr, "area_fraction": af, "merge_gap": gap,
                     "n_episodes": len(ep),
                     "n_with_6m_follow_up": int((ep.follow_up_months >= 6).sum()) if len(ep) else 0,
                     "n_with_12m_follow_up": int((ep.follow_up_months >= 12).sum()) if len(ep) else 0,
                     "onset_years": " ".join(sorted({str(o.year) for o in ep.onset})) if len(ep) else ""})
    sens = pd.DataFrame(rows)
    sens.to_csv(OUT / "episode_sensitivity.csv", index=False)

    p = PRIMARY
    sp = spi_cache[p["scale"]]
    ep = regional_episodes(sp.loc["1999-07-01":], p["cell_threshold"], p["area_fraction"], p["merge_gap"], p["min_duration"])
    ep = add_windows(ep[ep.onset >= "2000-01-01"].reset_index(drop=True), p["merge_gap"])
    # footprint across all candidate districts (SPI-6 retrospective)
    foot = []
    for d, cells in cells_by_d.items():
        sd = cell_spi(cells, p["scale"], ("1981-01-01", "2010-12-01"))
        frac = drought_fraction(sd, p["cell_threshold"])
        for _, e in ep.iterrows():
            seg = frac.loc[e.onset:e.end]
            foot.append({"episode_id": e.episode_id, "district": d, "mean_fraction": round(float(seg.mean()), 3),
                         "max_fraction": round(float(seg.max()), 3), "affected": bool(seg.mean() >= 0.5)})
    foot = pd.DataFrame(foot)
    foot.to_csv(OUT / "episode_district_footprint.csv", index=False)
    ep["affected_districts"] = ep.episode_id.map(foot[foot.affected].groupby("episode_id").district.apply(lambda s: ";".join(s)))
    ep["kolar_frac"] = ep.episode_id.map(foot[foot.district == "Kolar"].set_index("episode_id").mean_fraction)
    ep["chikkaballapura_frac"] = ep.episode_id.map(foot[foot.district == "Chikkaballapura"].set_index("episode_id").mean_fraction)
    ep["usable_recovery_window"] = ep.follow_up_months >= 6
    ep.to_csv(OUT / "pilot_regional_episodes.csv", index=False)
    frac_all = pd.DataFrame({f"spi{s}_frac_lt_m1": drought_fraction(spi_cache[s], -1.0) for s in (3, 6, 12)})
    frac_all["spi6_regional_mean"] = spi_cache[6].mean(axis=1)
    frac_all.to_parquet(OUT / "regional_drought_fraction.parquet")

    # ---- B: IMD origin-safe reference comparison -----------------------------------------------
    imd_path = ROOT / "data" / "intermediate" / "imd_rf25_monthly_bbox.npz"
    cmp = None
    if imd_path.exists():
        z = np.load(imd_path)
        st, lat, lon = z["stack"], z["lat"], z["lon"]
        iidx = pd.date_range(str(z["start"]), periods=st.shape[0], freq="MS")
        geoms = load_districts(PILOT)
        from shapely import contains_xy
        from shapely.ops import unary_union
        u = unary_union(list(geoms.values()))
        LON, LAT = np.meshgrid(lon, lat)
        inside = contains_xy(u, LON, LAT) & np.isfinite(st).all(axis=0)
        rr, cc = np.nonzero(inside)
        icells = {f"{r}_{c}": pd.Series(st[:, r, c], index=iidx) for r, c in zip(rr, cc)}
        print("IMD cells in pilot:", len(icells))
        isp = cell_spi(icells, p["scale"], ("1951-01-01", "2000-12-01"))
        iep = regional_episodes(isp.loc["1999-07-01":], p["cell_threshold"], p["area_fraction"], p["merge_gap"], 2)
        iep = iep[iep.onset >= "2000-01-01"].reset_index(drop=True)
        # also CHIRPS-equivalent fixed reference on IMD (1981-2010) to separate data-source vs reference effects
        isp2 = cell_spi(icells, p["scale"], ("1981-01-01", "2010-12-01"))
        iep2 = regional_episodes(isp2.loc["1999-07-01":], p["cell_threshold"], p["area_fraction"], p["merge_gap"], 2)
        iep2 = iep2[iep2.onset >= "2000-01-01"].reset_index(drop=True)
        frac_all["imd_spi6_ref1951_2000_frac"] = drought_fraction(isp, -1.0).reindex(frac_all.index)
        frac_all.to_parquet(OUT / "regional_drought_fraction.parquet")
        recs = []
        for _, e in ep.iterrows():
            def match(df):
                if df.empty:
                    return None
                ov = df[(df.onset <= e.end) & (df.end >= e.onset)]
                return ";".join(ov.episode_id) if len(ov) else None
            recs.append({"chirps_episode": e.episode_id, "onset": e.onset.date(), "end": e.end.date(),
                         "imd_ref1951_2000": match(iep), "imd_ref1981_2010": match(iep2)})
        for name, df in (("imd_ref1951_2000", iep), ("imd_ref1981_2010", iep2)):
            for _, e in df.iterrows():
                if not ((ep.onset <= e.end) & (ep.end >= e.onset)).any():
                    recs.append({"chirps_episode": None, "onset": e.onset.date(), "end": e.end.date(), name: e.episode_id})
        cmp = pd.DataFrame(recs)
        ifrac = drought_fraction(isp, -1.0)
        ep["imd_max_fraction"] = [round(float(ifrac.loc[e.onset:e.end].max()), 2) for _, e in ep.iterrows()]
        ep["imd_mean_fraction"] = [round(float(ifrac.loc[e.onset:e.end].mean()), 2) for _, e in ep.iterrows()]
        ep["imd_detected_episode"] = [bool(((iep.onset <= e.end) & (iep.end >= e.onset)).any()) for _, e in ep.iterrows()]
        ep["product_agreement"] = np.select([ep.imd_detected_episode, ep.imd_max_fraction >= 0.5],
                                            ["robust (CHIRPS and IMD)", "partial (IMD peak >= 0.5, not an IMD episode)"],
                                            "CHIRPS only")
        ep.to_csv(OUT / "pilot_regional_episodes.csv", index=False)
        cmp.to_csv(OUT / "imd_vs_chirps_episodes.csv", index=False)
        iep.to_csv(OUT / "imd_ref1951_2000_episodes.csv", index=False)
        corr = pd.concat([sp.mean(axis=1), isp.mean(axis=1)], axis=1, keys=["chirps", "imd"]).loc["2000":].corr().iloc[0, 1]
        print(f"regional mean SPI-6 correlation CHIRPS(1981-2010 ref) vs IMD(1951-2000 ref) 2000-2024: {corr:.3f}")
        print("IMD 1951-2000-ref episodes:", len(iep), "; IMD 1981-2010-ref episodes:", len(iep2))

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(2, 1, figsize=(12, 5.5), sharex=True)
    f = frac_all.loc["2000":]
    ax[0].plot(f.index, f.spi6_frac_lt_m1, lw=0.9, label="CHIRPS SPI-6 (ref 1981-2010)")
    if "imd_spi6_ref1951_2000_frac" in f:
        ax[0].plot(f.index, f.imd_spi6_ref1951_2000_frac, lw=0.9, alpha=0.8, label="IMD SPI-6 (ref 1951-2000)")
    ax[0].axhline(p["area_fraction"], color="k", lw=0.6, ls="--")
    ax[0].set_ylabel("fraction of cells SPI<-1")
    ax[0].legend(fontsize=8, loc="upper right")
    for _, e in ep.iterrows():
        for a in ax:
            a.axvspan(e.onset, e.end + pd.DateOffset(months=1), color="tab:red", alpha=0.15, lw=0)
        ax[1].axvspan(e.end + pd.DateOffset(months=1), e.follow_up_end + pd.DateOffset(months=1), color="tab:green",
                      alpha=0.12, lw=0)
    ax[1].plot(f.index, f.spi6_regional_mean, color="k", lw=0.8)
    ax[1].axhline(0, color="grey", lw=0.5)
    ax[1].set_ylabel("regional mean SPI-6")
    ax[0].set_title("Kolar + Chikkaballapura regional drought episodes (red) and follow-up windows (green); retrospective", fontsize=9)
    fig.tight_layout()
    fig.savefig(FIG / "pilot_regional_episodes.png", dpi=170)

    write_manifest(OUT / "event_independence_manifest.json", artefact="pilot_regional_episodes",
                   sources=[{"name": "CHIRPS v3.0 monthly", "native_resolution": "0.05 deg", "licence": "CC BY 4.0",
                             "note": "retrospective product; reference 1981-2010 used for characterisation only"},
                            {"name": "IMD 0.25 deg gridded rainfall", "native_resolution": "0.25 deg",
                             "note": "origin-safe reference 1951-2000", "access_date": str(date.today())}],
                   parameters={"primary": PRIMARY, "follow_up_max": FOLLOW_UP_MAX, "end": str(END.date())},
                   outputs=[OUT / "pilot_regional_episodes.csv", OUT / "episode_sensitivity.csv",
                            OUT / "episode_district_footprint.csv"] + ([OUT / "imd_vs_chirps_episodes.csv"] if cmp is not None else []))
    cols = ["episode_id", "onset", "end", "duration", "peak_fraction", "min_regional_mean_spi", "severity",
            "forecast_origin", "follow_up_end", "follow_up_months", "affected_districts"]
    print(ep[cols].to_string())
    print(sens.pivot_table(index=["scale", "cell_threshold"], columns=["area_fraction", "merge_gap"], values="n_episodes").to_string())
    if cmp is not None:
        print(cmp.to_string())
    return 0


if __name__ == "__main__":
    sys.exit(main())
