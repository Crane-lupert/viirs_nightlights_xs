"""Tests for meng_collider_bias_check — P0-K3."""
import numpy as np
import pandas as pd

from viirs_nightlights_xs.meng_collider_bias_check import (
    MengResidualICResult, meng_residual_ic_check, partial_out,
)


def test_partial_out_zero_residual_for_collinear():
    x = pd.Series([1, 2, 3, 4, 5, 6, 7, 8])
    y = 2 * x + 1  # perfect linear
    r = partial_out(y, x)
    assert r.abs().max() < 1e-9


def test_partial_out_returns_nan_for_constant_x():
    x = pd.Series([5.0, 5.0, 5.0, 5.0, 5.0])
    y = pd.Series([1.0, 2.0, 3.0, 4.0, 5.0])
    r = partial_out(y, x)
    assert r.isna().all()


def test_meng_check_insufficient_obs_fails():
    light = pd.DataFrame([{"firm": "A", "month": pd.Period("2024-01", freq="M"), "light_z": 1.0}])
    ret = pd.DataFrame([{"firm": "A", "month": pd.Period("2024-01", freq="M"), "forward_ret": 0.01}])
    gdp = pd.DataFrame([{"firm": "A", "year": 2024, "county_gdp_proxy": 1000.0}])
    r = meng_residual_ic_check(light, ret, gdp)
    assert not r.pass_gate
    assert "insufficient" in r.note


def test_meng_check_passes_with_strong_signal():
    rng = np.random.default_rng(42)
    n = 100
    light = rng.normal(size=n)
    ret = 0.5 * light + rng.normal(scale=0.1, size=n)  # strong signal
    gdp = rng.normal(size=n)  # uncorrelated control
    months = [pd.Period(f"2020-{((i % 12) + 1):02d}", freq="M") for i in range(n)]
    firms = [f"F{i // 12}" for i in range(n)]
    light_df = pd.DataFrame({"firm": firms, "month": months, "light_z": light})
    ret_df = pd.DataFrame({"firm": firms, "month": months, "forward_ret": ret})
    years = sorted({m.year for m in months})
    gdp_rows = []
    for f in set(firms):
        for y in years:
            gdp_rows.append({"firm": f, "year": y, "county_gdp_proxy": rng.normal()})
    gdp_df = pd.DataFrame(gdp_rows)
    r = meng_residual_ic_check(light_df, ret_df, gdp_df, threshold=0.03)
    assert r.pass_gate
    assert r.raw_ic > 0.03


def test_meng_check_returns_dataclass():
    light = pd.DataFrame({"firm": ["A"], "month": [pd.Period("2024-01", freq="M")], "light_z": [1.0]})
    ret = pd.DataFrame({"firm": ["A"], "month": [pd.Period("2024-01", freq="M")], "forward_ret": [0.01]})
    gdp = pd.DataFrame({"firm": ["A"], "year": [2024], "county_gdp_proxy": [1000.0]})
    r = meng_residual_ic_check(light, ret, gdp)
    assert isinstance(r, MengResidualICResult)
