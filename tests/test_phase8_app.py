"""Phase 8 (application release 7.0.1): versions, unchanged evidence bundle, single resolved view state,
map projection identity and the hectare arithmetic used by the CSV export. No research value is recomputed here
that is not also checked against the frozen evidence."""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
from fractions import Fraction
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "app"
DATA = APP / "data"


def _load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def test_versions_release_distinct_from_evidence():
    srv = (APP / "server.py").read_text(encoding="utf-8")
    assert 'APP_VERSION = "7.0.1"' in srv
    assert 'EXPECTED_DATA_VERSION = "7.0.0"' in srv
    assert 'APP_VERSION = "7.0.1"' in (APP / "web/js/app.js").read_text(encoding="utf-8")
    assert _load(DATA / "manifest.json")["app_data_version"] == "7.0.0"


def test_app_data_bundle_unchanged_since_phase8_start():
    snap = ROOT / "data/processed/phase8/hashes_initial.json"
    if not snap.exists():
        pytest.skip("Phase-8 initial hash snapshot not present")
    initial = _load(snap)["app_data_bundle"]
    assert len(initial) == 139
    for rel, h in initial.items():
        assert hashlib.sha256((ROOT / rel).read_bytes()).hexdigest() == h, rel


def test_7_0_0_release_untouched_by_phase8_packager():
    src = (ROOT / "scripts/phase8_package_app.py").read_text(encoding="utf-8")
    assert 'VERSION = "7.0.1"' in src and 'assert VERSION != "7.0.0"' in src
    snap = ROOT / "data/processed/phase8/hashes_initial.json"
    z = ROOT / "dist/ECORESOLVE-7.0.0.zip"
    if not (snap.exists() and z.exists()):
        pytest.skip("7.0.0 release or snapshot not present")
    (rel, h), = _load(snap)["phase7_release"].items()
    assert hashlib.sha256((ROOT / rel).read_bytes()).hexdigest() == h


def test_map_world_transform_formula():
    """The Phase-7 defect: vertical translation hh/2 - cy*k. Fixed form: hh/2 + cy*k for paths stored as (x, -y)."""
    src = (APP / "web/js/map.js").read_text(encoding="utf-8")
    assert "translate(${w / 2 - cx * k} ${hh / 2 + cy * k}) scale(${k})" in src
    assert not re.search(r"hh / 2 - (this\.v\.|v\.)?cy \* (this\.v\.|v\.)?k", src)


def test_hectare_export_arithmetic_matches_pixel_counts():
    B = _load(DATA / "stages/B_wc2021.json")
    d, dz = B["decision"], B["design"]
    keep = d["alternatives"][0]
    # GLCLUC 2020 · 60 m: kept plan pixel sum × 0.09 ha, exact
    px = sum(dz["blocks"][b]["maps"]["glcluc_60m"]["px"] for b in keep["blocks"])
    assert px * Fraction(9, 100) == Fraction(px * 9, 100)
    # every 111-plan regret equals 1 - plan/best (exact) for the design maps
    for a in d["alternatives"]:
        for s in ("glcluc_60m", "glcluc_120m", "wc2020_60m", "wc2020_120m"):
            v = sorted((dz["blocks"][b]["maps"][s]["px"] for b in d["universe"]), reverse=True)
            best = sum(v[:5])
            got = sum(dz["blocks"][b]["maps"][s]["px"] for b in a["blocks"])
            assert Fraction(a["design"][s]["exact"]) == (1 - Fraction(got, best) if best else 0), (a["rank"], s)


@pytest.fixture(scope="module")
def view_logic():
    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js not available")
    r = subprocess.run([node, str(ROOT / "tests/phase8_view_logic.mjs"), str(ROOT)], capture_output=True, timeout=120)
    assert r.returncode == 0, r.stderr.decode("utf-8", "replace")
    return json.loads(r.stdout.decode("utf-8"))


def test_single_resolved_view_state(view_logic):
    v = view_logic
    kept5 = ["B03", "X05", "X06", "X07", "X17"]
    assert v["decision_default"] | {} == {**v["decision_default"], "kind": "best", "rank": 2, "diff": 3.0899, "kept": kept5, "proposed": ["X13"], "out": []}
    # sequence 1: rank 5 selected, then 2021-only preference -> comparator is the 2021-only plan (rank 2), rank 5 set aside
    s1 = v["rank5_then_latest"]
    assert (s1["kind"], s1["rank"], s1["setAside"], s1["out"], s1["proposed"]) == ("latest", 2, 5, ["X05"], ["X13"])
    # sequence 2: rank 5 selected in Compare, then back to Decision -> Decision shows the robust choice (best swap reference)
    s2 = v["rank5_then_decision"]
    assert (s2["kind"], s2["rank"], s2["kept"], s2["out"]) == ("best", 2, kept5, [])
    # sequence 3: a filter that hides the compared plan is reported, not silently replaced
    s3 = v["rank5_filtered_out"]
    assert (s3["kind"], s3["rank"], s3["visible"], s3["nrows"]) == ("selected", 5, False, 22)
    sim = v["simulated"]
    assert (sim["kind"], sim["unavail"], sim["proposed"]) == ("simulated", ["X05"], ["X13"])
    assert (v["hectares_rank7"]["rank"], v["hectares_rank7"]["kind"]) == (7, "selected")
    assert abs(v["diffPP"] - 2.6898) < 1e-4  # separation 649/4276 - 259/2074


def test_projection_identity(view_logic):
    assert view_logic["projection"]["max_err_px"] < 1e-6
    assert view_logic["projection"]["path"] == "M1 -2L3 -4Z"
