"""Consolidated facility geolocation DB for Y16 universe.

Combines: SEC 10-K state mentions (cross-check) + EIA Form 860 (steel cogen + utility)
+ EPA FRS NAICS-filtered (manufacturing + warehousing + data) + datacenter hyperscaler
+ REIT listings (hardcoded representative).

Cross-firm dedup via entity_matcher (shared_utils.entity_matcher rapidfuzz cascade).

Output schema:
    firm | source | facility_name | city | state | lat | lon | facility_type | confidence
"""
from __future__ import annotations

import logging
import sys
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

logger = logging.getLogger(__name__)


def _load_shared_utils_entity_matcher():
    import os
    shared_root = os.environ.get("SHARED_UTILS_ROOT", "../shared-utils")
    sys.path.insert(0, shared_root)
    from shared_utils import entity_matcher  # noqa: E402
    return entity_matcher


@dataclass
class FacilityRecord:
    firm: str
    source: str  # "sec_10k" | "eia_860" | "epa_frs" | "hyperscaler_listings" | "reit_10k"
    facility_name: str
    city: str
    state: str
    lat: float
    lon: float
    facility_type: str
    confidence: float = 1.0


def build_facility_db(
    hyperscaler_df: pd.DataFrame,
    eia_df: pd.DataFrame | None = None,
    epa_df: pd.DataFrame | None = None,
    sec_10k_records: dict | None = None,
    universe_tickers: list[str] | None = None,
) -> pd.DataFrame:
    """Consolidate all facility sources into single DataFrame keyed by firm.

    Args:
        hyperscaler_df: from datacenter_hyperscaler_listings.all_hyperscaler_reit_facilities()
        eia_df: from eia_form_860_loader.load_eia_860_plants() (optional, Phase 0 may skip)
        epa_df: from epa_frs_loader.load_epa_frs_facilities_subset() (optional)
        sec_10k_records: {ticker: FirmTenK} from sec_edgar_10k_parser (state-level only, low precision)
        universe_tickers: filter to firms in our 30-firm universe
    """
    rows: list[dict] = []

    # hyperscaler/REIT listings (always available, high confidence — vendor publicly disclosed)
    for _, r in hyperscaler_df.iterrows():
        rows.append({
            "firm": r["firm"], "source": "hyperscaler_or_reit_listings",
            "facility_name": r.get("region_name", "") or r.get("city", ""),
            "city": r["city"], "state": r["state"],
            "lat": float(r["lat"]), "lon": float(r["lon"]),
            "facility_type": "datacenter" if r["firm"] in {"AMZN", "MSFT", "GOOG", "META", "ORCL", "CRM", "EQIX", "DLR"}
                             else ("records_dc" if r["firm"] == "IRM"
                             else ("pharma_distribution" if r["firm"] == "COR"
                             else ("cell_tower" if r["firm"] == "AMT"
                             else ("self_storage" if r["firm"] == "PSA"
                             else "other")))),
            "confidence": 1.0,
        })

    # EPA FRS NAICS-filtered (manufacturing + warehouse + data) — firm assignment by
    # facility_name fuzzy match to firm name (rule-based, no LLM)
    if epa_df is not None and universe_tickers:
        from .firm_universe import INDUSTRY_FIRMS
        em = _load_shared_utils_entity_matcher()
        # naive firm-name list for fuzzy match (ticker → company)
        firm_aliases: dict[str, list[str]] = {
            "NUE": ["Nucor"], "STLD": ["Steel Dynamics"], "CLF": ["Cleveland-Cliffs", "Cleveland Cliffs"],
            "CMC": ["Commercial Metals"], "WOR": ["Worthington"], "CRS": ["Carpenter Technology", "Carpenter Tech"],
            "WMT": ["Wal-Mart", "Walmart"], "TGT": ["Target Corp"], "COST": ["Costco"],
            "HD": ["Home Depot"], "KR": ["Kroger"], "LOW": ["Lowe's", "Lowes"],
            "FDX": ["FedEx", "Federal Express"], "UPS": ["United Parcel Service", "UPS"],
            "XPO": ["XPO Logistics"], "JBHT": ["J.B. Hunt", "JB Hunt"],
            "CHRW": ["C.H. Robinson", "CH Robinson"], "ODFL": ["Old Dominion Freight"],
        }
        for ticker in universe_tickers:
            if ticker not in firm_aliases:
                continue
            for alias in firm_aliases[ticker]:
                # case-insensitive substring match (rule-based)
                mask = epa_df["facility_name"].astype(str).str.contains(alias, case=False, na=False)
                hits = epa_df[mask].head(20)  # cap to avoid duplicate noise
                for _, h in hits.iterrows():
                    rows.append({
                        "firm": ticker, "source": "epa_frs",
                        "facility_name": h.get("facility_name", ""),
                        "city": h.get("city", ""), "state": h.get("state", ""),
                        "lat": float(h.get("lat", 0.0)), "lon": float(h.get("lon", 0.0)),
                        "facility_type": f"NAICS_{h.get('naics', 'unknown')}",
                        "confidence": 0.7,  # fuzzy match
                    })

    # EIA Form 860 (steel firms with captive cogen)
    if eia_df is not None:
        steel_alias = {"NUE": "Nucor", "STLD": "Steel Dynamics", "CLF": "Cleveland", "CMC": "Commercial Metals"}
        for ticker, alias in steel_alias.items():
            mask = eia_df["utility_name"].astype(str).str.contains(alias, case=False, na=False) \
                   | eia_df["plant_name"].astype(str).str.contains(alias, case=False, na=False)
            hits = eia_df[mask].head(10)
            for _, h in hits.iterrows():
                rows.append({
                    "firm": ticker, "source": "eia_860",
                    "facility_name": h.get("plant_name", ""),
                    "city": h.get("county", ""), "state": h.get("state", ""),
                    "lat": float(h.get("lat", 0.0)), "lon": float(h.get("lon", 0.0)),
                    "facility_type": "captive_cogen",
                    "confidence": 0.8,
                })

    df = pd.DataFrame(rows)
    if universe_tickers is not None:
        df = df[df["firm"].isin(universe_tickers)].copy()
    # drop facilities with missing lat/lon
    df = df[(df["lat"] != 0.0) & (df["lon"] != 0.0)].copy()
    # dedup by (firm, lat, lon) rounded to 0.01 deg (~1km)
    df["_lat_r"] = df["lat"].round(2)
    df["_lon_r"] = df["lon"].round(2)
    df = df.drop_duplicates(subset=["firm", "_lat_r", "_lon_r"], keep="first")
    df = df.drop(columns=["_lat_r", "_lon_r"])
    return df.reset_index(drop=True)


def firm_facility_counts(facility_db: pd.DataFrame) -> pd.DataFrame:
    return facility_db.groupby("firm").size().reset_index(name="n_facilities").sort_values("n_facilities", ascending=False)


def save_facility_db(df: pd.DataFrame, out: Path) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(out, compression="snappy")
    logger.info("facility DB saved rows=%d firms=%d -> %s", len(df), df["firm"].nunique(), out)
