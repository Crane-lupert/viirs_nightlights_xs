"""Tests for granger_prep — coverage summary + grangerable filter."""
import pandas as pd

from viirs_nightlights_xs.granger_prep import fundamentals_coverage_summary, grangerable_universe


def _mk_panel(firm_obs: dict[str, int]) -> pd.DataFrame:
    rows = []
    for firm, n in firm_obs.items():
        for i in range(n):
            rows.append({
                "firm": firm,
                "month": pd.Period(f"2020-{(i % 12) + 1:02d}", freq="M"),
                "revenue_yoy_growth": 0.05 + i * 0.001,
                "filed_date": pd.Timestamp(f"2020-{(i % 12) + 1:02d}-15"),
            })
    return pd.DataFrame(rows)


def test_coverage_summary_empty():
    s = fundamentals_coverage_summary(pd.DataFrame())
    assert s["n_firms"] == 0


def test_coverage_summary_basic():
    df = _mk_panel({"AAA": 30, "BBB": 15, "CCC": 5})
    s = fundamentals_coverage_summary(df)
    assert s["n_firms"] == 3
    assert s["min_obs"] == 5
    assert s["max_obs"] == 30
    assert s["firms_with_ge_30_obs"] == 1
    assert s["firms_with_ge_15_obs"] == 2


def test_grangerable_universe_filter():
    df = _mk_panel({"AAA": 35, "BBB": 25, "CCC": 5})
    assert grangerable_universe(df, min_obs=30) == ["AAA"]
    assert grangerable_universe(df, min_obs=15) == ["AAA", "BBB"]
    assert grangerable_universe(df, min_obs=3) == ["AAA", "BBB", "CCC"]


def test_grangerable_universe_empty():
    assert grangerable_universe(pd.DataFrame(), min_obs=15) == []
