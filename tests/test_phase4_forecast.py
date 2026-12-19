"""Phase-4 forecasting core on SYNTHETIC mock records: development-only training, earliest-cutoff rule, cluster
blocking, M2a from fully elapsed windows only, training-only preprocessing."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import phase4_confirm as C  # noqa: E402
from ecoresolve.recovery.stress import period_of  # noqa: E402

FEATS = C.H.OBS_F + C.H.RAIN_F + C.H.SPEC_F


def records(cells, years, seed, biome="savanna", realm="Neotropic"):
    rng = np.random.default_rng(seed)
    rows = []
    for cell in cells:
        for k in range(2):
            for y in years:
                for m in (1, 7):
                    issue = pd.Timestamp(year=y, month=m, day=1)
                    r = {"block_id": f"{cell}_{k}", "cell_id": cell, "biome": biome, "realm": realm, "design_stratum": "tall_tree",
                         "calendar": "half_years", "year": y, "month": m, "issue": f"{issue:%Y-%m-%d}",
                         "cutoff": f"{issue - pd.DateOffset(months=2):%Y-%m}", "period": period_of(y, m),
                         "target_end": f"{issue + pd.DateOffset(months=5):%Y-%m-%d}", "scored": True, "n_risk": 300,
                         "clusters": "Q01" if y == 2015 else "", "cluster_global_merges": "GQ00" if y == 2015 else ""}
                    for f in FEATS:
                        if f not in ("season_H2", "season_GS"):
                            r[f] = rng.normal()
                    r["lab_mid"] = float(np.clip(0.3 + 0.1 * r["zG_recent3"] + rng.normal(0, 0.05), 0, 1))
                    rows.append(r)
    return pd.DataFrame(rows)


DEV = records(["dev_a", "dev_b", "dev_c"], range(2011, 2023), 1)
TEST = records(["savanna|Australasia|+131.5|-13.5"], range(2011, 2023), 2)
LAGGED = TEST[["block_id", "issue", "target_end", "scored", "lab_mid"]].copy()
TEST_NOLAB = TEST.drop(columns=["lab_mid"])


def test_training_is_development_only_and_ends_by_earliest_cutoff():
    pr, _ = C.forecast(DEV, TEST_NOLAB, LAGGED, periods=("2016-H1", "2019-H2"))
    assert set(pr.period) == {"2016-H1", "2019-H2"}
    assert (pr.train_heldout_cells == 0).all()
    assert (C.month_end(pr.train_end_max) <= pd.to_datetime(pr.train_cutoff_limit)).all()


def test_heldout_cell_in_training_pool_is_refused():
    with pytest.raises(AssertionError):
        C.forecast(pd.concat([DEV, TEST]), TEST_NOLAB, LAGGED, periods=("2016-H1",))


def test_cluster_blocking_removes_shared_clusters():
    t = TEST_NOLAB.copy()
    t.loc[t.period == "2016-H1", "clusters"] = "Q01"      # shares cluster Q01 with the 2015 development records
    a, _ = C.forecast(DEV, t, LAGGED, periods=("2016-H1",))
    b, _ = C.forecast(DEV, t, LAGGED, cluster_block=False, periods=("2016-H1",))
    assert (a.n_train < b.n_train).all()
    assert (b.n_train - a.n_train == 6).all()             # 3 cells x 2 blocks x the 2015-01 issue (ends 2015-06)


def test_m2a_uses_only_elapsed_windows():
    lag = LAGGED.copy()
    lag.loc[:, "lab_mid"] = 0.123
    future = lag.copy()
    future["issue"] = "2030-01-01"
    future["target_end"] = "2030-06-01"
    future["lab_mid"] = 0.999           # a label from a window that has not ended must never be used
    pr, _ = C.forecast(DEV, TEST_NOLAB, pd.concat([lag, future]), periods=("2017-H1",))
    assert pr.m2a_used_lag.all() and np.allclose(pr.p_M2a_persistence, 0.123)


def test_m2a_falls_back_to_m1_without_history():
    pr, _ = C.forecast(DEV, TEST_NOLAB, LAGGED.iloc[0:0], periods=("2017-H1",))
    assert not pr.m2a_used_lag.any() and np.allclose(pr.p_M2a_persistence, pr.p_M1_climatology)


def test_test_features_do_not_change_other_rows_predictions():
    """Preprocessing is fitted on training data only: perturbing one held-out row changes only that row."""
    t2 = TEST_NOLAB.copy()
    i = t2.index[(t2.period == "2018-H1")][0]
    t2.loc[i, "zG_recent3"] = 50.0
    a, _ = C.forecast(DEV, TEST_NOLAB, LAGGED, periods=("2018-H1",))
    b, _ = C.forecast(DEV, t2, LAGGED, periods=("2018-H1",))
    diff = ~np.isclose(a.p_M4_full.to_numpy(), b.p_M4_full.to_numpy())
    assert diff.sum() == 1
