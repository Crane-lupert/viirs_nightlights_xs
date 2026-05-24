"""Gate L — nightlight signal latency shift sweep 1→N months.

CLAUDE.md §1.24: shift_n / shift_1 Sharpe ratio ≥ 0.5 PASS, < 0.5 → P2-K3 frozen-two-layer.

Interpretation: if signal Sharpe collapses when we delay VIIRS observation by n months,
the alpha relies on real-time signal access. PASS means alpha is robust to signal latency
(quarterly reporting lag exploitation framing).
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .layer_d import LongShortReturns, build_long_short_portfolio


@dataclass
class GateLResult:
    shift_sharpes: dict[int, float]
    shift_1_sharpe: float
    min_shift_n: int
    max_shift_n: int
    min_ratio_vs_shift_1: float
    pass_gate: bool
    note: str = ""


def sharpe(returns: pd.Series, annualize_periods: int = 12) -> float:
    r = returns.dropna()
    if len(r) < 6:
        return float("nan")
    std = float(r.std(ddof=1))
    if std < 1e-12:
        return float("nan")
    return float(r.mean() / std * np.sqrt(annualize_periods))


def gate_l_latency_sweep(
    decile_panel: pd.DataFrame,
    forward_returns: pd.DataFrame,
    sign_map: dict[str, str],
    horizon_col: str = "forward_ret_h5",
    shifts: tuple[int, ...] = (1, 2, 3, 5, 10, 20, 30),
) -> GateLResult:
    """Shift the light_z_tier signal by N months (lag exploitation framing).

    Sharpe at shift 1 is baseline. Sharpe at larger shifts should not collapse below 50%.
    """
    shift_sharpes: dict[int, float] = {}
    for shift_n in shifts:
        # Convert shift in trading days to months: 5 days ≈ 0.25 month; use month-units shifts directly
        # Implementation: lag signal by N months → recompute L/S
        shifted = decile_panel.copy()
        shifted["month"] = shifted["month"] + shift_n  # PeriodIndex monthly shift
        ls = build_long_short_portfolio(shifted, forward_returns, sign_map, horizon_col=horizon_col)
        sh = sharpe(ls.ls_monthly)
        shift_sharpes[shift_n] = sh

    shift_1 = shift_sharpes.get(1, float("nan"))
    if np.isnan(shift_1) or abs(shift_1) < 1e-9:
        return GateLResult(
            shift_sharpes=shift_sharpes, shift_1_sharpe=shift_1,
            min_shift_n=min(shifts), max_shift_n=max(shifts),
            min_ratio_vs_shift_1=float("nan"), pass_gate=False,
            note="shift_1 Sharpe undefined or zero",
        )
    ratios = {n: (sh / shift_1) for n, sh in shift_sharpes.items() if n != 1 and not np.isnan(sh)}
    min_ratio = min(ratios.values()) if ratios else float("nan")
    return GateLResult(
        shift_sharpes=shift_sharpes, shift_1_sharpe=shift_1,
        min_shift_n=min(shifts), max_shift_n=max(shifts),
        min_ratio_vs_shift_1=min_ratio,
        pass_gate=(not np.isnan(min_ratio)) and min_ratio >= 0.5,
        note="lag exploitation residual sweep",
    )
