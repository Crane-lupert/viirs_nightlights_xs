"""Day 3 Granger orthogonality pre-flight preparation (X7-lesson 4th proactive instance).

CLAUDE.md §1.10 P0-K5 CRITICAL: bidirectional Granger lags 1/2/3/5/10/15 between
IBES revenue revisions ↔ VIIRS nightlight signal. We use SEC XBRL quarterly revenue
YoY growth as IBES-revisions PROXY (free, deep history).

Day 3 actual test: granger_orthogonality_pre_flight.py (not yet written, scheduled).
Day 2 prep: download all fundamentals + cache + pre-stage VIIRS extraction.
"""
from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd

from .firm_universe import INDUSTRY_FIRMS, SAMPLE_END
from .sec_edgar_10k_parser import TICKER_TO_CIK
from .sec_xbrl_fundamentals import build_universe_fundamentals

logger = logging.getLogger(__name__)


def prep_fundamentals(cache_path: Path = Path("data/cache/firm_fundamentals_proxy.parquet")) -> pd.DataFrame:
    """Build firm-level monthly fundamentals revision proxy for all 30 universe firms.

    Returns long DataFrame: firm, month (Period M), revenue_yoy_growth, filed_date.
    """
    universe_tickers = [t for firms in INDUSTRY_FIRMS.values() for t in firms]
    ticker_cik_subset = {t: TICKER_TO_CIK[t] for t in universe_tickers if t in TICKER_TO_CIK}
    df = build_universe_fundamentals(ticker_cik_subset, cache_path)
    if df.empty:
        return df
    df["month"] = pd.to_datetime(df["month"].astype(str)).dt.to_period("M")
    return df


def fundamentals_coverage_summary(fundamentals_df: pd.DataFrame) -> dict:
    """Per-firm coverage stats."""
    if fundamentals_df.empty:
        return {"n_firms": 0, "median_obs": 0, "min_obs": 0, "max_obs": 0}
    counts = fundamentals_df.groupby("firm").size()
    return {
        "n_firms": int(len(counts)),
        "median_obs_per_firm": int(counts.median()),
        "min_obs": int(counts.min()),
        "max_obs": int(counts.max()),
        "firms_with_ge_30_obs": int((counts >= 30).sum()),
        "firms_with_ge_15_obs": int((counts >= 15).sum()),
    }


def grangerable_universe(fundamentals_df: pd.DataFrame, min_obs: int = 30) -> list[str]:
    """Universe firms with sufficient fundamentals obs for Granger lags 1-15."""
    if fundamentals_df.empty:
        return []
    counts = fundamentals_df.groupby("firm").size()
    return sorted(counts[counts >= min_obs].index.tolist())
