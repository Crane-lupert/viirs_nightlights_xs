"""Tests for datacenter_hyperscaler_listings."""
from viirs_nightlights_xs.datacenter_hyperscaler_listings import (
    AWS_US_REGIONS, AZURE_US_REGIONS, DLR_US_DATACENTERS, EQIX_US_DATACENTERS,
    GCP_US_REGIONS, META_US_DATACENTERS, all_hyperscaler_reit_facilities,
)


def test_aws_has_us_east_1_ashburn():
    ashburn = [r for r in AWS_US_REGIONS if r.city == "Ashburn"]
    assert len(ashburn) >= 1
    assert all(r.firm == "AMZN" for r in ashburn)


def test_azure_has_quincy_wa():
    quincy = [r for r in AZURE_US_REGIONS if r.city == "Quincy" and r.state == "WA"]
    assert len(quincy) >= 1
    assert all(r.firm == "MSFT" for r in quincy)


def test_gcp_has_council_bluffs():
    cb = [r for r in GCP_US_REGIONS if r.city == "Council Bluffs"]
    assert len(cb) >= 1
    assert all(r.firm == "GOOG" for r in cb)


def test_meta_facilities_no_duplicates():
    cities = [(r.city, r.state) for r in META_US_DATACENTERS]
    assert len(cities) == len(set(cities)), "Meta dc duplicates"


def test_eqix_top_metros_present():
    cities = {r.city for r in EQIX_US_DATACENTERS}
    assert "Ashburn" in cities
    assert "Chicago" in cities
    assert "Dallas" in cities


def test_dlr_ashburn_dallas_present():
    cities = {r.city for r in DLR_US_DATACENTERS}
    assert "Ashburn" in cities
    assert "Dallas" in cities


def test_all_facilities_combined_nonzero():
    df = all_hyperscaler_reit_facilities()
    assert len(df) > 50
    firms = set(df["firm"].unique())
    assert {"AMZN", "MSFT", "GOOG", "META", "EQIX", "DLR"} <= firms


def test_facility_lat_lon_valid_ranges():
    df = all_hyperscaler_reit_facilities()
    assert df["lat"].between(15, 50).all()  # US lat range
    assert df["lon"].between(-130, -60).all()  # US lon range
