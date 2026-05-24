"""Phase 2 Layer D + Gate K Phase 2 reconfirm + Gate L latency + Gate M cost + WF 3-fold CV.

Uses post-2016 sample window (Path 2 amendment). Final outcome determination.
"""
from __future__ import annotations

import json
import logging
from pathlib import Path

import pandas as pd

from viirs_nightlights_xs.ff5_loader import merged_factors
from viirs_nightlights_xs.firm_universe import SECTOR_ETFS, TECH_CAPEX_BASELINE_ETFS
from viirs_nightlights_xs.gate_l_latency import gate_l_latency_sweep
from viirs_nightlights_xs.gate_m_cost import gate_m_cost_check
from viirs_nightlights_xs.layer_d import (
    ANNUAL_COST_BP, build_layer_d_factor_panel, build_long_short_portfolio,
    layer_d_baseline_regression,
)
from viirs_nightlights_xs.per_industry_loo import build_forward_returns
from viirs_nightlights_xs.walk_forward_cv import walk_forward_3_fold

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger(__name__)

SAMPLE_START = pd.Period("2016-01", freq="M")


def main() -> dict:
    # Load post-2016 sample data
    decile_panel = pd.read_parquet("data/cache/decile_panel_full.parquet")
    if not isinstance(decile_panel["month"].iloc[0], pd.Period):
        decile_panel["month"] = pd.PeriodIndex(decile_panel["month"].astype(str), freq="M")
    decile_post = decile_panel[decile_panel["month"] >= SAMPLE_START]

    monthly_ret = pd.read_parquet("data/cache/firm_equity_monthly_ret.parquet")
    forward = build_forward_returns(monthly_ret)
    if not isinstance(forward["month"].iloc[0], pd.Period):
        forward["month"] = pd.PeriodIndex(forward["month"].astype(str), freq="M")
    forward_post = forward[forward["month"] >= SAMPLE_START]

    # Load lookahead lock v2
    lock_v2 = json.loads(Path("data/lookahead_lock_v2_path2.json").read_text())
    sign_map = lock_v2["light_z_sign_direction_by_industry"]
    logger.info("loaded lookahead lock v2 hash=%s sign_map=%s",
                lock_v2["git_commit_hash_at_lock"], sign_map)

    # Build factor panel for Layer D regression
    ff5_mom = merged_factors()
    ff5_mom_post = ff5_mom[ff5_mom["month"] >= SAMPLE_START]
    sector_etf_panel = monthly_ret[[c for c in monthly_ret.columns if c in SECTOR_ETFS]]
    sector_etf_post = sector_etf_panel[sector_etf_panel.index >= SAMPLE_START]
    tech_panel = monthly_ret[[c for c in monthly_ret.columns if c in TECH_CAPEX_BASELINE_ETFS]]
    tech_post = tech_panel[tech_panel.index >= SAMPLE_START]
    factor_panel = build_layer_d_factor_panel(ff5_mom_post, sector_etf_post, tech_post)
    logger.info("Layer D factor panel: %d months × %d factors", len(factor_panel), len(factor_panel.columns))

    horizons = ("forward_ret_h5", "forward_ret_h10", "forward_ret_h20", "forward_ret_h30")

    full_report: dict = {
        "phase": 2, "sample_window": "2016-01 to 2025-12",
        "lookahead_lock_v2_hash": lock_v2["git_commit_hash_at_lock"],
        "sign_map": sign_map,
        "horizons": {},
        "gate_l_latency": {},
        "wf_3_fold_cv": {},
    }

    # Layer D + Gate M per horizon
    for h in horizons:
        logger.info("=" * 60)
        logger.info("LAYER D regression at horizon %s", h)
        ls = build_long_short_portfolio(decile_post, forward_post, sign_map, horizon_col=h)
        logger.info("  L/S monthly: %d months, gross_mean=%.5f, gross_std=%.5f",
                    ls.n_months, ls.ls_monthly.mean(), ls.ls_monthly.std(ddof=1))
        ld = layer_d_baseline_regression(ls.ls_monthly, factor_panel, horizon_col=h)
        logger.info("  alpha_monthly=%.5f (t=%.2f, p=%.4f)", ld.alpha_monthly, ld.alpha_t_stat, ld.alpha_p_value)
        logger.info("  gross Sharpe=%.3f, net Sharpe (after %dbp annual)=%.3f, R²=%.3f",
                    ld.gross_sharpe_annual, ANNUAL_COST_BP, ld.net_sharpe_annual, ld.baseline_r_squared)
        logger.info("  PASS alpha_t≥3: %s, PASS net_sharpe≥0.30: %s",
                    ld.pass_alpha_t_3plus, ld.pass_net_sharpe_0_30)
        # Gate M
        gm = gate_m_cost_check(ld.alpha_monthly)
        logger.info("  Gate M: gross_alpha_annual=%.4f / annual_cost=%.4f = ratio=%.2f (need≥2): %s",
                    gm.gross_alpha_annual, gm.annual_cost, gm.ratio, "PASS" if gm.pass_gate else "FAIL")
        full_report["horizons"][h] = {
            "n_months": ld.n_months,
            "gross_mean_monthly": ld.gross_mean_monthly,
            "gross_sharpe_annual": ld.gross_sharpe_annual,
            "alpha_monthly": ld.alpha_monthly,
            "alpha_t_stat": ld.alpha_t_stat,
            "alpha_p_value": ld.alpha_p_value,
            "net_sharpe_annual": ld.net_sharpe_annual,
            "baseline_r_squared": ld.baseline_r_squared,
            "pass_alpha_t_3plus": ld.pass_alpha_t_3plus,
            "pass_net_sharpe_0_30": ld.pass_net_sharpe_0_30,
            "gate_m": {
                "gross_alpha_annual": gm.gross_alpha_annual, "annual_cost": gm.annual_cost,
                "ratio": gm.ratio, "pass": gm.pass_gate,
            },
            "beta_per_factor": ld.beta_per_factor,
        }

    # Gate L latency at primary horizon h5
    logger.info("=" * 60)
    logger.info("GATE L nightlight latency sweep (h5 horizon)")
    gl = gate_l_latency_sweep(decile_post, forward_post, sign_map, horizon_col="forward_ret_h5")
    logger.info("  shift Sharpes: %s", {k: f"{v:.3f}" if not pd.isna(v) else "NaN" for k, v in gl.shift_sharpes.items()})
    logger.info("  shift_1=%.3f, min_ratio_vs_shift1=%.3f (need≥0.5): %s",
                gl.shift_1_sharpe, gl.min_ratio_vs_shift_1, "PASS" if gl.pass_gate else "FAIL")
    full_report["gate_l_latency"] = {
        "shift_sharpes": {k: v for k, v in gl.shift_sharpes.items()},
        "shift_1_sharpe": gl.shift_1_sharpe,
        "min_ratio_vs_shift_1": gl.min_ratio_vs_shift_1,
        "pass": gl.pass_gate,
    }

    # Walk-forward 3-fold CV (h5)
    logger.info("=" * 60)
    logger.info("WALK-FORWARD 3-fold CV (h5 horizon)")
    wf = walk_forward_3_fold(decile_post, forward_post, sign_map, horizon_col="forward_ret_h5")
    for fr in wf.fold_results:
        logger.info("  fold %s (%s to %s, n=%d): gross_sharpe=%.3f net_sharpe=%.3f",
                    fr.fold_name, fr.start, fr.end, fr.n_months, fr.gross_sharpe, fr.net_sharpe)
    logger.info("  positive net Sharpe in %d/%d folds (need≥2): %s",
                wf.n_folds_positive_net_sharpe, wf.n_folds, "PASS" if wf.pass_gate else "FAIL")
    full_report["wf_3_fold_cv"] = {
        "n_folds": wf.n_folds,
        "n_folds_positive_net_sharpe": wf.n_folds_positive_net_sharpe,
        "folds": [{"name": f.fold_name, "start": f.start, "end": f.end, "n_months": f.n_months,
                   "gross_sharpe": f.gross_sharpe, "net_sharpe": f.net_sharpe}
                  for f in wf.fold_results],
        "pass": wf.pass_gate,
    }

    # OVERALL Phase 2 gate aggregate
    any_horizon_net_sharpe_pass = any(full_report["horizons"][h]["pass_net_sharpe_0_30"] for h in horizons)
    any_horizon_gate_m_pass = any(full_report["horizons"][h]["gate_m"]["pass"] for h in horizons)
    overall = {
        "any_horizon_net_sharpe_0_30_pass": any_horizon_net_sharpe_pass,
        "any_horizon_gate_m_pass": any_horizon_gate_m_pass,
        "gate_l_latency_pass": gl.pass_gate,
        "wf_3fold_cv_pass": wf.pass_gate,
        "phase_2_aggregate_pass": any_horizon_net_sharpe_pass and gl.pass_gate and wf.pass_gate,
    }
    logger.info("=" * 60)
    logger.info("PHASE 2 AGGREGATE: %s", overall)
    full_report["phase_2_aggregate"] = overall

    out = Path("data/cache/phase2_layer_d_path2.json")
    out.write_text(json.dumps(full_report, indent=2, default=str))
    logger.info("results -> %s", out)
    return full_report


if __name__ == "__main__":
    main()
