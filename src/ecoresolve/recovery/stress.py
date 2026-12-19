"""Phase-3 joint spectral-stress monitoring rule, risk set, labels and issue-time features (research/phase3_protocol.md).

Arrays are (n_months, n_pixels) on a regular monthly index; NaN = no valid observation. Every function that builds an
issue-time quantity receives the full arrays but reads only months <= cutoff (asserted by the cutoff-invariance tests);
labels read only the target months [issue, issue + horizon).
"""
from __future__ import annotations

import warnings
from dataclasses import dataclass, field

import numpy as np

from .baseline import episode_baseline

THR = -1.0
MAX_GAP = 3
HORIZON = 6
MIN_JOINT_VALID = 4


# ------------------------------------------------------------------------------------------------ run rules
def has_run(z: np.ndarray, thr: float = THR, max_gap: int = MAX_GAP) -> np.ndarray:
    """(T, P) -> (P,) bool: two successive valid observations both <= thr with <= max_gap missing months between them."""
    z = np.asarray(z, dtype=float)
    T, P = z.shape
    last_t = np.full(P, -10_000)
    last_low = np.zeros(P, bool)
    out = np.zeros(P, bool)
    for t in range(T):
        v = np.isfinite(z[t])
        low = v & (z[t] <= thr)
        close = (t - last_t - 1) <= max_gap
        out |= low & last_low & close
        last_t = np.where(v, t, last_t)
        last_low = np.where(v, low, last_low)
    return out


def determinate_no_run(z: np.ndarray, thr: float = THR, max_gap: int = MAX_GAP) -> np.ndarray:
    """No run AND no valid value <= thr whose immediately preceding or following month (inside the window) is missing:
    missing data could not have completed a run."""
    z = np.asarray(z, dtype=float)
    v = np.isfinite(z)
    low = v & (z <= thr)
    miss = ~v
    prev_miss = np.zeros_like(miss)
    prev_miss[1:] = miss[:-1]
    next_miss = np.zeros_like(miss)
    next_miss[:-1] = miss[1:]
    risky = (low & (prev_miss | next_miss)).any(axis=0)
    return ~has_run(z, thr, max_gap) & ~risky


def simultaneous_run(zG: np.ndarray, zM: np.ndarray, thr: float = THR, max_gap: int = MAX_GAP) -> np.ndarray:
    """Stricter sensitivity: run on the joint series (month valid only if both valid; value = max(zG, zM))."""
    j = np.where(np.isfinite(zG) & np.isfinite(zM), np.fmax(zG, zM), np.nan)
    return has_run(j, thr, max_gap)


POS, NEG, UNRES = 1, 0, -1


def label(zG: np.ndarray, zM: np.ndarray, rule: str = "joint") -> tuple[np.ndarray, np.ndarray]:
    """Target-window labels per pixel: 1 positive, 0 sufficiently observed negative, -1 unresolved.
    Returns (status, n_jointly_valid)."""
    jv = (np.isfinite(zG) & np.isfinite(zM)).sum(axis=0)
    if rule == "joint":
        pos = has_run(zG) & has_run(zM)
        det = determinate_no_run(zG) | determinate_no_run(zM)
    elif rule == "simultaneous":
        j = np.where(np.isfinite(zG) & np.isfinite(zM), np.fmax(zG, zM), np.nan)
        pos = has_run(j)
        det = determinate_no_run(j)
    else:
        raise ValueError(rule)
    neg = ~pos & (jv >= MIN_JOINT_VALID) & det
    st = np.full(zG.shape[1], UNRES, dtype=np.int8)
    st[pos] = POS
    st[neg] = NEG
    return st, jv


def fractions(status: np.ndarray) -> dict:
    n = int(status.size)
    p, u = int((status == POS).sum()), int((status == UNRES).sum())
    lo = p / n if n else np.nan
    up = (p + u) / n if n else np.nan
    return {"n": n, "positive": p, "negative": int((status == NEG).sum()), "unresolved": u, "lower": lo, "upper": up,
            "mid": (lo + up) / 2 if n else np.nan}


# ------------------------------------------------------------------------------------------------ calendar
def observable_months(valid_share_by_month: np.ndarray, month_of_year: np.ndarray, pixel_share: float = 0.30,
                      year_share: float = 0.50) -> np.ndarray:
    """valid_share_by_month: (T,) share of a block's pixels valid in each month of the pre-issue window.
    Returns (12,) bool: calendar month observable if >= pixel_share valid in >= year_share of years."""
    out = np.zeros(12, bool)
    for m in range(12):
        s = valid_share_by_month[month_of_year == m + 1]
        out[m] = len(s) > 0 and np.mean(s >= pixel_share) >= year_share
    return out


def cell_calendar(observable: np.ndarray) -> dict:
    """observable: (12,) bool (median over blocks). Returns {'kind', 'start_months'} per the frozen rule."""
    h1 = int(observable[0:6].sum())
    h2 = int(observable[6:12].sum())
    if h1 >= 4 and h2 >= 4:
        return {"kind": "half_years", "start_months": [1, 7], "h1": h1, "h2": h2}
    if h1 >= 4 or h2 >= 4:
        return {"kind": "half_year_single", "start_months": [1] if h1 >= 4 else [7], "h1": h1, "h2": h2}
    best, s_best = -1, None
    for s in range(1, 13):
        c = int(sum(observable[(s - 1 + k) % 12] for k in range(6)))
        if c > best:
            best, s_best = c, s
    if best >= 4:
        return {"kind": "growing_season", "start_months": [s_best], "h1": h1, "h2": h2, "gs_observable": best}
    return {"kind": "unobservable", "start_months": [], "h1": h1, "h2": h2, "gs_observable": best}


def period_of(issue_year: int, issue_month: int) -> str:
    """Half-year containing the 4th target month."""
    m = issue_month + 3
    y = issue_year + (m - 1) // 12
    m = (m - 1) % 12 + 1
    return f"{y}-H{1 if m <= 6 else 2}"


# ------------------------------------------------------------------------------------------------ issue-time state
@dataclass
class BlockArrays:
    """Thinned block series. G, M: (T, P) harmonised monthly NDVI / NDMI composites (NaN missing); n_oli, n_other: (T, P)
    valid observation counts by sensor group; tall: dict epoch -> (P,) bool; fire: (T, P) float (1 burned, 0 not, NaN
    unknown); spi3 / spi6: (T,) at the block's rainfall pixel; months: list of (year, month)."""
    G: np.ndarray
    M: np.ndarray
    n_oli: np.ndarray
    n_other: np.ndarray
    tall: dict
    fire: np.ndarray
    spi3: np.ndarray
    spi6: np.ndarray
    months: list
    extra: dict = field(default_factory=dict)


def epoch_for(issue_year: int, epochs=(2000, 2005, 2010, 2015, 2020)) -> int:
    return max(e for e in epochs if e <= issue_year - 1)


def _slope(y: np.ndarray) -> float:
    t = np.arange(len(y), dtype=float)
    f = np.isfinite(y)
    if f.sum() < 3:
        return np.nan
    return float(np.polyfit(t[f], y[f], 1)[0])


def issue_record(b: BlockArrays, issue_idx: int, growing_season: bool = False, min_risk: int = 50,
                 sensor_filter: str | None = None) -> dict:
    """All issue-time quantities (risk set, features) from months <= cutoff, and labels from the target months.

    issue_idx: index of the issue month in b.months. cutoff = issue_idx - 2. sensor_filter 'oli_only' masks target and
    feature-window observations that were not OLI-only months (reference unchanged) - era sensitivity."""
    c = issue_idx - 2
    T = len(b.months)
    assert issue_idx + HORIZON <= T, "target window beyond the extracted series"
    year, month = b.months[issue_idx]
    G, M = b.G, b.M
    if sensor_filter == "oli_only":
        keep = (b.n_other == 0) & (b.n_oli > 0)
        win = np.zeros(T, bool)
        win[max(0, c - 11):c + 1] = True
        win[issue_idx:issue_idx + HORIZON] = True
        G = np.where(win[:, None] & ~keep, np.nan, G)
        M = np.where(win[:, None] & ~keep, np.nan, M)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        import pandas as pd
        mi = pd.DatetimeIndex([f"{y}-{m:02d}-01" for y, m in b.months])
        cG, sG, _ = episode_baseline(G, mi, onset=c + 1, ref_years=8)
        cM, sM, _ = episode_baseline(M, mi, onset=c + 1, ref_years=8)
    cal = np.array([m - 1 for _, m in b.months])

    def z(X, cen, spr, sl):
        return (X[sl] - cen[cal[sl]]) / spr[cal[sl]]

    tgt = slice(issue_idx, issue_idx + HORIZON)
    tcal = cal[tgt]
    cover = (np.isfinite(cG[tcal]) & np.isfinite(sG[tcal]) & np.isfinite(cM[tcal]) & np.isfinite(sM[tcal])).sum(axis=0)
    ep = epoch_for(year)
    tall = b.tall[ep].astype(bool)
    rec_lo = c - (11 if growing_season else 5)
    jv_past = np.isfinite(G[rec_lo:c + 1]) & np.isfinite(M[rec_lo:c + 1])
    recent = jv_past.any(axis=0)
    lb = slice(c - 5, c + 1)
    zGl, zMl = z(G, cG, sG, lb), z(M, cM, sM, lb)
    active = has_run(zGl) & has_run(zMl)
    elig_base = tall & (cover >= 4)
    risk = elig_base & recent & ~active
    rec = {"year": year, "month": month, "issue": f"{year}-{month:02d}-01", "cutoff": f"{b.months[c][0]}-{b.months[c][1]:02d}",
           "period": period_of(year, month), "epoch": ep, "n_tall": int(tall.sum()), "n_baseline_ok": int(elig_base.sum()),
           "n_no_recent": int((elig_base & ~recent).sum()), "n_active": int((elig_base & recent & active).sum()),
           "n_risk": int(risk.sum()), "scored": bool(risk.sum() >= min_risk),
           "active_share": float((elig_base & recent & active).sum() / max(1, (elig_base & recent).sum()))}
    if risk.sum() == 0:
        return rec
    # ---- features (months <= c only)
    f3 = slice(c - 2, c + 1)
    zG3, zM3 = z(G, cG, sG, f3)[:, risk], z(M, cM, sM, f3)[:, risk]
    z6G, z6M = zGl[:, risk], zMl[:, risk]
    no, ot = b.n_oli[max(0, c - 11):c + 1][:, risk], b.n_other[max(0, c - 11):c + 1][:, risk]
    vref = np.isfinite(G[max(0, c - 95):c + 1]) & np.isfinite(M[max(0, c - 95):c + 1])
    calr = cal[max(0, c - 95):c + 1]
    opp = np.mean([vref[calr == m][:, risk].mean() if (calr == m).any() else 0.0 for m in tcal])
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        rec.update({
            "oli_share_12m": float(no.sum() / max(1, (no + ot).sum())) if (no + ot).sum() else np.nan,
            "prior_valid_6m": float(jv_past[-6:][:, risk].sum(axis=0).mean()),
            "ref_opportunity": float(opp),
            "spi3_cutoff": float(b.spi3[c]), "spi6_cutoff": float(b.spi6[c]),
            "zG_recent3": float(np.nanmean(zG3)) if np.isfinite(zG3).any() else np.nan,
            "zM_recent3": float(np.nanmean(zM3)) if np.isfinite(zM3).any() else np.nan,
            "zG_slope6": _slope(np.nanmean(z6G, axis=1)), "zM_slope6": _slope(np.nanmean(z6M, axis=1)),
            "stress_share_recent3": float(((zG3 <= THR) | (zM3 <= THR)).any(axis=0).mean()),
        })
    # ---- labels (target months only)
    zGt, zMt = z(G, cG, sG, tgt)[:, risk], z(M, cM, sM, tgt)[:, risk]
    st, jv = label(zGt, zMt, "joint")
    rec.update({f"lab_{k}": v for k, v in fractions(st).items()})
    rec["median_joint_valid_target"] = float(np.median(jv))
    sts, _ = label(zGt, zMt, "simultaneous")
    rec.update({f"sim_{k}": v for k, v in fractions(sts).items() if k in ("lower", "upper", "mid", "positive", "unresolved")})
    fire = b.fire[tgt][:, risk]
    burned = (fire == 1).any(axis=0)
    unknown = ~burned & np.isnan(fire).any(axis=0)
    stf = st.copy()
    stf[(st != POS) & (burned | unknown)] = UNRES
    rec.update({f"fire_{k}": v for k, v in fractions(stf).items() if k in ("lower", "upper", "mid", "unresolved")})
    rec["n_burned"] = int(burned.sum())
    rec["n_fire_unknown"] = int(unknown.sum())
    nxt = [e for e in sorted(b.tall) if e > ep]
    rec["n_possible_conversion"] = int((~b.tall[nxt[0]].astype(bool)[risk]).sum()) if nxt else 0
    return rec


ISSUE_KEYS = ("year", "month", "issue", "cutoff", "period", "epoch", "n_tall", "n_baseline_ok", "n_no_recent", "n_active",
              "n_risk", "scored", "active_share", "oli_share_12m", "prior_valid_6m", "ref_opportunity", "spi3_cutoff",
              "spi6_cutoff", "zG_recent3", "zM_recent3", "zG_slope6", "zM_slope6", "stress_share_recent3")
