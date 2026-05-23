"""Y16 firm universe lock — Option A 2026-05-24.

30 firms x 5 industries x 6 firms each. CLAUDE.md §1.15 authoritative.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Final

STEEL: Final[tuple[str, ...]] = ("NUE", "STLD", "CLF", "CMC", "WOR", "CRS")
RETAIL: Final[tuple[str, ...]] = ("WMT", "TGT", "COST", "HD", "KR", "LOW")
REIT: Final[tuple[str, ...]] = ("EQIX", "DLR", "IRM", "COR", "AMT", "PSA")
HYPERSCALER: Final[tuple[str, ...]] = ("MSFT", "AMZN", "GOOG", "META", "ORCL", "CRM")
LOGISTICS: Final[tuple[str, ...]] = ("FDX", "UPS", "XPO", "JBHT", "CHRW", "ODFL")

INDUSTRY_FIRMS: Final[dict[str, tuple[str, ...]]] = {
    "steel": STEEL,
    "retail": RETAIL,
    "reit": REIT,
    "hyperscaler": HYPERSCALER,
    "logistics": LOGISTICS,
}

SECTOR_ETF_HEDGE: Final[dict[str, str]] = {
    "steel": "XLB",
    "retail": "XLY",
    "reit": "XLK",
    "hyperscaler": "XLK",
    "logistics": "XLI",
}

SECTOR_ETFS: Final[tuple[str, ...]] = ("XLI", "XLY", "XLK", "XLB")
TECH_CAPEX_BASELINE_ETFS: Final[tuple[str, ...]] = ("QQQ", "SKYY", "CLOU", "VNQ")

SAMPLE_START: Final[str] = "2012-04-01"
SAMPLE_END: Final[str] = "2025-12-31"

# Bonferroni-K lock (CLAUDE.md §1.17)
BONFERRONI_K_PRIMARY: Final[int] = 50  # 5 industry x 5 light-Δ x 2 hedge
BONFERRONI_K_RELAX: Final[int] = 25  # 5 industry x 5 light-Δ (no hedge split)
CRITICAL_T_PRIMARY: Final[float] = 3.07
CRITICAL_T_RELAX: Final[float] = 2.97


@dataclass(frozen=True)
class FirmRecord:
    ticker: str
    industry: str
    sector_etf: str


def all_firms() -> tuple[FirmRecord, ...]:
    out: list[FirmRecord] = []
    for industry, firms in INDUSTRY_FIRMS.items():
        for t in firms:
            out.append(FirmRecord(ticker=t, industry=industry, sector_etf=SECTOR_ETF_HEDGE[industry]))
    return tuple(out)


def ticker_to_industry(ticker: str) -> str | None:
    for industry, firms in INDUSTRY_FIRMS.items():
        if ticker in firms:
            return industry
    return None


def universe_size() -> int:
    return sum(len(v) for v in INDUSTRY_FIRMS.values())
