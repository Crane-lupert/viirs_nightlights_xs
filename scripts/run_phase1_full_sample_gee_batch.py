"""Phase 1 step 1.1: Full-sample VIIRS GEE batch extraction 2012-2025.

CLAUDE.md §4 Day 4 + LT-1 protected long task.
Window: 2012-01 to 2025-12 (~168 months).
Output: data/cache/firm_monthly_ntl_full_2012_2025.parquet (long format).
Also: data/cache/firm_month_lightz_panel_full.parquet (firm-level z-score rollup).
"""
from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd

from viirs_nightlights_xs.gee_viirs_loader import FacilityPoint, batch_monthly_extraction
from viirs_nightlights_xs.vnp46a2_corrections import (
    apply_quality_filter, firm_level_rollup, log_ntl_z_score,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger(__name__)

START = "2012-01-19"  # VNP46A2 first granule date
END = "2025-12-31"


def main() -> None:
    facility_db = pd.read_parquet("data/cache/facility_db_expanded.parquet")
    facilities = [
        FacilityPoint(
            firm=r["firm"],
            facility_id=f"{r['firm']}_{i}",
            lat=float(r["lat"]),
            lon=float(r["lon"]),
        )
        for i, r in facility_db.iterrows()
    ]
    logger.info("Phase 1 full-sample GEE batch: %d facilities × %s to %s",
                len(facilities), START, END)
    raw = batch_monthly_extraction(facilities, start=START, end=END)
    out_raw = Path("data/cache/firm_monthly_ntl_full_2012_2025.parquet")
    raw.to_parquet(out_raw, compression="snappy")
    logger.info("raw monthly NTL saved: %d rows -> %s", len(raw), out_raw)

    filtered = apply_quality_filter(raw, max_qf_mean=2.0)
    z = log_ntl_z_score(filtered, rolling_months=12)
    firm_panel = firm_level_rollup(z)
    out_panel = Path("data/cache/firm_month_lightz_panel_full.parquet")
    firm_panel.to_parquet(out_panel, compression="snappy")
    logger.info("firm-month light z panel (full sample): %d rows × %d firms -> %s",
                len(firm_panel), firm_panel["firm"].nunique(), out_panel)


if __name__ == "__main__":
    main()
