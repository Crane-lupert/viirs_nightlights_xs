"""Gate M — cost regime check (CLAUDE.md §1.25).

gross_alpha / annual_cost ≥ 2 strict (mid-cap class, ~10bp roundtrip).
Cost: ~5bp equity rebalance + 2bp market impact + 30bp annualized borrow ~ 10bp roundtrip
       × 12 rebalances/year = 120bp annual cost.

Fail → P2-K4 frozen-two-layer.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .layer_d import ANNUAL_COST_BP


@dataclass
class GateMResult:
    gross_alpha_annual: float
    annual_cost: float
    ratio: float
    pass_gate: bool
    threshold: float = 2.0


def gate_m_cost_check(
    layer_d_alpha_monthly: float, annual_cost_bp: float = ANNUAL_COST_BP, threshold: float = 2.0,
) -> GateMResult:
    """gross_alpha_annual / annual_cost ≥ threshold."""
    gross_alpha_annual = layer_d_alpha_monthly * 12
    annual_cost = annual_cost_bp / 10000.0
    ratio = gross_alpha_annual / annual_cost if annual_cost > 1e-12 else float("nan")
    return GateMResult(
        gross_alpha_annual=gross_alpha_annual,
        annual_cost=annual_cost,
        ratio=float(ratio) if not np.isnan(ratio) else float("nan"),
        pass_gate=(not np.isnan(ratio)) and ratio >= threshold,
        threshold=threshold,
    )
