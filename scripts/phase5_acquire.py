"""Phase 5 preflight acquisition: small, anonymous, windowed reads for the 31 Karnataka development footprints only.

Products (and nothing else):
  * ESA WorldCover 2020 v100 (design map) and 2021 v200 (later descriptive stress test), 10 m, Planetary Computer
    STAC collection `esa-worldcover` (anonymous SAS signing).
  * GLAD GLCLUC 2020 v2 native window, read for TWO blocks only, to check registration against the cached 64 x 64
    block grids (the design uses the cached grids; no new GLCLUC download).

Rules (Phase 5 brief, preflight):
  * every request passes `guard()`: product in the allowed set, bbox inside one development footprint + 250 m;
  * one downloader (sequential), at most 2 attempts per failed request, GDAL internal retries disabled;
  * 20-minute total network budget, checked before every request; stalled reads are bounded by a GDAL timeout;
  * no product or year substitution: a missing window stays missing and is logged.
Outputs: data/intermediate/phase5/{wc2020,wc2021}_{block}.npz (native window + transform; git-ignored),
         data/processed/phase5/acquisition_log.jsonl, data/processed/phase5/acquisition_summary.json.
No ranking, proximity metric or per-block crop/tree statistic is computed here.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
from pyproj import Transformer
from rasterio.windows import from_bounds

ROOT = Path(__file__).resolve().parents[1]
INT = ROOT / "data" / "intermediate" / "phase5"
PROC = ROOT / "data" / "processed" / "phase5"
LOG = PROC / "acquisition_log.jsonl"
BUDGET_S = 20 * 60
N, RES = 64, 30.0
ALLOWED = {"wc2020": "1.0.0", "wc2021": "2.0.0", "glcluc2020": None}
GLCLUC_URL = "https://storage.googleapis.com/earthenginepartners-hansen/GLCLU2000-2020/v2/2020/20N_070E.tif"
GENV = dict(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MAX_RETRY="0", GDAL_HTTP_TIMEOUT="60",
            CPL_VSIL_CURL_CHUNK_SIZE="1048576")
TO_LL = Transformer.from_crs("EPSG:32643", "EPSG:4326", always_xy=True)
MARGIN_DEG = 0.0025   # ~ 250-280 m at these latitudes
READ_PAD_DEG = 0.001  # ~ 100-110 m read padding (inside the guard margin)


def blocks() -> pd.DataFrame:
    p = pd.read_csv(ROOT / "data/processed/benchmark/pilot_blocks.csv")
    e = pd.read_csv(ROOT / "data/processed/benchmark_v2/expansion_blocks.csv")
    b = pd.concat([p[["block_id", "district", "x0", "y1"]], e[["block_id", "district", "x0", "y1"]]], ignore_index=True)
    assert len(b) == 31 and b.block_id.is_unique
    return b


def footprint_ll(x0: float, y1: float) -> tuple[float, float, float, float]:
    xs = [x0, x0 + N * RES, x0, x0 + N * RES]
    ys = [y1, y1, y1 - N * RES, y1 - N * RES]
    lo, la = TO_LL.transform(xs, ys)
    return min(lo), min(la), max(lo), max(la)


class Forbidden(PermissionError):
    pass


def guard(product: str, bbox: tuple[float, float, float, float], fps: dict[str, tuple]) -> str:
    """Return the block id whose footprint (+ margin) contains bbox; raise otherwise."""
    if product not in ALLOWED:
        raise Forbidden(f"product not allowed: {product}")
    for bid, (a, b, c, d) in fps.items():
        if bbox[0] >= a - MARGIN_DEG and bbox[1] >= b - MARGIN_DEG and bbox[2] <= c + MARGIN_DEG and bbox[3] <= d + MARGIN_DEG:
            return bid
    raise Forbidden(f"bbox outside every development footprint: {bbox}")


def log(rec: dict) -> None:
    with LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps({"utc": pd.Timestamp.utcnow().isoformat(timespec="seconds"), **rec}) + "\n")


def read_window(href: str, bbox) -> tuple[np.ndarray, rasterio.Affine, str]:
    with rasterio.Env(**GENV), rasterio.open(href) as s:
        w = from_bounds(*bbox, s.transform).round_offsets().round_lengths()
        a = s.read(1, window=w, boundless=True, fill_value=s.nodata if s.nodata is not None else 0)
        return a, s.window_transform(w), str(s.crs)


def main() -> int:
    import planetary_computer as pc
    import pystac_client
    INT.mkdir(parents=True, exist_ok=True)
    PROC.mkdir(parents=True, exist_ok=True)
    t_start = time.time()
    b = blocks()
    fps = {r.block_id: footprint_ll(r.x0, r.y1) for r in b.itertuples()}
    stats = {"requests": 0, "failed_attempts": 0, "budget_exhausted": False, "missing": []}

    def budget_left() -> bool:
        if time.time() - t_start > BUDGET_S:
            stats["budget_exhausted"] = True
            return False
        return True

    def attempt(fn, **meta):
        for k in (1, 2):
            if not budget_left():
                log({**meta, "attempt": k, "status": "skipped_budget"})
                return None
            t0 = time.time()
            stats["requests"] += 1
            try:
                out = fn()
                log({**meta, "attempt": k, "status": "ok", "seconds": round(time.time() - t0, 1)})
                return out
            except Forbidden:
                raise
            except Exception as e:  # noqa: BLE001
                stats["failed_attempts"] += 1
                log({**meta, "attempt": k, "status": "error", "error": repr(e)[:200], "seconds": round(time.time() - t0, 1)})
        return None

    client = attempt(lambda: pystac_client.Client.open("https://planetarycomputer.microsoft.com/api/stac/v1",
                                                       modifier=pc.sign_inplace), product="stac", block="-")
    if client is None:
        print("STAC unavailable")
        return 1
    for r in b.itertuples():
        a_, b_, c_, d_ = fps[r.block_id]
        bbox = (a_ - READ_PAD_DEG, b_ - READ_PAD_DEG, c_ + READ_PAD_DEG, d_ + READ_PAD_DEG)
        for prod in ("wc2020", "wc2021"):
            out = INT / f"{prod}_{r.block_id}.npz"
            if out.exists():
                continue
            assert guard(prod, bbox, fps) == r.block_id
            items = attempt(lambda: list(client.search(collections=["esa-worldcover"], bbox=list(bbox),
                                                       query={"esa_worldcover:product_version": {"eq": ALLOWED[prod]}}).items()),
                            product=prod, block=r.block_id, step="search")
            if not items:
                stats["missing"].append(f"{prod}:{r.block_id}:no_item")
                continue
            mos, tr, crs, used = None, None, None, []
            for it in sorted(items, key=lambda i: i.id):
                got = attempt(lambda it=it: read_window(it.assets["map"].href, bbox), product=prod, block=r.block_id,
                              step="read", item=it.id)
                if got is None:
                    stats["missing"].append(f"{prod}:{r.block_id}:{it.id}")
                    continue
                a, t, c = got
                if mos is None:
                    mos, tr, crs = a.copy(), t, c
                else:
                    assert a.shape == mos.shape and np.allclose(tuple(t), tuple(tr), atol=1e-9), "tiles on different grids"
                    mos = np.where(mos == 0, a, mos)
                used.append(it.id)
            if mos is None:
                continue
            np.savez_compressed(out, data=mos.astype(np.uint8), transform=np.array(tuple(tr)[:6]), crs=crs,
                                items=np.array(used), version=ALLOWED[prod], bbox=np.array(bbox))
        print(r.block_id, round(time.time() - t_start), "s", flush=True)

    # GLCLUC 2020 registration check: 2 blocks (first pilot, first expansion), native window vs cached grid
    reg = []
    for bid in ("B00", "X00"):
        r = b.set_index("block_id").loc[bid]
        a_, b_, c_, d_ = fps[bid]
        bbox = (a_ - READ_PAD_DEG, b_ - READ_PAD_DEG, c_ + READ_PAD_DEG, d_ + READ_PAD_DEG)
        assert guard("glcluc2020", bbox, fps) == bid
        got = attempt(lambda: read_window("/vsicurl/" + GLCLUC_URL, bbox), product="glcluc2020", block=bid, step="read")
        if got is None:
            reg.append({"block_id": bid, "status": "unavailable"})
            continue
        a, t, _ = got
        np.savez_compressed(INT / f"glcluc2020_native_{bid}.npz", data=a, transform=np.array(tuple(t)[:6]))
        reg.append({"block_id": bid, "status": "ok", "native_shape": list(a.shape), "pixel_deg": [t.a, t.e]})
    summ = {"elapsed_s": round(time.time() - t_start, 1), "budget_s": BUDGET_S, **stats, "glcluc_registration_reads": reg,
            "files": sorted(p.name for p in INT.glob("*.npz"))}
    (PROC / "acquisition_summary.json").write_text(json.dumps(summ, indent=1))
    print(json.dumps({k: v for k, v in summ.items() if k != "files"}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
