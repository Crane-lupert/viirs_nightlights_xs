"""Facility-pixel attribution + VIIRS saturation/bloom single-firm isolation check.

CLAUDE.md §1.6 P0-K1 CRITICAL: facility-firm pair with ≥2 other firm-owned facilities
within 1.5×1.5 km buffer → indicates VIIRS pixel overlap problem (bloom + saturation).
≥30% of universe facilities must pass single-firm isolation.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
import pandas as pd

EARTH_RADIUS_KM = 6371.0


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance in km."""
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlmb = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlmb / 2) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return EARTH_RADIUS_KM * c


@dataclass
class IsolationResult:
    n_facilities_total: int
    n_facilities_isolated: int
    isolated_pct: float
    threshold_pct: float
    pass_gate: bool


def single_firm_isolation_check(
    facility_db: pd.DataFrame,
    buffer_km: float = 1.5,  # CLAUDE.md §1.6: 1.5×1.5 km
    other_firm_threshold: int = 2,  # ≥2 other firm-owned facilities -> contaminated
    pass_pct_threshold: float = 30.0,
) -> IsolationResult:
    """Each facility: count OTHER-firm facilities within `buffer_km`. If ≥`other_firm_threshold`
    OTHER firms in buffer, mark contaminated. Isolation rate = 1 - contaminated_rate.
    """
    df = facility_db.copy().reset_index(drop=True)
    n = len(df)
    contaminated = np.zeros(n, dtype=bool)
    for i in range(n):
        f_i, lat_i, lon_i = df.iloc[i][["firm", "lat", "lon"]]
        n_other = 0
        for j in range(n):
            if i == j:
                continue
            f_j, lat_j, lon_j = df.iloc[j][["firm", "lat", "lon"]]
            if f_j == f_i:
                continue  # same firm, doesn't count as contamination
            d = haversine_km(lat_i, lon_i, lat_j, lon_j)
            if d <= buffer_km:
                n_other += 1
                if n_other >= other_firm_threshold:
                    contaminated[i] = True
                    break
    isolated = (~contaminated).sum()
    pct = 100.0 * isolated / n if n else 0.0
    return IsolationResult(
        n_facilities_total=n,
        n_facilities_isolated=int(isolated),
        isolated_pct=pct,
        threshold_pct=pass_pct_threshold,
        pass_gate=pct >= pass_pct_threshold,
    )
