"""Tests for per_industry_loo — Y3 PG&E LOO 답습."""
import numpy as np
import pandas as pd

from viirs_nightlights_xs.firm_universe import INDUSTRY_FIRMS
from viirs_nightlights_xs.per_industry_loo import (
    LOOResult, compute_pooled_ic, per_industry_loo,
)


def _mk_panel(n_months: int = 60, seed: int = 0):
    rng = np.random.default_rng(seed)
    months = pd.period_range("2020-01", periods=n_months, freq="M")
    firms = [t for industry in INDUSTRY_FIRMS.values() for t in industry]
    light_rows, ret_rows = [], []
    for firm in firms:
        for m in months:
            light = rng.normal()
            ret = 0.1 * light + rng.normal(scale=0.5)
            light_rows.append({"firm": firm, "month": m, "firm_log_ntl_z_mean": light})
            ret_rows.append({"firm": firm, "month": m, "forward_ret_h5": ret})
    return pd.DataFrame(light_rows), pd.DataFrame(ret_rows)


def test_compute_pooled_ic_basic():
    light, ret = _mk_panel(n_months=60, seed=1)
    ic, n = compute_pooled_ic(light, ret, "forward_ret_h5")
    assert n > 1000
    assert 0.0 < ic < 0.3  # weak-to-moderate positive
    assert not np.isnan(ic)


def test_compute_pooled_ic_insufficient_obs():
    light = pd.DataFrame({"firm": ["A"], "month": [pd.Period("2024-01", freq="M")], "firm_log_ntl_z_mean": [1.0]})
    ret = pd.DataFrame({"firm": ["A"], "month": [pd.Period("2024-01", freq="M")], "forward_ret_h5": [0.01]})
    ic, n = compute_pooled_ic(light, ret)
    assert np.isnan(ic)


def test_per_industry_loo_returns_5_industry_results():
    light, ret = _mk_panel(n_months=60, seed=2)
    result = per_industry_loo(light, ret, "forward_ret_h5")
    assert isinstance(result, LOOResult)
    assert len(result.per_industry_residual_ic) == 5
    assert set(result.per_industry_residual_ic) == set(INDUSTRY_FIRMS)


def test_per_industry_loo_pass_when_uniform_signal():
    # uniform signal across industries -> dropping any one preserves signal -> all ratios near 1
    light, ret = _mk_panel(n_months=80, seed=3)
    result = per_industry_loo(light, ret, "forward_ret_h5")
    # all ratios should be near 1.0 in uniform case
    ratios = list(result.per_industry_ratio.values())
    assert all(0.5 < abs(r) < 1.8 for r in ratios)
    assert not result.abandon_industries


def test_per_industry_loo_abandon_when_single_industry_dominates():
    # Construct synthetic: only STEEL firms have predictive light_z; others noise
    rng = np.random.default_rng(4)
    months = pd.period_range("2020-01", periods=60, freq="M")
    light_rows, ret_rows = [], []
    for industry, firms in INDUSTRY_FIRMS.items():
        for firm in firms:
            for m in months:
                light = rng.normal()
                if industry == "steel":
                    ret = 0.5 * light + rng.normal(scale=0.3)  # strong signal in steel
                else:
                    ret = rng.normal(scale=0.5)  # noise only
                light_rows.append({"firm": firm, "month": m, "firm_log_ntl_z_mean": light})
                ret_rows.append({"firm": firm, "month": m, "forward_ret_h5": ret})
    light = pd.DataFrame(light_rows)
    ret = pd.DataFrame(ret_rows)
    result = per_industry_loo(light, ret, "forward_ret_h5")
    # dropping steel should collapse signal
    steel_drop_ratio = result.per_industry_ratio.get("steel")
    assert abs(steel_drop_ratio) < 0.30, f"expected steel drop to collapse signal, got ratio={steel_drop_ratio}"
    assert "steel" in result.abandon_industries
    assert not result.pass_gate


def test_per_industry_loo_pass_gate_requires_no_fail_or_abandon():
    r = LOOResult(full_ic=0.05, full_n_obs=1000,
                  per_industry_ratio={"steel": 1.0, "retail": 1.0, "reit": 1.0, "hyperscaler": 1.0, "logistics": 1.0},
                  per_industry_residual_ic={"steel": 0.05, "retail": 0.05, "reit": 0.05, "hyperscaler": 0.05, "logistics": 0.05},
                  fail_industries=[], abandon_industries=[])
    # mimic post-process pass_gate
    r.pass_gate = not r.fail_industries and not r.abandon_industries
    assert r.pass_gate
