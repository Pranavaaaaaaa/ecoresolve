import numpy as np
import pandas as pd
import pytest

from ecoresolve.recovery.baseline import anomalies, episode_baseline, monthly_composite

MONTHS = pd.date_range("2000-01-01", "2012-12-01", freq="MS")


def seasonal(n_px=3, seed=0):
    rng = np.random.default_rng(seed)
    s = 0.5 + 0.2 * np.sin(2 * np.pi * (MONTHS.month.to_numpy() - 1) / 12)
    return (s[:, None] + rng.normal(0, 0.02, (len(MONTHS), n_px))).astype("float32")


def test_monthly_composite_median_and_count():
    d = pd.DatetimeIndex(["2000-01-03", "2000-01-19", "2000-03-05"])
    v = np.array([[0.2, np.nan], [0.4, 0.5], [0.3, 0.3]])
    med, cnt = monthly_composite(d, v, MONTHS[:4])
    assert med[0, 0] == pytest.approx(0.3) and med[0, 1] == pytest.approx(0.5)
    assert cnt[0].tolist() == [2, 1] and np.isnan(med[1]).all() and cnt[2, 0] == 1


def test_baseline_cannot_see_onset_or_later():
    x = seasonal()
    onset = int(np.flatnonzero(MONTHS == "2010-01-01")[0])
    c1, s1, _ = episode_baseline(x, MONTHS, onset)
    y = x.copy()
    y[onset:] -= 5.0  # catastrophic change from onset onwards
    c2, s2, _ = episode_baseline(y, MONTHS, onset)
    np.testing.assert_array_equal(c1, c2)
    np.testing.assert_array_equal(s1, s2)


def test_exclusion_and_min_n_and_spread_floor():
    x = np.full((len(MONTHS), 1), 0.3, "float32")  # constant -> MAD 0 -> floored
    onset = 120
    c, s, _ = episode_baseline(x, MONTHS, onset, min_spread=0.02)
    assert np.allclose(s, 0.02) and np.allclose(c, 0.3)
    excl = np.zeros(len(MONTHS), bool)
    excl[:onset] = True
    c, s, _ = episode_baseline(x, MONTHS, onset, exclude=excl)
    assert np.isnan(c).all()


def test_anomaly_detects_drop_and_detrend_removes_trend():
    x = seasonal(1)
    onset = 120
    c, s, _ = episode_baseline(x, MONTHS, onset)
    y = x.copy()
    y[onset:onset + 6] -= 0.1
    z = anomalies(y, MONTHS, c, s)
    assert np.nanmean(z[onset:onset + 6]) < -2 and abs(np.nanmean(z[onset + 6:])) < 1.5
    # linear greening trend: detrended anomaly after onset is near zero, plain anomaly positive
    tr = (0.002 * np.arange(len(MONTHS)))[:, None].astype("float32")
    c, s, trend = episode_baseline(x + tr, MONTHS, onset, detrend=True)
    zd = anomalies(x + tr, MONTHS, c, s, trend)
    zp = anomalies(x + tr, MONTHS, c, s)
    assert abs(np.nanmean(zd[onset:])) < 1.0 < np.nanmean(zp[onset:])
