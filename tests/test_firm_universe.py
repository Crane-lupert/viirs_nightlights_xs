"""Tests for firm_universe — universe lock invariants."""
from viirs_nightlights_xs.firm_universe import (
    BONFERRONI_K_PRIMARY, BONFERRONI_K_RELAX, CRITICAL_T_PRIMARY, CRITICAL_T_RELAX,
    INDUSTRY_FIRMS, SECTOR_ETFS, SECTOR_ETF_HEDGE, TECH_CAPEX_BASELINE_ETFS,
    all_firms, ticker_to_industry, universe_size,
)


def test_universe_size_30():
    assert universe_size() == 30


def test_five_industries():
    assert len(INDUSTRY_FIRMS) == 5
    assert set(INDUSTRY_FIRMS) == {"steel", "retail", "reit", "hyperscaler", "logistics"}


def test_six_firms_per_industry():
    for industry, firms in INDUSTRY_FIRMS.items():
        assert len(firms) == 6, f"{industry} has {len(firms)} firms"


def test_no_x_ticker_delisted():
    flat = {t for firms in INDUSTRY_FIRMS.values() for t in firms}
    assert "X" not in flat, "X (US Steel) is delisted 2025-06-18, must not be in universe"


def test_steel_industry_correct():
    assert INDUSTRY_FIRMS["steel"] == ("NUE", "STLD", "CLF", "CMC", "WOR", "CRS")


def test_hyperscaler_includes_oracle_salesforce():
    assert "ORCL" in INDUSTRY_FIRMS["hyperscaler"]
    assert "CRM" in INDUSTRY_FIRMS["hyperscaler"]


def test_sector_etf_hedge_4_distinct():
    assert set(SECTOR_ETFS) == {"XLI", "XLY", "XLK", "XLB"}


def test_sector_etf_hedge_mapping():
    assert SECTOR_ETF_HEDGE["steel"] == "XLB"
    assert SECTOR_ETF_HEDGE["retail"] == "XLY"
    assert SECTOR_ETF_HEDGE["hyperscaler"] == "XLK"
    assert SECTOR_ETF_HEDGE["logistics"] == "XLI"


def test_tech_capex_baseline_etfs():
    assert SECTOR_ETFS != TECH_CAPEX_BASELINE_ETFS
    assert "QQQ" in TECH_CAPEX_BASELINE_ETFS


def test_bonferroni_k_50_25():
    # CLAUDE.md §1.17: 5 industry × 5 light-Δ × 2 hedge = 50 (primary), 5 × 5 = 25 (relax)
    assert BONFERRONI_K_PRIMARY == 50
    assert BONFERRONI_K_RELAX == 25


def test_critical_t_primary_relax():
    assert CRITICAL_T_PRIMARY > CRITICAL_T_RELAX
    assert 3.0 < CRITICAL_T_PRIMARY < 3.2  # Bonferroni-50 critical t
    assert 2.9 < CRITICAL_T_RELAX < 3.0


def test_ticker_to_industry_lookup():
    assert ticker_to_industry("NUE") == "steel"
    assert ticker_to_industry("MSFT") == "hyperscaler"
    assert ticker_to_industry("FDX") == "logistics"
    assert ticker_to_industry("NOT_A_TICKER") is None


def test_all_firms_size():
    firms = all_firms()
    assert len(firms) == 30
    assert all(hasattr(f, "ticker") and hasattr(f, "industry") and hasattr(f, "sector_etf") for f in firms)
