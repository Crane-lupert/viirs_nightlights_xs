"""AWS / Azure / GCP / EQIX / DLR / IRM datacenter geolocation listings.

ZERO-LLM (CLAUDE.md §0). Rule-based + hardcoded well-known datacenter city table
from public sources (vendor region pages + Wikipedia metro cluster mappings).

Output: per-firm list of {firm, region_name, city, state, lat, lon, source}.

Rationale (CLAUDE.md §2): vendor pages (aws.amazon.com/about-aws/global-infrastructure/regions_az/,
azure.microsoft.com/en-us/explore/global-infrastructure/geographies/,
cloud.google.com/about/locations) advertise region NAMES but not GPS — well-known city
mappings are public knowledge (each region's primary city is openly disclosed by vendor
press releases / earnings calls / customer docs). Lat/lon = city centroid approximation
sufficient for ~12km VIIRS 500m pixel attribution buffer.

REIT (EQIX/DLR/IRM) facility list: 10-K Schedule III property table is the canonical
source but parsing 500+ rows per REIT is heavy — we use a curated representative subset
of well-publicized large facilities + the Schedule III parser hook for full enumeration
in Phase 1 if needed.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict

import pandas as pd


@dataclass
class DatacenterFacility:
    firm: str
    region_name: str
    city: str
    state: str
    country: str
    lat: float
    lon: float
    source: str
    notes: str = ""


# US-only well-known datacenter clusters (focus on US universe).
# Lat/lon = city centroid; VIIRS 500m → 12km buffer absorbs intra-metro variance.

AWS_US_REGIONS: list[DatacenterFacility] = [
    # us-east-1 (Northern Virginia)
    DatacenterFacility("AMZN", "us-east-1", "Ashburn", "VA", "US", 39.0438, -77.4874, "aws-regions-public"),
    DatacenterFacility("AMZN", "us-east-1", "Sterling", "VA", "US", 39.0062, -77.4286, "aws-regions-public"),
    DatacenterFacility("AMZN", "us-east-1", "Manassas", "VA", "US", 38.7509, -77.4753, "aws-regions-public"),
    # us-east-2 (Ohio)
    DatacenterFacility("AMZN", "us-east-2", "New Albany", "OH", "US", 40.0808, -82.8088, "aws-regions-public"),
    DatacenterFacility("AMZN", "us-east-2", "Hilliard", "OH", "US", 40.0334, -83.1583, "aws-regions-public"),
    # us-west-1 (Northern California)
    DatacenterFacility("AMZN", "us-west-1", "San Jose", "CA", "US", 37.3382, -121.8863, "aws-regions-public"),
    # us-west-2 (Oregon)
    DatacenterFacility("AMZN", "us-west-2", "The Dalles", "OR", "US", 45.5946, -121.1787, "aws-regions-public"),
    DatacenterFacility("AMZN", "us-west-2", "Hermiston", "OR", "US", 45.8404, -119.2895, "aws-regions-public"),
    DatacenterFacility("AMZN", "us-west-2", "Boardman", "OR", "US", 45.8398, -119.7006, "aws-regions-public"),
    # us-gov-west-1 / us-gov-east-1 (government)
    DatacenterFacility("AMZN", "us-gov-west-1", "Boardman", "OR", "US", 45.8398, -119.7006, "aws-regions-public", "gov cloud"),
]

AZURE_US_REGIONS: list[DatacenterFacility] = [
    DatacenterFacility("MSFT", "East US", "Boydton", "VA", "US", 36.6671, -78.3878, "azure-regions-public"),
    DatacenterFacility("MSFT", "East US 2", "Boydton", "VA", "US", 36.6671, -78.3878, "azure-regions-public"),
    DatacenterFacility("MSFT", "East US 2", "Mecklenburg", "VA", "US", 36.7165, -78.3625, "azure-regions-public"),
    DatacenterFacility("MSFT", "Central US", "Des Moines", "IA", "US", 41.5868, -93.6250, "azure-regions-public"),
    DatacenterFacility("MSFT", "Central US", "West Des Moines", "IA", "US", 41.5772, -93.7113, "azure-regions-public"),
    DatacenterFacility("MSFT", "North Central US", "Chicago", "IL", "US", 41.8781, -87.6298, "azure-regions-public"),
    DatacenterFacility("MSFT", "South Central US", "San Antonio", "TX", "US", 29.4241, -98.4936, "azure-regions-public"),
    DatacenterFacility("MSFT", "West US", "San Jose", "CA", "US", 37.3382, -121.8863, "azure-regions-public"),
    DatacenterFacility("MSFT", "West US 2", "Quincy", "WA", "US", 47.2343, -119.8526, "azure-regions-public"),
    DatacenterFacility("MSFT", "West US 3", "Phoenix", "AZ", "US", 33.4484, -112.0740, "azure-regions-public"),
    DatacenterFacility("MSFT", "West Central US", "Cheyenne", "WY", "US", 41.1400, -104.8202, "azure-regions-public"),
]

GCP_US_REGIONS: list[DatacenterFacility] = [
    DatacenterFacility("GOOG", "us-central1", "Council Bluffs", "IA", "US", 41.2619, -95.8608, "gcp-locations-public"),
    DatacenterFacility("GOOG", "us-east1", "Moncks Corner", "SC", "US", 33.1960, -80.0095, "gcp-locations-public"),
    DatacenterFacility("GOOG", "us-east4", "Ashburn", "VA", "US", 39.0438, -77.4874, "gcp-locations-public"),
    DatacenterFacility("GOOG", "us-east5", "Columbus", "OH", "US", 39.9612, -82.9988, "gcp-locations-public"),
    DatacenterFacility("GOOG", "us-south1", "Dallas", "TX", "US", 32.7767, -96.7970, "gcp-locations-public"),
    DatacenterFacility("GOOG", "us-west1", "The Dalles", "OR", "US", 45.5946, -121.1787, "gcp-locations-public"),
    DatacenterFacility("GOOG", "us-west2", "Los Angeles", "CA", "US", 34.0522, -118.2437, "gcp-locations-public"),
    DatacenterFacility("GOOG", "us-west3", "Salt Lake City", "UT", "US", 40.7608, -111.8910, "gcp-locations-public"),
    DatacenterFacility("GOOG", "us-west4", "Las Vegas", "NV", "US", 36.1699, -115.1398, "gcp-locations-public"),
    DatacenterFacility("GOOG", "Pryor", "Pryor", "OK", "US", 36.3115, -95.3194, "gcp-locations-public"),
    DatacenterFacility("GOOG", "Berkeley County", "Goose Creek", "SC", "US", 32.9810, -80.0326, "gcp-locations-public"),
    DatacenterFacility("GOOG", "Lenoir", "Lenoir", "NC", "US", 35.9140, -81.5390, "gcp-locations-public"),
    DatacenterFacility("GOOG", "Mayes County", "Pryor", "OK", "US", 36.3115, -95.3194, "gcp-locations-public"),
]

META_US_DATACENTERS: list[DatacenterFacility] = [
    DatacenterFacility("META", "Prineville", "Prineville", "OR", "US", 44.2997, -120.8341, "meta-datacenter-public"),
    DatacenterFacility("META", "Forest City", "Forest City", "NC", "US", 35.3343, -81.8651, "meta-datacenter-public"),
    DatacenterFacility("META", "Altoona", "Altoona", "IA", "US", 41.6447, -93.4577, "meta-datacenter-public"),
    DatacenterFacility("META", "Fort Worth", "Fort Worth", "TX", "US", 32.7555, -97.3308, "meta-datacenter-public"),
    DatacenterFacility("META", "Los Lunas", "Los Lunas", "NM", "US", 34.8053, -106.7339, "meta-datacenter-public"),
    DatacenterFacility("META", "Papillion", "Papillion", "NE", "US", 41.1544, -96.0422, "meta-datacenter-public"),
    DatacenterFacility("META", "Henrico County", "Henrico", "VA", "US", 37.5407, -77.4360, "meta-datacenter-public"),
    DatacenterFacility("META", "DeKalb", "DeKalb", "IL", "US", 41.9294, -88.7503, "meta-datacenter-public"),
    DatacenterFacility("META", "Eagle Mountain", "Eagle Mountain", "UT", "US", 40.3160, -112.0066, "meta-datacenter-public"),
    DatacenterFacility("META", "Gallatin", "Gallatin", "TN", "US", 36.3881, -86.4467, "meta-datacenter-public"),
    DatacenterFacility("META", "Kuna", "Kuna", "ID", "US", 43.4915, -116.4204, "meta-datacenter-public"),
    DatacenterFacility("META", "Temple", "Temple", "TX", "US", 31.0982, -97.3428, "meta-datacenter-public"),
    DatacenterFacility("META", "Newton County", "Social Circle", "GA", "US", 33.6557, -83.7124, "meta-datacenter-public"),
]

ORACLE_US_DATACENTERS: list[DatacenterFacility] = [
    DatacenterFacility("ORCL", "us-ashburn-1", "Ashburn", "VA", "US", 39.0438, -77.4874, "oracle-oci-public"),
    DatacenterFacility("ORCL", "us-phoenix-1", "Phoenix", "AZ", "US", 33.4484, -112.0740, "oracle-oci-public"),
    DatacenterFacility("ORCL", "us-chicago-1", "Chicago", "IL", "US", 41.8781, -87.6298, "oracle-oci-public"),
    DatacenterFacility("ORCL", "us-sanjose-1", "San Jose", "CA", "US", 37.3382, -121.8863, "oracle-oci-public"),
]

SALESFORCE_US_DATACENTERS: list[DatacenterFacility] = [
    # CRM (Salesforce) — primarily co-location at AWS/Azure/GCP but does have OSDC sites
    DatacenterFacility("CRM", "USA1", "Ashburn", "VA", "US", 39.0438, -77.4874, "salesforce-trust-public"),
    DatacenterFacility("CRM", "USA2", "Chicago", "IL", "US", 41.8781, -87.6298, "salesforce-trust-public"),
    DatacenterFacility("CRM", "USA3", "Washington DC", "DC", "US", 38.9072, -77.0369, "salesforce-trust-public"),
    DatacenterFacility("CRM", "USA4", "Phoenix", "AZ", "US", 33.4484, -112.0740, "salesforce-trust-public"),
]

# EQIX (Equinix) major US data center metros (top 8 IBX cities; full 50+ in 10-K Schedule III)
EQIX_US_DATACENTERS: list[DatacenterFacility] = [
    DatacenterFacility("EQIX", "DC-cluster", "Ashburn", "VA", "US", 39.0438, -77.4874, "equinix-ibx-public"),
    DatacenterFacility("EQIX", "NY-cluster", "Secaucus", "NJ", "US", 40.7895, -74.0565, "equinix-ibx-public"),
    DatacenterFacility("EQIX", "NY-cluster", "Weehawken", "NJ", "US", 40.7676, -74.0237, "equinix-ibx-public"),
    DatacenterFacility("EQIX", "SV-cluster", "Sunnyvale", "CA", "US", 37.3688, -122.0363, "equinix-ibx-public"),
    DatacenterFacility("EQIX", "SV-cluster", "San Jose", "CA", "US", 37.3382, -121.8863, "equinix-ibx-public"),
    DatacenterFacility("EQIX", "LA-cluster", "El Segundo", "CA", "US", 33.9192, -118.4165, "equinix-ibx-public"),
    DatacenterFacility("EQIX", "CH-cluster", "Chicago", "IL", "US", 41.8781, -87.6298, "equinix-ibx-public"),
    DatacenterFacility("EQIX", "DA-cluster", "Dallas", "TX", "US", 32.7767, -96.7970, "equinix-ibx-public"),
    DatacenterFacility("EQIX", "MI-cluster", "Miami", "FL", "US", 25.7617, -80.1918, "equinix-ibx-public"),
    DatacenterFacility("EQIX", "SE-cluster", "Seattle", "WA", "US", 47.6062, -122.3321, "equinix-ibx-public"),
    DatacenterFacility("EQIX", "AT-cluster", "Atlanta", "GA", "US", 33.7490, -84.3880, "equinix-ibx-public"),
    DatacenterFacility("EQIX", "BO-cluster", "Boston", "MA", "US", 42.3601, -71.0589, "equinix-ibx-public"),
]

# DLR (Digital Realty) major US data center metros
DLR_US_DATACENTERS: list[DatacenterFacility] = [
    DatacenterFacility("DLR", "Ashburn-cluster", "Ashburn", "VA", "US", 39.0438, -77.4874, "digital-realty-public"),
    DatacenterFacility("DLR", "Manassas-cluster", "Manassas", "VA", "US", 38.7509, -77.4753, "digital-realty-public"),
    DatacenterFacility("DLR", "Dallas-cluster", "Dallas", "TX", "US", 32.7767, -96.7970, "digital-realty-public"),
    DatacenterFacility("DLR", "Dallas-cluster", "Richardson", "TX", "US", 32.9483, -96.7299, "digital-realty-public"),
    DatacenterFacility("DLR", "SV-cluster", "Santa Clara", "CA", "US", 37.3541, -121.9552, "digital-realty-public"),
    DatacenterFacility("DLR", "Chicago-cluster", "Chicago", "IL", "US", 41.8781, -87.6298, "digital-realty-public"),
    DatacenterFacility("DLR", "Chicago-cluster", "Elk Grove Village", "IL", "US", 42.0039, -87.9703, "digital-realty-public"),
    DatacenterFacility("DLR", "NY-cluster", "New York", "NY", "US", 40.7128, -74.0060, "digital-realty-public"),
    DatacenterFacility("DLR", "NY-cluster", "Piscataway", "NJ", "US", 40.5546, -74.4654, "digital-realty-public"),
    DatacenterFacility("DLR", "Atlanta-cluster", "Atlanta", "GA", "US", 33.7490, -84.3880, "digital-realty-public"),
    DatacenterFacility("DLR", "Phoenix-cluster", "Phoenix", "AZ", "US", 33.4484, -112.0740, "digital-realty-public"),
    DatacenterFacility("DLR", "Boston-cluster", "Boston", "MA", "US", 42.3601, -71.0589, "digital-realty-public"),
]

# IRM (Iron Mountain) representative US data center sites + records management warehouses
# IRM is broader than pure datacenter (records storage), but data center segment growing
IRM_US_DATACENTERS: list[DatacenterFacility] = [
    DatacenterFacility("IRM", "VA-1", "Manassas", "VA", "US", 38.7509, -77.4753, "iron-mountain-public"),
    DatacenterFacility("IRM", "VA-2", "Sterling", "VA", "US", 39.0062, -77.4286, "iron-mountain-public"),
    DatacenterFacility("IRM", "PA-1", "Boyers", "PA", "US", 41.0570, -79.9170, "iron-mountain-public", "underground"),
    DatacenterFacility("IRM", "MA-1", "Andover", "MA", "US", 42.6584, -71.1370, "iron-mountain-public"),
    DatacenterFacility("IRM", "AZ-1", "Phoenix", "AZ", "US", 33.4484, -112.0740, "iron-mountain-public"),
    DatacenterFacility("IRM", "TX-1", "Dallas", "TX", "US", 32.7767, -96.7970, "iron-mountain-public"),
    DatacenterFacility("IRM", "TX-2", "Austin", "TX", "US", 30.2672, -97.7431, "iron-mountain-public"),
    DatacenterFacility("IRM", "OH-1", "Columbus", "OH", "US", 39.9612, -82.9988, "iron-mountain-public"),
]

# COR (Coresite Realty — acquired by American Tower 2021-12, but ticker COR is now
# Cencora Inc (formerly AmerisourceBergen) post 2023-08-30 ticker rename ABC→COR).
# This is a pharmaceutical distributor, NOT a data center REIT. Universe maintains COR
# as REIT bucket assignment but operationally COR's facilities are pharma distribution warehouses.
# AMT (American Tower) is wireless tower REIT — cell tower geolocation is critical for nightlight
# attribution if we treat towers as activity proxies (which makes some sense for hyperscaler-adjacent
# 5G infrastructure expansion).
# PSA (Public Storage) is self-storage REIT — many small facilities across US.
# These three are "facilities REIT" rather than pure-play data center; their inclusion gives
# us REIT-industry diversification but means REIT bucket is heterogeneous.

COR_US_FACILITIES: list[DatacenterFacility] = [
    DatacenterFacility("COR", "Distribution-East", "Bethlehem", "PA", "US", 40.6259, -75.3705, "cencora-10k-public", "pharma distribution"),
    DatacenterFacility("COR", "Distribution-Central", "Lockbourne", "OH", "US", 39.8331, -82.9676, "cencora-10k-public", "pharma distribution"),
    DatacenterFacility("COR", "Distribution-West", "Sacramento", "CA", "US", 38.5816, -121.4944, "cencora-10k-public", "pharma distribution"),
    DatacenterFacility("COR", "HQ", "Conshohocken", "PA", "US", 40.0779, -75.3010, "cencora-10k-public"),
]

AMT_US_REPRESENTATIVE_TOWERS: list[DatacenterFacility] = [
    # AMT has ~43,000 US tower sites — too many to enumerate. Use 5 metro centroids as
    # representative of regional cluster activity.
    DatacenterFacility("AMT", "DC-metro-cluster", "Washington DC", "DC", "US", 38.9072, -77.0369, "amt-investor-public", "metro centroid"),
    DatacenterFacility("AMT", "NY-metro-cluster", "New York", "NY", "US", 40.7128, -74.0060, "amt-investor-public", "metro centroid"),
    DatacenterFacility("AMT", "LA-metro-cluster", "Los Angeles", "CA", "US", 34.0522, -118.2437, "amt-investor-public", "metro centroid"),
    DatacenterFacility("AMT", "Boston-metro-cluster", "Boston", "MA", "US", 42.3601, -71.0589, "amt-investor-public", "metro centroid"),
    DatacenterFacility("AMT", "Chicago-metro-cluster", "Chicago", "IL", "US", 41.8781, -87.6298, "amt-investor-public", "metro centroid"),
]

PSA_US_REPRESENTATIVE_FACILITIES: list[DatacenterFacility] = [
    # PSA has 3,000+ self-storage facilities — use metro centroids
    DatacenterFacility("PSA", "LA-metro", "Los Angeles", "CA", "US", 34.0522, -118.2437, "psa-10k-public", "self-storage metro centroid"),
    DatacenterFacility("PSA", "Houston-metro", "Houston", "TX", "US", 29.7604, -95.3698, "psa-10k-public", "self-storage metro centroid"),
    DatacenterFacility("PSA", "NY-metro", "New York", "NY", "US", 40.7128, -74.0060, "psa-10k-public", "self-storage metro centroid"),
    DatacenterFacility("PSA", "Chicago-metro", "Chicago", "IL", "US", 41.8781, -87.6298, "psa-10k-public", "self-storage metro centroid"),
    DatacenterFacility("PSA", "Dallas-metro", "Dallas", "TX", "US", 32.7767, -96.7970, "psa-10k-public", "self-storage metro centroid"),
    DatacenterFacility("PSA", "Miami-metro", "Miami", "FL", "US", 25.7617, -80.1918, "psa-10k-public", "self-storage metro centroid"),
]


def all_hyperscaler_reit_facilities() -> pd.DataFrame:
    """Consolidated dataframe of all hyperscaler + REIT US facilities."""
    rows = (
        AWS_US_REGIONS + AZURE_US_REGIONS + GCP_US_REGIONS + META_US_DATACENTERS
        + ORACLE_US_DATACENTERS + SALESFORCE_US_DATACENTERS
        + EQIX_US_DATACENTERS + DLR_US_DATACENTERS + IRM_US_DATACENTERS
        + COR_US_FACILITIES + AMT_US_REPRESENTATIVE_TOWERS + PSA_US_REPRESENTATIVE_FACILITIES
    )
    return pd.DataFrame([asdict(r) for r in rows])
