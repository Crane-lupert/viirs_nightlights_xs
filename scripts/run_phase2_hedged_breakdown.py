"""Tradability gap-fill: explicit hedged vs raw L/S Sharpe breakdown.

Layer D regression absorbs sector ETF as a factor, but the explicit
"1×β sector-ETF-hedged L/S portfolio" Sharpe vs raw L/S Sharpe should
be reported as a separate tradability signal (cleaner economic interpretation).

Per CLAUDE.md §1.16: 1×β systemic hedge per industry-firm
(steel→XLB, retail→XLY, REIT→XLK, hyperscaler→XLK, logistics→XLI).
"""
from __future__ import annotations

import json
import logging
from pathlib import Path

import numpy as np
import pandas as pd

from viirs_nightlights_xs.firm_universe import SECTOR_ETF_HEDGE, SECTOR_ETFS, ticker_to_industry
from viirs_nightlights_xs.gate_l_latency import sharpe
from viirs_nightlights_xs.layer_d import ANNUAL_COST_BP, build_long_short_portfolio
from viirs_nightlights_xs.per_industry_loo import build_forward_returns

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger(__name__)

SAMPLE_START = pd.Period("2016-01", freq="M")


def hedge_per_industry_ls(
    per_industry_ls: pd.DataFrame, sector_etf_panel: pd.DataFrame
) -> pd.DataFrame:
    """For each industry's L/S series, subtract 1×β sector-ETF return for that industry."""
    hedged = {}
    for industry, ls_series in per_industry_ls.items():
        etf_ticker = SECTOR_ETF_HEDGE[industry]
        if etf_ticker not in sector_etf_panel.columns:
            continue
        etf_ret = sector_etf_panel[etf_ticker]
        aligned = pd.concat([ls_series, etf_ret], axis=1, join="inner").dropna()
        aligned.columns = ["ls", "etf"]
        hedged[industry] = aligned["ls"] - aligned["etf"]
    return pd.DataFrame(hedged)


def main() -> dict:
    decile_panel = pd.read_parquet("data/cache/decile_panel_full.parquet")
    if not isinstance(decile_panel["month"].iloc[0], pd.Period):
        decile_panel["month"] = pd.PeriodIndex(decile_panel["month"].astype(str), freq="M")
    decile_post = decile_panel[decile_panel["month"] >= SAMPLE_START]
    monthly_ret = pd.read_parquet("data/cache/firm_equity_monthly_ret.parquet")
    forward = build_forward_returns(monthly_ret)
    if not isinstance(forward["month"].iloc[0], pd.Period):
        forward["month"] = pd.PeriodIndex(forward["month"].astype(str), freq="M")
    forward_post = forward[forward["month"] >= SAMPLE_START]
    sector_etf_panel = monthly_ret[[c for c in monthly_ret.columns if c in SECTOR_ETFS]]
    lock = json.loads(Path("data/lookahead_lock_v2_path2.json").read_text())
    sign_map = lock["light_z_sign_direction_by_industry"]

    horizons = ("forward_ret_h5", "forward_ret_h10", "forward_ret_h20", "forward_ret_h30")
    report: dict = {"sample_window": "2016-01 to 2025-12", "horizons": {}}

    for h in horizons:
        logger.info("=" * 60)
        logger.info("horizon %s — raw vs sector-ETF-hedged L/S Sharpe breakdown", h)
        ls = build_long_short_portfolio(decile_post, forward_post, sign_map, horizon_col=h)
        raw_sharpe = sharpe(ls.ls_monthly)
        per_industry_raw_sharpes = {ind: sharpe(s) for ind, s in ls.per_industry_ls.items()}
        hedged_panel = hedge_per_industry_ls(ls.per_industry_ls, sector_etf_panel)
        per_industry_hedged_sharpes = {ind: sharpe(s) for ind, s in hedged_panel.items()}
        hedged_agg = hedged_panel.mean(axis=1).dropna()
        hedged_agg_sharpe = sharpe(hedged_agg)

        # Net Sharpe (after cost)
        annual_cost_monthly = ANNUAL_COST_BP / 10000.0 / 12
        net_raw = (ls.ls_monthly - annual_cost_monthly).dropna()
        net_hedged = (hedged_agg - annual_cost_monthly).dropna()
        net_raw_sharpe = sharpe(net_raw)
        net_hedged_sharpe = sharpe(net_hedged)

        logger.info("  RAW aggregate: gross Sharpe=%.3f, net Sharpe=%.3f", raw_sharpe, net_raw_sharpe)
        logger.info("  HEDGED aggregate: gross Sharpe=%.3f, net Sharpe=%.3f", hedged_agg_sharpe, net_hedged_sharpe)
        logger.info("  per-industry raw: %s", {k: f"{v:.3f}" if not np.isnan(v) else "NaN" for k, v in per_industry_raw_sharpes.items()})
        logger.info("  per-industry hedged: %s", {k: f"{v:.3f}" if not np.isnan(v) else "NaN" for k, v in per_industry_hedged_sharpes.items()})

        report["horizons"][h] = {
            "raw_aggregate_gross_sharpe": raw_sharpe,
            "raw_aggregate_net_sharpe": net_raw_sharpe,
            "hedged_aggregate_gross_sharpe": hedged_agg_sharpe,
            "hedged_aggregate_net_sharpe": net_hedged_sharpe,
            "per_industry_raw_sharpes": per_industry_raw_sharpes,
            "per_industry_hedged_sharpes": per_industry_hedged_sharpes,
        }

    out = Path("data/cache/phase2_hedged_breakdown.json")
    out.write_text(json.dumps(report, indent=2, default=str))
    logger.info("results -> %s", out)

    # Summary across horizons
    logger.info("=" * 60)
    logger.info("TRADABILITY VERDICT (hedged vs raw):")
    for h in horizons:
        d = report["horizons"][h]
        winner = "RAW" if abs(d["raw_aggregate_net_sharpe"]) > abs(d["hedged_aggregate_net_sharpe"]) else "HEDGED"
        logger.info("  %s: raw net Sharpe=%.3f vs hedged net Sharpe=%.3f -> WINNER %s",
                    h, d["raw_aggregate_net_sharpe"], d["hedged_aggregate_net_sharpe"], winner)
    return report


if __name__ == "__main__":
    main()
