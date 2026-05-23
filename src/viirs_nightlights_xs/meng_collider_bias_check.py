"""P0-K3 CRITICAL: Meng 2024 collider bias regional GDP residual IC check.

CLAUDE.md §1.8: BEA county-level GDP control variable partial out
(lights ← regional GDP → firm sales chain).
Residual signal IC (Spearman) of (light-z-score residualized on county GDP) vs
forward equity return must be ≥ 0.03. < 0.03 → mechanism redundancy ABANDON.

Day 1 sub-task (e). Phase 1 full-sample re-confirmation also.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy.stats import spearmanr


@dataclass
class MengResidualICResult:
    n_obs_input: int
    n_obs_aligned: int
    raw_ic: float
    residual_ic: float
    threshold: float
    pass_gate: bool
    note: str = ""


def partial_out(y: pd.Series, x: pd.Series) -> pd.Series:
    """OLS residual y ~ x. Returns residual series (NaN-safe)."""
    aligned = pd.concat([y.rename("y"), x.rename("x")], axis=1).dropna()
    if len(aligned) < 5 or aligned["x"].std(ddof=1) == 0:
        return pd.Series(index=y.index, dtype=float)
    slope, intercept = np.polyfit(aligned["x"], aligned["y"], 1)
    resid_aligned = aligned["y"] - (slope * aligned["x"] + intercept)
    return resid_aligned.reindex(y.index)


def meng_residual_ic_check(
    firm_light_z: pd.DataFrame,  # cols: firm, month (Period), light_z
    firm_forward_return: pd.DataFrame,  # cols: firm, month, forward_ret
    facility_county_gdp: pd.DataFrame,  # cols: firm, year, county_gdp_proxy
    threshold: float = 0.03,
) -> MengResidualICResult:
    """Compute Spearman IC of (light_z ⊥ county_gdp) vs forward_ret across (firm, month).

    1. Merge firm_light_z + firm_forward_return + facility_county_gdp on (firm, month/year)
    2. Partial out county GDP from light_z (cross-section OLS per period or pooled)
    3. Compute Spearman IC of residual_light_z vs forward_ret pooled
    """
    df = firm_light_z.merge(firm_forward_return, on=["firm", "month"], how="inner")
    n_input = len(df)
    df["year"] = df["month"].apply(lambda p: p.year if hasattr(p, "year") else int(str(p)[:4]))
    df = df.merge(facility_county_gdp, on=["firm", "year"], how="left")
    df = df.dropna(subset=["light_z", "forward_ret"])
    n_aligned = len(df)

    if n_aligned < 30:
        return MengResidualICResult(
            n_obs_input=n_input, n_obs_aligned=n_aligned,
            raw_ic=float("nan"), residual_ic=float("nan"),
            threshold=threshold, pass_gate=False,
            note=f"insufficient aligned obs ({n_aligned} < 30)",
        )

    raw_ic, _ = spearmanr(df["light_z"], df["forward_ret"])

    if "county_gdp_proxy" in df.columns and df["county_gdp_proxy"].notna().sum() >= 30:
        resid_light = partial_out(df["light_z"], df["county_gdp_proxy"])
        valid = resid_light.notna()
        if valid.sum() < 30:
            residual_ic = float("nan")
            note = "post-partial-out alignment insufficient"
        else:
            residual_ic, _ = spearmanr(resid_light[valid], df.loc[valid, "forward_ret"])
            note = "partial-out succeeded"
    else:
        residual_ic = float("nan")
        note = "county_gdp_proxy missing or insufficient"

    pass_gate = (not np.isnan(residual_ic)) and abs(residual_ic) >= threshold
    return MengResidualICResult(
        n_obs_input=n_input, n_obs_aligned=n_aligned,
        raw_ic=float(raw_ic), residual_ic=float(residual_ic) if not np.isnan(residual_ic) else float("nan"),
        threshold=threshold, pass_gate=pass_gate, note=note,
    )
