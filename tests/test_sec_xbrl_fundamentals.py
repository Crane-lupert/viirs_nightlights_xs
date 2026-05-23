"""Tests for sec_xbrl_fundamentals — quarterly revenue concept lookup + revisions proxy."""
import pandas as pd
import pytest

from viirs_nightlights_xs.sec_xbrl_fundamentals import (
    REVENUE_CONCEPTS, fundamentals_revision_proxy,
)


def test_revenue_concepts_nonempty():
    assert len(REVENUE_CONCEPTS) >= 3
    assert "Revenues" in REVENUE_CONCEPTS


def test_fundamentals_revision_proxy_yoy_calc_logic(monkeypatch):
    # mock quarterly_revenue to return synthetic data
    fake_q = pd.DataFrame({
        "end": pd.to_datetime(["2020-03-31", "2020-06-30", "2020-09-30", "2020-12-31",
                                "2021-03-31", "2021-06-30", "2021-09-30", "2021-12-31"]),
        "revenue_usd": [100.0, 110.0, 120.0, 130.0,
                         110.0, 121.0, 132.0, 143.0],
        "fp": ["Q1"] * 4 + ["Q2"] * 4,
        "fy": [2020] * 4 + [2021] * 4,
        "accn": ["a"] * 8,
        "filed": pd.to_datetime(["2020-05-15", "2020-08-15", "2020-11-15", "2021-02-15",
                                  "2021-05-15", "2021-08-15", "2021-11-15", "2022-02-15"]),
    })
    from viirs_nightlights_xs import sec_xbrl_fundamentals as m
    monkeypatch.setattr(m, "quarterly_revenue", lambda cik: fake_q)
    result = m.fundamentals_revision_proxy("0000000001", "TEST")
    assert "revenue_yoy_growth" in result.columns
    assert "firm" in result.columns and "month" in result.columns
    # 2021 quarters should have YoY = (2021_Q / 2020_Q) - 1 ≈ 0.1
    assert len(result) == 4  # 2021 Q1-Q4 with YoY available
    assert result["revenue_yoy_growth"].iloc[0] == pytest.approx(0.10, abs=0.01)


def test_fundamentals_revision_proxy_empty_quarterly(monkeypatch):
    from viirs_nightlights_xs import sec_xbrl_fundamentals as m
    monkeypatch.setattr(m, "quarterly_revenue", lambda cik: pd.DataFrame())
    result = m.fundamentals_revision_proxy("0000000001", "TEST")
    assert result.empty
    assert list(result.columns) == ["firm", "month", "revenue_yoy_growth", "filed_date"]
