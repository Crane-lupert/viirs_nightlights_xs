"""Day 3 P0-K5 CRITICAL gate runner: bidirectional Granger orthogonality pre-flight.

Inputs:
  - data/cache/firm_month_lightz_panel.parquet (from run_phase0_day3_gee_batch.py)
  - data/cache/firm_fundamentals_proxy.parquet (from Day 2 granger_prep)

Output:
  - data/cache/phase0_day3_granger.json
"""
from __future__ import annotations

import json
import logging
from pathlib import Path

import pandas as pd

from viirs_nightlights_xs.granger_orthogonality_pre_flight import run_universe_granger

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger(__name__)


def main() -> dict:
    light_panel = pd.read_parquet("data/cache/firm_month_lightz_panel.parquet")
    ibes = pd.read_parquet("data/cache/firm_fundamentals_proxy.parquet")
    # ensure month is Period
    if not isinstance(light_panel["month"].iloc[0], pd.Period):
        light_panel["month"] = pd.PeriodIndex(light_panel["month"].astype(str), freq="M")
    if not isinstance(ibes["month"].iloc[0], pd.Period):
        ibes["month"] = pd.PeriodIndex(ibes["month"].astype(str), freq="M")

    logger.info("light panel: %d rows × %d firms", len(light_panel), light_panel["firm"].nunique())
    logger.info("IBES proxy panel: %d rows × %d firms", len(ibes), ibes["firm"].nunique())

    results, agg = run_universe_granger(light_panel, ibes, max_lag=15)
    logger.info("=" * 60)
    logger.info("AGGREGATE Granger orthogonality judgment: %s", agg.status)
    logger.info("  n_firms_tested=%d / n_firms_error=%d", agg.n_firms_tested, agg.n_firms_error)
    logger.info("  forward_dominant_majority=%d firms (>=4/6 lags forward F > reverse F)", agg.forward_dominant_majority)
    logger.info("  reverse_significant_at_5pct=%d firms (%.1f%%)",
                agg.reverse_significant_firms, agg.reverse_significant_pct)
    logger.info("  forward_one_lag_p<0.10 in %.1f%% firms", agg.forward_one_lag_p_lt_010_pct)
    if not agg.pass_gate:
        logger.info("  fail_reason: %s", agg.fail_reason)

    report = {
        "p0_k5_granger_orthogonality": {
            "status": "PASS" if agg.pass_gate else "FAIL",
            "fail_reason": agg.fail_reason,
            "n_firms_tested": agg.n_firms_tested,
            "n_firms_error": agg.n_firms_error,
            "forward_dominant_majority": agg.forward_dominant_majority,
            "reverse_significant_firms": agg.reverse_significant_firms,
            "reverse_significant_pct": agg.reverse_significant_pct,
            "forward_one_lag_p_lt_010_pct": agg.forward_one_lag_p_lt_010_pct,
        },
        "per_firm": [
            {
                "firm": r.firm, "n_obs": r.n_obs,
                "forward_dominant_lag_count": r.forward_dominant_lag_count() if not r.error else None,
                "reverse_sig_at_5pct": r.reverse_significant_at_5pct() if not r.error else None,
                "forward_p_per_lag": r.forward_p_per_lag,
                "reverse_p_per_lag": r.reverse_p_per_lag,
                "error": r.error,
            }
            for r in results
        ],
    }
    out = Path("data/cache/phase0_day3_granger.json")
    out.write_text(json.dumps(report, indent=2, default=str))
    logger.info("report -> %s", out)
    return report


if __name__ == "__main__":
    main()
