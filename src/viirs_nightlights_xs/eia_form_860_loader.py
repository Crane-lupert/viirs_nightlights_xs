"""EIA Form 860 power plant geolocation loader.

ZERO-LLM. Bulk CSV download from https://www.eia.gov/electricity/data/eia860/.
The 'Plant' sheet has plant_code, plant_name, state, county, latitude, longitude, utility,
NAICS, primary fuel. Useful for power-intensive industrial firms (steel plants generally
self-consume; some have on-site captive power).

Coverage primary: power generation. Y16 universe overlap = limited (steel firms NUE/STLD
have captive cogen; retail/REIT/hyperscaler/logistics mostly off-grid lease).
Used as supplementary geolocation source for steel + as utility-grid context.
"""
from __future__ import annotations

import io
import logging
import zipfile
from pathlib import Path

import httpx
import pandas as pd
from tenacity import retry, stop_after_attempt, wait_exponential

logger = logging.getLogger(__name__)

USER_AGENT = "viirs_nightlights_xs/0.1 (fawkes4700@gmail.com)"
EIA_860_BULK_URL = "https://www.eia.gov/electricity/data/eia860/archive/xls/eia8602023.zip"
# 2023 is latest finalized (released Sept 2024); 2024 preliminary available in 2025-Q3


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=2, min=2, max=30))
def _download_zip(url: str) -> bytes:
    r = httpx.get(url, headers={"User-Agent": USER_AGENT}, timeout=120, follow_redirects=True)
    r.raise_for_status()
    return r.content


def load_eia_860_plants(cache_dir: Path = Path("data/cache")) -> pd.DataFrame:
    """Load Form 860 Plant sheet. Cached to data/cache/eia860_plants.parquet."""
    cache = cache_dir / "eia860_plants.parquet"
    if cache.exists():
        return pd.read_parquet(cache)

    zip_bytes = _download_zip(EIA_860_BULK_URL)
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as z:
        # Plant sheet file is named like '2___Plant_Y2023.xlsx' (varies by year)
        plant_files = [n for n in z.namelist() if "Plant" in n and n.endswith(".xlsx")]
        if not plant_files:
            raise RuntimeError(f"no Plant xlsx in EIA 860 zip; namelist={z.namelist()[:5]}")
        with z.open(plant_files[0]) as f:
            # skip 1 header row (EIA 860 standard format)
            df = pd.read_excel(f, sheet_name=0, header=1, engine="openpyxl")

    df.columns = [c.strip() for c in df.columns]
    # canonical column names (EIA 860 has slight year-to-year drift)
    rename_map = {
        "Plant Code": "plant_code", "Plant Name": "plant_name",
        "Utility ID": "utility_id", "Utility Name": "utility_name",
        "State": "state", "County": "county", "Zip": "zip",
        "Latitude": "lat", "Longitude": "lon", "NERC Region": "nerc_region",
        "Sector Name": "sector_name", "Primary Purpose (NAICS Code)": "naics",
    }
    df = df.rename(columns={k: v for k, v in rename_map.items() if k in df.columns})
    keep = [c for c in ["plant_code", "plant_name", "utility_id", "utility_name",
                         "state", "county", "lat", "lon", "naics", "sector_name"]
            if c in df.columns]
    df = df[keep].copy()
    df["state"] = df["state"].astype(str).str.strip().str.upper()
    if "lat" in df.columns:
        df["lat"] = pd.to_numeric(df["lat"], errors="coerce")
        df["lon"] = pd.to_numeric(df["lon"], errors="coerce")
    if "plant_code" in df.columns:
        df["plant_code"] = pd.to_numeric(df["plant_code"], errors="coerce").astype("Int64")
    if "utility_id" in df.columns:
        df["utility_id"] = pd.to_numeric(df["utility_id"], errors="coerce").astype("Int64")
    cache.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(cache, compression="snappy")
    logger.info("EIA 860 plants cached rows=%d -> %s", len(df), cache)
    return df


def filter_steel_captive_cogen(df: pd.DataFrame) -> pd.DataFrame:
    """Filter to industrial cogen / NAICS 33 manufacturing-adjacent plants.

    Approximation: NAICS Primary Purpose containing 33 (manufacturing) or sector_name
    containing 'Industrial'.
    """
    naics_str = df["naics"].astype(str)
    mask_naics = naics_str.str.startswith("33", na=False) | naics_str.str.startswith("31", na=False)
    mask_sector = df["sector_name"].astype(str).str.contains("Industrial", case=False, na=False)
    return df[mask_naics | mask_sector].copy()
