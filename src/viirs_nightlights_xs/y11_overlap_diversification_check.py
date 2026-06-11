"""P0-K4 사용자 명시 CRITICAL: Y11 overlap diversification check.

CLAUDE.md §1.9: Y11 NO2 facility z-score vs Y16 nightlight facility z-score
Spearman correlation across overlapping firms (steel + REIT industrial subset).

DEFERRED-PENDING-Y11-DAY1-EOD (2026-05-24 사용자 결정).
- Y11 사이블링 자체가 Day 0 blocked, no NO2 facility z-score data yet.
- Y11 결과물은 <internal>/viirs_nightlights_xs/data/inbox/ 에 사용자가 넣어둘 예정.
- Phase 1 entry 전까지 Y11 data 없으면 conservative fallback: assume overlap > 0.7
  → auto-trigger scope reduce (steel drop, retain retail+REIT+hyperscaler+logistics).

Inbox watchdog 함수가 data 도착 감지 + retro-check.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

import pandas as pd
from scipy.stats import spearmanr

logger = logging.getLogger(__name__)

INBOX_PATH = Path(__file__).resolve().parents[2] / "data" / "inbox"
Y11_EXPECTED_FILENAME_PATTERNS: tuple[str, ...] = (
    "no2_facility_z.parquet",
    "y11_no2_facility_z.parquet",
    "no2_facility_z_score.parquet",
)


@dataclass
class Y11OverlapResult:
    status: str  # "deferred" | "pass" | "fail" | "scope_reduce_triggered"
    n_overlapping_firms: int = 0
    spearman_corr: float = float("nan")
    p_value: float = float("nan")
    threshold: float = 0.7
    overlapping_firms: list[str] = field(default_factory=list)
    note: str = ""


def watchdog_check_inbox(inbox_path: Path = INBOX_PATH) -> Path | None:
    """Look for Y11 NO2 facility z-score parquet in inbox. Returns Path if found."""
    if not inbox_path.exists():
        return None
    for pattern in Y11_EXPECTED_FILENAME_PATTERNS:
        candidates = list(inbox_path.glob(pattern))
        if candidates:
            return candidates[0]
    # Generic fallback: any parquet starting with 'no2' or 'y11'
    for parq in inbox_path.glob("*.parquet"):
        name_lower = parq.name.lower()
        if name_lower.startswith(("no2", "y11_")):
            return parq
    return None


def compute_overlap_correlation(
    y16_light_z: pd.DataFrame,  # cols: firm, month, light_z (firm-level z-score)
    y11_no2_z: pd.DataFrame,    # cols: firm, month, no2_z (Y11 facility-level z-score)
    threshold: float = 0.7,
) -> Y11OverlapResult:
    """Per-overlapping-firm Spearman correlation, then aggregate (median or mean).

    Threshold: aggregate Spearman > 0.7 → FAIL (overlap too high, cross-stack isomorphic)
    Threshold: aggregate Spearman ≤ 0.7 → PASS
    """
    overlap_firms = sorted(set(y16_light_z["firm"]) & set(y11_no2_z["firm"]))
    if not overlap_firms:
        return Y11OverlapResult(
            status="pass", n_overlapping_firms=0, spearman_corr=0.0, threshold=threshold,
            overlapping_firms=[], note="no overlapping firms — automatically PASS",
        )

    per_firm_corrs: list[tuple[str, float]] = []
    for firm in overlap_firms:
        a = y16_light_z[y16_light_z["firm"] == firm].set_index("month")["light_z"]
        b = y11_no2_z[y11_no2_z["firm"] == firm].set_index("month")["no2_z"]
        joined = pd.concat([a, b], axis=1, join="inner").dropna()
        if len(joined) < 12:
            continue
        rho, _ = spearmanr(joined.iloc[:, 0], joined.iloc[:, 1])
        per_firm_corrs.append((firm, float(rho)))

    if not per_firm_corrs:
        return Y11OverlapResult(
            status="deferred", n_overlapping_firms=len(overlap_firms),
            threshold=threshold, overlapping_firms=overlap_firms,
            note="overlapping firms exist but no firm has ≥12 paired observations",
        )

    median_rho = float(pd.Series([c for _, c in per_firm_corrs]).median())
    status = "fail" if abs(median_rho) > threshold else "pass"
    return Y11OverlapResult(
        status=status, n_overlapping_firms=len(overlap_firms),
        spearman_corr=median_rho, threshold=threshold,
        overlapping_firms=overlap_firms,
        note=f"per-firm median Spearman across {len(per_firm_corrs)} firms",
    )


def deferred_status_report() -> Y11OverlapResult:
    """When Y11 inbox empty + Y16 has not reached Phase 1 entry: deferred status."""
    inbox_file = watchdog_check_inbox()
    if inbox_file is None:
        return Y11OverlapResult(
            status="deferred",
            note=f"Y11 NO2 facility z-score not yet in inbox ({INBOX_PATH}); "
                 f"awaiting Y11 Phase 0 Day 1 EOD output. "
                 f"Phase 1 entry blocked until P0-K4 resolves (conservative fallback: scope reduce steel-drop).",
        )
    return Y11OverlapResult(
        status="deferred", note=f"Y11 data detected at {inbox_file} — call compute_overlap_correlation() to run",
    )


def conservative_scope_reduce_fallback() -> dict[str, list[str]]:
    """If Y11 never arrives + Phase 1 entry imminent: drop steel, retain other 4 industries."""
    from .firm_universe import INDUSTRY_FIRMS
    return {k: list(v) for k, v in INDUSTRY_FIRMS.items() if k != "steel"}
