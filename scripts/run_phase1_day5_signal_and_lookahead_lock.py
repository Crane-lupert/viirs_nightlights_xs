"""Phase 1 Day 5: signal construction + cell pair sufficiency + Day-5 lookahead lock commit.

CLAUDE.md §1.26 P1-K5 invariant: light-z-sign-direction + decile cutoff frozen at git hash.
post-hoc verifiable via `git log -p data/lookahead_lock.json`.
"""
from __future__ import annotations

import json
import logging
import subprocess
from pathlib import Path

import pandas as pd

from viirs_nightlights_xs.firm_universe import INDUSTRY_FIRMS
from viirs_nightlights_xs.pair_sufficiency import (
    enumerate_cells_bonferroni_25, enumerate_cells_bonferroni_50,
    overall_sufficiency_summary, pair_sufficiency_per_cell,
)
from viirs_nightlights_xs.per_industry_loo import build_forward_returns
from viirs_nightlights_xs.signal_construction import (
    DECILE_CUTOFF_PCT, PRIMARY_HORIZON_MONTHS,
    build_quintile_panel, commit_lookahead_lock,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger(__name__)


def get_current_git_hash() -> str:
    r = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True)
    return r.stdout.strip()


def main() -> dict:
    light_panel = pd.read_parquet("data/cache/firm_month_lightz_panel_full.parquet")
    if not isinstance(light_panel["month"].iloc[0], pd.Period):
        light_panel["month"] = pd.PeriodIndex(light_panel["month"].astype(str), freq="M")
    monthly_ret = pd.read_parquet("data/cache/firm_equity_monthly_ret.parquet")
    forward = build_forward_returns(monthly_ret)
    if not isinstance(forward["month"].iloc[0], pd.Period):
        forward["month"] = pd.PeriodIndex(forward["month"].astype(str), freq="M")
    logger.info("light panel: %d rows, forward returns: %d rows", len(light_panel), len(forward))

    # 1. Build quintile panel (pooled cross-section per month, CLAUDE.md §1.17)
    decile_panel = build_quintile_panel(light_panel, n_tiers=5)
    logger.info("quintile panel: %d rows; n_tiers=5", len(decile_panel))
    decile_panel.to_parquet("data/cache/decile_panel_full.parquet", compression="snappy")
    # report quintile-by-industry counts
    if not decile_panel.empty:
        crosstab = decile_panel.groupby(["industry", "light_z_tier"]).size().unstack(fill_value=0)
        logger.info("quintile × industry cell counts:\n%s", crosstab.to_string())

    # 2. Pair sufficiency check per cell (Bonferroni-50 primary; Bonferroni-25 relax)
    firm_month_panel = decile_panel[["firm", "month"]].copy()
    cells_50 = enumerate_cells_bonferroni_50()
    sufficiency_50 = pair_sufficiency_per_cell(firm_month_panel, cells_50, min_obs=20)
    summary_50 = overall_sufficiency_summary(sufficiency_50, bonferroni_k=50)
    logger.info("Bonferroni-50 sufficiency summary: %s", summary_50)

    cells_25 = enumerate_cells_bonferroni_25()
    sufficiency_25 = pair_sufficiency_per_cell(firm_month_panel, cells_25, min_obs=20)
    summary_25 = overall_sufficiency_summary(sufficiency_25, bonferroni_k=25)
    logger.info("Bonferroni-25 sufficiency summary: %s", summary_25)

    # 3. Day 5 lookahead lock — commit per-industry signal sign + decile cutoff
    git_hash = get_current_git_hash()
    spec = commit_lookahead_lock(light_panel, forward, git_hash=git_hash)
    logger.info("Day 5 lookahead lock committed: git_hash=%s", git_hash)
    logger.info("per-industry signal direction: %s", spec.light_z_sign_direction_by_industry)

    report = {
        "phase": 1, "day": 5,
        "decile_panel_rows": len(decile_panel),
        "n_tiers": 5,
        "bonferroni_50_summary": summary_50,
        "bonferroni_25_summary": summary_25,
        "lookahead_lock": {
            "git_hash_at_lock": git_hash,
            "light_z_sign_direction_by_industry": spec.light_z_sign_direction_by_industry,
            "decile_cutoff_pct": spec.decile_cutoff_pct,
            "horizon_months": spec.horizon_months,
        },
    }
    Path("data/cache/phase1_day5_signal_lookahead.json").write_text(json.dumps(report, indent=2, default=str))
    return report


if __name__ == "__main__":
    main()
