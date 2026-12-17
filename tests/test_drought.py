import numpy as np
import pandas as pd
import pytest

from ecoresolve.drought import extract_events, spi
from ecoresolve.drought.events import events_frame


def monthly(values, start="1981-01-01"):
    return pd.Series(values, index=pd.date_range(start, periods=len(values), freq="MS"))


def synthetic_precip(n_years=45, seed=1):
    rng = np.random.default_rng(seed)
    clim = np.array([5, 5, 10, 30, 80, 90, 100, 110, 150, 140, 60, 15], float)
    vals = np.concatenate([rng.gamma(2.0, clim / 2.0) for _ in range(n_years)])
    return monthly(vals)


def test_spi_reference_period_is_approximately_standard_normal():
    p = synthetic_precip()
    s = spi(p, 3, "1981-01-01", "2010-12-01")
    ref = s.loc["1981":"2010"].dropna()
    assert abs(ref.mean()) < 0.1
    assert 0.85 < ref.std() < 1.15


def test_spi_does_not_use_post_reference_data():
    """Changing precipitation after the reference period must not change SPI inside it, nor
    the transform applied to an unchanged later month (frozen parameters)."""
    p = synthetic_precip()
    p2 = p.copy()
    p2.loc["2015":] = p2.loc["2015":] * 3.0
    s1 = spi(p, 3, "1981-01-01", "2010-12-01")
    s2 = spi(p2, 3, "1981-01-01", "2010-12-01")
    pd.testing.assert_series_equal(s1.loc[:"2014-10"], s2.loc[:"2014-10"])


def test_spi_requires_enough_reference_years():
    p = synthetic_precip(n_years=10)
    with pytest.raises(ValueError):
        spi(p, 3, "1981-01-01", "1990-12-01")


def test_spi_handles_zero_months():
    p = synthetic_precip()
    jan = p.index.month == 1
    # 40 % of Januaries dry: mixed distribution must give finite SPI, dry months share one value
    dry = jan & (p.index.year % 5 < 2)
    p[dry] = 0.0
    s = spi(p, 1, "1981-01-01", "2010-12-01")
    assert np.isfinite(s[jan]).all()
    assert s[dry].nunique() == 1 and (s[dry] < 0).all()


def test_spi_undefined_when_gamma_cannot_be_fitted():
    p = synthetic_precip()
    p[p.index.month == 1] = 0.0
    p.iloc[12 * 5] = 3.0  # a single wet January in 30 reference years
    s = spi(p, 1, "1981-01-01", "2010-12-01")
    assert s[s.index.month == 1].isna().all()  # undefined, reported as NaN rather than invented


def test_event_extraction_basic_and_pooling():
    idx = [0.2, -1.2, -1.5, 0.1, -1.1, -0.4, 0.3, 0.5, 0.6, -0.2]
    ev = extract_events(monthly(idx), onset_threshold=-1.0, end_threshold=0.0, end_persistence=2, min_duration=2)
    assert len(ev) == 1
    e = ev[0]
    # single short wet month (0.1) does not terminate; event spans months 1..5 (-1.2 .. -0.4)
    assert e.onset == pd.Timestamp("1981-02-01")
    assert e.end == pd.Timestamp("1981-06-01")
    assert e.termination == pd.Timestamp("1981-07-01")
    assert e.duration == 5
    assert e.severity == pytest.approx(0.2 + 0.5 + 0.1)
    assert e.peak == -1.5
    assert not e.right_censored


def test_event_right_censored_and_min_duration():
    ev = extract_events(monthly([0.5, -1.3, 0.5, 0.5, -1.2, -1.4, -0.8]), min_duration=2)
    assert len(ev) == 1  # first one-month dip discarded
    assert ev[0].right_censored and pd.isna(ev[0].termination)
    df = events_frame(ev)
    assert {"onset", "termination", "severity"} <= set(df.columns)


# --- forecast-origin safety (strategist correction §3) ---------------------------------------
from ecoresolve.drought import LookAheadError, forecast_origin, spi_origin_safe, spi_rolling_origin_safe


def test_origin_safe_rejects_reference_beyond_origin():
    p = synthetic_precip()
    with pytest.raises(LookAheadError):
        spi_origin_safe(p, 6, "2005-06-01", "1981-01-01", "2010-12-01")  # 1981-2010 ref for a 2005 origin
    s = spi_origin_safe(p, 6, "2015-06-01", "1981-01-01", "2010-12-01")
    assert s.index.max() == pd.Timestamp("2015-06-01")


def test_rolling_reference_cannot_see_post_origin_or_origin_month():
    p = synthetic_precip()
    origin = pd.Timestamp("2016-03-01")
    base = spi_rolling_origin_safe(p, 3, origin, n_years=30)
    p2 = p.copy()
    p2.loc[origin + pd.DateOffset(months=1):] *= 5.0  # change the future
    pd.testing.assert_series_equal(base, spi_rolling_origin_safe(p2, 3, origin, n_years=30))
    assert base.index.max() == origin
    # the reference parameters must not depend on the origin month's own accumulation
    p3 = p.copy()
    p3.loc[origin] *= 4.0
    b3 = spi_rolling_origin_safe(p3, 3, origin, n_years=30)
    pd.testing.assert_series_equal(base.loc[:origin - pd.DateOffset(months=1)],
                                   b3.loc[:origin - pd.DateOffset(months=1)])


def test_forecast_origin_after_confirmation_and_latency():
    idx = [0.2, -1.2, -1.5, -1.1, 0.3, 0.5, 0.6]
    e = extract_events(monthly(idx), end_persistence=2)[0]
    assert e.termination == pd.Timestamp("1981-05-01")
    assert forecast_origin(e, end_persistence=2, latency_months=1) == pd.Timestamp("1981-07-01")
    cens = extract_events(monthly([0.5, -1.3, -1.2, -1.5]))[0]
    with pytest.raises(ValueError):
        forecast_origin(cens)
