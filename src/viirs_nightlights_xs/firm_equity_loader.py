"""Yahoo Finance equity loader for Y16 universe.

Downloads OHLCV + Adj Close for 30 firms + 4 sector ETF + 4 tech-capex baseline ETF.
Saves to data/cache/firm_equity.parquet (Adj Close panel).
"""
from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd
import yfinance as yf

from .firm_universe import (
    INDUSTRY_FIRMS,
    SAMPLE_END,
    SAMPLE_START,
    SECTOR_ETFS,
    TECH_CAPEX_BASELINE_ETFS,
)

logger = logging.getLogger(__name__)


def all_universe_tickers() -> list[str]:
    firms = [t for firms in INDUSTRY_FIRMS.values() for t in firms]
    return firms + list(SECTOR_ETFS) + list(TECH_CAPEX_BASELINE_ETFS)


def download_adj_close_panel(
    start: str = SAMPLE_START,
    end: str = SAMPLE_END,
    tickers: list[str] | None = None,
) -> pd.DataFrame:
    """Download Adj Close panel. Wide DataFrame indexed by date, columns by ticker."""
    if tickers is None:
        tickers = all_universe_tickers()
    df = yf.download(
        tickers, start=start, end=end, progress=False, auto_adjust=False, group_by="column"
    )
    if isinstance(df.columns, pd.MultiIndex):
        adj = df["Adj Close"] if "Adj Close" in df.columns.get_level_values(0) else df["Close"]
    else:
        adj = df[["Adj Close"]] if "Adj Close" in df.columns else df[["Close"]]
        adj.columns = [tickers[0]]
    adj = adj.sort_index().dropna(how="all")
    return adj


def save_panel(adj: pd.DataFrame, out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    adj.to_parquet(out_path, compression="snappy")
    logger.info("saved Adj Close panel rows=%d cols=%d -> %s", len(adj), adj.shape[1], out_path)


def monthly_returns(adj: pd.DataFrame) -> pd.DataFrame:
    """Last-of-month Adj Close -> monthly simple returns. Index=PeriodIndex(M)."""
    m = adj.resample("ME").last()
    ret = m.pct_change().dropna(how="all")
    ret.index = ret.index.to_period("M")
    return ret
