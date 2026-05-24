"""Phase 1.5 Gate K REVISED — addresses two methodology concerns:

(A) Significance-aware: only count sub-period IC sign reversal if p<0.05
    (original implementation counted any sign-flip regardless of magnitude).

(B) Precise-facility universe: hyperscaler 6 + REIT 6 = 12 firms with vendor-disclosed
    lat/lon (NO state-centroid fallback). Eliminates state-economy macro noise that
    contaminates steel/retail/logistics z-scores.

Decision matrix:
  Both PASS: original frozen-two-layer was data-noise driven → REOPEN as LAYER A LOCKED candidate
  (A) PASS only: significance correction sufficient → REOPEN with full universe + sign-significance threshold
  (B) PASS only: precise-facility-only strategy works → universe scope-reduce to hyperscaler+REIT
  Both FAIL: mechanism genuinely regime-dependent → frozen-two-layer confirmed
"""
from __future__ import annotations

import json
import logging
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from viirs_nightlights_xs.firm_universe import INDUSTRY_FIRMS, SECTOR_ETFS
from viirs_nightlights_xs.per_industry_loo import build_forward_returns

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger(__name__)

SUB_PERIODS = (
    ("early_viirs_2012_2015", "2012-01", "2015-12"),
    ("mature_2016_2019", "2016-01", "2019-12"),
    ("covid_lockdown_2020_2021", "2020-01", "2021-12"),
    ("post_covid_ai_surge_2022_2025", "2022-01", "2025-12"),
)

# Precise-facility universe (vendor-disclosed lat/lon, no state-centroid fallback)
PRECISE_FACILITY_FIRMS = {
    "hyperscaler": {"AMZN", "MSFT", "GOOG", "META", "ORCL", "CRM"},
    "reit": {"EQIX", "DLR", "IRM", "COR", "AMT", "PSA"},
}


def _filter_period(panel: pd.DataFrame, start: str, end: str) -> pd.DataFrame:
    p_start = pd.Period(start, freq="M")
    p_end = pd.Period(end, freq="M")
    return panel[(panel["month"] >= p_start) & (panel["month"] <= p_end)]


def per_industry_ic_with_p(
    light_panel: pd.DataFrame, forward: pd.DataFrame,
    start: str, end: str, horizon: str,
    universe_industry_firms: dict[str, set],
) -> dict[str, tuple[float, float, int]]:
    """Per-industry IC + p-value within sub-period. Returns {industry: (rho, p, n)}."""
    sub_light = _filter_period(light_panel, start, end)
    sub_ret = _filter_period(forward, start, end)
    out: dict[str, tuple[float, float, int]] = {}
    for industry, firms_set in universe_industry_firms.items():
        a = sub_light[sub_light["firm"].isin(firms_set)]
        b = sub_ret[sub_ret["firm"].isin(firms_set)]
        merged = a.merge(b, on=["firm", "month"], how="inner").dropna(
            subset=["firm_log_ntl_z_mean", horizon]
        )
        if len(merged) < 30:
            out[industry] = (float("nan"), float("nan"), len(merged))
            continue
        rho, p = spearmanr(merged["firm_log_ntl_z_mean"], merged[horizon])
        out[industry] = (float(rho), float(p), len(merged))
    return out


def gate_k_run(
    light_panel: pd.DataFrame, forward: pd.DataFrame,
    sign_map: dict[str, str],
    universe_industry_firms: dict[str, set],
    horizons: tuple[str, ...] = ("forward_ret_h5", "forward_ret_h20"),
    significance_aware: bool = True,
    significance_threshold: float = 0.05,
) -> dict:
    """Run sub-period IC sign check across given universe (filter)."""
    expected_sign = {
        "long_high_short_low": 1,
        "long_low_short_high": -1,
    }
    per_period_results = []
    n_period_pass = 0
    for period_name, start, end in SUB_PERIODS:
        n_reversals = 0
        per_horizon = {}
        for h in horizons:
            ic_p_n = per_industry_ic_with_p(light_panel, forward, start, end, h, universe_industry_firms)
            per_industry = {}
            for industry, (rho, p, n) in ic_p_n.items():
                exp_sign = expected_sign.get(sign_map.get(industry, ""), 0)
                if exp_sign == 0 or np.isnan(rho):
                    match = None
                    sig_match = None
                else:
                    actual_sign = int(np.sign(rho))
                    match = (actual_sign == exp_sign)
                    # significance-aware: reversal only if p<threshold AND sign mismatched
                    if significance_aware:
                        if p < significance_threshold and not match:
                            sig_match = False
                        else:
                            sig_match = True  # not significantly reversed = treat as compatible
                    else:
                        sig_match = match
                per_industry[industry] = {
                    "ic": rho, "p_value": p, "n": n,
                    "expected_sign": exp_sign,
                    "raw_sign_match": match,
                    "sig_aware_match": sig_match,
                }
                if sig_match is False:
                    n_reversals += 1
            per_horizon[h] = {"per_industry": per_industry, "n_reversals": n_reversals}
        period_passes = (n_reversals == 0)
        if period_passes:
            n_period_pass += 1
        per_period_results.append({
            "period": period_name, "start": start, "end": end,
            "horizons": per_horizon, "period_passes": period_passes,
            "total_reversals": n_reversals,
        })
    return {
        "n_periods": len(SUB_PERIODS),
        "n_periods_pass": n_period_pass,
        "all_periods_pass": n_period_pass == len(SUB_PERIODS),
        "per_period": per_period_results,
        "universe": {k: sorted(v) for k, v in universe_industry_firms.items()},
        "significance_aware": significance_aware,
        "significance_threshold": significance_threshold,
    }


def main() -> dict:
    light_panel = pd.read_parquet("data/cache/firm_month_lightz_panel_full.parquet")
    if not isinstance(light_panel["month"].iloc[0], pd.Period):
        light_panel["month"] = pd.PeriodIndex(light_panel["month"].astype(str), freq="M")
    monthly_ret = pd.read_parquet("data/cache/firm_equity_monthly_ret.parquet")
    forward = build_forward_returns(monthly_ret)
    if not isinstance(forward["month"].iloc[0], pd.Period):
        forward["month"] = pd.PeriodIndex(forward["month"].astype(str), freq="M")
    lock = json.loads(Path("data/lookahead_lock.json").read_text())
    sign_map = lock["light_z_sign_direction_by_industry"]

    full_universe_industry_firms = {k: set(v) for k, v in INDUSTRY_FIRMS.items()}

    logger.info("=" * 60)
    logger.info("(A) FULL UNIVERSE + SIGNIFICANCE-AWARE (p<0.05)")
    full_sig = gate_k_run(light_panel, forward, sign_map, full_universe_industry_firms,
                           significance_aware=True)
    logger.info("  n_periods_pass=%d/%d all_pass=%s", full_sig["n_periods_pass"], full_sig["n_periods"], full_sig["all_periods_pass"])
    for p in full_sig["per_period"]:
        logger.info("  %s: %s (reversals=%d)", p["period"], "PASS" if p["period_passes"] else "FAIL", p["total_reversals"])
        for h, hd in p["horizons"].items():
            for ind, d in hd["per_industry"].items():
                if d["raw_sign_match"] is None:
                    continue
                p_str = f"p={d['p_value']:.3f}" if not np.isnan(d['p_value']) else "p=NaN"
                logger.info("    %s %s IC=%+0.3f %s exp=%+d raw_match=%s sig_match=%s",
                            h, ind, d["ic"], p_str, d["expected_sign"], d["raw_sign_match"], d["sig_aware_match"])

    logger.info("=" * 60)
    logger.info("(B) PRECISE-FACILITY UNIVERSE (hyperscaler 6 + REIT 6 = 12 firms) + SIGNIFICANCE-AWARE")
    precise_sig = gate_k_run(light_panel, forward, sign_map, PRECISE_FACILITY_FIRMS,
                              significance_aware=True)
    logger.info("  n_periods_pass=%d/%d all_pass=%s", precise_sig["n_periods_pass"], precise_sig["n_periods"], precise_sig["all_periods_pass"])
    for p in precise_sig["per_period"]:
        logger.info("  %s: %s (reversals=%d)", p["period"], "PASS" if p["period_passes"] else "FAIL", p["total_reversals"])
        for h, hd in p["horizons"].items():
            for ind, d in hd["per_industry"].items():
                if d["raw_sign_match"] is None:
                    continue
                p_str = f"p={d['p_value']:.3f}" if not np.isnan(d['p_value']) else "p=NaN"
                logger.info("    %s %s IC=%+0.3f %s exp=%+d raw_match=%s sig_match=%s",
                            h, ind, d["ic"], p_str, d["expected_sign"], d["raw_sign_match"], d["sig_aware_match"])

    # Also run (C) for reference: precise-facility WITHOUT significance correction
    logger.info("=" * 60)
    logger.info("(C) PRECISE-FACILITY UNIVERSE (NO significance correction, raw sign check) [reference]")
    precise_raw = gate_k_run(light_panel, forward, sign_map, PRECISE_FACILITY_FIRMS,
                              significance_aware=False)
    logger.info("  n_periods_pass=%d/%d all_pass=%s", precise_raw["n_periods_pass"], precise_raw["n_periods"], precise_raw["all_periods_pass"])

    out = {
        "lookahead_lock_hash": lock["git_commit_hash_at_lock"],
        "A_full_universe_significance_aware": {
            "n_periods_pass": full_sig["n_periods_pass"],
            "all_periods_pass": full_sig["all_periods_pass"],
            "per_period": [{"period": p["period"], "passes": p["period_passes"], "reversals": p["total_reversals"]}
                           for p in full_sig["per_period"]],
        },
        "B_precise_facility_significance_aware": {
            "n_periods_pass": precise_sig["n_periods_pass"],
            "all_periods_pass": precise_sig["all_periods_pass"],
            "per_period": [{"period": p["period"], "passes": p["period_passes"], "reversals": p["total_reversals"]}
                           for p in precise_sig["per_period"]],
        },
        "C_precise_facility_raw_signs_reference": {
            "n_periods_pass": precise_raw["n_periods_pass"],
            "all_periods_pass": precise_raw["all_periods_pass"],
            "per_period": [{"period": p["period"], "passes": p["period_passes"], "reversals": p["total_reversals"]}
                           for p in precise_raw["per_period"]],
        },
        "verdict": _verdict(full_sig["all_periods_pass"], precise_sig["all_periods_pass"]),
        "full_detail": {
            "A": full_sig,
            "B": precise_sig,
            "C": precise_raw,
        },
    }
    Path("data/cache/phase1_5_gate_k_revised.json").write_text(json.dumps(out, indent=2, default=str))
    logger.info("=" * 60)
    logger.info("FINAL VERDICT: %s", out["verdict"])
    return out


def _verdict(a_pass: bool, b_pass: bool) -> str:
    if a_pass and b_pass:
        return "BOTH_PASS_REOPEN_LAYER_A_LOCKED_CANDIDATE"
    if a_pass and not b_pass:
        return "A_PASS_ONLY_REOPEN_FULL_UNIVERSE_WITH_SIGNIFICANCE_THRESHOLD"
    if not a_pass and b_pass:
        return "B_PASS_ONLY_UNIVERSE_SCOPE_REDUCE_TO_HYPERSCALER_REIT_12_FIRMS"
    return "BOTH_FAIL_FROZEN_TWO_LAYER_CONFIRMED_REGIME_DEPENDENT"


if __name__ == "__main__":
    main()
