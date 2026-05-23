"""Tests for pair_sufficiency — Y3 sibling + Bonferroni-50 cell construction."""
import pandas as pd

from viirs_nightlights_xs.pair_sufficiency import (
    enumerate_cells_bonferroni_25, enumerate_cells_bonferroni_50,
    overall_sufficiency_summary, pair_sufficiency_per_cell, y3_sibling_check,
)


def test_enumerate_cells_50():
    cells = enumerate_cells_bonferroni_50()
    assert len(cells) == 50
    ids = {c.cell_id for c in cells}
    assert len(ids) == 50


def test_enumerate_cells_25():
    cells = enumerate_cells_bonferroni_25()
    assert len(cells) == 25
    assert all(c.hedge_type == "sector_etf_hedged" for c in cells)


def test_y3_sibling_pass_when_ge_5_industries_3_plus():
    from viirs_nightlights_xs.firm_universe import INDUSTRY_FIRMS
    # Cover 5 firms in each of 3 industries
    covered: set[str] = set()
    for ind in list(INDUSTRY_FIRMS)[:3]:
        covered.update(INDUSTRY_FIRMS[ind][:5])
    uni = [t for firms in INDUSTRY_FIRMS.values() for t in firms]
    fdb = pd.DataFrame()
    r = y3_sibling_check(fdb, uni, covered_firms_override=covered)
    assert r.industries_with_ge_5_firms == 3
    assert r.pass_y3_sibling


def test_y3_sibling_fail_when_lt_3_industries_at_5():
    from viirs_nightlights_xs.firm_universe import INDUSTRY_FIRMS
    covered = set(list(INDUSTRY_FIRMS.values())[0][:5])  # only 1 industry covered
    uni = [t for firms in INDUSTRY_FIRMS.values() for t in firms]
    fdb = pd.DataFrame()
    r = y3_sibling_check(fdb, uni, covered_firms_override=covered)
    assert r.industries_with_ge_5_firms == 1
    assert not r.pass_y3_sibling


def test_y3_min_universe_30_strict():
    from viirs_nightlights_xs.firm_universe import INDUSTRY_FIRMS
    uni = [t for firms in INDUSTRY_FIRMS.values() for t in firms]
    covered = set(uni)  # all 30
    r = y3_sibling_check(pd.DataFrame(), uni, covered_firms_override=covered)
    assert r.pass_min_universe_30


def test_pair_sufficiency_min_20_pass():
    from viirs_nightlights_xs.firm_universe import INDUSTRY_FIRMS
    # 6 firms × 30 months = 180 obs per industry; per tier ~36 -> pass min 20
    rows = [
        {"firm": f, "month": pd.Period(f"2024-{i:02d}", freq="M")}
        for f in INDUSTRY_FIRMS["steel"]
        for i in range(1, 13)
    ] * 3  # ~216 obs per industry
    panel = pd.DataFrame(rows)
    cells = enumerate_cells_bonferroni_50()
    df = pair_sufficiency_per_cell(panel, [c for c in cells if c.industry == "steel"], min_obs=20)
    assert df["pass_min_20"].all()


def test_overall_sufficiency_summary():
    df = pd.DataFrame([{"pass_min_20": True}, {"pass_min_20": True}, {"pass_min_20": False}])
    s = overall_sufficiency_summary(df, bonferroni_k=3)
    assert s["n_cells_total"] == 3
    assert s["n_cells_pass_n_min"] == 2
    assert not s["all_cells_pass"]
    assert abs(s["pct_pass"] - 66.67) < 0.1
