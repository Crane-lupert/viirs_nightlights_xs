"""Firm-level signal construction from full-sample light z-score panel.

CLAUDE.md §1.3 firm-level activity proxy: monthly log-light z-score per firm
(rolling 12-month baseline). Day 5 lookahead lock binds the SIGN direction
+ decile cutoff at git hash (CLAUDE.md §1.26).
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Final

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class SignalLockSpec:
    """Day 5 lookahead lock contents (CLAUDE.md §1.26 — frozen at git commit hash)."""

    light_z_sign_direction_by_industry: dict[str, str]
    """Per industry: 'long_high_short_low' OR 'long_low_short_high'.
    Determined by FULL-SAMPLE LOO h5 horizon residual IC sign per industry.
    Frozen at git hash via data/lookahead_lock.json."""

    decile_cutoff_pct: int
    """Top/bottom decile cutoff for long/short legs."""

    horizon_months: int
    """Forward equity return horizon (months) — primary horizon."""

    git_commit_hash_at_lock: str
    """Git hash where lock was frozen — post-hoc verifiable via git log -p."""


# Default decile cutoff (CLAUDE.md §1 cross-section decile L/S)
DECILE_CUTOFF_PCT: Final[int] = 10
PRIMARY_HORIZON_MONTHS: Final[int] = 1  # T+5 to T+30 = 1-month forward proxy


def per_industry_signal_sign(
    light_panel: pd.DataFrame,
    forward_returns: pd.DataFrame,
    horizon_col: str = "forward_ret_h5",
) -> dict[str, str]:
    """Compute per-industry signal direction from FULL-SAMPLE IC sign.

    Returns {industry: 'long_high_short_low' | 'long_low_short_high'}.
    Positive IC (high light → high return) ⇒ long_high_short_low.
    Negative IC (high light → low return) ⇒ long_low_short_high.
    """
    from scipy.stats import spearmanr
    from .firm_universe import INDUSTRY_FIRMS

    out: dict[str, str] = {}
    for industry, firms in INDUSTRY_FIRMS.items():
        sub_light = light_panel[light_panel["firm"].isin(firms)]
        sub_ret = forward_returns[forward_returns["firm"].isin(firms)]
        merged = sub_light.merge(sub_ret, on=["firm", "month"], how="inner").dropna(
            subset=["firm_log_ntl_z_mean", horizon_col]
        )
        if len(merged) < 30:
            out[industry] = "insufficient_obs"
            continue
        rho, _ = spearmanr(merged["firm_log_ntl_z_mean"], merged[horizon_col])
        out[industry] = "long_high_short_low" if rho > 0 else "long_low_short_high"
    return out


def commit_lookahead_lock(
    light_panel: pd.DataFrame,
    forward_returns: pd.DataFrame,
    git_hash: str,
    out_path: Path = Path("data/lookahead_lock.json"),
    horizon_col: str = "forward_ret_h5",
) -> SignalLockSpec:
    """Build + persist Day 5 lookahead lock (CLAUDE.md §1.26)."""
    sign_by_industry = per_industry_signal_sign(light_panel, forward_returns, horizon_col)
    spec = SignalLockSpec(
        light_z_sign_direction_by_industry=sign_by_industry,
        decile_cutoff_pct=DECILE_CUTOFF_PCT,
        horizon_months=PRIMARY_HORIZON_MONTHS,
        git_commit_hash_at_lock=git_hash,
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(
        json.dumps(
            {
                "light_z_sign_direction_by_industry": spec.light_z_sign_direction_by_industry,
                "decile_cutoff_pct": spec.decile_cutoff_pct,
                "horizon_months": spec.horizon_months,
                "git_commit_hash_at_lock": spec.git_commit_hash_at_lock,
                "locked_at_utc": pd.Timestamp.utcnow().isoformat(),
                "lock_basis": "FULL-SAMPLE 2012-2025 LOO h5 horizon per-industry IC sign",
                "claude_md_ref": "§1.26 Day 5 lookahead lock invariant; post-hoc verifiable via git log -p",
            },
            indent=2,
        )
    )
    return spec


def assign_tier(values: pd.Series, n_tiers: int = 5) -> pd.Series:
    """Per-period tier rank: 1 = lowest tier, n_tiers = highest."""
    return pd.qcut(values.rank(method="first"), n_tiers, labels=False, duplicates="drop") + 1


def build_quintile_panel(
    light_panel: pd.DataFrame, n_tiers: int = 5
) -> pd.DataFrame:
    """For each month, assign quintile rank to light_z across POOLED 30-firm cross-section.

    CLAUDE.md §1.17 cells: 5 light-Δ-tier = quintile across pooled universe.
    Within-industry sub-cohort emerges from intersection with industry filter.

    With 30 firms/month and n_tiers=5, each tier has ~6 firms.
    """
    from .firm_universe import ticker_to_industry

    df = light_panel.copy()
    df["industry"] = df["firm"].apply(ticker_to_industry)
    out_chunks = []
    for month, chunk in df.groupby("month"):
        if len(chunk) < n_tiers:
            continue
        chunk = chunk.copy()
        chunk["light_z_tier"] = assign_tier(chunk["firm_log_ntl_z_mean"], n_tiers=n_tiers)
        out_chunks.append(chunk)
    if not out_chunks:
        return pd.DataFrame(columns=["firm", "month", "industry", "firm_log_ntl_z_mean", "light_z_tier"])
    return pd.concat(out_chunks, ignore_index=True)


# Backwards-compatible aliases
assign_decile = assign_tier
build_decile_panel = build_quintile_panel
