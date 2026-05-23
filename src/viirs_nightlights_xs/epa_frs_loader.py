"""EPA Facility Registry Service (FRS) industrial facility geolocation loader.

ZERO-LLM. National FRS bulk download from https://www.epa.gov/frs/epa-state-combined-csv-download.
NAICS-filtered to manufacturing (31-33) + warehousing (493) + data centers (518).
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
# EPA FRS national CSV (large; ~400 MB unzipped). For Phase 0 Day 1 probe we use
# state-by-state subset endpoints instead of national bulk to keep cache size manageable.
FRS_STATE_BASE = "https://ofmpub.epa.gov/frs_public2/downloads/state_files/national_combined.zip"
# Smaller alternative: NAICS-filtered national CSV
FRS_NAICS_FILTERED_URL = "https://echo.epa.gov/files/echodownloads/FRS_NAICS_CSV.zip"


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=2, min=2, max=30))
def _download(url: str) -> bytes:
    r = httpx.get(url, headers={"User-Agent": USER_AGENT}, timeout=180, follow_redirects=True)
    r.raise_for_status()
    return r.content


def load_epa_frs_facilities_subset(
    naics_prefixes: tuple[str, ...] = ("31", "32", "33", "493", "518"),
    cache_dir: Path = Path("data/cache"),
) -> pd.DataFrame:
    """Load EPA FRS facility subset filtered by NAICS prefix.

    Cached to data/cache/epa_frs_filtered.parquet.

    NAICS 31-33 = manufacturing (steel etc), 493 = warehousing/storage (logistics),
    518 = data processing / data center colocation.
    """
    cache = cache_dir / "epa_frs_filtered.parquet"
    if cache.exists():
        return pd.read_parquet(cache)

    raw = _download(FRS_NAICS_FILTERED_URL)
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        csv_files = [n for n in z.namelist() if n.endswith(".csv")]
        if not csv_files:
            raise RuntimeError(f"no CSV in FRS NAICS zip; namelist={z.namelist()[:5]}")
        with z.open(csv_files[0]) as f:
            df = pd.read_csv(f, low_memory=False, dtype=str, encoding="latin-1")

    df.columns = [c.strip().lower() for c in df.columns]
    # Common FRS columns: registry_id, primary_name, location_address, city_name,
    # state_code, postal_code, latitude83, longitude83, naics_code
    rename_map = {
        "registry_id": "frs_id", "primary_name": "facility_name",
        "city_name": "city", "state_code": "state",
        "postal_code": "zip", "latitude83": "lat", "longitude83": "lon",
        "naics_code": "naics",
    }
    df = df.rename(columns={k: v for k, v in rename_map.items() if k in df.columns})
    if "naics" in df.columns:
        df = df[df["naics"].astype(str).str.startswith(naics_prefixes, na=False)].copy()
    keep = [c for c in ["frs_id", "facility_name", "city", "state", "zip", "lat", "lon", "naics"]
            if c in df.columns]
    df = df[keep].copy()
    if "lat" in df.columns:
        df["lat"] = pd.to_numeric(df["lat"], errors="coerce")
        df["lon"] = pd.to_numeric(df["lon"], errors="coerce")
        df = df.dropna(subset=["lat", "lon"])
    if "state" in df.columns:
        df["state"] = df["state"].astype(str).str.strip().str.upper()
    cache.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(cache, compression="snappy")
    logger.info("EPA FRS filtered rows=%d -> %s", len(df), cache)
    return df
