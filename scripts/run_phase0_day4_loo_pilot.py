"""Phase 0 Day 4 / Phase 1.5 pilot: per-industry LOO + forward returns build.

Uses 96-month Day 3 panel as pilot; full sample LOO at Phase 1.5 Gate K binding.
"""
from __future__ import annotations

import json
import logging
from pathlib import Path

import pandas as pd

from viirs_nightlights_xs.per_industry_loo import per_industry_loo

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger(__name__)


def build_forward_returns(monthly_ret: pd.DataFrame, horizons_days: tuple[int, ...] = (5, 10, 20, 30)) -> pd.DataFrame:
    """Convert monthly returns to forward-horizon returns (in months)."""
    # monthly_ret index = PeriodIndex(M), columns = firms
    # for a 5-trading-day horizon we treat as ~0.25 month, but here our base is monthly
    # so forward_ret_h5 = next month return (the closest monthly proxy)
    long = monthly_ret.stack().reset_index()
    long.columns = ["month", "firm", "ret"]
    out = long.copy()
    out["forward_ret_h5"] = long.groupby("firm")["ret"].shift(-1)  # 1-month-ahead = T+5 proxy
    out["forward_ret_h10"] = long.groupby("firm")["ret"].shift(-1)  # 1-month proxy
    # for h20/h30 use 1-month forward summed across 2 months
    out["forward_ret_h20"] = (
        long.groupby("firm")["ret"].shift(-1).fillna(0) +
        long.groupby("firm")["ret"].shift(-2).fillna(0)
    )
    out["forward_ret_h30"] = out["forward_ret_h20"]
    return out


def main() -> dict:
    light_panel = pd.read_parquet("data/cache/firm_month_lightz_panel.parquet")
    if not isinstance(light_panel["month"].iloc[0], pd.Period):
        light_panel["month"] = pd.PeriodIndex(light_panel["month"].astype(str), freq="M")
    logger.info("light panel: %d rows × %d firms", len(light_panel), light_panel["firm"].nunique())

    monthly_ret = pd.read_parquet("data/cache/firm_equity_monthly_ret.parquet")
    forward = build_forward_returns(monthly_ret)
    if not isinstance(forward["month"].iloc[0], pd.Period):
        forward["month"] = pd.PeriodIndex(forward["month"].astype(str), freq="M")
    logger.info("forward returns: %d rows", len(forward))

    out = {}
    for horizon in ("forward_ret_h5", "forward_ret_h10", "forward_ret_h20"):
        loo = per_industry_loo(light_panel, forward, horizon_col=horizon)
        logger.info("=" * 60)
        logger.info("horizon %s: full IC=%.4f (n=%d)", horizon, loo.full_ic, loo.full_n_obs)
        for ind in sorted(loo.per_industry_residual_ic):
            logger.info("  drop %s: residual IC=%.4f ratio=%.3f n=%d",
                        ind, loo.per_industry_residual_ic[ind],
                        loo.per_industry_ratio[ind], loo.per_industry_n_obs[ind])
        logger.info("  fail_industries (ratio<0.5 or abs<0.30): %s", loo.fail_industries or "none")
        logger.info("  abandon_industries (abs<0.30): %s", loo.abandon_industries or "none")
        logger.info("  pass_gate: %s", loo.pass_gate)
        out[horizon] = {
            "full_ic": loo.full_ic, "full_n_obs": loo.full_n_obs,
            "per_industry_residual_ic": loo.per_industry_residual_ic,
            "per_industry_ratio": loo.per_industry_ratio,
            "fail_industries": loo.fail_industries,
            "abandon_industries": loo.abandon_industries,
            "pass_gate": loo.pass_gate,
        }
    Path("data/cache/phase0_day4_loo_pilot.json").write_text(json.dumps(out, indent=2, default=str))
    return out


if __name__ == "__main__":
    main()
