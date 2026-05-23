"""Phase 1.5 Gate K runner — B2 Lock 5 sub-period sign reversal + B2 Lock 6 inflation trap."""
from __future__ import annotations

import json
import logging
from pathlib import Path

import pandas as pd

from viirs_nightlights_xs.firm_universe import SECTOR_ETFS
from viirs_nightlights_xs.layer_a import per_cell_t_test
from viirs_nightlights_xs.per_industry_loo import build_forward_returns
from viirs_nightlights_xs.phase15_gate_k import aggregate_gate_k_judgment, sub_period_gate_k

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger(__name__)


def main() -> dict:
    # Reconstruct full-sample cells for sign reference
    decile_panel = pd.read_parquet("data/cache/decile_panel_full.parquet")
    if not isinstance(decile_panel["month"].iloc[0], pd.Period):
        decile_panel["month"] = pd.PeriodIndex(decile_panel["month"].astype(str), freq="M")
    light_panel = pd.read_parquet("data/cache/firm_month_lightz_panel_full.parquet")
    if not isinstance(light_panel["month"].iloc[0], pd.Period):
        light_panel["month"] = pd.PeriodIndex(light_panel["month"].astype(str), freq="M")
    monthly_ret = pd.read_parquet("data/cache/firm_equity_monthly_ret.parquet")
    forward = build_forward_returns(monthly_ret)
    if not isinstance(forward["month"].iloc[0], pd.Period):
        forward["month"] = pd.PeriodIndex(forward["month"].astype(str), freq="M")
    sector_etf_ret_panel = monthly_ret[[c for c in monthly_ret.columns if c in SECTOR_ETFS]]
    lock = json.loads(Path("data/lookahead_lock.json").read_text())
    sign_map = lock["light_z_sign_direction_by_industry"]

    # Full-sample cells across 2 representative horizons
    horizons = ("forward_ret_h5", "forward_ret_h20")
    full_sample_cells: dict[tuple[str, str], dict] = {}
    for h in horizons:
        cells = per_cell_t_test(decile_panel, forward, h, sign_map, sector_etf_ret_panel)
        for c in cells:
            full_sample_cells[(c.cell_id, h)] = {
                "mean": c.mean_ret, "t": c.t_stat, "pass_b50": c.pass_bonferroni_50,
            }

    # Run sub-period Gate K
    sub_results = sub_period_gate_k(light_panel, forward, full_sample_cells, sign_map,
                                     sector_etf_ret_panel, horizons=horizons)
    for spr in sub_results:
        logger.info("sub-period %s (%s to %s, n=%d):", spr.period_name, spr.start, spr.end, spr.n_obs)
        for h, hr in spr.horizon_results.items():
            logger.info("    %s: cells=%d pass_b50=%d pass_b25=%d industry_sign_reversals=%d",
                        h, hr["n_cells"], hr["n_pass_b50"], hr["n_pass_b25"],
                        hr.get("n_industry_sign_reversals", "?"))
            for industry, sig in hr["per_industry_ic_signs"].items():
                match_str = "?" if sig["match"] is None else ("✓" if sig["match"] else "✗")
                logger.info("        %s: IC=%.4f expected_sign=%+d match=%s",
                            industry, sig["ic"] if sig["ic"] == sig["ic"] else float("nan"),
                            sig["expected_sign"], match_str)
        logger.info("    B2 Lock 5 sign_stable=%s | B2 Lock 6 any_cells_pass=%s",
                    spr.pass_b2_lock_5_sign_stable, spr.pass_b2_lock_6_any_cells_pass)

    agg = aggregate_gate_k_judgment(sub_results)
    logger.info("=" * 60)
    logger.info("Phase 1.5 Gate K AGGREGATE: %s", agg)

    report = {
        "phase_1_5_gate_k": {
            "lookahead_lock_hash": lock["git_commit_hash_at_lock"],
            "sub_periods": [
                {
                    "period_name": s.period_name, "start": s.start, "end": s.end,
                    "n_obs": s.n_obs, "horizons": s.horizon_results,
                    "b2_lock_5_sign_stable": s.pass_b2_lock_5_sign_stable,
                    "b2_lock_6_any_cells_pass": s.pass_b2_lock_6_any_cells_pass,
                }
                for s in sub_results
            ],
            "aggregate": agg,
        },
    }
    Path("data/cache/phase1_5_gate_k_results.json").write_text(json.dumps(report, indent=2, default=str))
    return report


if __name__ == "__main__":
    main()
