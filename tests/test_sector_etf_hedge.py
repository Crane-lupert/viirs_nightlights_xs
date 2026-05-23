"""Tests for sector_etf_hedge."""
import numpy as np
import pandas as pd
import pytest

from viirs_nightlights_xs.sector_etf_hedge import (
    hedge_firm_return, hedge_panel, realized_alpha_sharpe,
)


def _mk_ret(periods=24, mean=0.01, std=0.05, seed=0):
    rng = np.random.default_rng(seed)
    idx = pd.period_range("2023-01", periods=periods, freq="M")
    return pd.Series(rng.normal(mean, std, size=periods), index=idx)


def test_hedge_firm_return_industry_match():
    firm = _mk_ret(seed=1)
    etf = pd.DataFrame({"XLK": _mk_ret(seed=2), "XLB": _mk_ret(seed=3)})
    hr = hedge_firm_return(firm, etf, "MSFT")
    assert hr.beta == 1.0
    assert len(hr.residual) > 0


def test_hedge_unknown_ticker_raises():
    firm = _mk_ret()
    etf = pd.DataFrame({"XLB": _mk_ret()})
    with pytest.raises(ValueError):
        hedge_firm_return(firm, etf, "NOT_A_TICKER")


def test_hedge_missing_etf_raises():
    firm = _mk_ret()
    etf = pd.DataFrame({"XLY": _mk_ret()})  # MSFT hedge is XLK, not in panel
    with pytest.raises(ValueError):
        hedge_firm_return(firm, etf, "MSFT")


def test_hedge_panel_filters_unknown():
    panel = pd.DataFrame({"MSFT": _mk_ret(seed=1), "FOO": _mk_ret(seed=2)})
    etf = pd.DataFrame({"XLK": _mk_ret(seed=3)})
    out = hedge_panel(panel, etf)
    assert "MSFT" in out.columns
    assert "FOO" not in out.columns


def test_realized_alpha_sharpe_positive():
    s = pd.Series([0.01, 0.02, 0.01, 0.015, 0.012])  # all positive small
    sh = realized_alpha_sharpe(s)
    assert sh > 0


def test_realized_alpha_sharpe_zero_std_nan():
    s = pd.Series([0.01] * 12)
    sh = realized_alpha_sharpe(s)
    assert np.isnan(sh)


def test_realized_alpha_sharpe_short_series_nan():
    s = pd.Series([0.01, 0.02])
    sh = realized_alpha_sharpe(s)
    assert np.isnan(sh)
