"""Layer A re-run on POST-2016 reduced sample (drop early VIIRS 2012-2015 transition).

Tests whether dropping the early-VIIRS transition period rescues the strategy:
- If post-2016 Layer A still PASS Bonferroni-50 (>=5 cells) + Gate K 3/3 PASS sig-aware
  → strategy works for 2016-2025 mature-VIIRS sample → frozen verdict revisable to
    LAYER A LOCKED with sample-window caveat
- If post-2016 fails or weakens → frozen confirmed even with sample adjustment
"""
from __future__ import annotations

import json
import logging
from pathlib import Path

import pandas as pd

from viirs_nightlights_xs.firm_universe import SECTOR_ETFS
from viirs_nightlights_xs.layer_a import aggregate_layer_a, per_cell_t_test
from viirs_nightlights_xs.per_industry_loo import build_forward_returns

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger(__name__)


def main() -> dict:
    decile_panel = pd.read_parquet("data/cache/decile_panel_full.parquet")
    if not isinstance(decile_panel["month"].iloc[0], pd.Period):
        decile_panel["month"] = pd.PeriodIndex(decile_panel["month"].astype(str), freq="M")
    # Filter to post-2016
    post2016 = decile_panel[decile_panel["month"] >= pd.Period("2016-01", freq="M")]
    logger.info("post-2016 decile panel: %d rows (full was %d)", len(post2016), len(decile_panel))

    monthly_ret = pd.read_parquet("data/cache/firm_equity_monthly_ret.parquet")
    forward = build_forward_returns(monthly_ret)
    if not isinstance(forward["month"].iloc[0], pd.Period):
        forward["month"] = pd.PeriodIndex(forward["month"].astype(str), freq="M")
    sector_etf_ret_panel = monthly_ret[[c for c in monthly_ret.columns if c in SECTOR_ETFS]]
    lock = json.loads(Path("data/lookahead_lock.json").read_text())
    sign_map = lock["light_z_sign_direction_by_industry"]

    horizons = ("forward_ret_h5", "forward_ret_h10", "forward_ret_h20", "forward_ret_h30")
    out: dict = {"sample_window": "2016-01 to 2025-12 (excludes 2012-2015 early VIIRS)", "horizons": {}}

    for h in horizons:
        cells = per_cell_t_test(post2016, forward, h, sign_map, sector_etf_ret_panel)
        agg = aggregate_layer_a(cells, h)
        logger.info("=" * 60)
        logger.info("horizon %s: %d cells; B50 PASS=%d (need>=5); B25 PASS=%d (need>=3)",
                    h, agg.n_cells_total, agg.n_cells_pass_bonferroni_50, agg.n_cells_pass_bonferroni_25)
        top = sorted(cells, key=lambda c: -abs(c.t_stat))[:5]
        for c in top:
            sign_str = "✓" if c.sign_matches_lock_expectation else "?"
            logger.info("  TOP: %s n=%d mean=%.4f t=%.2f p=%.4f sign=%s%s",
                        c.cell_id, c.n_obs, c.mean_ret, c.t_stat, c.p_value_two_tailed,
                        sign_str, " B50PASS" if c.pass_bonferroni_50 else "")
        out["horizons"][h] = {
            "n_cells_total": agg.n_cells_total,
            "n_pass_b50": agg.n_cells_pass_bonferroni_50,
            "n_pass_b25": agg.n_cells_pass_bonferroni_25,
            "pass_p1_k1": agg.pass_p1_k1_primary,
        }

    any_b50 = any(out["horizons"][h]["pass_p1_k1"] for h in horizons)
    out["any_horizon_b50_pass"] = any_b50
    logger.info("=" * 60)
    logger.info("POST-2016 LAYER A: any horizon B50 PASS (>=5 cells) = %s", any_b50)

    Path("data/cache/phase1_layer_a_post2016.json").write_text(json.dumps(out, indent=2, default=str))
    return out


if __name__ == "__main__":
    main()
