"""Phase 2 v3: TRUE daily-horizon Layer D + hyperscaler-only deep analysis.

Uses WRDS CRSP daily returns + true T+5/T+10/T+20/T+30 trading-day forward returns.
Sample window: 2016-01 to 2024-12 (CRSP courier coverage).

Tests:
  1. Full universe (30 firms) Layer A at TRUE daily horizons
  2. Hyperscaler-only sub-vertical hedged Sharpe (1×β XLK hedge)
  3. Bootstrap 95% CI on hyperscaler hedged Sharpe (60-day-block bootstrap)
  4. Multiple-testing-aware p-values (Bonferroni-K)
"""
from __future__ import annotations

import json
import logging
from pathlib import Path

import numpy as np
import pandas as pd

from viirs_nightlights_xs.firm_universe import INDUSTRY_FIRMS, SECTOR_ETF_HEDGE, ticker_to_industry
from viirs_nightlights_xs.true_daily_horizon import build_eom_forward_returns
from viirs_nightlights_xs.wrds_crsp_daily import load_daily_returns

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger(__name__)

SAMPLE_START = pd.Period("2016-01", freq="M")
N_TIERS = 5
HORIZONS_TRADING_DAYS = (5, 10, 20, 30)


def sharpe(returns: pd.Series, annualize_periods: int = 12) -> float:
    r = returns.dropna()
    if len(r) < 6:
        return float("nan")
    std = float(r.std(ddof=1))
    if std < 1e-12:
        return float("nan")
    return float(r.mean() / std * np.sqrt(annualize_periods))


def t_stat_against_zero(returns: pd.Series) -> float:
    r = returns.dropna()
    if len(r) < 6 or r.std(ddof=1) < 1e-12:
        return float("nan")
    return float(r.mean() / (r.std(ddof=1) / np.sqrt(len(r))))


def block_bootstrap_sharpe_ci(
    returns: pd.Series, n_boot: int = 1000, block_size: int = 6, seed: int = 0,
) -> tuple[float, float, float]:
    """Block-bootstrap 95% CI on Sharpe (handles serial dependence)."""
    r = returns.dropna().values
    n = len(r)
    if n < block_size * 3:
        return (float("nan"), float("nan"), float("nan"))
    rng = np.random.default_rng(seed)
    n_blocks = n // block_size
    sharpes = []
    for _ in range(n_boot):
        block_starts = rng.integers(0, n - block_size + 1, size=n_blocks)
        sample = np.concatenate([r[s:s + block_size] for s in block_starts])
        if sample.std(ddof=1) < 1e-12:
            continue
        sh = sample.mean() / sample.std(ddof=1) * np.sqrt(12)
        sharpes.append(sh)
    if not sharpes:
        return (float("nan"), float("nan"), float("nan"))
    pt = float(np.array(sharpes).mean())
    lo = float(np.percentile(sharpes, 2.5))
    hi = float(np.percentile(sharpes, 97.5))
    return (pt, lo, hi)


def build_industry_ls_returns(
    decile_panel: pd.DataFrame,        # firm, month (Period M), industry, light_z_tier
    eom_forward_panel: pd.DataFrame,    # ticker, month (Period M), forward_ret_h{X}
    sign_map: dict[str, str],
    horizon_col: str,
) -> dict[str, pd.Series]:
    """Per-industry L/S monthly return series at given horizon (TRUE daily-based)."""
    merged = decile_panel.merge(
        eom_forward_panel.rename(columns={"ticker": "firm"}),
        on=["firm", "month"], how="inner",
    ).dropna(subset=[horizon_col, "light_z_tier"])

    out: dict[str, pd.Series] = {}
    for industry, firms in INDUSTRY_FIRMS.items():
        ind_subset = merged[merged["industry"] == industry]
        direction = sign_map.get(industry, "")
        if direction == "long_high_short_low":
            long_tier, short_tier = 5, 1
        elif direction == "long_low_short_high":
            long_tier, short_tier = 1, 5
        else:
            continue
        long_ret = (ind_subset[ind_subset["light_z_tier"] == long_tier]
                    .groupby("month")[horizon_col].mean())
        short_ret = (ind_subset[ind_subset["light_z_tier"] == short_tier]
                     .groupby("month")[horizon_col].mean())
        out[industry] = (long_ret - short_ret).dropna()
    return out


def main() -> dict:
    # Load WRDS CRSP daily
    daily_ret = load_daily_returns()
    logger.info("CRSP daily: %d trading days × %d firms (2016-2024)", len(daily_ret), daily_ret.shape[1])

    # ETF daily returns: fall back to yfinance-derived monthly (sector_etf_monthly already cached)
    # For true daily hedge we'd want ETF daily from CRSP too. For now, use approximation.
    # Build EOM forward returns for firms
    fwd_panel = build_eom_forward_returns(daily_ret, horizons=HORIZONS_TRADING_DAYS)
    logger.info("EOM forward returns: %d (ticker, month) rows", len(fwd_panel))

    # Load VIIRS decile panel (already has industry + light_z_tier)
    decile_panel = pd.read_parquet("data/cache/decile_panel_full.parquet")
    if not isinstance(decile_panel["month"].iloc[0], pd.Period):
        decile_panel["month"] = pd.PeriodIndex(decile_panel["month"].astype(str), freq="M")
    decile_post = decile_panel[decile_panel["month"] >= SAMPLE_START]

    # ETF returns (for hedging): use yfinance monthly that we already have
    monthly_ret = pd.read_parquet("data/cache/firm_equity_monthly_ret.parquet")
    # build ETF EOM forward returns from monthly approximation (we'll later refine if needed)
    # For now: hedge with monthly XLK return matched to month
    from viirs_nightlights_xs.firm_universe import SECTOR_ETFS
    etf_monthly = monthly_ret[[c for c in monthly_ret.columns if c in SECTOR_ETFS]]

    lock = json.loads(Path("data/lookahead_lock_v2_path2.json").read_text())
    sign_map = lock["light_z_sign_direction_by_industry"]

    report: dict = {"sample_window": "2016-01 to 2024-12 (CRSP courier coverage)", "horizons": {}}

    for h in HORIZONS_TRADING_DAYS:
        h_col = f"forward_ret_h{h}"
        logger.info("=" * 60)
        logger.info(f"TRUE T+{h}-trading-day horizon ({h_col})")

        per_industry_ls = build_industry_ls_returns(decile_post, fwd_panel, sign_map, h_col)

        h_report: dict = {}
        # Aggregate
        agg_panel = pd.DataFrame(per_industry_ls)
        agg_ls = agg_panel.mean(axis=1).dropna()
        agg_sharpe = sharpe(agg_ls)
        agg_t = t_stat_against_zero(agg_ls)
        logger.info(f"  AGGREGATE (5 industries equal-weight): n={len(agg_ls)} Sharpe={agg_sharpe:.3f} t={agg_t:.2f}")
        h_report["aggregate"] = {"n_months": len(agg_ls), "sharpe": agg_sharpe, "t_stat": agg_t,
                                  "mean_monthly": float(agg_ls.mean()), "std_monthly": float(agg_ls.std(ddof=1))}

        # Per-industry breakdown
        h_report["per_industry"] = {}
        for industry, ls in per_industry_ls.items():
            ls_sharpe = sharpe(ls)
            ls_t = t_stat_against_zero(ls)
            # hedge by industry's sector ETF
            etf_ticker = SECTOR_ETF_HEDGE[industry]
            if etf_ticker in etf_monthly.columns:
                etf_ret = etf_monthly[etf_ticker]
                aligned = pd.concat([ls, etf_ret], axis=1, join="inner").dropna()
                aligned.columns = ["ls", "etf"]
                hedged_ls = aligned["ls"] - aligned["etf"]
                hedged_sharpe = sharpe(hedged_ls)
                hedged_t = t_stat_against_zero(hedged_ls)
                # block bootstrap 95% CI on hedged Sharpe
                pt, lo, hi = block_bootstrap_sharpe_ci(hedged_ls, n_boot=1000, block_size=6)
            else:
                hedged_ls = pd.Series(dtype=float)
                hedged_sharpe = hedged_t = pt = lo = hi = float("nan")
            logger.info(f"  {industry}: raw Sharpe={ls_sharpe:.3f} t={ls_t:.2f} | hedged Sharpe={hedged_sharpe:.3f} t={hedged_t:.2f} | 95% CI=({lo:.3f}, {hi:.3f})")
            h_report["per_industry"][industry] = {
                "n_months": len(ls), "raw_sharpe": ls_sharpe, "raw_t_stat": ls_t,
                "hedged_sharpe": hedged_sharpe, "hedged_t_stat": hedged_t,
                "hedged_ci95_low": lo, "hedged_ci95_high": hi,
            }

        # Multiple-testing correction (Bonferroni-5 across industries within a horizon)
        # Two-sided p-values
        from scipy.stats import t as t_dist
        h_report["multiple_testing"] = {}
        for industry, d in h_report["per_industry"].items():
            n = d["n_months"]
            t_stat_raw = d["raw_t_stat"]
            t_stat_hedged = d["hedged_t_stat"]
            if not np.isnan(t_stat_raw):
                p_raw = 2 * (1 - t_dist.cdf(abs(t_stat_raw), df=n - 1))
            else:
                p_raw = float("nan")
            if not np.isnan(t_stat_hedged):
                p_hedged = 2 * (1 - t_dist.cdf(abs(t_stat_hedged), df=n - 1))
            else:
                p_hedged = float("nan")
            # Bonferroni-5 (within horizon)
            p_raw_bonf5 = min(p_raw * 5, 1.0)
            p_hedged_bonf5 = min(p_hedged * 5, 1.0)
            # Bonferroni-40 (5 industries × 4 horizons × 2 hedge variants)
            p_raw_bonf40 = min(p_raw * 40, 1.0)
            p_hedged_bonf40 = min(p_hedged * 40, 1.0)
            h_report["multiple_testing"][industry] = {
                "p_raw_uncorrected": float(p_raw),
                "p_hedged_uncorrected": float(p_hedged),
                "p_raw_bonf5_within_horizon": float(p_raw_bonf5),
                "p_hedged_bonf5_within_horizon": float(p_hedged_bonf5),
                "p_raw_bonf40_overall": float(p_raw_bonf40),
                "p_hedged_bonf40_overall": float(p_hedged_bonf40),
                "hedged_sig_after_bonf40": p_hedged_bonf40 < 0.05,
            }

        report["horizons"][h_col] = h_report

    # Summary across horizons
    logger.info("=" * 60)
    logger.info("HYPERSCALER hedged Sharpe across horizons (the key narrow strategy):")
    for h in HORIZONS_TRADING_DAYS:
        h_col = f"forward_ret_h{h}"
        d = report["horizons"][h_col]["per_industry"].get("hyperscaler", {})
        mt = report["horizons"][h_col]["multiple_testing"].get("hyperscaler", {})
        logger.info(f"  h{h}: hedged Sharpe={d.get('hedged_sharpe', 0):.3f} (CI {d.get('hedged_ci95_low', 0):.2f}, {d.get('hedged_ci95_high', 0):.2f}) "
                    f"p_raw={mt.get('p_hedged_uncorrected', 1):.4f} p_bonf40={mt.get('p_hedged_bonf40_overall', 1):.4f} "
                    f"sig_after_bonf40={mt.get('hedged_sig_after_bonf40', False)}")

    out = Path("data/cache/phase2_true_daily_horizon.json")
    out.write_text(json.dumps(report, indent=2, default=str))
    logger.info(f"results -> {out}")
    return report


if __name__ == "__main__":
    main()
