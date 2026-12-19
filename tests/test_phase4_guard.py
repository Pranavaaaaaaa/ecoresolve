"""Phase-4 access guard: forbidden requests fail, allowlisted requests pass (uses the committed manifest only;
no network access)."""
import json
from pathlib import Path

import pandas as pd
import pytest

from ecoresolve.evaluation.holdout_guard import AccessDenied, Allowlist

ROOT = Path(__file__).resolve().parents[1]
MAN = ROOT / "configs" / "phase4_manifest.json"
G = Allowlist.from_manifest(MAN)
CELLS = pd.read_csv(ROOT / "data" / "processed" / "phase3" / "cells_phase3.csv")
ARNHEM = "savanna|Australasia|+131.5|-13.5"


def _box(lon, lat, h=0.01):
    return (lon - h, lat - h, lon + h, lat + h)


def test_allowlist_is_exactly_the_12_heldout_cells():
    test = set(CELLS[CELLS.role == "HELD_OUT_TEST"].cell_id)
    lock = {c["cell_id"] for c in json.loads((ROOT / "data/processed/phase3/lock_lists.json").read_text())["international_test_cells"]}
    assert set(G.cells) == test == lock and len(test) == 12
    assert ARNHEM in G.cells   # Arnhem Land is a member, so it is included (fire rule applies)


def test_allowlisted_block_request_passes():
    lon, lat = 131.5, -13.5
    assert G.check("landsat", _box(lon + 0.2, lat - 0.2), "2002-06-01", "2022-12-31") == ARNHEM
    assert G.check("glcluc", _box(lon, lat)) == ARNHEM
    assert G.check("modis_fire", _box(lon, lat), "2010-01-01", "2022-12-31") == ARNHEM
    assert G.check("chirps", (lon - 1, lat - 1, lon + 1, lat + 1), "1981-01-01", "2022-12-31") == ARNHEM
    assert G.check("era5", (lon + 0.75, lat - 0.75, lon + 0.75, lat - 0.75), "1981-01-01", "2022-12-31") == ARNHEM


@pytest.mark.parametrize("cell", list(CELLS[CELLS.role == "development"].cell_id))
def test_every_development_cell_is_forbidden(cell):
    r = CELLS.set_index("cell_id").loc[cell]
    with pytest.raises(AccessDenied):
        G.check("landsat", _box(r.lon, r.lat), "2002-06-01", "2022-12-31")


def test_karnataka_is_forbidden():
    for lon, lat in ((75.7, 16.8), (76.6, 16.2), (75.9, 14.5), (75.8, 12.4), (78.1, 13.1)):   # Bijapur, Raichur, Davanagere, Kodagu, Kolar
        with pytest.raises(AccessDenied):
            G.check("landsat", _box(lon, lat), "2002-06-01", "2022-12-31")
        with pytest.raises(AccessDenied):
            G.check("era5", (lon, lat, lon, lat), "1981-01-01", "2022-12-31")


def test_unlisted_location_is_forbidden():
    with pytest.raises(AccessDenied):
        G.check("landsat", _box(10.0, 50.0), "2002-06-01", "2022-12-31")


def test_dates_on_or_after_2023_are_forbidden():
    with pytest.raises(AccessDenied):
        G.check("landsat", _box(131.5, -13.5), "2002-06-01", "2023-01-01")
    with pytest.raises(AccessDenied):
        G.check("era5", (131.5, -13.5, 131.5, -13.5), "1981-01-01", "2023-05-31")
    with pytest.raises(AccessDenied):
        G.check("modis_fire", _box(131.5, -13.5), "2010-01-01", "2023-06-30")


def test_landsat_before_window_and_missing_end_are_forbidden():
    with pytest.raises(AccessDenied):
        G.check("landsat", _box(131.5, -13.5), "1999-01-01", "2022-12-31")
    with pytest.raises(AccessDenied):
        G.check("landsat", _box(131.5, -13.5), "2002-06-01", None)


def test_rainfall_margin_does_not_extend_to_landsat():
    with pytest.raises(AccessDenied):
        G.check("landsat", (130.5, -14.5, 132.5, -12.5), "2002-06-01", "2022-12-31")


def test_unknown_source_and_unlisted_cell_are_forbidden():
    with pytest.raises(AccessDenied):
        G.check("sentinel2", _box(131.5, -13.5), "2016-01-01", "2022-12-31")
    with pytest.raises(AccessDenied):
        G.check_cell("tropical_rainforest|Indomalayan|+81.5|+19.5")
    G.check_cell(ARNHEM)


def test_bbox_spanning_two_cells_is_forbidden():
    # the two Nearctic boreal cells are 9 deg apart: one bbox covering both cannot lie inside one cell
    with pytest.raises(AccessDenied):
        G.check("landsat", (-75.9, 55.6, -66.1, 56.9), "2002-06-01", "2022-12-31")
