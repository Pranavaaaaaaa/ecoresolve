"""Mutually exclusive recovery endpoints, horizon status and issue-time (origin-safe) risk sets.

Phase 2C (research/phase2c_protocol.md sections 2 and 4). Time is integer months on any common axis; observations are
irregular and nothing is interpolated. Runs follow the same rule as ``intervals.recovery_interval``: ``persistence``
consecutive VALID observations, consecutive members at most ``max_gap`` missing months apart.

Paired final state (within P1 = both indices impacted), exactly one of
    both_recovered | G_recovered_M_censored | G_censored_M_recovered | both_censored
Single-index horizon status for T in [L, U]:  recovered_by_h (U <= h) | not_recovered_through_h (L > h) | unresolved.
Paired "both recovered by h" status: both_recovered_by_h | not_both_through_h (some index L > h) | unresolved.

Joint recovery (hindcast target): BOTH indices >= rec_thr in the same valid month, for ``persistence`` consecutive
valid months. Issue-time state uses ONLY observations with t < issue.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

PAIRED_STATES = ("both_recovered", "G_recovered_M_censored", "G_censored_M_recovered", "both_censored")
IMPACTED = ("recovered", "right_censored")


def paired_final_state(g_status, m_status) -> np.ndarray:
    g = np.asarray(g_status, dtype=object)
    m = np.asarray(m_status, dtype=object)
    out = np.full(g.shape, "not_P1", dtype=object)
    p1 = np.isin(g, IMPACTED) & np.isin(m, IMPACTED)
    out[p1 & (g == "recovered") & (m == "recovered")] = "both_recovered"
    out[p1 & (g == "recovered") & (m == "right_censored")] = "G_recovered_M_censored"
    out[p1 & (g == "right_censored") & (m == "recovered")] = "G_censored_M_recovered"
    out[p1 & (g == "right_censored") & (m == "right_censored")] = "both_censored"
    return out


def horizon_status(L, U, h) -> np.ndarray:
    L = np.asarray(L, float)
    U = np.asarray(U, float)
    out = np.full(L.shape, "unresolved", dtype=object)
    out[U <= h] = "recovered_by_h"
    out[(L > h) & ~(U <= h)] = "not_recovered_through_h"
    out[np.isnan(L)] = "not_defined"
    return out


def paired_horizon_status(LG, UG, LM, UM, h) -> np.ndarray:
    sg, sm = horizon_status(LG, UG, h), horizon_status(LM, UM, h)
    out = np.full(sg.shape, "unresolved", dtype=object)
    out[(sg == "recovered_by_h") & (sm == "recovered_by_h")] = "both_recovered_by_h"
    out[(sg == "not_recovered_through_h") | (sm == "not_recovered_through_h")] = "not_both_through_h"
    out[(sg == "not_defined") | (sm == "not_defined")] = "not_defined"
    return out


def runs(t, flag, length: int, max_gap: int) -> list[tuple[int, int]]:
    """(start_index, end_index) of maximal runs of flagged consecutive observations with gaps <= max_gap."""
    t = np.asarray(t, float)
    out, i = [], 0
    while i < len(t):
        if not flag[i]:
            i += 1
            continue
        j = i
        while j + 1 < len(t) and flag[j + 1] and (t[j + 1] - t[j] - 1) <= max_gap:
            j += 1
        if j - i + 1 >= length:
            out.append((i, j))
        i = j + 1
    return out


def first_confirmed_run(t, ok, persistence: int, max_gap: int, after: float = -np.inf):
    """First run of ``persistence`` consecutive valid ok-observations (gaps <= max_gap) starting after ``after``.
    Returns (start_t, confirm_t) or (nan, nan)."""
    t = np.asarray(t, float)
    ok = np.asarray(ok, bool)
    for i in range(len(t)):
        if t[i] <= after or not ok[i]:
            continue
        j = i + persistence - 1
        if j >= len(t):
            break
        if all(ok[k] and (t[k] - t[k - 1] - 1) <= max_gap for k in range(i + 1, j + 1)):
            return float(t[i]), float(t[j])
    return np.nan, np.nan


@dataclass
class IssueState:
    in_risk_set: bool
    reason: str
    zG_last: float = np.nan
    zM_last: float = np.nan
    last_obs_t: float = np.nan
    last_joint_nonrec_t: float = np.nan


def issue_state(t, zG, zM, onset: int, issue: int, impact_thr: float = -1.0, rec_thr: float = -0.5,
                persistence: int = 2, max_gap: int = 3, recent: int = 4) -> IssueState:
    """Risk-set membership at ``issue`` using only observations with onset <= t < issue (origin-safe)."""
    t = np.asarray(t, float)
    zG = np.asarray(zG, float)
    zM = np.asarray(zM, float)
    v = np.isfinite(zG) & np.isfinite(zM) & (t >= onset) & (t < issue)
    t, zG, zM = t[v], zG[v], zM[v]
    if len(t) == 0:
        return IssueState(False, "no observation before issue")
    impG = runs(t, zG <= impact_thr, persistence, max_gap)
    impM = runs(t, zM <= impact_thr, persistence, max_gap)
    if not impG or not impM:
        return IssueState(False, "not impacted in both indices before issue")
    first_imp = max(t[impG[0][0]], t[impM[0][0]])
    joint_ok = (zG >= rec_thr) & (zM >= rec_thr)
    s, c = first_confirmed_run(t, joint_ok, persistence, max_gap, after=first_imp)
    if np.isfinite(c):
        return IssueState(False, "joint recovery already confirmed before issue")
    if t[-1] < issue - recent:
        return IssueState(False, "no observation in the last months before issue")
    nonrec = t[~joint_ok]
    return IssueState(True, "at risk", float(zG[-1]), float(zM[-1]), float(t[-1]),
                      float(nonrec.max()) if len(nonrec) else np.nan)


def horizon_label(t, zG, zM, issue: int, horizon: int = 6, rec_thr: float = -0.5, persistence: int = 2,
                  max_gap: int = 3, joint: bool = True, index: str = "G"):
    """Status at issue + horizon - 1 (target months issue .. issue + horizon - 1) for a pixel in the risk set.

    Uses observations t >= issue - (max_gap + 1) so that a run straddling issue is handled consistently, and up to the
    confirmation limit issue + horizon - 1 + max_gap + 1 (callers must not pass anything beyond the temporal lock).
    Returns (status, L, U): confirmed_recovery | observed_non_recovery | unresolved.
    """
    t = np.asarray(t, float)
    zG = np.asarray(zG, float)
    zM = np.asarray(zM, float)
    last_target = issue + horizon - 1
    limit = last_target + max_gap + 1
    if joint:
        ok_obs = np.isfinite(zG) & np.isfinite(zM)
        rec = (zG >= rec_thr) & (zM >= rec_thr)
    else:
        z = zG if index == "G" else zM
        ok_obs = np.isfinite(z)
        rec = z >= rec_thr
    keep = ok_obs & (t <= limit)
    t, rec = t[keep], rec[keep]
    before = t < issue
    last_nonrec_before = t[before & ~rec].max() if (before & ~rec).any() else issue - 1
    s, _ = first_confirmed_run(t, rec, persistence, max_gap, after=last_nonrec_before)
    # last non-recovered observation before the run start (or before the limit if no run)
    cut = s if np.isfinite(s) else np.inf
    nr = t[(~rec) & (t < cut)]
    L = (nr.max() if len(nr) else last_nonrec_before) + 1
    U = s if np.isfinite(s) else np.inf
    if U <= last_target:
        return "confirmed_recovery", L, U
    if L > last_target:
        return "observed_non_recovery", L, U
    return "unresolved", L, U


def block_fractions(statuses) -> dict:
    s = np.asarray(statuses, dtype=object)
    n = len(s)
    c = int((s == "confirmed_recovery").sum())
    u = int((s == "unresolved").sum())
    nr = int((s == "observed_non_recovery").sum())
    if n == 0:
        return {"n": 0, "confirmed": 0, "unresolved": 0, "non_recovery": 0, "lower": np.nan, "upper": np.nan, "mid": np.nan}
    return {"n": n, "confirmed": c, "unresolved": u, "non_recovery": nr, "lower": c / n, "upper": (c + u) / n,
            "mid": (2 * c + u) / (2 * n)}
