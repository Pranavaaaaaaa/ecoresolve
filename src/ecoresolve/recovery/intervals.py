"""Interval-censored spectral recovery times and paired greenness-moisture lag bounds.

Time is in integer months relative to a reference month t0 (here: first month after the regional
drought episode ends). Observations are irregular (cloud, SLC-off, sensor gaps); nothing is interpolated.

Single index (recovery_interval)
--------------------------------
1. Impact: at least ``impact_persistence`` consecutive valid observations (<= ``max_gap`` missing months
   apart) in the impact window must be <= ``impact_thr`` (a single noisy low value is not an impact);
   the trough is the minimum among the observations belonging to such runs. No valid observation in the window -> 'no_data'; minimum above threshold
   -> 'not_impacted' (no recovery time is defined).
2. Recovery: the first run of ``persistence`` consecutive VALID observations after the trough with
   anomaly >= ``rec_thr``, consecutive observations in the run being at most ``max_gap`` missing months
   apart. The recovery month T is the (unknown) month the persistent run began.
3. Interval: U = month of the first observation of the confirmed run (T <= U); L = 1 + month of the last
   valid observation before U whose anomaly was below ``rec_thr`` (T >= L). So T in [L, U], L <= U, and
   L == U when the months are observed back to back. No confirmed run before the end of follow-up ->
   right-censored: T in [L, inf), L = 1 + last valid non-recovered month.
4. Relapse ('contradictory' trajectory): a valid observation <= ``impact_thr`` after a confirmed recovery
   within follow-up. T is still the first confirmed recovery; the flag is reported, never hidden.

Pair (lag_bounds, classify_lag)
-------------------------------
D = T_M - T_G with T_G in [L_G, U_G], T_M in [L_M, U_M]  ->  D in [L_M - U_G, U_M - L_G] (closed, integer
months). Infinite U yields infinite bounds. For a threshold k >= 1:
  moisture lag (D >= k): definite if D_min >= k; ruled_out if D_max < k; otherwise indeterminate when
  both recovered, unresolved when censoring leaves it open.
  greenness lag (D <= -k): definite if D_max <= -k; ruled_out if D_min > -k; else as above.
Prevalence identification bounds: lower = definite / N, upper = (N - ruled_out) / N (Manski-type
bounds: no assumption on where unresolved cases fall).
"""
from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np

INF = np.inf


@dataclass
class RecoveryInterval:
    status: str  # recovered | right_censored | not_impacted | no_data
    trough_t: float = np.nan
    trough_value: float = np.nan
    L: float = np.nan
    U: float = np.nan
    relapse: bool = False
    n_valid_followup: int = 0
    last_valid_t: float = np.nan

    @property
    def exact(self) -> bool:
        return self.status == "recovered" and self.L == self.U

    def to_dict(self, prefix: str = "") -> dict:
        d = asdict(self)
        d["exact"] = self.exact
        return {prefix + k: v for k, v in d.items()}


def _run_members(t, flag, length: int, max_gap: int) -> np.ndarray:
    """Boolean mask of elements belonging to runs of >= ``length`` consecutive flagged observations."""
    out = np.zeros(len(t), bool)
    i = 0
    while i < len(t):
        if not flag[i]:
            i += 1
            continue
        j = i
        while j + 1 < len(t) and flag[j + 1] and (t[j + 1] - t[j] - 1) <= max_gap:
            j += 1
        if j - i + 1 >= length:
            out[i:j + 1] = True
        i = j + 1
    return out


def recovery_interval(t, anom, impact_window: tuple[int, int], follow_end: int, impact_thr: float = -1.0,
                      rec_thr: float = -0.5, persistence: int = 2, max_gap: int = 3,
                      impact_persistence: int = 1) -> RecoveryInterval:
    t = np.asarray(t, dtype=float)
    a = np.asarray(anom, dtype=float)
    ok = np.isfinite(a) & (t >= impact_window[0]) & (t <= follow_end)
    t, a = t[ok], a[ok]
    order = np.argsort(t, kind="stable")
    t, a = t[order], a[order]
    win = (t >= impact_window[0]) & (t <= impact_window[1])
    if not win.any():
        return RecoveryInterval("no_data", n_valid_followup=int(len(t)))
    wi = np.flatnonzero(win)
    members = _run_members(t[wi], a[wi] <= impact_thr, impact_persistence, max_gap)
    if not members.any():
        k = wi[np.argmin(a[wi])]
        return RecoveryInterval("not_impacted", t[k], a[k], n_valid_followup=int(len(t)),
                                last_valid_t=float(t[-1]))
    cand = wi[members]
    k = cand[np.argmin(a[cand])]
    trough_t, trough_v = t[k], a[k]
    tt, aa = t[k + 1:], a[k + 1:]
    rec = aa >= rec_thr
    last_nonrec = trough_t
    start = None
    for i in range(len(tt)):
        if not rec[i]:
            last_nonrec = tt[i]
            continue
        j_end = i + persistence - 1
        if j_end >= len(tt):
            break
        run_ok = all(rec[j] and (tt[j] - tt[j - 1] - 1) <= max_gap for j in range(i + 1, j_end + 1))
        if run_ok:
            start = i
            break
    n_after = int(len(tt))
    last_t = float(t[-1])
    if start is None:
        return RecoveryInterval("right_censored", trough_t, trough_v, L=last_nonrec + 1, U=INF,
                                n_valid_followup=n_after, last_valid_t=last_t)
    U = tt[start]
    relapse = bool(np.any(aa[start + persistence:] <= impact_thr))
    return RecoveryInterval("recovered", trough_t, trough_v, L=last_nonrec + 1, U=U, relapse=relapse,
                            n_valid_followup=n_after, last_valid_t=last_t)


def lag_bounds(Lg, Ug, Lm, Um):
    """Vectorised D = T_M - T_G bounds; NaN where either index has no recovery interval."""
    Lg, Ug, Lm, Um = (np.asarray(x, dtype=float) for x in (Lg, Ug, Lm, Um))
    with np.errstate(invalid="ignore"):
        dmin = Lm - Ug  # Ug = inf -> -inf
        dmax = Um - Lg  # Um = inf -> +inf
    return dmin, dmax


def classify_lag(dmin, dmax, k: int, direction: str = "moisture") -> np.ndarray:
    dmin = np.asarray(dmin, dtype=float)
    dmax = np.asarray(dmax, dtype=float)
    out = np.full(dmin.shape, "not_defined", dtype=object)
    defined = ~(np.isnan(dmin) | np.isnan(dmax))
    finite = np.isfinite(dmin) & np.isfinite(dmax)
    if direction == "moisture":
        definite, ruled = dmin >= k, dmax < k
    elif direction == "greenness":
        definite, ruled = dmax <= -k, dmin > -k
    else:
        raise ValueError(direction)
    out[defined & ~definite & ~ruled & finite] = "indeterminate"
    out[defined & ~definite & ~ruled & ~finite] = "unresolved_censored"
    out[defined & ruled] = "ruled_out"
    out[defined & definite] = "definite"
    return out


def prevalence_bounds(classes, denominator: int | None = None) -> dict:
    """Identification bounds for the share of units with the lag, over ``denominator`` units.

    Units outside the paired-defined set (e.g. not impacted) count as 'ruled_out' only if the caller
    passes them in ``classes`` with that label; by default N = number of classified units.
    """
    c = np.asarray(classes, dtype=object)
    c = c[c != "not_defined"]
    n = len(c) if denominator is None else denominator
    if n == 0:
        return {"n": 0, "lower": np.nan, "upper": np.nan}
    definite = int((c == "definite").sum())
    ruled = int((c == "ruled_out").sum())
    open_ = len(c) - definite - ruled
    return {"n": n, "definite": definite, "ruled_out": ruled, "open": open_,
            "lower": definite / n, "upper": (definite + open_ + (n - len(c))) / n}


def persistent_relapse(t, anom, recovered_at: float, follow_end: int, relapse_thr: float = -1.0,
                       persistence: int = 2, max_gap: int = 3) -> bool:
    """Phase-2B relapse rule (replaces the single-observation flag, which the pilot showed to be noise-dominated):
    after the confirmed recovery month ``recovered_at`` (the interval's U), a run of >= ``persistence``
    consecutive valid observations with anomaly <= ``relapse_thr`` (gaps <= ``max_gap`` months) within follow-up."""
    if not np.isfinite(recovered_at):
        return False
    t = np.asarray(t, float)
    a = np.asarray(anom, float)
    keep = np.isfinite(a) & (t > recovered_at) & (t <= follow_end)
    t, a = t[keep], a[keep]
    if len(t) < persistence:
        return False
    return bool(_run_members(t, a <= relapse_thr, persistence, max_gap).any())
