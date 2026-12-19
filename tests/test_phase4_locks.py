"""Phase-4 lock integrity on generated files (skips until generated): allowlisted cells only, separation, and no date
after 2022-12-31 in any Phase-4 cache or derived file."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
MAN = json.loads((ROOT / "configs" / "phase4_manifest.json").read_text(encoding="utf-8"))
P4 = ROOT / "data" / "processed" / "phase4"
C4 = ROOT / "data" / "intermediate" / "phase4"
END = pd.Timestamp(MAN["access_exception"]["hard_end"])
ALLOW = {c["cell_id"]: c["bounds_lonlat"] for c in MAN["access_exception"]["allowlisted_cells"]}


def test_manifest_allowlist_matches_phase3_locks():
    lock = json.loads((ROOT / "data/processed/phase3/lock_lists.json").read_text())
    assert set(ALLOW) == {c["cell_id"] for c in lock["international_test_cells"]}
    assert lock["temporal_lock_from"] == "2023-06-01" and END < pd.Timestamp(lock["temporal_lock_from"])


def test_phase4_blocks_inside_allowlisted_cells():
    f = P4 / "blocks_phase4.csv"
    if not f.exists():
        pytest.skip("blocks not drawn yet")
    b = pd.read_csv(f)
    assert set(b.cell_id) <= set(ALLOW) and len(b) <= 48 and (b.groupby("cell_id").size() <= 4).all()
    for r in b.itertuples():
        x0, y0, x1, y1 = ALLOW[r.cell_id]
        assert x0 < r.lon < x1 and y0 < r.lat < y1
    assert (b.min_dist_dev_centre_km - 2 * 1.358 >= 10).all()


def test_phase4_caches_end_by_2022():
    if not C4.exists():
        pytest.skip("no Phase-4 cache")
    for f in C4.glob("scenes_*.csv"):
        s = pd.read_csv(f)
        if len(s):
            assert pd.to_datetime(s.datetime, utc=True).max().tz_localize(None) <= END + pd.Timedelta(days=1), f.name
    for f in C4.glob("block_*.npz"):
        ids = np.load(f, allow_pickle=False)["item_ids"]
        if len(ids):
            assert pd.to_datetime([i.split("_")[3] for i in ids], format="%Y%m%d").max() <= END, f.name
    for f in C4.glob("rain_*.csv"):
        assert pd.to_datetime(pd.read_csv(f).month).max() <= END, f.name
    for f in C4.glob("fire_*.npz"):
        assert pd.to_datetime(np.load(f, allow_pickle=False)["months"]).max() <= END, f.name


def test_heldout_cells_remain_sealed_after_option_1():
    """Strategist Option 1 (2026-12-19): no held-out Landsat, fire, rainfall, record or prediction file may exist."""
    s = json.loads((P4 / "sealed_holdouts.json").read_text(encoding="utf-8"))
    assert {c["cell_id"] for c in s["cells"]} == set(ALLOW)
    assert sum(c["blocks_drawn"] > 0 for c in s["cells"]) == 10
    forbidden = ["block_H*.npz", "scenes_H*.csv", "rain_H*.csv", "fire_H*.npz", "features_phase4*.parquet", "labels_phase4*.parquet"]
    for pat in forbidden:
        assert not list((ROOT / "data").rglob(pat)), pat
    rep = ROOT / "reports" / "phase4"
    assert not (rep / "prediction_hash_ledger.json").exists() and not (rep / "confirmation_summary.json").exists()
    log = [json.loads(x) for x in (P4 / "extraction_log_phase4.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    assert {r["stage"] for r in log} <= {"select"}
