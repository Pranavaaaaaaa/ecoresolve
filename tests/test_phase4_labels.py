"""Phase-4 section 1: label semantics under missing months (SYNTHETIC trajectories only).

The frozen Phase-3 rule labels *observable* joint spectral stress. These tests document, without changing the rule:
- two consecutive missing months surrounded by normal observations give a NEGATIVE (if >= 4 jointly valid months),
  even though hidden low values inside the gap would form a run in the complete (unobserved) trajectory;
- a valid low value next to a missing month gives UNRESOLVED (a missing neighbour could complete a run);
- fewer than 4 jointly valid months gives UNRESOLVED;
- a run may bridge <= 3 missing months.
"""
import numpy as np

from ecoresolve.recovery.stress import NEG, POS, UNRES, determinate_no_run, has_run, label

N = 0.2    # normal anomaly
L = -1.5   # low anomaly
X = np.nan


def col(*v):
    return np.array(v, dtype=float).reshape(-1, 1)


def test_two_missing_months_between_normals_is_negative_under_observable_rule():
    obs = col(N, X, X, N, N, N)
    st, jv = label(obs, obs.copy())
    assert jv[0] == 4 and st[0] == NEG
    # the hidden complete trajectory could contain a run inside the gap: complete-data rule would say positive
    hidden = col(N, L, L, N, N, N)
    assert has_run(hidden)[0] and has_run(hidden.copy())[0]
    st_c, _ = label(hidden, hidden.copy())
    assert st_c[0] == POS    # what complete data would have shown; the frozen observable label stays NEG


def test_low_next_to_missing_month_is_unresolved():
    obs = col(N, L, X, N, N, N)
    assert not has_run(obs)[0] and not determinate_no_run(obs)[0]
    st, _ = label(obs, obs.copy())
    assert st[0] == UNRES


def test_negative_needs_only_one_determinate_index():
    g = col(N, N, N, N, N, N)          # NDVI determinately non-qualifying
    m = col(N, L, X, N, N, N)          # NDMI ambiguous
    st, _ = label(g, m)
    assert st[0] == NEG                # joint positive impossible because NDVI has no run and cannot get one


def test_too_few_jointly_valid_months_is_unresolved():
    obs = col(N, X, X, X, N, N)
    st, jv = label(obs, obs.copy())
    assert jv[0] == 3 and st[0] == UNRES


def test_run_bridges_up_to_three_missing_months_but_not_four():
    assert has_run(col(L, X, X, X, L, N))[0]
    assert not has_run(col(L, X, X, X, X, L))[0]


def test_low_at_window_edge_does_not_borrow_outside_months():
    obs = col(N, N, N, N, N, L)        # a following low outside the horizon is not borrowed
    st, _ = label(obs, obs.copy())
    assert st[0] == NEG
