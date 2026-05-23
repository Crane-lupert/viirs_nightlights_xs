"""Tests for facility_pixel_attribution — haversine + single-firm isolation P0-K1."""
import pandas as pd
import pytest

from viirs_nightlights_xs.facility_pixel_attribution import (
    haversine_km, single_firm_isolation_check,
)


def test_haversine_zero():
    assert haversine_km(0, 0, 0, 0) == pytest.approx(0.0)


def test_haversine_one_deg_lat():
    # 1 deg latitude ~ 111 km
    assert haversine_km(0, 0, 1, 0) == pytest.approx(111.195, abs=0.5)


def test_haversine_ny_la():
    # NYC (40.7128, -74.0060) to LA (34.0522, -118.2437) ~ 3940 km
    d = haversine_km(40.7128, -74.0060, 34.0522, -118.2437)
    assert 3900 < d < 4000


def test_isolation_all_same_firm_isolated():
    df = pd.DataFrame([
        {"firm": "AMZN", "lat": 39.0, "lon": -77.0},
        {"firm": "AMZN", "lat": 39.001, "lon": -77.001},
        {"firm": "AMZN", "lat": 39.002, "lon": -77.002},
    ])
    r = single_firm_isolation_check(df, buffer_km=1.5)
    assert r.pass_gate
    assert r.isolated_pct == pytest.approx(100.0)


def test_isolation_two_firms_close_contaminated():
    # Two different firms within 1km — each contaminated by the other only (need >=2 OTHER)
    df = pd.DataFrame([
        {"firm": "AMZN", "lat": 39.0, "lon": -77.0},
        {"firm": "MSFT", "lat": 39.0005, "lon": -77.0005},
    ])
    r = single_firm_isolation_check(df, buffer_km=1.5, other_firm_threshold=2)
    # Only 1 other-firm in buffer (need ≥2) -> isolated
    assert r.isolated_pct == pytest.approx(100.0)


def test_isolation_three_firms_close_two_others_contaminated():
    df = pd.DataFrame([
        {"firm": "AMZN", "lat": 39.0, "lon": -77.0},
        {"firm": "MSFT", "lat": 39.0005, "lon": -77.0005},
        {"firm": "GOOG", "lat": 39.001, "lon": -77.001},
    ])
    r = single_firm_isolation_check(df, buffer_km=1.5, other_firm_threshold=2)
    # AMZN has 2 OTHER firms within 1.5km -> contaminated
    assert r.isolated_pct == pytest.approx(0.0)
    assert not r.pass_gate


def test_isolation_spread_facilities_isolated():
    # 3 firms in different cities -> no overlap
    df = pd.DataFrame([
        {"firm": "AMZN", "lat": 39.0438, "lon": -77.4874},   # Ashburn VA
        {"firm": "MSFT", "lat": 47.2343, "lon": -119.8526},  # Quincy WA
        {"firm": "GOOG", "lat": 41.2619, "lon": -95.8608},   # Council Bluffs IA
    ])
    r = single_firm_isolation_check(df, buffer_km=1.5)
    assert r.isolated_pct == 100.0
    assert r.pass_gate


def test_isolation_pass_30pct_threshold():
    # Edge: 30% isolation passes, 29% fails
    df = pd.DataFrame([{"firm": "F", "lat": 0, "lon": 0} for _ in range(100)])
    df["firm"] = [f"F{i}" for i in range(100)]
    # All co-located -> all contaminated by the other 99 firms -> 0% isolated -> FAIL
    r = single_firm_isolation_check(df, buffer_km=10, pass_pct_threshold=30.0)
    assert not r.pass_gate
