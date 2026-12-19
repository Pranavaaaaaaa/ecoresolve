"""Phase-3 stress rule, labels, calendar and issue-time cutoff invariance (SYNTHETIC test data only)."""
import numpy as np
import pytest

from ecoresolve.recovery.stress import (NEG, POS, UNRES, BlockArrays, ISSUE_KEYS, cell_calendar, determinate_no_run,
                                        epoch_for, has_run, issue_record, label, observable_months, period_of,
                                        simultaneous_run)

nan = np.nan


def col(*v):
    return np.array(v, float)[:, None]


def test_has_run_rules():
    assert has_run(col(-1.2, -1.1, 0, 0, 0, 0))[0]
    assert not has_run(col(-1.2, 0.0, -1.1, 0, 0, 0))[0]          # successive valid obs, not both low
    assert has_run(col(-1.2, nan, nan, nan, -1.5, 0))[0]          # 3 missing months between: allowed
    assert not has_run(col(-1.2, nan, nan, nan, nan, -1.5))[0]    # 4 missing: not allowed
    assert not has_run(col(-1.2, nan, nan, nan, nan, nan))[0]     # a single low value is not a run
    assert has_run(col(-1.0, -1.0, 0, 0, 0, 0))[0]                # threshold inclusive


def test_determinate_and_labels():
    # low value next to a missing month -> not determinate
    assert not determinate_no_run(col(0, -1.5, nan, 0, 0, 0))[0]
    assert determinate_no_run(col(0, -1.5, 0, nan, 0, 0))[0]
    zG = np.column_stack([[-2, -2, 0, 0, 0, 0], [0, 0, 0, 0, 0, 0], [-2, -2, 0, 0, 0, 0], [-2, nan, nan, nan, nan, 0]]).astype(float)
    zM = np.column_stack([[0, 0, -2, -2, 0, 0], [0, 0, 0, 0, 0, 0], [0, 0, 0, 0, 0, 0], [0, nan, nan, nan, nan, 0]]).astype(float)
    st, jv = label(zG, zM)
    assert st[0] == POS                 # both indices qualify at different times
    assert st[1] == NEG                 # fully observed, no stress
    assert st[2] == NEG                 # only NDVI qualifies; NDMI determinately not
    assert st[3] == UNRES               # only 2 jointly valid months
    assert list(jv) == [6, 6, 6, 2]
    sim, _ = label(zG, zM, "simultaneous")
    assert sim[0] == NEG                # not simultaneous


def test_simultaneous_is_stricter():
    rng = np.random.default_rng(0)
    zG, zM = rng.normal(-0.8, 1, (6, 500)), rng.normal(-0.8, 1, (6, 500))
    assert (simultaneous_run(zG, zM) <= (has_run(zG) & has_run(zM))).all()


def test_calendar_rules():
    assert cell_calendar(np.ones(12, bool))["kind"] == "half_years"
    obs = np.zeros(12, bool)
    obs[[5, 6, 7, 8]] = True                           # Jun-Sep only (boreal-like): H1 1, H2 3
    c = cell_calendar(obs)
    assert c["kind"] == "growing_season" and c["start_months"] == [4] and c["gs_observable"] == 4
    obs2 = np.zeros(12, bool)
    obs2[6:12] = True
    assert cell_calendar(obs2) == {"kind": "half_year_single", "start_months": [7], "h1": 0, "h2": 6}
    assert cell_calendar(np.zeros(12, bool))["kind"] == "unobservable"
    moy = np.tile(np.arange(1, 13), 8)
    share = np.where(np.isin(moy, [1, 2]), 0.1, 0.9)
    o = observable_months(share, moy)
    assert not o[0] and not o[1] and o[2:].all()


def test_period_and_epoch():
    assert period_of(2015, 1) == "2015-H1" and period_of(2015, 7) == "2015-H2"
    assert period_of(2015, 5) == "2015-H2"   # May-Oct: 4th month August
    assert period_of(2015, 11) == "2016-H1"
    assert epoch_for(2011) == 2010 and epoch_for(2015) == 2010 and epoch_for(2016) == 2015 and epoch_for(2022) == 2020


def _synthetic_block(seed=1, T=12 * 14, P=300):
    rng = np.random.default_rng(seed)
    months = [(2003 + i // 12, i % 12 + 1) for i in range(T)]
    seas = np.sin(2 * np.pi * np.arange(T) / 12)[:, None]
    G = 0.6 + 0.1 * seas + rng.normal(0, 0.03, (T, P))
    M = 0.3 + 0.08 * seas + rng.normal(0, 0.03, (T, P))
    miss = rng.random((T, P)) < 0.3
    G[miss] = np.nan
    M[miss] = np.nan
    n_oli = (~miss & (np.arange(T)[:, None] > 120)).astype(np.int16)
    n_other = (~miss & (np.arange(T)[:, None] <= 120)).astype(np.int16)
    tall = {e: rng.random(P) < 0.8 for e in (2000, 2005, 2010, 2015, 2020)}
    fire = np.where(rng.random((T, P)) < 0.02, 1.0, 0.0)
    return BlockArrays(G=G, M=M, n_oli=n_oli, n_other=n_other, tall=tall, fire=fire,
                       spi3=rng.normal(0, 1, T), spi6=rng.normal(0, 1, T), months=months)


def _perturb_after(b: BlockArrays, c: int, mode: str, seed=7):
    rng = np.random.default_rng(seed)
    G, M = b.G.copy(), b.M.copy()
    n_oli, n_other, fire = b.n_oli.copy(), b.n_other.copy(), b.fire.copy()
    s3, s6 = b.spi3.copy(), b.spi6.copy()
    if mode == "truncate":
        G[c + 1:] = np.nan
        M[c + 1:] = np.nan
        n_oli[c + 1:] = 0
        n_other[c + 1:] = 0
        fire[c + 1:] = np.nan
        s3[c + 1:] = np.nan
        s6[c + 1:] = np.nan
    else:
        G[c + 1:] += rng.normal(0, 0.5, G[c + 1:].shape)
        M[c + 1:] = rng.permutation(M[c + 1:].ravel()).reshape(M[c + 1:].shape)
        n_oli[c + 1:] = rng.integers(0, 3, n_oli[c + 1:].shape)
        fire[c + 1:] = 1.0
        s3[c + 1:] = -5
        s6[c + 1:] = 5
    tall = dict(b.tall)
    year = b.months[c + 2][0]
    for e in tall:
        if e > year - 1:     # later epochs replaced: must not matter
            tall[e] = rng.random(len(tall[e])) < 0.1
    return BlockArrays(G=G, M=M, n_oli=n_oli, n_other=n_other, tall=tall, fire=fire, spi3=s3, spi6=s6, months=b.months)


@pytest.mark.parametrize("mode", ["truncate", "perturb"])
@pytest.mark.parametrize("issue_idx", [12 * 8, 12 * 8 + 6, 12 * 11])
def test_issue_record_cutoff_invariance(mode, issue_idx):
    b = _synthetic_block()
    ref = issue_record(b, issue_idx)
    alt = issue_record(_perturb_after(b, issue_idx - 2, mode), issue_idx)
    for k in ISSUE_KEYS:
        a, r = alt.get(k), ref.get(k)
        if isinstance(r, float) and np.isnan(r):
            assert isinstance(a, float) and np.isnan(a), k
        else:
            assert a == r, (k, a, r)


def test_labels_change_only_with_future():
    b = _synthetic_block()
    i = 12 * 9
    ref = issue_record(b, i)
    G = b.G.copy()
    G[i:i + 6] -= 0.5      # strong future NDVI drop
    M = b.M.copy()
    M[i:i + 6] -= 0.5
    alt = issue_record(BlockArrays(G=G, M=M, n_oli=b.n_oli, n_other=b.n_other, tall=b.tall, fire=b.fire, spi3=b.spi3,
                                   spi6=b.spi6, months=b.months), i)
    assert alt["n_risk"] == ref["n_risk"]
    assert alt["lab_lower"] > ref["lab_lower"]
