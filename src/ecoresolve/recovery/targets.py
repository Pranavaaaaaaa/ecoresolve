"""Satellite-derived spectral recovery targets with persistence and censoring.

These are SPECTRAL RECOVERY PROXIES, not validated ecological recovery (see CLAUDE.md).

Definitions (provisional; thresholds are subject to the sensitivity analysis in
research/experimental_protocol.md):

* Input is a monthly standardized-anomaly series a(t) for ONE indicator at ONE location,
  with NaN for months without a valid (quality-masked) observation, and the recovery-window
  start t0 (the drought event's termination month).
* An observation is "in recovered state" if a(t) >= ``threshold``.
* Recovery is confirmed at the first valid observation of a run of ``persistence`` consecutive
  valid observations that are all in recovered state, where consecutive valid observations
  may be separated by at most ``max_gap`` missing months (otherwise the run is broken: we
  cannot claim persistence across a long blind interval).
* Event time is measured in months since t0 (t0 itself is offset 0).
* Interval censoring: if months are missing between the last valid non-recovered observation
  (offset L) and the confirmed recovery observation (offset R), recovery happened in (L, R].
  With no gap, L = R - 1 (exact at monthly resolution). If the run starts at offset 0 with no
  earlier observation, L = -1 (i.e. already recovered at window start).
* Right censoring: no confirmed recovery before ``horizon`` months or before the series / a
  confounding-disturbance flag ends follow-up. The censoring time is the offset of the last
  usable valid observation. Censored trajectories are NEVER labelled as non-recovery.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class RecoveryOutcome:
    event_observed: bool       # recovery confirmed within follow-up
    time: int | None           # offset (months) of confirmed recovery (= right bound R)
    lower: int | None          # left bound L of the interval (L, R]; None if right-censored
    censor_time: int | None    # last usable offset if right-censored
    n_valid: int               # valid observations used in follow-up
    reason: str                # 'recovered' | 'horizon' | 'end_of_data' | 'confounder' | 'no_data'

    @property
    def interval_censored(self) -> bool:
        return self.event_observed and self.lower is not None and self.time - self.lower > 1

    def to_dict(self) -> dict:
        d = asdict(self)
        d["interval_censored"] = self.interval_censored
        return d


def recovery_time(anomaly: pd.Series, t0: pd.Timestamp, threshold: float = -0.5, persistence: int = 2,
                  max_gap: int = 2, horizon: int = 24, stop_at: pd.Timestamp | None = None) -> RecoveryOutcome:
    """Compute the persistent recovery time of one indicator after t0.

    ``stop_at``: first month of a confounding disturbance (fire, harvest, land-use change, or a
    new drought onset); follow-up is truncated before it and the outcome is right-censored if
    recovery has not been confirmed by then.
    """
    if persistence < 1:
        raise ValueError("persistence must be >= 1")
    s = anomaly.sort_index()
    t0 = pd.Timestamp(t0)
    end = t0 + pd.DateOffset(months=horizon - 1)
    reason_end = "horizon"
    if stop_at is not None and pd.Timestamp(stop_at) <= end:
        end = pd.Timestamp(stop_at) - pd.DateOffset(months=1)
        reason_end = "confounder"
    series_end = s.index.max()
    if series_end < end:
        end = series_end
        reason_end = "end_of_data" if reason_end == "horizon" else reason_end
    window = s[(s.index >= t0) & (s.index <= end)].dropna()
    if window.empty:
        return RecoveryOutcome(False, None, None, None, 0, "no_data")
    offs = np.array([(d.year - t0.year) * 12 + (d.month - t0.month) for d in window.index])
    ok = window.to_numpy() >= threshold
    n = len(offs)
    last_bad = -1  # offset of last valid non-recovered obs; -1 = none in window
    i = 0
    while i < n:
        if not ok[i]:
            last_bad = offs[i]
            i += 1
            continue
        # candidate run starting at i
        j = i
        run = 1
        while run < persistence and j + 1 < n and ok[j + 1] and offs[j + 1] - offs[j] - 1 <= max_gap:
            j += 1
            run += 1
        if run >= persistence:
            return RecoveryOutcome(True, int(offs[i]), int(last_bad), None, n, "recovered")
        # run broken; continue scanning from the element after the run start
        if j + 1 < n and not ok[j + 1]:
            i = j + 1
        elif j + 1 < n:  # broken by a long gap: restart run at j+1
            i = j + 1
        else:
            break
    return RecoveryOutcome(False, None, None, int(offs[-1]), n, reason_end)


def joint_outcome(green: RecoveryOutcome, moist: RecoveryOutcome) -> dict:
    """Joint spectral recovery (both indicators recovered) and recovery discordance.

    Joint time = max of the two times when both observed (upper bound R; lower bound = max of
    lower bounds). If either is right-censored the joint outcome is right-censored at the
    largest offset known to precede joint recovery.
    Discordance D = T_moist - T_green; when only one side is observed D is reported as a bound.
    """
    if green.reason == "no_data" or moist.reason == "no_data":
        return {"joint_observed": False, "joint_time": None, "joint_lower": None, "joint_censor": None,
                "discordance": None, "discordance_bound": None, "discordance_type": "undefined"}
    if green.event_observed and moist.event_observed:
        jt = max(green.time, moist.time)
        jl = max(green.lower, moist.lower)
        return {"joint_observed": True, "joint_time": jt, "joint_lower": jl, "joint_censor": None,
                "discordance": moist.time - green.time, "discordance_bound": None, "discordance_type": "exact"}
    known = [x for x in (green.time if green.event_observed else None,
                         moist.time if moist.event_observed else None) if x is not None]
    cens = [x for x in (green.censor_time, moist.censor_time) if x is not None]
    jc = max(known + cens)
    if green.event_observed and not moist.event_observed:
        dtype, bound = "moisture_lags_at_least", moist.censor_time - green.time
    elif moist.event_observed and not green.event_observed:
        dtype, bound = "greenness_lags_at_least", green.censor_time - moist.time
    else:
        dtype, bound = "both_censored", None
    return {"joint_observed": False, "joint_time": None, "joint_lower": None, "joint_censor": jc,
            "discordance": None, "discordance_bound": bound, "discordance_type": dtype}
