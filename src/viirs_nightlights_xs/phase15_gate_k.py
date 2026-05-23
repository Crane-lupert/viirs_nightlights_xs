"""Phase 1.5 Gate K — B2 Lock 5 + Lock 6 sub-period sign stability check.

CLAUDE.md §1.13/§1.14:
4 sub-periods:
  - early VIIRS 2012-2015
  - mature 2016-2019
  - COVID lockdown 2020-2021 (natural experiment, lights drop)
  - post-COVID + AI data center surge 2022-2025

B2 Lock 5 — PER-INDUSTRY IC sign stability:
  Per industry, compute Spearman IC (light_z vs forward_ret) in each sub-period.
  Sign must match lookahead-lock per-industry direction in all 4 sub-periods.
  Any sub-period IC sign reversal vs lockahead → FAIL.

B2 Lock 6 — inflation-n trap:
  Each sub-period must have at least 1 PASS cell (Bonferroni-25 relax).
  Sub-period 0 PASS cells → FAIL (suggests inflated-n trap in full sample).

Both must PASS for Gate K PASS.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from scipy.stats import spearmanr

from .firm_universe import INDUSTRY_FIRMS
from .layer_a import per_cell_t_test
from .signal_construction import build_quintile_panel

logger = logging.getLogger(__name__)

SUB_PERIODS: tuple[tuple[str, str, str], ...] = (
    ("early_viirs_2012_2015", "2012-01", "2015-12"),
    ("mature_2016_2019", "2016-01", "2019-12"),
    ("covid_lockdown_2020_2021", "2020-01", "2021-12"),
    ("post_covid_ai_surge_2022_2025", "2022-01", "2025-12"),
)


@dataclass
class SubPeriodResult:
    period_name: str
    start: str
    end: str
    n_obs: int
    horizon_results: dict[str, dict] = field(default_factory=dict)
    # per (cell_id, horizon) sign relative to full-sample sign
    pass_b2_lock_5_sign_stable: bool = True
    pass_b2_lock_6_any_cells_pass: bool = True


def _filter_period(panel: pd.DataFrame, start: str, end: str) -> pd.DataFrame:
    p_start = pd.Period(start, freq="M")
    p_end = pd.Period(end, freq="M")
    return panel[(panel["month"] >= p_start) & (panel["month"] <= p_end)]


def _per_industry_sub_period_ic(
    light_panel: pd.DataFrame, forward_returns: pd.DataFrame,
    start: str, end: str, horizon_col: str,
) -> dict[str, float]:
    """Per-industry Spearman IC within sub-period."""
    sub_light = _filter_period(light_panel, start, end)
    sub_ret = _filter_period(forward_returns, start, end)
    out: dict[str, float] = {}
    for industry, firms in INDUSTRY_FIRMS.items():
        a = sub_light[sub_light["firm"].isin(firms)]
        b = sub_ret[sub_ret["firm"].isin(firms)]
        merged = a.merge(b, on=["firm", "month"], how="inner").dropna(
            subset=["firm_log_ntl_z_mean", horizon_col]
        )
        if len(merged) < 30:
            out[industry] = float("nan")
            continue
        rho, _ = spearmanr(merged["firm_log_ntl_z_mean"], merged[horizon_col])
        out[industry] = float(rho)
    return out


def sub_period_gate_k(
    light_panel: pd.DataFrame,
    forward_returns: pd.DataFrame,
    full_sample_cells: dict[tuple[str, str], dict],
    sign_map: dict[str, str],
    sector_etf_ret_panel: pd.DataFrame | None = None,
    horizons: tuple[str, ...] = ("forward_ret_h5", "forward_ret_h20"),
) -> list[SubPeriodResult]:
    """B2 Lock 5 + 6 sub-period evaluation.

    Lock 5 (sign stability): per-industry IC sign must match lookahead lock direction
        in every sub-period at every horizon.
    Lock 6 (inflation trap): every sub-period must have at least 1 PASS cell
        (Bonferroni-25) at any horizon.
    """
    # Pre-compute expected IC sign per industry from lookahead lock
    expected_ic_sign: dict[str, int] = {}
    for industry, direction in sign_map.items():
        if direction == "long_high_short_low":
            expected_ic_sign[industry] = 1
        elif direction == "long_low_short_high":
            expected_ic_sign[industry] = -1
        else:
            expected_ic_sign[industry] = 0

    results: list[SubPeriodResult] = []
    for period_name, start, end in SUB_PERIODS:
        sub_decile = _filter_period(
            build_quintile_panel(_filter_period(light_panel, start, end), n_tiers=5),
            start, end,
        )
        sub_forward = _filter_period(forward_returns, start, end)
        spr = SubPeriodResult(period_name=period_name, start=start, end=end, n_obs=len(sub_decile))
        sign_reversals = 0
        any_cells_pass_horizon = False
        for h in horizons:
            cells = per_cell_t_test(sub_decile, sub_forward, h, sign_map, sector_etf_ret_panel)
            n_pass = sum(1 for c in cells if c.pass_bonferroni_50)
            n_pass_25 = sum(1 for c in cells if c.pass_bonferroni_25)
            if n_pass_25 > 0:
                any_cells_pass_horizon = True
            # Per-industry IC sign vs lookahead expectation
            sub_period_ic = _per_industry_sub_period_ic(light_panel, forward_returns, start, end, h)
            this_horizon_reversals = 0
            per_industry_signs = {}
            for industry, ic in sub_period_ic.items():
                expected = expected_ic_sign.get(industry, 0)
                if expected == 0 or np.isnan(ic) or abs(ic) < 0.005:  # near-zero IC = no determination
                    per_industry_signs[industry] = {"ic": ic, "expected_sign": expected, "match": None}
                    continue
                actual_sign = int(np.sign(ic))
                match = (actual_sign == expected)
                per_industry_signs[industry] = {"ic": ic, "expected_sign": expected, "match": match}
                if not match:
                    this_horizon_reversals += 1
            sign_reversals += this_horizon_reversals
            spr.horizon_results[h] = {
                "n_cells": len(cells),
                "n_pass_b50": n_pass,
                "n_pass_b25": n_pass_25,
                "per_industry_ic_signs": per_industry_signs,
                "n_industry_sign_reversals": this_horizon_reversals,
            }
        spr.pass_b2_lock_5_sign_stable = sign_reversals == 0
        spr.pass_b2_lock_6_any_cells_pass = any_cells_pass_horizon
        results.append(spr)
    return results


def aggregate_gate_k_judgment(sub_results: list[SubPeriodResult]) -> dict:
    n_periods = len(sub_results)
    n_sign_stable = sum(1 for s in sub_results if s.pass_b2_lock_5_sign_stable)
    n_any_cells_pass = sum(1 for s in sub_results if s.pass_b2_lock_6_any_cells_pass)
    sign_stable_all = n_sign_stable == n_periods
    no_inflation_trap = n_any_cells_pass == n_periods
    return {
        "n_periods": n_periods,
        "n_periods_sign_stable": n_sign_stable,
        "n_periods_any_cells_pass": n_any_cells_pass,
        "b2_lock_5_sign_stable_all_periods": sign_stable_all,
        "b2_lock_6_no_inflation_trap": no_inflation_trap,
        "gate_k_pass": sign_stable_all and no_inflation_trap,
        "fail_reasons": (
            [] if sign_stable_all and no_inflation_trap
            else (["sign reversal in sub-period (B2 Lock 5)"] if not sign_stable_all else [])
                 + (["sub-period(s) with zero passing cells (B2 Lock 6 inflated n trap)"] if not no_inflation_trap else [])
        ),
    }
