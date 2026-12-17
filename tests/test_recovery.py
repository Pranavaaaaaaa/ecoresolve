import numpy as np
import pandas as pd
import pytest

from ecoresolve.recovery import joint_outcome, recovery_time

T0 = pd.Timestamp("2019-01-01")


def series(vals):
    return pd.Series(vals, index=pd.date_range(T0, periods=len(vals), freq="MS"), dtype=float)


def test_exact_recovery_with_persistence():
    s = series([-2, -1.5, -1, -0.4, -0.6, -0.3, -0.2, 0.1])
    r = recovery_time(s, T0, threshold=-0.5, persistence=2)
    # offset 3 (-0.4) is followed by -0.6 -> not persistent; run starts at offset 5
    assert r.event_observed and r.time == 5 and r.lower == 4 and not r.interval_censored


def test_temporary_fluctuation_not_recovery():
    s = series([-2, 0.5, -1.5, -1.2, -1.1, -1.3])
    r = recovery_time(s, T0, threshold=-0.5, persistence=2)
    assert not r.event_observed and r.reason == "end_of_data" and r.censor_time == 5


def test_interval_censoring_over_missing_months():
    s = series([-2, -1.5, np.nan, np.nan, 0.0, 0.2, 0.3])
    r = recovery_time(s, T0, threshold=-0.5, persistence=2, max_gap=2)
    assert r.event_observed and r.time == 4 and r.lower == 1 and r.interval_censored


def test_long_gap_breaks_persistence():
    s = series([-2, 0.1, np.nan, np.nan, np.nan, 0.2, 0.3])
    r = recovery_time(s, T0, threshold=-0.5, persistence=2, max_gap=2)
    # 0.1 at offset 1 cannot pair with 0.2 at offset 5 (gap 3 > 2): run restarts at offset 5
    assert r.event_observed and r.time == 5 and r.lower == 0


def test_censoring_is_not_non_recovery_and_horizon():
    s = series([-2] * 30)
    r = recovery_time(s, T0, horizon=12)
    assert not r.event_observed and r.reason == "horizon" and r.censor_time == 11


def test_confounder_truncates_followup():
    s = series([-2, -2, -2, 0.5, 0.5, 0.5])
    r = recovery_time(s, T0, stop_at=pd.Timestamp("2019-04-01"))
    assert not r.event_observed and r.reason == "confounder" and r.censor_time == 2


def test_immediate_recovery_and_no_data():
    r = recovery_time(series([0.1, 0.2, 0.3]), T0)
    assert r.event_observed and r.time == 0 and r.lower == -1
    r2 = recovery_time(series([np.nan, np.nan]), T0)
    assert r2.reason == "no_data"


def test_persistence_parameter_validation():
    with pytest.raises(ValueError):
        recovery_time(series([0.0]), T0, persistence=0)


def test_joint_and_discordance():
    g = recovery_time(series([-2, -1, 0, 0, 0, 0, 0, 0]), T0)
    m = recovery_time(series([-2, -2, -2, -2, -1, 0, 0, 0]), T0)
    j = joint_outcome(g, m)
    assert j["joint_observed"] and j["joint_time"] == 5 and j["discordance"] == 3
    m_c = recovery_time(series([-2] * 8), T0)
    j2 = joint_outcome(g, m_c)
    assert not j2["joint_observed"] and j2["discordance_type"] == "moisture_lags_at_least"
    assert j2["discordance_bound"] == 7 - 2 and j2["joint_censor"] == 7
