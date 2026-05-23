"""Tests for granger_orthogonality_pre_flight — P0-K5 critical gate."""
import numpy as np
import pandas as pd

from viirs_nightlights_xs.granger_orthogonality_pre_flight import (
    AggregateGrangerResult, FirmGrangerResult, aggregate_judgment, per_firm_granger,
    run_universe_granger,
)


def _mk_random_panel(firm: str, n: int = 50, seed: int = 0) -> tuple[pd.Series, pd.Series]:
    rng = np.random.default_rng(seed)
    idx = pd.period_range("2020-01", periods=n, freq="M")
    a = pd.Series(rng.normal(size=n), index=idx)
    b = pd.Series(rng.normal(size=n), index=idx)
    return a, b


def test_per_firm_granger_insufficient_obs():
    light, ibes = _mk_random_panel("X", n=10)
    r = per_firm_granger("X", light, ibes, max_lag=15)
    assert r.error is not None
    assert "insufficient" in r.error


def test_per_firm_granger_returns_result_for_sufficient_obs():
    light, ibes = _mk_random_panel("X", n=60, seed=1)
    r = per_firm_granger("X", light, ibes, max_lag=15)
    assert r.error is None
    assert r.n_obs >= 60
    assert len(r.forward_f_per_lag) > 0
    assert len(r.reverse_f_per_lag) > 0


def test_forward_dominant_lag_count_basic():
    r = FirmGrangerResult(firm="X", n_obs=60,
                          forward_f_per_lag={1: 2.0, 2: 3.0, 3: 1.5, 5: 2.5, 10: 1.0, 15: 4.0},
                          reverse_f_per_lag={1: 1.0, 2: 1.0, 3: 2.0, 5: 1.0, 10: 1.5, 15: 1.0})
    # forward > reverse at lags 1, 2, 5, 15 = 4 of 6
    assert r.forward_dominant_lag_count() == 4


def test_reverse_significant_at_5pct_true():
    r = FirmGrangerResult(firm="X", n_obs=60,
                          reverse_p_per_lag={1: 0.5, 2: 0.04, 3: 0.3, 5: 0.6})
    assert r.reverse_significant_at_5pct()


def test_reverse_significant_at_5pct_false():
    r = FirmGrangerResult(firm="X", n_obs=60,
                          reverse_p_per_lag={1: 0.5, 2: 0.10, 3: 0.3, 5: 0.6})
    assert not r.reverse_significant_at_5pct()


def test_aggregate_pass_when_forward_dominant_majority_and_reverse_quiet():
    # 10 firms: 8 forward-dominant ≥4/6, 1 reverse-significant
    results = []
    for i in range(8):
        results.append(FirmGrangerResult(
            firm=f"F{i}", n_obs=60,
            forward_f_per_lag={k: 5.0 for k in (1, 2, 3, 5, 10, 15)},
            forward_p_per_lag={k: 0.02 for k in (1, 2, 3, 5, 10, 15)},
            reverse_f_per_lag={k: 0.5 for k in (1, 2, 3, 5, 10, 15)},
            reverse_p_per_lag={k: 0.6 for k in (1, 2, 3, 5, 10, 15)},
        ))
    for i in range(8, 10):
        results.append(FirmGrangerResult(
            firm=f"F{i}", n_obs=60,
            forward_f_per_lag={k: 1.0 for k in (1, 2, 3, 5, 10, 15)},
            forward_p_per_lag={k: 0.5 for k in (1, 2, 3, 5, 10, 15)},
            reverse_f_per_lag={k: 3.0 for k in (1, 2, 3, 5, 10, 15)},
            reverse_p_per_lag={k: 0.04 for k in (1, 2, 3, 5, 10, 15)},
        ))
    agg = aggregate_judgment(results)
    assert agg.forward_dominant_majority == 8
    assert agg.reverse_significant_firms == 2
    assert agg.reverse_significant_pct == 20.0
    assert agg.pass_gate


def test_aggregate_fail_when_reverse_majority_significant():
    # 5 firms with reverse strong (50% > 40% threshold)
    results = []
    for i in range(5):
        results.append(FirmGrangerResult(
            firm=f"F{i}", n_obs=60,
            forward_f_per_lag={k: 5.0 for k in (1, 2, 3, 5, 10, 15)},
            forward_p_per_lag={k: 0.02 for k in (1, 2, 3, 5, 10, 15)},
            reverse_f_per_lag={k: 0.5 for k in (1, 2, 3, 5, 10, 15)},
            reverse_p_per_lag={k: 0.6 for k in (1, 2, 3, 5, 10, 15)},
        ))
    for i in range(5, 10):
        results.append(FirmGrangerResult(
            firm=f"F{i}", n_obs=60,
            forward_f_per_lag={k: 1.0 for k in (1, 2, 3, 5, 10, 15)},
            forward_p_per_lag={k: 0.5 for k in (1, 2, 3, 5, 10, 15)},
            reverse_f_per_lag={k: 3.0 for k in (1, 2, 3, 5, 10, 15)},
            reverse_p_per_lag={k: 0.04 for k in (1, 2, 3, 5, 10, 15)},
        ))
    agg = aggregate_judgment(results)
    # 50% reverse significant > 40% threshold
    assert agg.reverse_significant_pct == 50.0
    assert not agg.pass_gate
    assert "reverse significant" in agg.fail_reason


def test_aggregate_empty_results_fail():
    agg = aggregate_judgment([])
    assert not agg.pass_gate
    assert agg.n_firms_tested == 0


def test_run_universe_granger_returns_per_firm_and_aggregate():
    rng = np.random.default_rng(2)
    months = pd.period_range("2020-01", periods=60, freq="M")
    light_rows, ibes_rows = [], []
    for firm in ["AAA", "BBB", "CCC"]:
        for m in months:
            light_rows.append({"firm": firm, "month": m, "firm_log_ntl_z_mean": rng.normal()})
            if rng.random() < 0.33:  # quarterly-like sparsity
                ibes_rows.append({"firm": firm, "month": m, "revenue_yoy_growth": rng.normal()})
    light_panel = pd.DataFrame(light_rows)
    ibes_panel = pd.DataFrame(ibes_rows)
    results, agg = run_universe_granger(light_panel, ibes_panel, max_lag=10)
    assert len(results) == 3
    assert isinstance(agg, AggregateGrangerResult)
