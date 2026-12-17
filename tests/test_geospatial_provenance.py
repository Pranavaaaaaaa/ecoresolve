import json

import numpy as np
from rasterio.transform import from_origin
from shapely.geometry import box

from ecoresolve.geospatial import cell_centre_mask, union_bounds
from ecoresolve.provenance import sha256_file, write_manifest


def test_cell_centre_mask_matches_polygon():
    tr = from_origin(77.0, 14.0, 0.05, 0.05)  # 0.05 deg grid, like CHIRPS
    geom = box(77.1, 13.8, 77.2, 13.9)  # covers exactly 2x2 cell centres
    m = cell_centre_mask(geom, tr, (10, 10))
    assert m.sum() == 4
    rows, cols = np.where(m)
    assert set(rows) == {2, 3} and set(cols) == {2, 3}


def test_union_bounds_with_padding():
    b = union_bounds([box(0, 0, 1, 1), box(2, -1, 3, 0.5)], pad=0.1)
    assert b == (-0.1, -1.1, 3.1, 1.1)


def test_manifest_records_hash_sources_and_environment(tmp_path):
    out = tmp_path / "x.csv"
    out.write_text("a,b\n1,2\n")
    man = write_manifest(tmp_path / "m.json", artefact="t", sources=[{"name": "s", "access_date": "2026-12-17"}],
                         parameters={"p": 1}, outputs=[out, tmp_path / "missing.csv"])
    saved = json.loads((tmp_path / "m.json").read_text())
    assert saved["outputs"][0]["sha256"] == sha256_file(out)
    assert len(saved["outputs"]) == 1  # missing outputs are not silently listed
    assert saved["sources"][0]["name"] == "s" and "python" in saved["environment"]
    assert man["parameters"] == {"p": 1}


def test_manifest_paths_are_repo_relative():
    from ecoresolve.provenance import REPO_ROOT, portable_path
    p = REPO_ROOT / "data" / "processed" / "x.csv"
    assert portable_path(p) == "data/processed/x.csv"
    assert ":" not in portable_path(p) and "Users" not in portable_path(p)
