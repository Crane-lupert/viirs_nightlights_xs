"""Google Earth Engine VIIRS DNB (Black Marble VNP46A2) loader.

Uses GEE managed mirror NASA/VIIRS/002/VNP46A2 (250GB/month free tier).
Extracts per-facility monthly mean radiance from the BRDF-corrected nighttime
light band (Gap_Filled_DNB_BRDF_Corrected_NTL).
"""
from __future__ import annotations

import json
import logging
import os
from dataclasses import dataclass
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

logger = logging.getLogger(__name__)

VNP46A2_COLLECTION = "NASA/VIIRS/002/VNP46A2"
NTL_BAND = "Gap_Filled_DNB_BRDF_Corrected_NTL"
QF_BAND = "Mandatory_Quality_Flag"


def init_gee():
    """Initialize Earth Engine with service account from .env."""
    load_dotenv()
    sa_path = os.getenv("GEE_SERVICE_ACCOUNT_JSON")
    if not sa_path or not Path(sa_path).exists():
        raise RuntimeError(f"GEE_SERVICE_ACCOUNT_JSON not set or missing: {sa_path}")
    import ee
    from google.oauth2 import service_account
    sa = json.load(open(sa_path))
    creds = service_account.Credentials.from_service_account_file(
        sa_path, scopes=["https://www.googleapis.com/auth/earthengine"]
    )
    ee.Initialize(creds, project=sa["project_id"])
    return ee


@dataclass(frozen=True)
class FacilityPoint:
    firm: str
    facility_id: str
    lat: float
    lon: float


def extract_facility_monthly_means(
    facilities: list[FacilityPoint],
    start: str = "2012-04-01",
    end: str = "2025-12-31",
    buffer_m: int = 750,  # half of 1.5km buffer (CLAUDE.md §1.6 single-firm isolation)
) -> pd.DataFrame:
    """Extract per-facility per-month mean BRDF-corrected NTL radiance.

    Returns long DataFrame with columns: firm, facility_id, month (PeriodIndex M),
    ntl_mean, ntl_count (n valid pixels), quality_mean.
    """
    ee = init_gee()
    collection = ee.ImageCollection(VNP46A2_COLLECTION).filterDate(start, end)

    # build FeatureCollection of facility points with metadata
    features = [
        ee.Feature(
            ee.Geometry.Point([fp.lon, fp.lat]).buffer(buffer_m),
            {"firm": fp.firm, "facility_id": fp.facility_id},
        )
        for fp in facilities
    ]
    fc = ee.FeatureCollection(features)

    def _reduce_image(img: "ee.Image") -> "ee.FeatureCollection":  # type: ignore
        ntl = img.select(NTL_BAND)
        qf = img.select(QF_BAND)
        # Use mean over buffer
        out = ntl.addBands(qf).reduceRegions(
            collection=fc,
            reducer=ee.Reducer.mean().combine(ee.Reducer.count(), sharedInputs=False),
            scale=500,  # VIIRS DNB native pixel size
        )
        date_str = ee.Date(img.get("system:time_start")).format("YYYY-MM-dd")
        return out.map(lambda f: f.set("date", date_str))

    # Aggregate daily images to monthly composite first (mean) for efficiency
    months = pd.date_range(start, end, freq="MS")
    rows: list[dict] = []
    for month_start in months:
        m_end = (month_start + pd.offsets.MonthEnd(0)).strftime("%Y-%m-%d")
        m_start = month_start.strftime("%Y-%m-%d")
        monthly_collection = collection.filterDate(m_start, m_end)
        monthly_mean_img = monthly_collection.select([NTL_BAND, QF_BAND]).mean()
        reduced = monthly_mean_img.reduceRegions(
            collection=fc,
            reducer=ee.Reducer.mean(),
            scale=500,
        )
        # getInfo serializes to Python dict (eager — slow but reliable for small FC)
        try:
            info = reduced.getInfo()
        except Exception as e:
            logger.warning("month %s GEE reduceRegions failed: %s", m_start, str(e)[:100])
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
    return pd.DataFrame(rows)


def extract_small_pilot(facilities: list[FacilityPoint], n_months: int = 3) -> pd.DataFrame:
    """Pilot extraction for Phase 0 Day 1 verification (3 months only, fast)."""
    return extract_facility_monthly_means(
        facilities, start="2024-01-01", end=f"2024-{n_months:02d}-28"
    )
