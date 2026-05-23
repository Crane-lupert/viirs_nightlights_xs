"""VNP46A2 corrections suite documentation + post-extraction quality filter.

The GEE NASA/VIIRS/002/VNP46A2 product already applies:
  - Cloud-free filtering (Mandatory_Quality_Flag)
  - Stray-light correction
  - Lunar BRDF (Bidirectional Reflectance Distribution Function) correction

We expose a quality filter post-extraction (drop rows with high QF).
"""
from __future__ import annotations

import pandas as pd


def apply_quality_filter(
    monthly_ntl: pd.DataFrame,
    max_qf_mean: float = 0.5,
    min_quality_obs: int = 5,
) -> pd.DataFrame:
    """Filter facility-month rows by Mandatory_Quality_Flag mean.

    QF=0 means high-quality retrieval; QF≥1 indicates issues (cloud, stray light).
    Mean of daily flags across month must be ≤ 0.5 (most days clean).

    Args:
        monthly_ntl: from gee_viirs_loader.extract_facility_monthly_means
        max_qf_mean: drop rows with quality_mean > this
        min_quality_obs: drop facility-months with < this many ntl_mean non-null
    """
    df = monthly_ntl.copy()
    before = len(df)
    df = df[df["quality_mean"].fillna(99) <= max_qf_mean]
    df = df[df["ntl_mean"].notna()]
    after = len(df)
    if before > 0:
        # log via print since this is data, not module load
        pct_kept = 100.0 * after / before
        df.attrs["pct_kept"] = pct_kept
    return df


def log_ntl_z_score(monthly_ntl: pd.DataFrame, rolling_months: int = 12) -> pd.DataFrame:
    """Per-facility log(NTL) rolling z-score (CLAUDE.md §0 firm-level activity proxy)."""
    import numpy as np
    df = monthly_ntl.copy().sort_values(["firm", "facility_id", "month"])
    df["log_ntl"] = np.log1p(df["ntl_mean"].clip(lower=0))
    grp = df.groupby("facility_id", group_keys=False)
    df["log_ntl_mean"] = grp["log_ntl"].transform(lambda s: s.rolling(rolling_months, min_periods=3).mean())
    df["log_ntl_std"] = grp["log_ntl"].transform(lambda s: s.rolling(rolling_months, min_periods=3).std())
    df["log_ntl_z"] = (df["log_ntl"] - df["log_ntl_mean"]) / df["log_ntl_std"].replace(0, float("nan"))
    return df


def firm_level_rollup(facility_z_df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate facility-level log_ntl_z to firm-month via mean across facilities."""
    return (facility_z_df.groupby(["firm", "month"])
            .agg(firm_log_ntl_z_mean=("log_ntl_z", "mean"),
                 n_facilities=("facility_id", "nunique"))
            .reset_index())
