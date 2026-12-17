import numpy as np
import pandas as pd

from ecoresolve.drought.regional import drought_fraction, regional_episodes


def cells(values_by_cell):
    idx = pd.date_range("2000-01-01", periods=len(values_by_cell[0]), freq="MS")
    return pd.DataFrame(np.array(values_by_cell).T, index=idx)


def test_synchronous_district_droughts_form_one_episode():
    # 4 cells; all dry in months 2-5 -> ONE regional episode, not four
    v = [[0, 0, -1.5, -1.6, -1.2, -1.1, 0, 0] for _ in range(4)]
    ep = regional_episodes(cells(v))
    assert len(ep) == 1 and ep.iloc[0].duration == 4 and ep.iloc[0].peak_fraction == 1.0


def test_area_fraction_threshold_and_merge_gap():
    base = [0, -1.5, -1.5, 0, -1.5, -1.5, 0, 0, 0, 0, -1.5, -1.5]
    v = [base, base, [0] * 12, [0] * 12]  # 50 % of cells dry
    assert len(regional_episodes(cells(v), area_fraction=0.6)) == 0
    ep = regional_episodes(cells(v), area_fraction=0.5, merge_gap=1)
    assert len(ep) == 2  # 1-month gap merged; 4-month gap not
    assert ep.iloc[0].duration == 5


def test_fraction_ignores_missing_cells():
    v = [[-2, -2], [np.nan, 0]]
    f = drought_fraction(cells(v))
    assert f.iloc[0] == 1.0 and f.iloc[1] == 0.5


def test_episodes_from_fraction_matches_cell_version():
    from ecoresolve.drought.regional import episodes_from_fraction
    base = [0, -1.5, -1.5, 0, -1.5, -1.5, 0, 0, 0, 0, -1.5, -1.5]
    c = cells([base, base, [0] * 12, [0] * 12])
    a = regional_episodes(c, area_fraction=0.5, merge_gap=1)
    b = episodes_from_fraction(drought_fraction(c), 0.5, 1)
    assert list(a.onset) == list(b.onset) and list(a.end) == list(b.end)
