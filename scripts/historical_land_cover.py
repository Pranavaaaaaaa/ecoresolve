"""Historical land-cover strata for the pilot (Kolar + Chikkaballapura) from GLAD GLCLUC 2000-2020 v2.

Potapov et al. (2022) Front. Remote Sens. 3:856903, doi:10.3389/frsen.2022.856903 (CC BY 4.0).
Epoch maps 2000, 2005, 2010, 2015, 2020 at 0.00025 deg (~27 m); tile 20N_070E.

Strata (configs/glcluc_legend.csv codes):
  tree_tall   25..48 with height >= 5 m (codes 27..48; GLAD 'forest' definition)
  tree_short  codes 25..26 (3-4 m tree cover)
  shortveg_open   codes 2..18   (semi-arid short vegetation, 11-75 % cover) -> scrub / open savanna candidate
  shortveg_dense  codes 19..24  (dense short vegetation, 79-100 % cover)
  sparse      codes 0..1
  wetland_veg 100..148, water 200..207, cropland 244, built 250, other
Natural vs planted vs orchard vs agricultural trees is NOT identifiable from GLCLUC and is not inferred.

Outputs: data/intermediate/glcluc_pilot_epochs.npz (git-ignored), data/processed/land_cover/
  glcluc_strata_by_district.csv, glcluc_transitions_2000_2020.csv, manifest.
"""
from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
from rasterio.features import geometry_mask
from rasterio.windows import from_bounds

import ecoresolve  # noqa: F401
from ecoresolve.geospatial import load_districts, union_bounds
from ecoresolve.provenance import write_manifest

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]
URL = "https://storage.googleapis.com/earthenginepartners-hansen/GLCLU2000-2020/v2/{y}/20N_070E.tif"
EPOCHS = [2000, 2005, 2010, 2015, 2020]
OUT_NPZ = ROOT / "data" / "intermediate" / "glcluc_pilot_epochs.npz"
OUT = ROOT / "data" / "processed" / "land_cover"
STRATA = ["tree_tall", "tree_short", "shortveg_open", "shortveg_dense", "sparse", "cropland", "built",
          "water", "wetland_veg", "other"]


def stratum_codes(a: np.ndarray) -> np.ndarray:
    """Map GLCLUC codes to integer stratum index (position in STRATA)."""
    s = np.full(a.shape, STRATA.index("other"), np.uint8)
    s[(a >= 27) & (a <= 48)] = 0
    s[(a >= 25) & (a <= 26)] = 1
    s[(a >= 2) & (a <= 18)] = 2
    s[(a >= 19) & (a <= 24)] = 3
    s[a <= 1] = 4
    s[a == 244] = 5
    s[a == 250] = 6
    s[(a >= 200) & (a <= 207)] = 7
    s[(a >= 100) & (a <= 148)] = 8
    return s


def main() -> int:
    geoms = load_districts(["Kolar", "Chikkaballapura"])
    bounds = union_bounds(geoms.values(), pad=0.02)
    if not OUT_NPZ.exists():
        maps, transform = [], None
        env = dict(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", CPL_VSIL_CURL_CHUNK_SIZE="8388608",
                   GDAL_HTTP_MULTIRANGE="YES", GDAL_HTTP_MERGE_CONSECUTIVE_RANGES="YES")
        for y in EPOCHS:
            with rasterio.Env(**env), rasterio.open("/vsicurl/" + URL.format(y=y)) as s:
                w = from_bounds(*bounds, s.transform).round_offsets().round_lengths()
                maps.append(s.read(1, window=w))
                transform = s.window_transform(w)
            print("read", y, maps[-1].shape, flush=True)
        OUT_NPZ.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(OUT_NPZ, codes=np.stack(maps), epochs=np.array(EPOCHS), transform=np.array(transform)[:6])
    z = np.load(OUT_NPZ)
    codes, tr = z["codes"], rasterio.Affine(*z["transform"])
    strata = stratum_codes(codes)
    OUT.mkdir(parents=True, exist_ok=True)
    rows, trans = [], []
    for name, g in geoms.items():
        inside = geometry_mask([g], out_shape=codes.shape[1:], transform=tr, invert=True)
        n = int(inside.sum())
        for k, y in enumerate(EPOCHS):
            vals = np.bincount(strata[k][inside], minlength=len(STRATA))
            rows += [{"district": name, "epoch": y, "stratum": s, "pixels": int(v), "fraction": v / n}
                     for s, v in zip(STRATA, vals)]
        a, b = strata[0][inside], strata[-1][inside]
        m = pd.crosstab(pd.Categorical(np.array(STRATA)[a], STRATA), pd.Categorical(np.array(STRATA)[b], STRATA),
                        dropna=False)
        m.index.name, m.columns.name = "stratum_2000", "stratum_2020"
        trans.append(m.stack().rename("pixels").reset_index().assign(district=name))
        # persistence of woody strata through ALL epochs (survivorship check)
        for s in ("tree_tall", "tree_short", "shortveg_open", "shortveg_dense"):
            i = STRATA.index(s)
            start = strata[0][inside] == i
            always = np.all(strata[:, inside][:, start] == i, axis=0).sum()
            rows.append({"district": name, "epoch": "2000-2020", "stratum": f"{s}_persistent_all_epochs",
                         "pixels": int(always), "fraction": always / max(start.sum(), 1)})
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "glcluc_strata_by_district.csv", index=False)
    tdf = pd.concat(trans)
    tdf.to_csv(OUT / "glcluc_transitions_2000_2020.csv", index=False)
    write_manifest(OUT / "glcluc_manifest.json", artefact="glcluc_pilot_strata",
                   sources=[{"name": "GLAD GLCLUC 2000-2020 v2", "url": URL.format(y="{year}"),
                             "doi": "10.3389/frsen.2022.856903", "native_resolution": "0.00025 deg (~27 m)",
                             "licence": "CC BY 4.0", "access_date": str(date.today())}],
                   parameters={"epochs": EPOCHS, "bounds": bounds, "strata": STRATA},
                   outputs=[OUT / "glcluc_strata_by_district.csv", OUT / "glcluc_transitions_2000_2020.csv"],
                   notes="Natural vs planted/orchard not identifiable; maps used as stratifier only (GLAD guidance).")
    piv = df[df.epoch != "2000-2020"].pivot_table(index=["district", "stratum"], columns="epoch", values="fraction")
    print(piv.round(4).to_string())
    print(df[df.epoch == "2000-2020"].round(3).to_string())
    return 0


if __name__ == "__main__":
    sys.exit(main())
