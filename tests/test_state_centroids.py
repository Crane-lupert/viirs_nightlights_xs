"""Tests for state_centroids."""
from viirs_nightlights_xs.state_centroids import STATE_CENTROIDS, get_centroid


def test_50_states_plus_dc_pr():
    assert len(STATE_CENTROIDS) == 52  # 50 + DC + PR


def test_get_centroid_known_states():
    ca = get_centroid("CA")
    assert ca is not None and 30 < ca[0] < 45 and -130 < ca[1] < -110


def test_get_centroid_case_insensitive():
    assert get_centroid("tx") == get_centroid("TX")
    assert get_centroid("Tx") == get_centroid("TX")


def test_get_centroid_unknown_returns_none():
    assert get_centroid("ZZ") is None


def test_va_ashburn_proximity():
    # Virginia centroid should be reasonably close to Ashburn VA
    va = get_centroid("VA")
    ashburn_lat, ashburn_lon = 39.0438, -77.4874
    assert abs(va[0] - ashburn_lat) < 3
    assert abs(va[1] - ashburn_lon) < 3


def test_all_centroids_in_us_range():
    for abbr, (lat, lon) in STATE_CENTROIDS.items():
        # Continental US + Alaska + Hawaii + PR
        assert 15 < lat < 75, f"{abbr} lat out of range"
        assert -180 < lon < -60, f"{abbr} lon out of range"
