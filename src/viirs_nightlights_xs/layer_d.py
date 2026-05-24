"""Phase 2 Layer D — L/S decile portfolio + 5-component baseline absorb.

CLAUDE.md §1.20 Layer D baseline:
  FF5 (Mkt_RF, SMB, HML, RMW, CMA) + Momentum (MOM)
  + 4 sector ETF (XLI/XLY/XLK/XLB)
  + tech-capex baseline (NDX proxy=QQQ + SKYY + CLOU + VNQ)
  + BEA county-level regional GDP (annual, skipped for monthly regression simplicity)

L/S portfolio construction:
  Per industry, per month:
    long_leg = firms in extreme quintile per lookahead-lock sign (top if +, bottom if -)
    short_leg = firms in opposite extreme quintile
  L/S return = long_leg_mean_ret - short_leg_mean_ret
  Aggregate across 5 industries (equal-weight)

Layer D regression:
  y_t = alpha + sum(beta_k * factor_k_t) + epsilon_t
  Net alpha t-stat + Net Sharpe (alpha - annual_cost) / vol(residual)

Cost (CLAUDE.md §1.25): ~10bp roundtrip mid-cap, monthly rebalance → ~120bp annual
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Final

import numpy as np
import pandas as pd
import statsmodels.api as sm

from .firm_universe import SECTOR_ETF_HEDGE, ticker_to_industry

logger = logging.getLogger(__name__)

ANNUAL_COST_BP: Final[float] = 120.0  # 10bp roundtrip × 12 rebalances


@dataclass
class LongShortReturns:
    """Monthly L/S returns panel + per-industry breakdown."""

    ls_monthly: pd.Series          # aggregated L/S monthly (equal-weight industries)
    per_industry_ls: pd.DataFrame  # cols: industry, monthly L/S returns
    n_months: int


def build_long_short_portfolio(
    decile_panel: pd.DataFrame,    # cols: firm, month, industry, light_z_tier
    forward_returns: pd.DataFrame,  # cols: firm, month, forward_ret_h{X}
    sign_map: dict[str, str],
    horizon_col: str = "forward_ret_h5",
    extreme_quintile_long: int = 5,
    extreme_quintile_short: int = 1,
) -> LongShortReturns:
    """Construct per-industry L/S portfolio + aggregate.

    Per industry, long = extreme quintile per lookahead sign + short = opposite quintile.
    Aggregate L/S = mean across 5 industries (equal-weight).
    """
    merged = decile_panel.merge(forward_returns, on=["firm", "month"], how="inner")
    if "industry" not in merged.columns:
        merged["industry"] = merged["firm"].apply(ticker_to_industry)
    merged = merged.dropna(subset=[horizon_col, "light_z_tier"])

    industries = sorted(merged["industry"].unique())
    per_industry_ls_dict: dict[str, pd.Series] = {}
    for industry in industries:
        ind_subset = merged[merged["industry"] == industry]
        direction = sign_map.get(industry, "")
        if direction == "long_high_short_low":
            long_tier, short_tier = extreme_quintile_long, extreme_quintile_short
        elif direction == "long_low_short_high":
            long_tier, short_tier = extreme_quintile_short, extreme_quintile_long
        else:
            continue
        long_returns = (ind_subset[ind_subset["light_z_tier"] == long_tier]
                        .groupby("month")[horizon_col].mean())
        short_returns = (ind_subset[ind_subset["light_z_tier"] == short_tier]
                         .groupby("month")[horizon_col].mean())
        ls = (long_returns - short_returns).dropna()
        per_industry_ls_dict[industry] = ls

    if not per_industry_ls_dict:
        return LongShortReturns(ls_monthly=pd.Series(dtype=float),
                                per_industry_ls=pd.DataFrame(), n_months=0)

    per_industry_df = pd.DataFrame(per_industry_ls_dict)
    aggregate_ls = per_industry_df.mean(axis=1).dropna()
    return LongShortReturns(
        ls_monthly=aggregate_ls,
        per_industry_ls=per_industry_df,
        n_months=len(aggregate_ls),
    )


@dataclass
class LayerDResult:
    horizon: str
    n_months: int
    gross_mean_monthly: float
    gross_sharpe_annual: float
    alpha_monthly: float
    alpha_t_stat: float
    alpha_p_value: float
    residual_vol_monthly: float
    net_alpha_annual: float
    net_sharpe_annual: float       # after annual cost subtraction
    baseline_r_squared: float
    n_baseline_components: int
    pass_alpha_t_3plus: bool
    pass_net_sharpe_0_30: bool     # CLAUDE.md §1.21 F6 absorption gate
    beta_per_factor: dict[str, float] = field(default_factory=dict)


def layer_d_baseline_regression(
    ls_monthly: pd.Series,
    factor_panel: pd.DataFrame,   # cols indexed by month
    horizon_col: str = "forward_ret_h5",
    annual_cost_bp: float = ANNUAL_COST_BP,
) -> LayerDResult:
    """Regress L/S monthly returns on Layer D baseline factors. Returns alpha + net Sharpe."""
    aligned = pd.concat([ls_monthly.rename("y"), factor_panel], axis=1, join="inner").dropna()
    n = len(aligned)
    if n < 24:
        return LayerDResult(
            horizon=horizon_col, n_months=n,
            gross_mean_monthly=float("nan"), gross_sharpe_annual=float("nan"),
            alpha_monthly=float("nan"), alpha_t_stat=float("nan"), alpha_p_value=float("nan"),
            residual_vol_monthly=float("nan"),
            net_alpha_annual=float("nan"), net_sharpe_annual=float("nan"),
            baseline_r_squared=float("nan"),
            n_baseline_components=len(factor_panel.columns),
            pass_alpha_t_3plus=False, pass_net_sharpe_0_30=False,
        )

    y = aligned["y"]
    X = aligned[factor_panel.columns]
    X_const = sm.add_constant(X)
    model = sm.OLS(y, X_const).fit()
    alpha = float(model.params["const"])
    alpha_t = float(model.tvalues["const"])
    alpha_p = float(model.pvalues["const"])
    r2 = float(model.rsquared)
    residuals = model.resid
    resid_vol = float(residuals.std(ddof=1))
    gross_mean = float(y.mean())
    gross_vol = float(y.std(ddof=1))
    gross_sharpe = gross_mean / gross_vol * np.sqrt(12) if gross_vol > 1e-12 else float("nan")

    # net Sharpe: annual alpha minus annual cost, divided by annual residual vol
    annual_alpha = alpha * 12
    annual_cost = annual_cost_bp / 10000.0
    net_alpha_annual = annual_alpha - annual_cost
    annual_resid_vol = resid_vol * np.sqrt(12)
    net_sharpe = net_alpha_annual / annual_resid_vol if annual_resid_vol > 1e-12 else float("nan")

    beta_per = {k: float(v) for k, v in model.params.items() if k != "const"}

    return LayerDResult(
        horizon=horizon_col, n_months=n,
        gross_mean_monthly=gross_mean, gross_sharpe_annual=gross_sharpe,
        alpha_monthly=alpha, alpha_t_stat=alpha_t, alpha_p_value=alpha_p,
        residual_vol_monthly=resid_vol,
        net_alpha_annual=net_alpha_annual, net_sharpe_annual=net_sharpe,
        baseline_r_squared=r2,
        n_baseline_components=len(factor_panel.columns),
        pass_alpha_t_3plus=abs(alpha_t) >= 3.0,
        pass_net_sharpe_0_30=net_sharpe >= 0.30,
        beta_per_factor=beta_per,
    )


def build_layer_d_factor_panel(
    ff5_mom: pd.DataFrame,                # cols: month, Mkt_RF, SMB, HML, RMW, CMA, RF, MOM
    sector_etf_panel: pd.DataFrame,        # cols indexed by month, columns XLI/XLY/XLK/XLB
    tech_capex_baseline_panel: pd.DataFrame,  # cols indexed by month, columns QQQ/SKYY/CLOU/VNQ
) -> pd.DataFrame:
    """Assemble 5-component Layer D baseline factor panel for regression."""
    base = ff5_mom.set_index("month")[["Mkt_RF", "SMB", "HML", "RMW", "CMA", "MOM"]].copy()
    sector_etf_panel = sector_etf_panel.copy()
    tech_capex_baseline_panel = tech_capex_baseline_panel.copy()
    sector_etf_panel.columns = [f"sector_{c}" for c in sector_etf_panel.columns]
    tech_capex_baseline_panel.columns = [f"techcap_{c}" for c in tech_capex_baseline_panel.columns]
    merged = base.join(sector_etf_panel, how="left").join(tech_capex_baseline_panel, how="left")
    return merged.dropna(how="all")
