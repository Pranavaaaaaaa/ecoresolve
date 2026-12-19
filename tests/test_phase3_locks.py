"""Phase-3 lock integrity: design counts, extraction scope, and every derived or cached Phase-3 file (skips files that
have not been generated yet; caches are git-ignored and regenerable)."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
MAN = json.loads((ROOT / "configs" / "phase3_manifest.json").read_text(encoding="utf-8"))
P3 = ROOT / "data" / "processed" / "phase3"
CACHE = ROOT / "data" / "intermediate" / "phase3"
LOCK = pd.Timestamp(MAN["temporal"]["lock_from"])
END = pd.Timestamp(MAN["temporal"]["extraction_end"])


def test_temporal_design_before_lock():
    assert END < LOCK
    # last issue 2022-07-01 -> target Jul..Dec 2022
    last_target = pd.Timestamp("2022-07-01") + pd.DateOffset(months=5)
    assert last_target <= END < LOCK


def test_cells_roles_and_strata():
    c = pd.read_csv(P3 / "cells_phase3.csv")
    dev, test = c[c.role == "development"], c[c.role == "HELD_OUT_TEST"]
    assert len(dev) == 24 and len(test) == 12
    assert dev.biome.value_counts().to_dict() == {"mediterranean": 7, "tropical_rainforest": 5, "temperate_forest": 4,
                                                  "tropical_dry_forest": 3, "savanna": 3, "boreal": 2}
    locked = {tuple(s.split("|")) for s in json.loads((P3 / "lock_lists.json").read_text())["locked_strata_biome_x_realm"]}
    assert not any((b, r) in locked for b, r in zip(dev.biome, dev.realm))
    assert all((b, r) in locked for b, r in zip(test.biome, test.realm))


def _km(lon1, lat1, lon2, lat2):
    lon1, lat1, lon2, lat2 = map(np.radians, (lon1, lat1, lon2, lat2))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 6371.0 * 2 * np.arcsin(np.sqrt(a))


def test_blocks_inside_development_cells_and_separated():
    f = P3 / "blocks_phase3.csv"
    if not f.exists():
        pytest.skip("blocks not drawn yet")
    b = pd.read_csv(f)
    c = pd.read_csv(P3 / "cells_phase3.csv").set_index("cell_id")
    assert (c.loc[b.cell_id, "role"].values == "development").all()
    assert ((b.lon - c.loc[b.cell_id, "lon"].values).abs() < 0.5).all() and ((b.lat - c.loc[b.cell_id, "lat"].values).abs() < 0.5).all()
    test = c[c.role == "HELD_OUT_TEST"]
    for _, r in b.iterrows():   # distance from block centre to the nearest point of each test cell box, minus half-diagonal
        for _, t in test.iterrows():
            nx = np.clip(r.lon, t.lon - 0.5, t.lon + 0.5)
            ny = np.clip(r.lat, t.lat - 0.5, t.lat + 0.5)
            assert _km(r.lon, r.lat, nx, ny) - 1.4 >= MAN["extraction_permission"]["separation_km_from_test_cells"]
    xy = b[["lon", "lat"]].to_numpy()
    for i in range(len(xy)):
        d = _km(xy[i, 0], xy[i, 1], xy[i + 1:, 0], xy[i + 1:, 1])
        assert (d >= MAN["sampling"]["min_separation_m"] / 1000 - 1e-6).all()
    assert (b.design_stratum == "tall_tree").sum() <= MAN["sampling"]["max_primary_blocks"]


def test_cached_scenes_before_extraction_end():
    files = sorted(CACHE.glob("scenes_*.csv")) if CACHE.exists() else []
    if not files:
        pytest.skip("no Phase-3 cache")
    for f in files:
        s = pd.read_csv(f)
        if len(s):
            assert pd.to_datetime(s.datetime, utc=True).max().tz_localize(None) <= END + pd.Timedelta(days=1), f.name
    for f in sorted(CACHE.glob("block_*.npz")):
        ids = np.load(f, allow_pickle=False)["item_ids"]
        dates = pd.to_datetime([i.split("_")[3] for i in ids], format="%Y%m%d") if len(ids) else pd.DatetimeIndex([])
        assert len(dates) == 0 or dates.max() <= END, f.name


@pytest.mark.parametrize("folder", [P3, ROOT / "reports" / "phase3"])
def test_derived_files_respect_lock(folder):
    if not folder.exists():
        pytest.skip("not generated")
    for f in list(folder.glob("*.csv")) + list(folder.glob("*.parquet")):
        if "log" in f.stem:
            continue
        d = pd.read_parquet(f) if f.suffix == ".parquet" else pd.read_csv(f)
        for col in [c for c in d.columns if c in ("issue", "cutoff", "date", "month", "target_end", "datetime")]:
            v = pd.to_datetime(d[col].astype(str).str[:10], errors="coerce").dropna()
            if len(v):
                assert v.max() < LOCK, (f.name, col)
