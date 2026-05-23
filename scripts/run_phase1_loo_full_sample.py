"""Phase 1.5 Gate K binding: per-industry LOO on FULL sample 2012-2025.

Settles the Day 4 96-month pilot question of single-industry-dominance (steel).
"""
from __future__ import annotations

import json
import logging
from pathlib import Path

import pandas as pd

from viirs_nightlights_xs.per_industry_loo import build_forward_returns, per_industry_loo

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger(__name__)


def main() -> dict:
    light_panel = pd.read_parquet("data/cache/firm_month_lightz_panel_full.parquet")
    if not isinstance(light_panel["month"].iloc[0], pd.Period):
        light_panel["month"] = pd.PeriodIndex(light_panel["month"].astype(str), freq="M")
    logger.info("FULL-SAMPLE light panel: %d rows × %d firms (months %s to %s)",
                len(light_panel), light_panel["firm"].nunique(),
                light_panel["month"].min(), light_panel["month"].max())

    monthly_ret = pd.read_parquet("data/cache/firm_equity_monthly_ret.parquet")
    forward = build_forward_returns(monthly_ret)
    if not isinstance(forward["month"].iloc[0], pd.Period):
        forward["month"] = pd.PeriodIndex(forward["month"].astype(str), freq="M")

    out = {}
    for horizon in ("forward_ret_h5", "forward_ret_h10", "forward_ret_h20"):
        loo = per_industry_loo(light_panel, forward, horizon_col=horizon)
        logger.info("=" * 60)
        logger.info("horizon %s: full IC=%.4f (n=%d)", horizon, loo.full_ic, loo.full_n_obs)
        for ind in sorted(loo.per_industry_residual_ic):
            logger.info("  drop %s: residual IC=%.4f ratio=%.3f n=%d",
                        ind, loo.per_industry_residual_ic[ind],
                        loo.per_industry_ratio[ind], loo.per_industry_n_obs[ind])
        logger.info("  fail_industries (ratio<0.5): %s", loo.fail_industries or "none")
        logger.info("  abandon_industries (|ratio|<0.30): %s", loo.abandon_industries or "none")
        logger.info("  pass_gate: %s", loo.pass_gate)
        out[horizon] = {
            "full_ic": loo.full_ic, "full_n_obs": loo.full_n_obs,
            "per_industry_residual_ic": loo.per_industry_residual_ic,
            "per_industry_ratio": loo.per_industry_ratio,
            "fail_industries": loo.fail_industries,
            "abandon_industries": loo.abandon_industries,
            "pass_gate": loo.pass_gate,
        }
    Path("data/cache/phase1_loo_full_sample.json").write_text(json.dumps(out, indent=2, default=str))
    return out


if __name__ == "__main__":
    main()
