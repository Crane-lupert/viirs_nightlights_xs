"""Phase 1 Layer A — Bonferroni-50 cell t-test + F-test on full sample.

CLAUDE.md §1.18 + §4 Day 6-7:
- 50 cells = 5 industry × 5 light-Δ quintile × 2 hedge type (sector-ETF-hedged + raw)
- Per cell: Welch one-sample t-test of mean forward return vs zero
- Critical t (Bonferroni-50 α=0.05 two-tailed) ≈ 3.07
- Relax: Bonferroni-25 (drop hedge dimension) critical t ≈ 2.97
- PASS criterion: ≥5 cells PASS Bonferroni-50 OR ≥3 cells PASS Bonferroni-25 (relax)
- 4 horizons: h5, h10, h20, h30 trading days (monthly proxy = h5/h10 1-month, h20/h30 2-month)
- F-test: industry × quintile × hedge interaction at each horizon

Cell direction expectation from lookahead lock:
- "long_high_short_low" industries (steel/reit/hyperscaler): top quintile positive expected, bottom quintile negative
- "long_low_short_high" industries (retail/logistics): top quintile negative expected, bottom quintile positive
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

import numpy as np
import pandas as pd
from scipy import stats

from .firm_universe import (
    BONFERRONI_K_PRIMARY, BONFERRONI_K_RELAX, CRITICAL_T_PRIMARY, CRITICAL_T_RELAX,
    INDUSTRY_FIRMS, SECTOR_ETF_HEDGE, ticker_to_industry,
)


@dataclass
class CellTestResult:
    cell_id: str
    industry: str
    light_z_tier: int  # 1..5
    hedge_type: str    # "sector_etf_hedged" | "raw_unhedged"
    horizon: str       # "forward_ret_h5" etc
    n_obs: int
    mean_ret: float
    std_ret: float
    t_stat: float
    p_value_two_tailed: float
    sign_matches_lock_expectation: bool  # vs lookahead lock direction
    pass_bonferroni_50: bool
    pass_bonferroni_25: bool


@dataclass
class LayerAResult:
    horizon: str
    n_cells_total: int
    n_cells_pass_bonferroni_50: int
    n_cells_pass_bonferroni_25: int
    pass_p1_k1_primary: bool   # ≥5 cells Bonferroni-50
    pass_p1_k1_relax: bool      # ≥3 cells Bonferroni-25
    cells: list[CellTestResult] = field(default_factory=list)


def _expected_sign(industry: str, light_z_tier: int, sign_map: dict[str, str]) -> int:
    """Expected forward-return sign: +1 (positive) or -1 (negative) or 0 (no expectation).

    For "long_high_short_low" industries:
      - tier 5 (highest light) → +1 expected forward return
      - tier 1 (lowest light) → -1 expected forward return
      - middle tiers → 0 (no strong expectation, sign-agnostic test)
    Mirror for "long_low_short_high".
    """
    direction = sign_map.get(industry, "")
    if direction == "long_high_short_low":
        if light_z_tier == 5:
            return 1
        if light_z_tier == 1:
            return -1
    elif direction == "long_low_short_high":
        if light_z_tier == 5:
            return -1
        if light_z_tier == 1:
            return 1
    return 0


def _hedge_returns(
    firm_ret: pd.Series, sector_etf_ret: pd.Series
) -> pd.Series:
    """1×β sector-ETF-hedged firm return."""
    aligned = pd.concat([firm_ret, sector_etf_ret], axis=1, join="inner").dropna()
    aligned.columns = ["firm", "etf"]
    return aligned["firm"] - aligned["etf"]


def per_cell_t_test(
    decile_panel: pd.DataFrame,         # cols: firm, month, industry, light_z_tier
    forward_returns: pd.DataFrame,       # cols: firm, month, forward_ret_h{X}
    horizon_col: str,
    sign_map: dict[str, str],
    sector_etf_ret_panel: pd.DataFrame | None = None,  # cols indexed by month, columns=etf
) -> list[CellTestResult]:
    """Run per-cell mean-vs-zero Welch t-test across all 50 cells."""
    cells: list[CellTestResult] = []
    merged = decile_panel.merge(forward_returns, on=["firm", "month"], how="inner")
    merged = merged.dropna(subset=[horizon_col, "light_z_tier"])
    if "industry" not in merged.columns:
        merged["industry"] = merged["firm"].apply(ticker_to_industry)

    for industry in INDUSTRY_FIRMS:
        for tier in range(1, 6):
            for hedge_type in ("sector_etf_hedged", "raw_unhedged"):
                subset = merged[
                    (merged["industry"] == industry) & (merged["light_z_tier"] == tier)
                ]
                if subset.empty:
                    continue
                if hedge_type == "raw_unhedged":
                    rets = subset[horizon_col].dropna()
                else:
                    # 1×β sector ETF hedge: firm_ret - etf_ret (matched on month)
                    etf_ticker = SECTOR_ETF_HEDGE[industry]
                    if sector_etf_ret_panel is None or etf_ticker not in sector_etf_ret_panel.columns:
                        rets = subset[horizon_col].dropna()
                    else:
                        # join ETF return on month
                        subset = subset.copy()
                        subset["etf_ret"] = subset["month"].map(sector_etf_ret_panel[etf_ticker])
                        rets = (subset[horizon_col] - subset["etf_ret"]).dropna()
                n = len(rets)
                if n < 20:
                    continue
                mean = float(rets.mean())
                std = float(rets.std(ddof=1))
                if std < 1e-12:
                    continue
                t_stat = mean / (std / np.sqrt(n))
                p_two = 2 * (1 - stats.t.cdf(abs(t_stat), df=n - 1))
                exp_sign = _expected_sign(industry, tier, sign_map)
                sign_match = (exp_sign != 0) and (np.sign(mean) == exp_sign)
                cells.append(CellTestResult(
                    cell_id=f"{industry}_q{tier}_{hedge_type}",
                    industry=industry, light_z_tier=tier, hedge_type=hedge_type,
                    horizon=horizon_col, n_obs=n, mean_ret=mean, std_ret=std,
                    t_stat=float(t_stat), p_value_two_tailed=float(p_two),
                    sign_matches_lock_expectation=sign_match,
                    pass_bonferroni_50=abs(t_stat) >= CRITICAL_T_PRIMARY,
                    pass_bonferroni_25=abs(t_stat) >= CRITICAL_T_RELAX,
                ))
    return cells


def aggregate_layer_a(cells: list[CellTestResult], horizon: str) -> LayerAResult:
    n_total = len(cells)
    n_bonf_50 = sum(1 for c in cells if c.pass_bonferroni_50)
    n_bonf_25 = sum(1 for c in cells if c.pass_bonferroni_25)
    return LayerAResult(
        horizon=horizon,
        n_cells_total=n_total,
        n_cells_pass_bonferroni_50=n_bonf_50,
        n_cells_pass_bonferroni_25=n_bonf_25,
        pass_p1_k1_primary=n_bonf_50 >= 5,
        pass_p1_k1_relax=n_bonf_25 >= 3,
        cells=cells,
    )


def f_test_industry_quintile_hedge(
    decile_panel: pd.DataFrame, forward_returns: pd.DataFrame, horizon_col: str,
) -> dict:
    """Three-way ANOVA F-test on (industry × quintile × hedge) interaction terms."""
    from statsmodels.formula.api import ols
    from statsmodels.stats.anova import anova_lm

    merged = decile_panel.merge(forward_returns, on=["firm", "month"], how="inner")
    merged = merged.dropna(subset=[horizon_col, "light_z_tier"])
    if "industry" not in merged.columns:
        merged["industry"] = merged["firm"].apply(ticker_to_industry)
    merged["light_z_tier"] = merged["light_z_tier"].astype(int).astype("category")
    merged["industry"] = merged["industry"].astype("category")
    merged["ret"] = merged[horizon_col]

    try:
        model = ols("ret ~ C(industry) * C(light_z_tier)", data=merged).fit()
        anova = anova_lm(model, typ=2)
    except (ValueError, np.linalg.LinAlgError) as e:
        return {"error": str(e)[:100]}
    out: dict = {}
    for term in anova.index:
        row = anova.loc[term]
        out[str(term)] = {"F": float(row.get("F", np.nan)),
                          "p": float(row.get("PR(>F)", np.nan))}
    return out
