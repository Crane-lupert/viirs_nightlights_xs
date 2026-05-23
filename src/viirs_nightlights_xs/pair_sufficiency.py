"""Pair sufficiency + Y3 sibling check + Bonferroni-50 cell construction.

CLAUDE.md §1.12 + §1.15 + §1.17 + §1.6 (P0-K7 data center sub-vertical ≥10 firms).

Cells: 5 industry × 5 light-Δ × 2 hedge-type = 50 cells (Bonferroni-50 primary),
or 5 industry × 5 light-Δ = 25 cells (Bonferroni-25 relax).
Each cell n_with_event ≥ 20 events (F1-1 sample-ample strict).
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from .firm_universe import (
    BONFERRONI_K_PRIMARY,
    BONFERRONI_K_RELAX,
    INDUSTRY_FIRMS,
    SECTOR_ETF_HEDGE,
)


@dataclass
class Y3SiblingResult:
    n_universe_post_attribution: int
    n_industries: int
    industries_with_ge_5_firms: int
    pass_y3_sibling: bool
    pass_min_universe_30: bool
    pass_p0_k7_datacenter_subvertical: bool  # hyperscaler + REIT ≥ 10
    industry_firm_counts: dict[str, int] = field(default_factory=dict)
    note: str = ""


def y3_sibling_check(
    facility_db: pd.DataFrame,
    universe_tickers: list[str],
    covered_firms_override: set[str] | None = None,
) -> Y3SiblingResult:
    """Universe min 30 + ≥3 industries each ≥5 firms + datacenter sub-vertical ≥10.

    Args:
        covered_firms_override: optional set of firms considered "covered" (e.g. union of
            facility_db + SEC 10-K parseable). If None, falls back to facility_db only.
    """
    if covered_firms_override is not None:
        covered_firms = covered_firms_override
    else:
        covered_firms = set(facility_db["firm"].unique()) if not facility_db.empty else set()
    industry_counts: dict[str, int] = {}
    for industry, firms in INDUSTRY_FIRMS.items():
        industry_counts[industry] = sum(1 for f in firms if f in covered_firms)
    n_post = len(covered_firms & set(universe_tickers))
    ge5 = sum(1 for n in industry_counts.values() if n >= 5)
    n_dc = industry_counts.get("hyperscaler", 0) + industry_counts.get("reit", 0)
    return Y3SiblingResult(
        n_universe_post_attribution=n_post,
        n_industries=len(industry_counts),
        industries_with_ge_5_firms=ge5,
        pass_y3_sibling=ge5 >= 3,
        pass_min_universe_30=n_post >= 30,
        pass_p0_k7_datacenter_subvertical=n_dc >= 10,
        industry_firm_counts=industry_counts,
        note=f"covered={sorted(covered_firms & set(universe_tickers))}",
    )


@dataclass
class CellConstructionSpec:
    industry: str
    light_delta_tier: int  # 1..5 (1=strongest negative Δ, 5=strongest positive Δ)
    hedge_type: str  # "sector_etf_hedged" | "raw_unhedged"

    @property
    def cell_id(self) -> str:
        return f"{self.industry}_lightΔ{self.light_delta_tier}_{self.hedge_type}"


def enumerate_cells_bonferroni_50() -> list[CellConstructionSpec]:
    """5 industry × 5 light-Δ tier × 2 hedge-type = 50 cells (Bonferroni-K primary)."""
    cells: list[CellConstructionSpec] = []
    for industry in INDUSTRY_FIRMS:
        for tier in range(1, 6):
            for hedge in ("sector_etf_hedged", "raw_unhedged"):
                cells.append(CellConstructionSpec(industry=industry, light_delta_tier=tier, hedge_type=hedge))
    return cells


def enumerate_cells_bonferroni_25() -> list[CellConstructionSpec]:
    """5 industry × 5 light-Δ tier = 25 cells (Bonferroni-K relax)."""
    cells: list[CellConstructionSpec] = []
    for industry in INDUSTRY_FIRMS:
        for tier in range(1, 6):
            cells.append(CellConstructionSpec(industry=industry, light_delta_tier=tier, hedge_type="sector_etf_hedged"))
    return cells


def pair_sufficiency_per_cell(
    firm_month_panel: pd.DataFrame,  # cols: firm, month
    cells: list[CellConstructionSpec],
    min_obs: int = 20,
) -> pd.DataFrame:
    """For each cell, count (firm, month) pairs that satisfy. Returns per-cell n_obs."""
    rows: list[dict] = []
    for cell in cells:
        firms_in_industry = INDUSTRY_FIRMS.get(cell.industry, ())
        cell_panel = firm_month_panel[firm_month_panel["firm"].isin(firms_in_industry)]
        n = len(cell_panel)
        # Approx: each light-Δ tier = ~20% of total cell observations (quintile cut)
        n_per_tier = n // 5
        rows.append({
            "cell_id": cell.cell_id, "industry": cell.industry,
            "light_delta_tier": cell.light_delta_tier, "hedge_type": cell.hedge_type,
            "n_obs_estimated": n_per_tier,
            "pass_min_20": n_per_tier >= min_obs,
        })
    return pd.DataFrame(rows)


def overall_sufficiency_summary(cell_df: pd.DataFrame, bonferroni_k: int = BONFERRONI_K_PRIMARY) -> dict:
    n_total = len(cell_df)
    n_pass = int(cell_df["pass_min_20"].sum())
    return {
        "bonferroni_k": bonferroni_k,
        "n_cells_total": n_total,
        "n_cells_pass_n_min": n_pass,
        "all_cells_pass": bool(n_pass == n_total),
        "pct_pass": 100.0 * n_pass / n_total if n_total else 0.0,
    }
