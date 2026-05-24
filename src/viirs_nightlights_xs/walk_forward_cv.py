"""Walk-forward 3-fold chronological CV (CLAUDE.md §1.23 AMENDED Path 2).

3 folds on post-2016 sample:
  - mature 2016-2019
  - COVID 2020-2021
  - AI-surge 2022-2025

PASS: ≥ 2/3 folds positive net-cost Sharpe.
FAIL → P2-K6 frozen-two-layer.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from .gate_l_latency import sharpe
from .layer_d import ANNUAL_COST_BP, build_long_short_portfolio


FOLDS: tuple[tuple[str, str, str], ...] = (
    ("mature_2016_2019", "2016-01", "2019-12"),
    ("covid_2020_2021", "2020-01", "2021-12"),
    ("ai_surge_2022_2025", "2022-01", "2025-12"),
)


@dataclass
class FoldResult:
    fold_name: str
    start: str
    end: str
    n_months: int
    gross_sharpe: float
    net_sharpe: float


@dataclass
class WFCVResult:
    n_folds: int
    n_folds_positive_net_sharpe: int
    fold_results: list[FoldResult] = field(default_factory=list)
    pass_gate: bool = False  # ≥ 2/3 positive net
    threshold_folds: int = 2


def walk_forward_3_fold(
    decile_panel: pd.DataFrame,
    forward_returns: pd.DataFrame,
    sign_map: dict[str, str],
    horizon_col: str = "forward_ret_h5",
    annual_cost_bp: float = ANNUAL_COST_BP,
) -> WFCVResult:
    fold_results: list[FoldResult] = []
    for fold_name, start, end in FOLDS:
        p_start = pd.Period(start, freq="M")
        p_end = pd.Period(end, freq="M")
        sub_panel = decile_panel[(decile_panel["month"] >= p_start) & (decile_panel["month"] <= p_end)]
        sub_forward = forward_returns[(forward_returns["month"] >= p_start) & (forward_returns["month"] <= p_end)]
        ls = build_long_short_portfolio(sub_panel, sub_forward, sign_map, horizon_col=horizon_col)
        gross_sharpe = sharpe(ls.ls_monthly)
        # net_sharpe = (mean - annual_cost/12) / std * sqrt(12)
        rets = ls.ls_monthly.dropna()
        if len(rets) < 6 or rets.std(ddof=1) < 1e-12:
            net_sharpe = float("nan")
        else:
            annual_cost = annual_cost_bp / 10000.0
            monthly_cost = annual_cost / 12
            net_ret = rets - monthly_cost
            net_sharpe = float(net_ret.mean() / net_ret.std(ddof=1) * np.sqrt(12))
        fold_results.append(FoldResult(
            fold_name=fold_name, start=start, end=end,
            n_months=ls.n_months, gross_sharpe=gross_sharpe, net_sharpe=net_sharpe,
        ))

    n_positive = sum(1 for f in fold_results if (not np.isnan(f.net_sharpe)) and f.net_sharpe > 0)
    return WFCVResult(
        n_folds=len(FOLDS),
        n_folds_positive_net_sharpe=n_positive,
        fold_results=fold_results,
        pass_gate=n_positive >= 2,
    )
