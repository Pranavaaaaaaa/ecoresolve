import numpy as np
import pandas as pd
import pytest

from ecoresolve.preprocessing import seasonal_anomaly


def seasonal_series(n_years=8, seed=0):
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2015-01-01", periods=12 * n_years, freq="MS")
    base = 0.5 + 0.2 * np.sin(2 * np.pi * (idx.month - 1) / 12)
    return pd.Series(base + rng.normal(0, 0.03, len(idx)), index=idx)


def test_frozen_requires_cutoff():
    with pytest.raises(ValueError):
        seasonal_anomaly(seasonal_series(), mode="frozen", cutoff=None)


def test_frozen_ignores_post_cutoff_values():
    s = seasonal_series()
    s2 = s.copy()
    s2.loc["2020":] += 10.0  # massive post-cutoff change
    a1 = seasonal_anomaly(s, mode="frozen", cutoff="2019-12-01")
    a2 = seasonal_anomaly(s2, mode="frozen", cutoff="2019-12-01")
    np.testing.assert_allclose(a1["ref_centre"], a2["ref_centre"])
    np.testing.assert_allclose(a1.loc[:"2019", "anomaly"], a2.loc[:"2019", "anomaly"])


def test_expanding_uses_only_strictly_past_values():
    s = seasonal_series()
    a = seasonal_anomaly(s, mode="expanding", method="standard", min_years=3)
    ts = pd.Timestamp("2019-06-01")
    prev = s[(s.index.month == 6) & (s.index < ts)]
    assert a.loc[ts, "n_ref"] == len(prev)
    assert a.loc[ts, "ref_centre"] == pytest.approx(prev.mean())
    # perturbing the current and future values must not alter the reference at ts
    s2 = s.copy()
    s2.loc[ts:] += 5
    a2 = seasonal_anomaly(s2, mode="expanding", method="standard", min_years=3)
    assert a2.loc[ts, "ref_centre"] == pytest.approx(a.loc[ts, "ref_centre"])


def test_insufficient_reference_gives_nan_not_zero():
    a = seasonal_anomaly(seasonal_series(), mode="expanding", min_years=3)
    first_years = a.loc[:"2017-12"]
    assert first_years["anomaly"].isna().all()


def test_seasonal_cycle_removed():
    a = seasonal_anomaly(seasonal_series(), mode="frozen", cutoff="2022-12-01", method="robust")
    by_month = a["anomaly"].groupby(a.index.month).mean()
    assert by_month.abs().max() < 0.5
