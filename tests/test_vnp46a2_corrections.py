"""Tests for vnp46a2_corrections — quality filter + log-z-score."""
import numpy as np
import pandas as pd

from viirs_nightlights_xs.vnp46a2_corrections import (
    apply_quality_filter, firm_level_rollup, log_ntl_z_score,
)


def _mk(n_months=24, n_facilities=2, firm="AMZN"):
    months = [pd.Period(f"2023-{((i % 12) + 1):02d}", freq="M") for i in range(n_months)]
    rows = []
    for f in range(n_facilities):
        for i, m in enumerate(months):
            rows.append({
                "firm": firm, "facility_id": f"F{f}",
                "month": m,
                "ntl_mean": 10 + i * 0.5 + f * 5,
                "quality_mean": 0.1 if i % 2 == 0 else 0.6,  # alternate high-low quality
            })
    return pd.DataFrame(rows)


def test_quality_filter_drops_high_qf():
    df = _mk(n_months=24, n_facilities=2)
    before = len(df)
    out = apply_quality_filter(df, max_qf_mean=0.5)
    # half had qf=0.6 -> dropped
    assert len(out) < before
    assert (out["quality_mean"] <= 0.5).all()


def test_quality_filter_keeps_low_qf():
    df = _mk(n_months=12)
    df["quality_mean"] = 0.0  # all clean
    out = apply_quality_filter(df, max_qf_mean=0.5)
    assert len(out) == len(df)


def test_log_ntl_z_score_zero_when_constant():
    df = _mk(n_months=24, n_facilities=1)
    df["ntl_mean"] = 50.0  # constant -> std=0 -> z NaN
    out = log_ntl_z_score(df)
    assert out["log_ntl_z"].isna().all()


def test_log_ntl_z_score_nonzero_on_varying():
    rng = np.random.default_rng(0)
    df = _mk(n_months=24, n_facilities=1)
    df["ntl_mean"] = 10 + rng.normal(scale=5, size=len(df))
    out = log_ntl_z_score(df, rolling_months=6)
    # at least some non-NaN z values
    assert out["log_ntl_z"].notna().sum() > 0
    assert out["log_ntl_z"].abs().max() < 10  # reasonable scale


def test_firm_level_rollup_aggregates_facilities():
    df = _mk(n_months=12, n_facilities=3, firm="AMZN")
    z = log_ntl_z_score(df, rolling_months=3)
    rolled = firm_level_rollup(z)
    # 12 months × 1 firm = 12 rows
    assert len(rolled) == 12
    assert (rolled["n_facilities"] == 3).all()
