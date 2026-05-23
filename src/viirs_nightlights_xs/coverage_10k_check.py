"""P0-K2 CRITICAL: 10-K property table firm coverage check.

CLAUDE.md §1.7: 10-K property table firm coverage ≥ 60% Day 1 CRITICAL.
< 60% → ABANDON (data center secrecy sub-mode).

Coverage = firms with EITHER (a) ≥1 SEC EDGAR 10-K Item 2 Property state mention
OR (b) ≥1 facility in hyperscaler/REIT listings OR (c) ≥1 EIA 860 / EPA FRS hit.
"""
from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from .sec_edgar_10k_parser import FirmTenK


@dataclass
class CoverageResult:
    n_universe: int
    n_covered: int
    coverage_pct: float
    threshold_pct: float
    pass_gate: bool
    covered_firms: list[str]
    uncovered_firms: list[str]


def compute_coverage(
    universe_tickers: list[str],
    sec_10k_records: dict[str, FirmTenK] | None = None,
    facility_db: pd.DataFrame | None = None,
    threshold_pct: float = 60.0,
) -> CoverageResult:
    """Per-firm coverage check: any source counts."""
    sec_10k_records = sec_10k_records or {}
    covered: set[str] = set()

    # 10-K source
    for t in universe_tickers:
        rec = sec_10k_records.get(t)
        if rec is not None and rec.coverage_ok:
            covered.add(t)

    # facility DB (hyperscaler + REIT + EIA + EPA)
    if facility_db is not None and not facility_db.empty:
        for t in facility_db["firm"].unique():
            if t in universe_tickers:
                covered.add(t)

    n_uni = len(universe_tickers)
    n_cov = len(covered)
    pct = 100.0 * n_cov / n_uni if n_uni else 0.0
    return CoverageResult(
        n_universe=n_uni,
        n_covered=n_cov,
        coverage_pct=pct,
        threshold_pct=threshold_pct,
        pass_gate=pct >= threshold_pct,
        covered_firms=sorted(covered),
        uncovered_firms=sorted(set(universe_tickers) - covered),
    )
