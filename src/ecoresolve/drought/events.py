"""Run-theory drought event extraction from a standardized index (e.g. SPI, SPEI).

An event starts when the index falls below ``onset_threshold`` and ends at the first month
after which the index stays at or above ``end_threshold`` for ``end_persistence`` consecutive
months. Short wet interruptions (< ``end_persistence``) therefore do not split an event.
Events shorter than ``min_duration`` months are discarded. Severity is the sum of
(onset_threshold - index) over event months (positive number), peak intensity is the minimum.

Drought events are defined from the meteorological index ONLY; vegetation response is
measured afterwards, so the event definition is independent of the response variable
(avoids the circularity of defining drought from NDVI decline and then using that decline
as evidence of impact).
"""
from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class DroughtEvent:
    onset: pd.Timestamp        # first month with index < onset_threshold
    end: pd.Timestamp          # last month that belongs to the event
    termination: pd.Timestamp  # first month of the persistent non-drought run (recovery window start)
    duration: int              # months from onset to end inclusive
    severity: float            # sum of deficits below onset threshold
    peak: float                # minimum index value
    peak_month: pd.Timestamp
    right_censored: bool       # series ended before termination could be confirmed

    def to_dict(self) -> dict:
        return asdict(self)


def extract_events(index: pd.Series, onset_threshold: float = -1.0, end_threshold: float = 0.0,
                   end_persistence: int = 2, min_duration: int = 2) -> list[DroughtEvent]:
    s = index.dropna()
    if s.empty:
        return []
    vals = s.to_numpy(dtype=float)
    dates = s.index
    n = len(vals)
    events: list[DroughtEvent] = []
    i = 0
    while i < n:
        if vals[i] >= onset_threshold:
            i += 1
            continue
        start = i
        j = i
        term_idx = None
        while j < n:
            if vals[j] >= end_threshold:
                k = j
                while k < n and vals[k] >= end_threshold and k - j < end_persistence:
                    k += 1
                if k - j >= end_persistence:
                    term_idx = j
                    break
                if k >= n:  # ran out of data inside a candidate termination run
                    break
                j = k
            else:
                j += 1
        last = (term_idx - 1) if term_idx is not None else n - 1
        # trim trailing months of the event that are not in drought (index >= end_threshold)
        while last > start and vals[last] >= end_threshold:
            last -= 1
        seg = vals[start:last + 1]
        dur = last - start + 1
        if dur >= min_duration:
            deficit = np.clip(onset_threshold - seg, 0, None).sum()
            pk = int(np.argmin(seg))
            events.append(DroughtEvent(
                onset=dates[start], end=dates[last],
                termination=dates[term_idx] if term_idx is not None else pd.NaT,
                duration=int(dur), severity=float(deficit), peak=float(seg[pk]),
                peak_month=dates[start + pk], right_censored=term_idx is None))
        i = (term_idx + end_persistence) if term_idx is not None else n
    return events


def events_frame(events: list[DroughtEvent]) -> pd.DataFrame:
    return pd.DataFrame([e.to_dict() for e in events])


def forecast_origin(event: DroughtEvent, end_persistence: int = 2, latency_months: int = 1) -> pd.Timestamp:
    """Earliest month at which a forecast can be issued for an event without look-ahead.

    Termination is defined by ``end_persistence`` consecutive non-drought months, so it is only
    *confirmed* at termination + (end_persistence - 1) months; precipitation for that month becomes
    available after ``latency_months`` (CHIRPS final ~3rd week of the following month; IMD later).
    """
    if pd.isna(event.termination):
        raise ValueError("event not terminated (right-censored): no forecast origin")
    return event.termination + pd.DateOffset(months=end_persistence - 1 + latency_months)
