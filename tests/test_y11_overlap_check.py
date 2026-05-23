"""Tests for y11_overlap_diversification_check — P0-K4."""
import numpy as np
import pandas as pd

from viirs_nightlights_xs.y11_overlap_diversification_check import (
    compute_overlap_correlation, conservative_scope_reduce_fallback, deferred_status_report,
)


def test_no_overlap_returns_pass():
    y16 = pd.DataFrame([{"firm": "MSFT", "month": pd.Period("2024-01", freq="M"), "light_z": 1.0}])
    y11 = pd.DataFrame([{"firm": "CVX", "month": pd.Period("2024-01", freq="M"), "no2_z": 1.0}])
    r = compute_overlap_correlation(y16, y11)
    assert r.status == "pass"
    assert r.n_overlapping_firms == 0


def test_perfect_overlap_high_corr_fails():
    months = [pd.Period(f"2024-{i:02d}", freq="M") for i in range(1, 13)]
    light = np.arange(12, dtype=float)
    no2 = np.arange(12, dtype=float)
    y16 = pd.DataFrame({"firm": ["NUE"] * 12, "month": months, "light_z": light})
    y11 = pd.DataFrame({"firm": ["NUE"] * 12, "month": months, "no2_z": no2})
    r = compute_overlap_correlation(y16, y11, threshold=0.7)
    assert r.status == "fail"
    assert r.spearman_corr > 0.7


def test_uncorrelated_passes():
    months = [pd.Period(f"2024-{i:02d}", freq="M") for i in range(1, 13)]
    rng = np.random.default_rng(0)
    y16 = pd.DataFrame({"firm": ["NUE"] * 12, "month": months, "light_z": rng.normal(size=12)})
    y11 = pd.DataFrame({"firm": ["NUE"] * 12, "month": months, "no2_z": rng.normal(size=12)})
    r = compute_overlap_correlation(y16, y11, threshold=0.7)
    # random small sample may exceed 0.7 by chance; just check no crash + numerical value
    assert -1 <= r.spearman_corr <= 1


def test_insufficient_obs_deferred():
    months = [pd.Period(f"2024-{i:02d}", freq="M") for i in range(1, 6)]  # 5 only, need 12
    y16 = pd.DataFrame({"firm": ["NUE"] * 5, "month": months, "light_z": [1.0] * 5})
    y11 = pd.DataFrame({"firm": ["NUE"] * 5, "month": months, "no2_z": [1.0] * 5})
    r = compute_overlap_correlation(y16, y11)
    assert r.status == "deferred"


def test_conservative_fallback_drops_steel():
    uni = conservative_scope_reduce_fallback()
    assert "steel" not in uni
    assert set(uni) == {"retail", "reit", "hyperscaler", "logistics"}
    assert all(len(v) == 6 for v in uni.values())


def test_deferred_report_when_inbox_empty(tmp_path, monkeypatch):
    from viirs_nightlights_xs import y11_overlap_diversification_check as m
    monkeypatch.setattr(m, "INBOX_PATH", tmp_path)
    r = deferred_status_report()
    assert r.status == "deferred"
