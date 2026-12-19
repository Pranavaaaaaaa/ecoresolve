"""Phase 5 planning library on MOCK rasters (SYNTHETIC test fixtures only; no real data)."""
from __future__ import annotations

import itertools
import math
from fractions import Fraction

import numpy as np
import pandas as pd
import pytest

from ecoresolve.planning import monitoring as MO
from ecoresolve.planning import survey as SV


# ------------------------------------------------------------------------------------------------ class mappings
def test_glcluc_lookup_matches_legend():
    c = np.array([24, 25, 26, 27, 48, 49, 125, 148, 244, 250, 200, 255])
    crop, tree, valid = SV.masks(c, "glcluc")
    assert tree.tolist() == [False, False, False, True, True, False, False, False, False, False, False, False]
    assert crop.tolist() == [False] * 8 + [True, False, False, False]
    assert valid.tolist() == [True, True, True, True, True, False, True, True, True, True, True, False]
    cat = SV.category(c, "glcluc")
    assert list(cat[[1, 3, 6, 8, 9, 10]]) == ["short_tree", "tree", "wetland", "crop", "built", "water"]


def test_worldcover_lookup_and_unknowns():
    c = np.array([10, 20, 30, 40, 50, 80, 0, SV.TIE])
    crop, tree, valid = SV.masks(c, "worldcover")
    assert tree.tolist() == [True] + [False] * 7
    assert crop.tolist() == [False, False, False, True, False, False, False, False]
    assert valid.tolist() == [True] * 6 + [False, False]
    # water, built-up, grass and shrub are never crop
    assert not crop[[1, 2, 4, 5]].any()


def test_pixel_area_units():
    assert SV.PIXEL_HA == pytest.approx(0.09)
    assert SV.interior_mask().sum() * SV.PIXEL_HA == pytest.approx(282.24)


# ------------------------------------------------------------------------------------------------ geometry
def test_offsets_inclusive_radius():
    o60 = set(SV.offsets(60))
    assert (0, 2) in o60 and (1, 1) in o60 and (1, 2) not in o60 and (0, 0) not in o60
    assert len(o60) == 12
    o120 = SV.offsets(120)
    assert (0, 4) in o120 and (3, 3) not in o120 and (2, 3) in o120  # 30*sqrt(13)=108.2 m
    assert all(30 * math.hypot(*d) <= 120 + 1e-9 for d in o120)


def test_interior_edges():
    m = SV.interior_mask()
    assert m[4, 4] and not m[3, 10] and not m[60, 10] and m[59, 59]
    # pixel 4 edge is at 120 m from the block edge, centre at 135 m
    assert 4 * 30 == 120


def test_no_double_counting_and_distinct_tree():
    crop = np.zeros((64, 64), bool)
    tree = np.zeros((64, 64), bool)
    crop[30, 30] = True
    tree[29, 30] = tree[31, 30] = tree[30, 29] = True      # three neighbours: still one crop pixel
    assert SV.crop_near_tree(crop, tree, 60).sum() == 1
    # a pixel that is both crop and tree cannot exist in one categorical map; the focal pixel is never its own tree
    crop2 = np.zeros((64, 64), bool)
    crop2[10, 10] = True
    assert SV.crop_near_tree(crop2, crop2, 60).sum() == 0


def test_radius_boundary_counts():
    crop = np.zeros((64, 64), bool)
    tree = np.zeros((64, 64), bool)
    crop[30, 30] = True
    tree[30, 32] = True                     # 60 m exactly -> counted
    assert SV.crop_near_tree(crop, tree, 60).sum() == 1
    tree[:] = False
    tree[31, 32] = True                     # 67.1 m -> not at 60 m, yes at 120 m
    assert SV.crop_near_tree(crop, tree, 60).sum() == 0
    assert SV.crop_near_tree(crop, tree, 120).sum() == 1


def _mock_maps():
    g = np.full((64, 64), 10, np.uint8)       # GLCLUC short vegetation
    w = np.full((64, 64), 30, np.uint8)       # WorldCover grassland
    g[20:30, 20:30] = 244
    g[20:30, 30] = 30                          # trees (>= 5 m) right of the crop patch
    w[20:30, 20:30] = 40
    w[20:30, 31] = 10                          # WorldCover trees one pixel further away
    return g, w


def test_score_block_scenarios_and_support():
    g, w = _mock_maps()
    s = SV.score_block("T", {"glcluc": g, "wc2020": w}, {"glcluc": "glcluc", "wc2020": "worldcover"})
    assert s.support.sum() == SV.interior_mask().sum()
    assert s.pixels["glcluc_60m"] == 10 * 2       # columns 28, 29 within 60 m of column 30
    assert s.pixels["wc2020_60m"] == 10 * 1       # column 29 within 60 m of column 31
    assert s.pixels["glcluc_120m"] == 10 * 4
    assert s.pixels["wc2020_120m"] == 10 * 3


def test_missing_label_removes_support_not_counted_as_zero():
    g, w = _mock_maps()
    w[25, 25] = SV.TIE
    s = SV.score_block("T", {"glcluc": g, "wc2020": w}, {"glcluc": "glcluc", "wc2020": "worldcover"})
    lost = SV.interior_mask().sum() - s.support.sum()
    assert lost == len(SV.offsets(120)) + 1                  # focal + full 120 m neighbourhood excluded
    assert not s.support[25, 25] and not s.support[25, 29]
    # an all-missing block has no support -> None (missing), not 0 (measured zero)
    s2 = SV.score_block("E", {"glcluc": np.full((64, 64), 255, np.uint8), "wc2020": w},
                        {"glcluc": "glcluc", "wc2020": "worldcover"})
    assert s2.pixels["glcluc_60m"] is None
    # a block with support and no crop is a measured zero
    s3 = SV.score_block("Z", {"glcluc": np.full((64, 64), 10, np.uint8), "wc2020": np.full((64, 64), 30, np.uint8)},
                        {"glcluc": "glcluc", "wc2020": "worldcover"})
    assert s3.pixels["glcluc_60m"] == 0


def test_overlap_undefined_when_empty():
    a = np.zeros((4, 4), bool)
    assert SV.overlap(a, a) == (0, 0, None)
    b = a.copy()
    b[0, 0] = True
    assert SV.overlap(b, b)[2] == 1.0


# ------------------------------------------------------------------------------------------------ registration
def test_modal_aggregate_registration_and_ties():
    from pyproj import Transformer
    to_ll = Transformer.from_crs("EPSG:32643", "EPSG:4326", always_xy=True).transform
    x0, y1 = 700020.0, 1500000.0
    lo, la = to_ll([x0 - 100, x0 + 2100], [y1 + 100, y1 - 2100])
    a = 1 / 12000                                   # ~9.2 m native pixels
    cols = int((lo[1] - lo[0]) / a) + 2
    rows = int((la[0] - la[1]) / a) + 2
    native = np.full((rows, cols), 40, np.uint8)
    tr = (a, 0.0, lo[0], 0.0, -a, la[0])
    codes, share, nod = SV.modal_aggregate(native, tr, x0, y1, to_ll, sub=10)
    assert (codes == 40).all() and np.allclose(share, 1) and np.allclose(nod, 0)
    native[:, : cols // 2] = 10                     # left half trees -> majority per cell is deterministic
    native[0, 0] = 0
    codes, share, nod = SV.modal_aggregate(native, tr, x0, y1, to_ll, sub=10)
    assert set(np.unique(codes)) <= {10, 40, SV.TIE, SV.MISSING}
    assert (codes[:, 0] == 10).all() and (codes[:, -1] == 40).all()
    # explicit tie: a 2-class native raster split exactly at a cell's midline gives TIE in that column
    native2 = np.zeros((4, 4), np.uint8)
    native2[:, :2] = 10
    native2[:, 2:] = 40
    ident = lambda x, y: (np.asarray(x), np.asarray(y))  # noqa: E731
    c2, s2, _ = SV.modal_aggregate(native2, (15.0, 0, 0.0, 0, -15.0, 60.0), 0.0, 60.0, ident, sub=10, n=2, res=30.0)
    assert c2[0, 0] == 10 and c2[0, 1] == 40
    c3, _, _ = SV.modal_aggregate(native2, (15.0, 0, 0.0, 0, -15.0, 60.0), 15.0, 60.0, ident, sub=10, n=1, res=30.0)
    assert c3[0, 0] == SV.TIE


def test_modal_aggregate_nodata_is_missing():
    ident = lambda x, y: (np.asarray(x), np.asarray(y))  # noqa: E731
    native = np.full((4, 4), 40, np.uint8)
    native[0, 0] = 0
    c, s, nod = SV.modal_aggregate(native, (15.0, 0, 0.0, 0, -15.0, 60.0), 0.0, 60.0, ident, sub=10, n=2, res=30.0)
    assert c[0, 0] == SV.MISSING and c[1, 1] == 40 and nod[0, 0] == pytest.approx(0.25)


# ------------------------------------------------------------------------------------------------ selection
def _brute(ids, V, k):
    O = SV.optimum(V, k)
    best = None
    for c in itertools.combinations(range(len(ids)), k):
        R = SV.regret_exact(V[list(c)].sum(axis=0), O)
        key = (max(R), sum(R, Fraction(0)) / V.shape[1], tuple(sorted(ids[i] for i in c)))
        best = key if best is None or key < best else best
    return best


@pytest.mark.parametrize("seed", [0, 1, 2, 3])
def test_minimax_matches_brute_force_and_milp(seed):
    rng = np.random.default_rng(seed)
    ids = [f"B{i:02d}" for i in range(11)]
    V = rng.integers(0, 400, size=(11, 4))
    for k in (3, 5):
        sel = SV.minimax_select(ids, V, k, chunk=37)
        mx, mean, tup = _brute(ids, V, k)
        assert sel.ids == tup and sel.max_regret == mx and sel.mean_regret == mean
        obj, gap, x = SV.milp_minimax(V, k)
        assert obj == pytest.approx(float(mx), abs=1e-7)
        assert x.sum() == k


def test_deterministic_ties_alphabetical():
    ids = ["C", "A", "B", "D"]
    V = np.array([[5, 5], [5, 5], [5, 5], [1, 1]])
    sel = SV.minimax_select(ids, V, 2)
    assert sel.ids == ("A", "B") and sel.exact_ties_at_optimum == 3
    assert SV.topk(ids, V[:, 0], 2) == ("A", "B")


def test_unavailable_and_insufficient_scenarios():
    ids = ["A", "B", "C"]
    V = np.array([[3, 0], [2, 0], [1, 0]])
    assert SV.minimax_select(ids, V, 2).status == "uninformative"
    assert SV.minimax_select(ids, V, 2).zero_scenarios == (1,)
    assert SV.minimax_select(ids, np.array([[1, 1]]), 2).status == "insufficient"
    assert SV.minimax_select(ids, np.array([[3, 1], [2, 2], [1, 3]]), 3).status == "trivial"


def test_set_regrets_and_random_sets():
    ids = ["A", "B", "C", "D"]
    V = np.array([[4, 0], [3, 1], [2, 2], [1, 3]])
    r = SV.set_regrets(ids, V, ("A", "B"), 2)
    assert r["regret"][0] == 0 and r["regret"][1] == pytest.approx(1 - 1 / 5)
    sets, how = SV.random_sets(4, 2, 100, seed=1)
    assert how == "exact_enumeration" and len(sets) == 6
    sets, how = SV.random_sets(30, 5, 50, seed=1)
    assert len(sets) == 50 and all(len(set(s)) == 5 for s in sets)
    assert sets == SV.random_sets(30, 5, 50, seed=1)[0]


def test_mean_normalised_zero_column():
    V = np.array([[2, 0], [1, 0]])
    assert SV.mean_normalised(V).tolist() == [0.5, 0.25]


# ------------------------------------------------------------------------------------------------ guard and hashes
def test_forbidden_reads():
    fps = {"B00": (78.0, 13.0, 78.02, 13.02)}
    assert SV.footprint_guard("wc2020", (78.0, 13.0, 78.02, 13.02), fps, {"wc2020", "wc2021"}) == "B00"
    with pytest.raises(SV.ForbiddenRead):
        SV.footprint_guard("landsat", (78.0, 13.0, 78.02, 13.02), fps, {"wc2020", "wc2021"})
    with pytest.raises(SV.ForbiddenRead):
        SV.footprint_guard("wc2020", (77.0, 13.0, 78.02, 13.02), fps, {"wc2020"})


def test_acquisition_script_guard_rejects_outside_reads():
    import importlib.util
    import pathlib
    p = pathlib.Path(__file__).resolve().parents[1] / "scripts" / "phase5_acquire.py"
    spec = importlib.util.spec_from_file_location("p5a", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    fps = {"B00": (78.0, 13.0, 78.02, 13.02)}
    with pytest.raises(m.Forbidden):
        m.guard("era5", (78.0, 13.0, 78.02, 13.02), fps)
    with pytest.raises(m.Forbidden):
        m.guard("wc2020", (75.0, 14.0, 75.5, 14.5), fps)
    assert set(m.ALLOWED) == {"wc2020", "wc2021", "glcluc2020"}


def test_shortlist_hash_integrity():
    obj = {"k5": {"minimax": ["B01", "X02"]}, "seed": 1}
    h = SV.shortlist_hash(obj)
    SV.verify_shortlist({"seed": 1, "k5": {"minimax": ["B01", "X02"]}}, h)   # key order irrelevant
    with pytest.raises(ValueError):
        SV.verify_shortlist({"k5": {"minimax": ["B01", "X03"]}, "seed": 1}, h)


def test_opportunity_bounds():
    crop = np.zeros((64, 64), bool)
    tree = np.zeros((64, 64), bool)
    valid = np.ones((64, 64), bool)
    sup = SV.interior_mask()
    crop[30, 30] = crop[40, 40] = True
    tree[30, 31] = True
    assert SV.opportunity_bounds(crop, tree, valid, 60, sup) == (1, 1, 0)
    valid[40, 41] = False   # unknown label: the unknown pixel itself (could be crop) and the crop pixel next to it
    assert SV.opportunity_bounds(crop, tree, valid, 60, sup) == (1, 3, 2)


# ------------------------------------------------------------------------------------------------ monitoring
def test_monitoring_never_infers_zero():
    empty = pd.DataFrame(columns=["G_status", "M_status", "baseline_ok"])
    assert MO.joint_flags(empty)["status"] == "unavailable_no_cohort"
    rows = pd.DataFrame({"G_status": ["recovered"] * 3 + ["not_impacted"] * 20,
                         "M_status": ["right_censored"] * 3 + ["not_impacted"] * 20, "baseline_ok": True})
    out = MO.joint_flags(rows, min_n=10)
    assert out["shares"] is None and out["n_impacted_both"] == 3 and out["status"].startswith("suppressed")
    rows = pd.DataFrame({"G_status": ["recovered"] * 8 + ["right_censored"] * 4,
                         "M_status": ["recovered"] * 6 + ["right_censored"] * 6, "baseline_ok": True})
    out = MO.joint_flags(rows, min_n=10)
    assert out["shares"]["both_recovered"] == pytest.approx(0.5)
    assert out["shares"]["unresolved"] == pytest.approx(0.5)
    assert out["counts"]["both_censored"] == 4


# ------------------------------------------------------------------------------------------------ run script on mocks
def _load_run():
    import importlib.util
    import pathlib
    p = pathlib.Path(__file__).resolve().parents[1] / "scripts" / "phase5_run.py"
    spec = importlib.util.spec_from_file_location("p5run", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_run_script_selection_pipeline_on_mock_values():
    R = _load_run()
    rng = np.random.default_rng(7)
    ids = [f"M{i:02d}" for i in range(12)]
    V = rng.integers(0, 300, size=(12, 4))
    sel = R.select_all(ids, V, "mock")
    for k in ("3", "5", "8"):
        d = sel["budgets"][k]
        assert d["milp_agrees_on_objective"] and len(d["minimax"]) == int(k)
    rows = R.evaluate_lists(ids, V, sel, R.SCEN)
    mm = [r for r in rows if r["method"] == "minimax" and r["k"] == 5][0]
    for r in rows:
        if r["k"] == 5:
            assert r["max_regret"] >= mm["max_regret"] - 1e-12      # minimax is never beaten on its own criterion
    rnd, sets = R.random_benchmark(ids, V, 5, seed=1, draws=100)
    assert rnd["n_sets"] == 100 and float(rnd["max_regret_quantiles"]["0.05"]) >= mm["max_regret"] - 1e-12


def test_run_script_eligibility_rules():
    R = _load_run()
    t = pd.DataFrame({"block_id": ["A", "B", "C"], "support_frac": [0.95, 0.89, 0.99],
                      **{f"v_{s}_px": [5, 5, 0] for s in R.SCEN}})
    e = R.eligibility(t)
    assert e.eligible.tolist() == [True, False, False]
    assert e.exclusion.tolist() == ["", "X_SUPPORT_LT_0.90", "X_ZERO_ALL_SCENARIOS"]


def test_config_frozen_values():
    R = _load_run()
    assert R.CFG["metric"]["radii_m"] == [60, 120]
    assert R.CFG["support"]["quality_rule"].startswith("eligible only if common support >= 0.90")
    assert R.CFG["universe"]["budgets"] == {"primary": 5, "sensitivity": [3, 8]}
    assert R.BUDGETS == [3, 5, 8]
    assert R.ambiguous_taluk_blocks() == ["B01", "X11", "X12", "X15", "X16"]
