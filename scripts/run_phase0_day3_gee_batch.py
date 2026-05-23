"""Day 3 sub-step: GEE batch monthly VIIRS extraction for all 174 facilities.

Window: 2018-01 to 2025-12 (96 months) — sufficient for Granger lags 1-15 with margin.
Output: data/cache/firm_monthly_ntl_2018_2025.parquet (long format).
Also: data/cache/firm_month_lightz_panel.parquet (firm-level z-score rollup).
"""
from __future__ import annotations

import logging
import time
from pathlib import Path

import pandas as pd

from viirs_nightlights_xs.gee_viirs_loader import FacilityPoint, init_gee
from viirs_nightlights_xs.vnp46a2_corrections import (
    apply_quality_filter, firm_level_rollup, log_ntl_z_score,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger(__name__)

START = "2018-01-01"
END = "2025-12-31"


def batch_monthly_extraction(
    facilities: list[FacilityPoint],
    start: str = START,
    end: str = END,
    buffer_m: int = 750,
) -> pd.DataFrame:
    """GEE monthly mean composite extraction with bulk reduce per month."""
    ee = init_gee()
    months = pd.date_range(start, end, freq="MS")
    logger.info("GEE batch: %d facilities × %d months", len(facilities), len(months))

    # Build FeatureCollection once
    features = [
        ee.Feature(
            ee.Geometry.Point([fp.lon, fp.lat]).buffer(buffer_m),
            {"firm": fp.firm, "facility_id": fp.facility_id},
        )
        for fp in facilities
    ]
    fc = ee.FeatureCollection(features)

    NTL_BAND = "Gap_Filled_DNB_BRDF_Corrected_NTL"
    QF_BAND = "Mandatory_Quality_Flag"
    rows: list[dict] = []
    t0 = time.time()
    for i, m0 in enumerate(months):
        m_start = m0.strftime("%Y-%m-%d")
        m_end = (m0 + pd.offsets.MonthEnd(0)).strftime("%Y-%m-%d")
        monthly_img = (
            ee.ImageCollection("NASA/VIIRS/002/VNP46A2")
            .filterDate(m_start, m_end)
            .select([NTL_BAND, QF_BAND])
            .mean()
        )
        reduced = monthly_img.reduceRegions(
            collection=fc, reducer=ee.Reducer.mean(), scale=500,
        )
        try:
            info = reduced.getInfo()
        except Exception as e:
            logger.warning("month %s failed: %s", m_start, str(e)[:100])
            continue
        for feat in info.get("features", []):
            props = feat.get("properties", {})
            rows.append({
                "firm": props.get("firm"),
                "facility_id": props.get("facility_id"),
                "month": pd.Period(m_start[:7], freq="M"),
                "ntl_mean": props.get(NTL_BAND),
                "quality_mean": props.get(QF_BAND),
            })
        if (i + 1) % 12 == 0:
            elapsed = time.time() - t0
            eta = elapsed * (len(months) - i - 1) / (i + 1)
            logger.info("month %d/%d (%s) — elapsed %.1fs ETA %.1fs",
                        i + 1, len(months), m_start, elapsed, eta)
    logger.info("GEE batch done in %.1fs, rows=%d", time.time() - t0, len(rows))
    return pd.DataFrame(rows)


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
    raw = batch_monthly_extraction(facilities)
    out_raw = Path("data/cache/firm_monthly_ntl_2018_2025.parquet")
    out_raw.parent.mkdir(parents=True, exist_ok=True)
    raw.to_parquet(out_raw, compression="snappy")
    logger.info("raw monthly NTL saved: %d rows -> %s", len(raw), out_raw)

    # Quality filter + z-score + firm rollup
    filtered = apply_quality_filter(raw, max_qf_mean=2.0)  # VIIRS QF mean over month, looser threshold
    z = log_ntl_z_score(filtered, rolling_months=12)
    firm_panel = firm_level_rollup(z)
    out_panel = Path("data/cache/firm_month_lightz_panel.parquet")
    firm_panel.to_parquet(out_panel, compression="snappy")
    logger.info("firm-month light z panel saved: %d rows × %d firms -> %s",
                len(firm_panel), firm_panel["firm"].nunique(), out_panel)


if __name__ == "__main__":
    main()
