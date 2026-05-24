"""True T+N trading-day forward returns from CRSP daily, matched with monthly VIIRS signal.

VIIRS signal: monthly composite (e.g. month=2024-03 z-score).
Trading: at end of month T (last trading day of that month), use VIIRS signal to take position.
Hold T+1 to T+N trading days. forward_ret_h{N} = product of daily returns over that window.
"""
from __future__ import annotations

import logging

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


def build_eom_forward_returns(
    daily_returns: pd.DataFrame,
    horizons: tuple[int, ...] = (5, 10, 20, 30),
) -> pd.DataFrame:
    """At each end-of-month, compute forward T+1..T+N cumulative return per firm.

    Args:
        daily_returns: wide panel, index=daily DatetimeIndex, columns=tickers
        horizons: trading-day forward horizons

    Returns:
        Long DataFrame with columns: month (Period M), ticker, forward_ret_h5, h10, h20, h30
    """
    # Identify last trading day of each calendar month
    daily_returns = daily_returns.sort_index()
    daily_returns.index = pd.to_datetime(daily_returns.index)
    month_periods = daily_returns.index.to_series().dt.to_period("M")
    last_td_of_month = daily_returns.groupby(month_periods).apply(lambda g: g.index.max())
    eom_dates = pd.DatetimeIndex(last_td_of_month.values)

    n_rows = len(daily_returns)
    date_to_pos = {d: i for i, d in enumerate(daily_returns.index)}
    pos_to_date = {i: d for d, i in date_to_pos.items()}

    rows: list[dict] = []
    for eom in eom_dates:
        i_eom = date_to_pos.get(eom)
        if i_eom is None:
            continue
        for ticker in daily_returns.columns:
            ret_series = daily_returns[ticker]
            row: dict = {"month": eom.to_period("M"), "ticker": ticker, "eom_date": eom}
            for h in horizons:
                if i_eom + h >= n_rows:
                    row[f"forward_ret_h{h}"] = np.nan
                    continue
                # T+1..T+h trading days (inclusive)
                window = ret_series.iloc[i_eom + 1 : i_eom + 1 + h]
                if window.isna().any() or len(window) < h:
                    row[f"forward_ret_h{h}"] = np.nan
                else:
                    cum = (1 + window).prod() - 1
                    row[f"forward_ret_h{h}"] = cum
            rows.append(row)
    df = pd.DataFrame(rows)
    return df


def build_eom_sector_etf_forward_returns(
    daily_etf_returns: pd.DataFrame,
    horizons: tuple[int, ...] = (5, 10, 20, 30),
) -> pd.DataFrame:
    """Same as above but for sector ETFs (used for hedging)."""
    return build_eom_forward_returns(daily_etf_returns, horizons=horizons)
