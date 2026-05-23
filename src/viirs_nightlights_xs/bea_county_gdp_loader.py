"""BEA county-level regional GDP loader (bulk CSV fallback, BEA API discontinued 2026-05-24).

CLAUDE.md §1.8 P0-K3 CRITICAL: BEA county-level GDP control variable partial-out
(lights ← regional GDP → firm sales chain — Meng 2024 collider bias mitigation).

Public bulk CSV from https://www.bea.gov/data/gdp/gdp-county-and-metropolitan-area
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
# BEA county GDP bulk download (CAGDP1 = all industry total)
BEA_COUNTY_GDP_URL = "https://apps.bea.gov/regional/zip/CAGDP1.zip"


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=2, min=2, max=30))
def _download(url: str) -> bytes:
    r = httpx.get(url, headers={"User-Agent": USER_AGENT}, timeout=120, follow_redirects=True)
    r.raise_for_status()
    return r.content


def load_county_gdp(cache_dir: Path = Path("data/bea_county_gdp")) -> pd.DataFrame:
    """Load BEA CAGDP1 (county-level all-industry GDP, annual, 2001-latest).

    Cached parquet. Schema:
        geo_fips (5-digit), geo_name, time_period (year), gdp_thousand_dollars,
        state_fips, county_fips
    """
    cache = cache_dir / "bea_cagdp1_county.parquet"
    if cache.exists():
        return pd.read_parquet(cache)

    raw = _download(BEA_COUNTY_GDP_URL)
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        csv_files = [n for n in z.namelist() if "CAGDP1" in n and n.endswith(".csv") and "ALL_AREAS" in n.upper()]
        if not csv_files:
            csv_files = [n for n in z.namelist() if n.endswith(".csv")]
        if not csv_files:
            raise RuntimeError(f"no CSV in BEA CAGDP1 zip; namelist={z.namelist()[:5]}")
        with z.open(csv_files[0]) as f:
            df = pd.read_csv(f, low_memory=False, dtype=str, encoding="latin-1")

    df.columns = [c.strip() for c in df.columns]
    # CAGDP1 has multi-year wide format: columns include 2001, 2002, ..., 2023 or similar
    # We melt into long format
    id_cols = [c for c in df.columns if not c.isdigit() and len(c) != 4]
    year_cols = [c for c in df.columns if c.isdigit() and len(c) == 4]
    if not year_cols:
        # try int conversion check
        year_cols = [c for c in df.columns if c.strip().isdigit() and len(c.strip()) == 4]
    melted = df.melt(id_vars=id_cols, value_vars=year_cols, var_name="year", value_name="value")
    melted["year"] = melted["year"].astype(int)
    melted["value"] = pd.to_numeric(melted["value"], errors="coerce")

    # Filter to "All industry total" line code if LineCode column present
    if "LineCode" in melted.columns:
        melted = melted[melted["LineCode"].astype(str) == "1"]  # All industry total
    elif "Statistic" in melted.columns:
        melted = melted[melted["Statistic"].astype(str).str.contains("All industry", case=False, na=False)]

    keep_cols_rename = {
        "GeoFIPS": "geo_fips", "GeoName": "geo_name", "Region": "region",
        "TableName": "table_name", "year": "year", "value": "gdp_thousand_dollars",
    }
    melted = melted.rename(columns={k: v for k, v in keep_cols_rename.items() if k in melted.columns})
    keep = [c for c in ["geo_fips", "geo_name", "region", "table_name", "year", "gdp_thousand_dollars"]
            if c in melted.columns]
    out = melted[keep].dropna(subset=["gdp_thousand_dollars"]).copy()

    if "geo_fips" in out.columns:
        out["geo_fips"] = out["geo_fips"].astype(str).str.strip().str.replace('"', "")
        # FIPS 5-digit (state 2 + county 3)
        out["state_fips"] = out["geo_fips"].str[:2]
        out["county_fips"] = out["geo_fips"].str[2:5]
    cache.parent.mkdir(parents=True, exist_ok=True)
    out.to_parquet(cache, compression="snappy")
    logger.info("BEA CAGDP1 county GDP rows=%d -> %s", len(out), cache)
    return out
