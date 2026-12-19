"""Phase-4 frozen decision rule on SYNTHETIC mock predictions (never a result)."""
import numpy as np
import pandas as pd

from ecoresolve.evaluation.confirmation import (BIOMES, PERIODS, decide, era_of, strongest_baseline)

MODELS = ["M0_intercept", "M1_climatology", "M2a_persistence", "M2b_observation", "M3_rain", "M4_full"]


def mock(m4_err=0.05, base_err=0.10, width=0.02, seed=0, biomes=BIOMES, periods=PERIODS):
    """SYNTHETIC: 2 cells per biome, 2 blocks per cell, every period; two clusters."""
    rng = np.random.default_rng(seed)
    rows = []
    for p in periods:
        for b in biomes:
            for c in range(2):
                for k in range(2):
                    mid = rng.uniform(0.2, 0.6)
                    r = {"period": p, "biome": b, "cell_id": f"{b}_{c}", "block_id": f"{b}_{c}_{k}",
                         "clusters": "Q01" if p < "2018" else ("Q02" if c == 0 else ""),
                         "lab_mid": mid, "lab_lower": mid - width, "lab_upper": mid + width}
                    for m in MODELS:
                        e = m4_err if m == "M4_full" else base_err + 0.01 * MODELS.index(m)
                        r["p_" + m] = mid + e * rng.choice([-1, 1])
                    rows.append(r)
    return pd.DataFrame(rows)


def refits_from(pr):
    out = {}
    for k in ("Q01", "Q02"):
        out[k] = pr[~pr.clusters.str.contains(k)].copy()
    return out


OK = {"all": True}


def test_positive_when_every_check_passes():
    pr = mock()
    r = decide(pr, refits_from(pr), OK)
    assert r["verdict"].startswith("POSITIVE") and r["check1"] and r["coverage_ok"]


def test_negative_when_m4_loses():
    pr = mock(m4_err=0.2)
    assert decide(pr, refits_from(pr), OK)["verdict"] == "NEGATIVE"


def test_negative_when_m4_ties_strongest_baseline():
    pr = mock()
    pr["p_M4_full"] = pr["p_M0_intercept"]
    assert decide(pr, refits_from(pr), OK)["verdict"] == "NEGATIVE"


def test_inconclusive_when_worst_case_fails():
    # tiny midpoint gain but wide label intervals: max over admissible labels is positive
    pr = mock(m4_err=0.095, base_err=0.10, width=0.3)
    r = decide(pr, refits_from(pr), OK)
    assert r["check1"] and not r["comparators"]["M3_rain"]["check4"]
    assert r["verdict"] == "INCONCLUSIVE"


def test_inconclusive_when_a_cluster_refit_fails():
    pr = mock()
    rf = refits_from(pr)
    rf["Q02"] = rf["Q02"].assign(p_M4_full=rf["Q02"].p_M0_intercept + 0.5)
    assert decide(pr, rf, OK)["verdict"] == "INCONCLUSIVE"


def test_missing_refit_is_not_evaluable():
    pr = mock()
    rf = refits_from(pr)
    del rf["Q01"]
    r = decide(pr, rf, OK)
    assert not r["evaluable"] and r["verdict"] == "INCONCLUSIVE (coverage failure)"


def test_missing_biome_or_period_is_coverage_failure():
    pr = mock(biomes=BIOMES[:-1])
    assert decide(pr, refits_from(pr), OK)["verdict"] == "INCONCLUSIVE (coverage failure)"
    pr = mock(periods=PERIODS[1:])
    assert decide(pr, refits_from(pr), OK)["verdict"] == "INCONCLUSIVE (coverage failure)"


def test_integrity_failure_takes_precedence():
    pr = mock()
    assert decide(pr, refits_from(pr), {"a": True, "b": False})["verdict"].startswith("INVALID")
    pr = mock(biomes=BIOMES[:-1])
    assert decide(pr, refits_from(pr), {"a": False})["verdict"].startswith("INVALID")


def test_strongest_baseline_ties_resolved_by_model_order():
    s = {"M0_intercept": 0.2, "M1_climatology": 0.1, "M2a_persistence": 0.1, "M2b_observation": 0.3, "M3_rain": 0.1, "M4_full": 0}
    assert strongest_baseline(s) == "M1_climatology"


def test_second_comparator_added_when_strongest_is_not_m3():
    pr = mock()
    pr["p_M1_climatology"] = pr.lab_mid + 0.06 * np.sign(pr.p_M1_climatology - pr.lab_mid)
    r = decide(pr, refits_from(pr), OK)
    assert r["strongest_baseline"] == "M1_climatology" and set(r["comparators"]) == {"M3_rain", "M1_climatology"}


def test_era_grouping_matches_phase3_code():
    assert [era_of(p) for p in ("2014-H1", "2016-H2", "2017-H1", "2021-H2", "2022-H1", "2022-H2")] == \
           ["2014-2016", "2014-2016", "2017-2021", "2017-2021", "2022", "2022"]
