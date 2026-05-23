"""Phase 1 Day 6-7: Bonferroni-50 cell t-test + F-test runner.

Loads:
  - data/cache/decile_panel_full.parquet (Day 5 output)
  - data/cache/firm_equity_monthly_ret.parquet
  - data/lookahead_lock.json (sign direction per industry)

Writes: data/cache/phase1_layer_a_results.json
"""
from __future__ import annotations

import json
import logging
from pathlib import Path

import pandas as pd

from viirs_nightlights_xs.firm_universe import SECTOR_ETFS
from viirs_nightlights_xs.layer_a import (
    aggregate_layer_a, f_test_industry_quintile_hedge, per_cell_t_test,
)
from viirs_nightlights_xs.per_industry_loo import build_forward_returns

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger(__name__)


def main() -> dict:
    decile_panel = pd.read_parquet("data/cache/decile_panel_full.parquet")
    if not isinstance(decile_panel["month"].iloc[0], pd.Period):
        decile_panel["month"] = pd.PeriodIndex(decile_panel["month"].astype(str), freq="M")

    monthly_ret = pd.read_parquet("data/cache/firm_equity_monthly_ret.parquet")
    forward = build_forward_returns(monthly_ret)
    if not isinstance(forward["month"].iloc[0], pd.Period):
        forward["month"] = pd.PeriodIndex(forward["month"].astype(str), freq="M")

    # Sector ETF monthly returns panel (for hedged cell variant)
    sector_etf_ret_panel = monthly_ret[[c for c in monthly_ret.columns if c in SECTOR_ETFS]]

    # Load lookahead lock for per-industry sign expectation
    lock = json.loads(Path("data/lookahead_lock.json").read_text())
    sign_map = lock["light_z_sign_direction_by_industry"]
    logger.info("loaded lookahead lock at git=%s, sign_map=%s", lock["git_commit_hash_at_lock"], sign_map)

    horizons = ("forward_ret_h5", "forward_ret_h10", "forward_ret_h20", "forward_ret_h30")
    full_report: dict = {"phase": 1, "day": "6-7", "horizons": {}, "lookahead_lock_hash": lock["git_commit_hash_at_lock"]}

    for h in horizons:
        cells = per_cell_t_test(decile_panel, forward, h, sign_map, sector_etf_ret_panel)
        agg = aggregate_layer_a(cells, h)
        logger.info("=" * 60)
        logger.info("horizon %s: %d cells tested; PASS Bonferroni-50=%d (need>=5); PASS Bonferroni-25=%d (need>=3)",
                    h, agg.n_cells_total, agg.n_cells_pass_bonferroni_50, agg.n_cells_pass_bonferroni_25)
        # show top 5 cells by |t|
        top = sorted(cells, key=lambda c: -abs(c.t_stat))[:5]
        for c in top:
            sign_str = "sign✓" if c.sign_matches_lock_expectation else "sign?"
            logger.info("  TOP: %s n=%d mean=%.4f t=%.2f p=%.4f %s%s",
                        c.cell_id, c.n_obs, c.mean_ret, c.t_stat, c.p_value_two_tailed,
                        " B50PASS" if c.pass_bonferroni_50 else "", " " + sign_str)
        f_result = f_test_industry_quintile_hedge(decile_panel, forward, h)
        logger.info("F-test: %s", json.dumps(f_result, default=str)[:300])
        full_report["horizons"][h] = {
            "n_cells_total": agg.n_cells_total,
            "n_cells_pass_bonferroni_50": agg.n_cells_pass_bonferroni_50,
            "n_cells_pass_bonferroni_25": agg.n_cells_pass_bonferroni_25,
            "pass_p1_k1_primary_5plus": agg.pass_p1_k1_primary,
            "pass_p1_k1_relax_3plus": agg.pass_p1_k1_relax,
            "f_test": f_result,
            "top_cells_by_abs_t": [
                {
                    "cell_id": c.cell_id, "n": c.n_obs, "mean": c.mean_ret,
                    "t": c.t_stat, "p": c.p_value_two_tailed,
                    "pass_b50": c.pass_bonferroni_50, "pass_b25": c.pass_bonferroni_25,
                    "sign_match": c.sign_matches_lock_expectation,
                }
                for c in top
            ],
        }

    # P1-K1 aggregate decision across horizons
    any_pass_50 = any(full_report["horizons"][h]["pass_p1_k1_primary_5plus"] for h in horizons)
    any_pass_25 = any(full_report["horizons"][h]["pass_p1_k1_relax_3plus"] for h in horizons)
    full_report["p1_k1_aggregate"] = {
        "any_horizon_pass_bonferroni_50_5plus": any_pass_50,
        "any_horizon_pass_bonferroni_25_3plus": any_pass_25,
        "p1_k1_pass": any_pass_50 or any_pass_25,
    }
    logger.info("=" * 60)
    logger.info("P1-K1 AGGREGATE: any_horizon Bonferroni-50 >=5 cells = %s; relax-25 >=3 = %s; overall PASS = %s",
                any_pass_50, any_pass_25, any_pass_50 or any_pass_25)

    out = Path("data/cache/phase1_layer_a_results.json")
    out.write_text(json.dumps(full_report, indent=2, default=str))
    logger.info("results -> %s", out)
    return full_report


if __name__ == "__main__":
    main()
