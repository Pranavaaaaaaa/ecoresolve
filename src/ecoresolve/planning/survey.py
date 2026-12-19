"""Survey prioritisation under conflicting land-cover maps (Phase 5).

Target: *mapped crop-tree proximity*, the hectares of mapped cropland whose 30 m pixel centres lie within a
Euclidean distance d of at least one distinct mapped tree pixel of the SAME product. It is a field-check
opportunity on a sampling block. It is NOT agroforestry area, suitability, damage, benefit or a planting
recommendation, and a map cannot establish deliberate crop-tree management.

Grid: the original 64 x 64 block grid of 30 m pixels (EPSG:32643, origin x0, y1 per block). Crop pixels are scored
only in a fixed interior (pixel centres >= 135 m, pixel edges >= 120 m from the block edge); the whole block is
available to find tree neighbours.

Selection: for budget k and scenario s, O[s] = sum of the k largest v[b,s] over eligible blocks, and a set S has
regret R[S,s] = 1 - sum_{b in S} v[b,s] / O[s]. The minimax set minimises max_s R[S,s]. Ties are broken by lower
mean regret, then by the alphabetically smallest sorted tuple of block ids. Exact enumeration is used, with exact
rational re-checks of near-ties.
"""
from __future__ import annotations

import itertools
import math
from dataclasses import dataclass, field
from fractions import Fraction

import numpy as np

N = 64
RES = 30.0
PIXEL_HA = RES * RES / 10_000.0       # 0.09 ha
INTERIOR_EDGE_M = 120.0
MISSING = 0       # aggregated code: no valid label
TIE = 254         # aggregated WorldCover code: unresolved modal tie -> unknown

# ------------------------------------------------------------------------------------------------ class lookups
# GLAD GLCLUC 2020 v2 legend (data/raw/glcluc/legend.xlsx): 0-24 terra-firma short vegetation; 25-48 terra-firma
# tree height 3 m .. >25 m; 100-148 wetland; 200-207 open water; 241 snow/ice; 244 cropland; 250 built-up; 254 ocean;
# 255 no data; everything else "not used".
GLCLUC_TREE = tuple(range(27, 49))        # terra-firma trees >= 5 m (27 = 5 m ... 48 = > 25 m)
GLCLUC_CROP = (244,)
GLCLUC_VALID = tuple(range(0, 25)) + tuple(range(25, 49)) + tuple(range(100, 125)) + tuple(range(125, 149)) \
    + tuple(range(200, 208)) + (241, 244, 250, 254)
# ESA WorldCover v100 / v200 map legend (both versions): 10 tree cover, 20 shrubland, 30 grassland, 40 cropland,
# 50 built-up, 60 bare/sparse, 70 snow/ice, 80 permanent water, 90 herbaceous wetland, 95 mangroves, 100 moss/lichen;
# 0 no data. WorldCover "tree cover" is NOT the same class definition as GLCLUC trees >= 5 m.
WC_TREE = (10,)
WC_CROP = (40,)
WC_VALID = (10, 20, 30, 40, 50, 60, 70, 80, 90, 95, 100)


def category(codes: np.ndarray, product: str) -> np.ndarray:
    """Coarse category for disagreement reporting: crop, tree, short_tree, shortveg, grass, shrub, built, water,
    wetland, bare, other, missing, tie."""
    c = np.asarray(codes).astype(int)
    out = np.full(c.shape, "other", dtype=object)
    if product == "glcluc":
        out[(c >= 0) & (c <= 24)] = "shortveg"
        out[(c >= 25) & (c <= 26)] = "short_tree"
        out[np.isin(c, GLCLUC_TREE)] = "tree"
        out[(c >= 100) & (c <= 148)] = "wetland"
        out[((c >= 200) & (c <= 207)) | (c == 254)] = "water"
        out[c == 244] = "crop"
        out[c == 250] = "built"
        out[~np.isin(c, GLCLUC_VALID)] = "missing"
    elif product == "worldcover":
        lut = {10: "tree", 20: "shrub", 30: "grass", 40: "crop", 50: "built", 60: "bare", 70: "other", 80: "water",
               90: "wetland", 95: "wetland", 100: "other"}
        for k, v in lut.items():
            out[c == k] = v
        out[c == TIE] = "tie"
        out[c == MISSING] = "missing"
    else:
        raise ValueError(product)
    return out


def masks(codes: np.ndarray, product: str) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(crop, tree, valid) boolean masks. GLCLUC: valid = a used legend value (255 and 'not used' are invalid).
    WorldCover aggregated: valid = a legend class (MISSING and TIE are invalid)."""
    c = np.asarray(codes).astype(int)
    if product == "glcluc":
        return np.isin(c, GLCLUC_CROP), np.isin(c, GLCLUC_TREE), np.isin(c, GLCLUC_VALID)
    if product == "worldcover":
        return np.isin(c, WC_CROP), np.isin(c, WC_TREE), np.isin(c, WC_VALID)
    raise ValueError(product)


# ------------------------------------------------------------------------------------------------ WorldCover -> 30 m
def modal_aggregate(native: np.ndarray, transform: tuple, x0: float, y1: float, to_lonlat, sub: int = 30,
                    n: int = N, res: float = RES, nodata: int = 0):
    """Area-weighted modal class of a fine geographic raster (codes 0-255) on the 30 m UTM block grid.

    Each 30 m cell is represented by sub x sub equally spaced sample points (default 30 x 30 = 1 m spacing; each point
    stands for 1/sub^2 of the cell area) mapped to the native pixel that contains them (no interpolation), so class
    counts approximate area weights at 1 m. Returns (codes, modal_share, nodata_share):
      * codes: modal class; MISSING if any sample point is nodata or outside the window; TIE if the two largest
        class counts are equal (unresolved at the sampling resolution -> unknown);
      * modal_share: share of the cell's sample points in the modal class (1 - mixed-cell fraction);
      * nodata_share: share of sample points that are nodata / outside.
    `to_lonlat(x, y)` maps UTM coordinates to lon/lat (pyproj Transformer.transform)."""
    a, b, c, d, e, f = transform[:6]
    assert b == 0 and d == 0, "rotated rasters not supported"
    step = res / sub
    off = step / 2 + step * np.arange(n * sub)
    X, Y = np.meshgrid(x0 + off, y1 - off)
    lo, la = to_lonlat(X, Y)
    col = np.floor((np.asarray(lo) - c) / a).astype(int)
    row = np.floor((np.asarray(la) - f) / e).astype(int)
    inside = (row >= 0) & (row < native.shape[0]) & (col >= 0) & (col < native.shape[1])
    vals = np.full(X.shape, nodata, dtype=np.int64)
    vals[inside] = native[row[inside], col[inside]]
    cell = (np.arange(n * sub) // sub)[:, None] * n + (np.arange(n * sub) // sub)[None, :]
    cnt = np.bincount((cell * 256 + vals).ravel(), minlength=n * n * 256).reshape(n * n, 256)
    tot = cnt.sum(axis=1)
    nod = (cnt[:, nodata] / tot).reshape(n, n)
    valid = cnt.copy()
    valid[:, nodata] = 0
    order = np.argsort(-valid, axis=1, kind="stable")
    top, second = valid[np.arange(n * n), order[:, 0]], valid[np.arange(n * n), order[:, 1]]
    codes = order[:, 0].astype(np.uint8)
    codes[top == second] = TIE
    codes[cnt[:, nodata] > 0] = MISSING
    share = np.where(cnt[:, nodata] > 0, 0.0, top / tot)
    return codes.reshape(n, n), share.reshape(n, n), nod


# ------------------------------------------------------------------------------------------------ geometry
def interior_mask(n: int = N, res: float = RES, edge_m: float = INTERIOR_EDGE_M) -> np.ndarray:
    """Pixels whose whole footprint lies >= edge_m from the block edge (centres >= edge_m + res/2)."""
    m = int(math.ceil(edge_m / res))
    msk = np.zeros((n, n), bool)
    msk[m:n - m, m:n - m] = True
    return msk


def offsets(radius_m: float, res: float = RES, tol: float = 1e-9) -> list[tuple[int, int]]:
    """Distinct-pixel offsets whose centre distance is <= radius (closed ball, numerical tolerance tol metres)."""
    r = int(math.floor(radius_m / res + 1e-12))
    return [(di, dj) for di in range(-r, r + 1) for dj in range(-r, r + 1)
            if (di, dj) != (0, 0) and res * math.hypot(di, dj) <= radius_m + tol]


def _shift_any(mask: np.ndarray, offs) -> np.ndarray:
    """out[i,j] = any(mask[i+di, j+dj]) for (di,dj) in offs; positions outside the array count as False."""
    n0, n1 = mask.shape
    out = np.zeros_like(mask, dtype=bool)
    for di, dj in offs:
        src = mask[max(0, di):n0 + min(0, di), max(0, dj):n1 + min(0, dj)]
        out[max(0, -di):n0 + min(0, -di), max(0, -dj):n1 + min(0, -dj)] |= src
    return out


def _shift_all(mask: np.ndarray, offs) -> np.ndarray:
    """out[i,j] = all(mask[i+di, j+dj]) over offs and the focal pixel; outside the array counts as False."""
    return ~_shift_any(~mask, list(offs) + [(0, 0)])


def crop_near_tree(crop: np.ndarray, tree: np.ndarray, radius_m: float) -> np.ndarray:
    """Crop pixels with at least one distinct tree pixel centre within radius (each crop pixel counted once)."""
    return crop & _shift_any(tree, offsets(radius_m))


def neighbourhood_complete(valid: np.ndarray, radius_m: float) -> np.ndarray:
    """Focal pixel and every pixel within radius are valid (and inside the block)."""
    return _shift_all(valid, offsets(radius_m))


@dataclass
class BlockScores:
    block_id: str
    support: np.ndarray                    # common evaluable interior (bool 64x64)
    opportunity: dict = field(default_factory=dict)   # scenario -> bool 64x64 (within support)
    pixels: dict = field(default_factory=dict)        # scenario -> int pixel count (None if no support)


def score_block(block_id: str, design: dict[str, np.ndarray], products: dict[str, str], radii=(60.0, 120.0),
                support_radius: float = 120.0) -> BlockScores:
    """design: map name -> 64x64 codes; products: map name -> 'glcluc' | 'worldcover'.
    Support = interior AND complete support_radius neighbourhood in EVERY design map (same support for all scenarios)."""
    inter = interior_mask()
    sup = inter.copy()
    mk = {}
    for name, codes in design.items():
        crop, tree, valid = masks(codes, products[name])
        mk[name] = (crop, tree)
        sup &= neighbourhood_complete(valid, support_radius)
    out = BlockScores(block_id, sup)
    for name in design:
        crop, tree = mk[name]
        for r in radii:
            key = f"{name}_{int(r)}m"
            opp = crop_near_tree(crop, tree, r) & sup
            out.opportunity[key] = opp
            out.pixels[key] = int(opp.sum()) if sup.any() else None
    return out


def overlap(a: np.ndarray, b: np.ndarray):
    """Pixel-level overlap of two opportunity masks: (intersection, union, jaccard or None when undefined)."""
    i, u = int((a & b).sum()), int((a | b).sum())
    return i, u, (i / u if u else None)


# ------------------------------------------------------------------------------------------------ selection
def optimum(V: np.ndarray, k: int) -> np.ndarray:
    """O[s]: sum of the k largest values per scenario column (integers)."""
    return np.sort(V, axis=0)[::-1][:k].sum(axis=0)


def regret_exact(S_sum: np.ndarray, O: np.ndarray) -> list[Fraction]:
    return [Fraction(int(o) - int(s), int(o)) for s, o in zip(S_sum, O)]


@dataclass
class Selection:
    k: int
    status: str                       # ok | insufficient | trivial | uninformative
    ids: tuple = ()
    max_regret: Fraction | None = None
    mean_regret: Fraction | None = None
    exact_ties_at_optimum: int | None = None
    near_ties_within_tol: int | None = None
    tol: float = 1e-9
    n_sets: int | None = None
    zero_scenarios: tuple = ()


def minimax_select(ids: list[str], V: np.ndarray, k: int, chunk: int = 400_000, tol: float = 1e-9) -> Selection:
    """Exact minimax-regret selection by complete enumeration of all k-subsets (memory-safe chunks).

    V: (n_blocks, n_scenarios) integer pixel counts over ELIGIBLE blocks; ids sorted or not (ties use sorted ids).
    Near-optimal sets (float max regret within tol of the float minimum) are re-evaluated with exact rationals;
    exact ties at the optimum are counted and broken by lower exact mean regret, then the alphabetically smallest
    sorted id tuple."""
    V = np.asarray(V, dtype=np.int64)
    n, m = V.shape
    O = optimum(V, k) if n >= k else None
    if n < k:
        return Selection(k, "insufficient")
    zero = tuple(int(s) for s in np.where(O == 0)[0])
    if zero:
        return Selection(k, "uninformative", zero_scenarios=zero)
    n_sets = math.comb(n, k)
    best = math.inf
    cand: list[tuple[int, ...]] = []
    Of = O.astype(float)
    it = itertools.combinations(range(n), k)
    while True:
        block = list(itertools.islice(it, chunk))
        if not block:
            break
        idx = np.asarray(block, dtype=np.int16)
        S = V[idx].sum(axis=1)
        mr = (1.0 - S / Of).max(axis=1)
        lo = mr.min()
        if lo < best - tol:
            best = lo
            cand = [tuple(r) for r in idx[mr <= best + tol]]
        elif lo <= best + tol:
            cand += [tuple(r) for r in idx[mr <= best + tol]]
            best = min(best, lo)
            cand = [c for c in cand if float(max(regret_exact(V[list(c)].sum(axis=0), O))) <= best + tol]
    exact = []
    for c in cand:
        R = regret_exact(V[list(c)].sum(axis=0), O)
        exact.append((max(R), sum(R, Fraction(0)) / m, tuple(sorted(ids[i] for i in c))))
    mx = min(e[0] for e in exact)
    at = [e for e in exact if e[0] == mx]
    at.sort(key=lambda e: (e[1], e[2]))
    status = "trivial" if n == k else "ok"
    return Selection(k, status, at[0][2], at[0][0], at[0][1], exact_ties_at_optimum=len(at),
                     near_ties_within_tol=len(exact), tol=tol, n_sets=n_sets)


def milp_minimax(V: np.ndarray, k: int):
    """Independent check with an exact MILP (HiGHS): min t s.t. t >= 1 - V[:,s].x/O[s], sum x = k, x binary.
    Returns (objective, mip_gap, x)."""
    from scipy.optimize import Bounds, LinearConstraint, milp
    V = np.asarray(V, dtype=float)
    n, m = V.shape
    O = optimum(V, k)
    c = np.zeros(n + 1)
    c[-1] = 1.0
    A = np.zeros((m + 1, n + 1))
    lb, ub = np.full(m + 1, -np.inf), np.zeros(m + 1)
    for s in range(m):          # 1 - V_s.x / O_s - t <= 0  ->  -V_s/O_s . x - t <= -1
        A[s, :n] = -V[:, s] / O[s]
        A[s, -1] = -1.0
        ub[s] = -1.0
    A[m, :n] = 1.0
    lb[m] = ub[m] = k
    integrality = np.r_[np.ones(n), 0]
    res = milp(c, constraints=LinearConstraint(A, lb, ub), integrality=integrality,
               bounds=Bounds(np.r_[np.zeros(n), 0.0], np.r_[np.ones(n), 1.0]), options={"mip_rel_gap": 0.0})
    gap = getattr(res, "mip_gap", None)
    return float(res.fun), gap, np.round(res.x[:n]).astype(int)


def topk(ids: list[str], score: np.ndarray, k: int) -> tuple[str, ...]:
    """Deterministic top-k: higher score first, ties by block id ascending."""
    order = sorted(range(len(ids)), key=lambda i: (-float(score[i]), ids[i]))
    return tuple(sorted(ids[i] for i in order[:k]))


def mean_normalised(V: np.ndarray) -> np.ndarray:
    """Mean over scenarios of v[b,s] / max_b v[b,s] (0 where a scenario maximum is 0)."""
    V = np.asarray(V, dtype=float)
    mx = V.max(axis=0)
    with np.errstate(invalid="ignore", divide="ignore"):
        Z = np.where(mx > 0, V / np.where(mx > 0, mx, 1), 0.0)
    return Z.mean(axis=1)


def set_regrets(ids: list[str], V: np.ndarray, sel: tuple[str, ...], k: int) -> dict:
    """Hectare totals and exact regrets of a frozen set under every scenario column of V."""
    V = np.asarray(V, dtype=np.int64)
    pos = [ids.index(b) for b in sel]
    O = optimum(V, k)
    S = V[pos].sum(axis=0)
    R = [None if o == 0 else Fraction(int(o) - int(s), int(o)) for s, o in zip(S, O)]
    return {"pixels": S.tolist(), "hectares": (S * PIXEL_HA).round(4).tolist(), "optimum_pixels": O.tolist(),
            "regret": [None if r is None else float(r) for r in R],
            "max_regret": None if None in R else float(max(R)),
            "mean_regret": None if None in R else float(sum(R, Fraction(0)) / len(R))}


def random_sets(n: int, k: int, draws: int, seed: int):
    """Uniform k-subsets: exact enumeration when C(n,k) <= draws, else `draws` seeded independent draws."""
    if math.comb(n, k) <= draws:
        return [tuple(c) for c in itertools.combinations(range(n), k)], "exact_enumeration"
    rng = np.random.default_rng(seed)
    return [tuple(sorted(rng.choice(n, size=k, replace=False).tolist())) for _ in range(draws)], f"{draws}_seeded_draws"


# ------------------------------------------------------------------------------------------------ read guard
class ForbiddenRead(PermissionError):
    pass


def footprint_guard(product: str, bbox_ll, footprints_ll: dict, allowed: set, margin_deg: float = 0.0025) -> str:
    """Allow a read only for an allowed product and a lon/lat bbox inside one development footprint (+ margin)."""
    if product not in allowed:
        raise ForbiddenRead(f"product not allowed: {product}")
    for bid, (a, b, c, d) in footprints_ll.items():
        if (bbox_ll[0] >= a - margin_deg and bbox_ll[1] >= b - margin_deg and bbox_ll[2] <= c + margin_deg
                and bbox_ll[3] <= d + margin_deg):
            return bid
    raise ForbiddenRead(f"bbox outside every development footprint: {tuple(bbox_ll)}")


# ------------------------------------------------------------------------------------------------ hashing
def canonical_json(obj) -> str:
    import json
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), default=str)


def shortlist_hash(obj) -> str:
    """SHA-256 of the canonical JSON of a frozen shortlist object (sorted keys, no whitespace)."""
    import hashlib
    return hashlib.sha256(canonical_json(obj).encode("utf-8")).hexdigest()


def verify_shortlist(obj, expected: str) -> None:
    if shortlist_hash(obj) != expected:
        raise ValueError("frozen shortlist hash mismatch: lists changed after freezing")


# ------------------------------------------------------------------------------------------------ stress bounds
def opportunity_bounds(crop: np.ndarray, tree: np.ndarray, valid: np.ndarray, radius_m: float,
                       support: np.ndarray) -> tuple[int, int, int]:
    """Bounds on the crop-near-tree pixel count on a FIXED support when some labels are unknown (valid=False).

    definite 1: focal valid crop with >= 1 valid tree neighbour within radius;
    definite 0: focal valid non-crop, or focal valid crop whose whole neighbourhood is valid with no tree;
    undetermined: everything else on the support. Returns (lower, upper, n_undetermined)."""
    offs = offsets(radius_m)
    c, t = crop & valid, tree & valid
    one = c & _shift_any(t, offs) & support
    zero = ((valid & ~crop) | (c & ~_shift_any(t, offs) & _shift_all(valid, offs))) & support
    und = support & ~one & ~zero
    return int(one.sum()), int(one.sum() + und.sum()), int(und.sum())
