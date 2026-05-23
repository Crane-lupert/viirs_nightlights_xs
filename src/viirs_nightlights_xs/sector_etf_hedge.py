"""4-sector ETF systemic hedge (D8 architecture 답습, 4-sector class variant).

CLAUDE.md §1.16: steel→XLB / retail→XLY / REIT→XLK / hyperscaler→XLK / logistics→XLI.
1×β systemic hedge per industry-firm.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .firm_universe import SECTOR_ETF_HEDGE, ticker_to_industry


@dataclass(frozen=True)
class HedgedReturn:
    raw: pd.Series      # firm raw monthly return
    hedge: pd.Series    # 1×β × sector_etf monthly return
    residual: pd.Series  # raw - hedge
    beta: float          # rolling-OLS β estimate window


def hedge_firm_return(
    firm_ret: pd.Series,
    etf_ret_panel: pd.DataFrame,
    ticker: str,
    rolling_window: int = 24,
    min_obs: int = 12,
) -> HedgedReturn:
    """1×β rolling-OLS sector ETF hedge of single firm monthly return.

    β fixed at 1.0 (CLAUDE.md §1.16: "1×β systemic hedge") — full sector exposure removed.
    """
    industry = ticker_to_industry(ticker)
    if industry is None:
        raise ValueError(f"ticker {ticker} not in Y16 universe")
    etf = SECTOR_ETF_HEDGE[industry]
    if etf not in etf_ret_panel.columns:
        raise ValueError(f"hedge ETF {etf} not in panel")
    etf_ret = etf_ret_panel[etf]
    aligned = pd.concat([firm_ret, etf_ret], axis=1, join="inner").dropna()
    aligned.columns = ["firm", "etf"]
    beta = 1.0
    hedge = beta * aligned["etf"]
    residual = aligned["firm"] - hedge
    return HedgedReturn(raw=aligned["firm"], hedge=hedge, residual=residual, beta=beta)


def hedge_panel(
    firm_ret_panel: pd.DataFrame, etf_ret_panel: pd.DataFrame
) -> pd.DataFrame:
    """Apply 1×β sector ETF hedge to every firm column. Returns residual panel."""
    out = {}
    for ticker in firm_ret_panel.columns:
        if ticker_to_industry(ticker) is None:
            continue
        try:
            hr = hedge_firm_return(firm_ret_panel[ticker], etf_ret_panel, ticker)
        except (ValueError, KeyError):
            continue
        out[ticker] = hr.residual
    if not out:
        return pd.DataFrame(index=firm_ret_panel.index)
    df = pd.DataFrame(out)
    df.index.name = firm_ret_panel.index.name
    return df


def realized_alpha_sharpe(residual: pd.Series, annualize: int = 12) -> float:
    """Annualized Sharpe of residual (post-hedge alpha). Monthly returns -> sqrt(12) scale."""
    r = residual.dropna()
    if len(r) < 3:
        return float("nan")
    std = float(r.std(ddof=1))
    if not np.isfinite(std) or std < 1e-12:
        return float("nan")
    return float(r.mean() / std * np.sqrt(annualize))
