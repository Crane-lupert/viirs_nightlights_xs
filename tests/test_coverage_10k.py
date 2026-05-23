"""Tests for coverage_10k_check — P0-K2."""
import pandas as pd

from viirs_nightlights_xs.coverage_10k_check import compute_coverage
from viirs_nightlights_xs.sec_edgar_10k_parser import FirmTenK, FacilityMention


def _mk_record(ticker, ok=True, n_mentions=1):
    return FirmTenK(
        ticker=ticker, cik="0000000001", accession="acc", filing_date="2024-01-01",
        mentions=[FacilityMention(state="Texas", abbr="TX", count_hint=n_mentions, item_section="item2_property")]
        if ok else [],
        coverage_ok=ok,
    )


def test_coverage_all_via_10k():
    uni = ["A", "B", "C", "D", "E"]
    sec = {t: _mk_record(t, ok=True) for t in uni}
    res = compute_coverage(uni, sec_10k_records=sec, threshold_pct=60.0)
    assert res.n_covered == 5
    assert res.coverage_pct == 100.0
    assert res.pass_gate


def test_coverage_partial_60_pct_pass():
    uni = ["A", "B", "C", "D", "E"]
    sec = {t: _mk_record(t, ok=(t in {"A", "B", "C"})) for t in uni}
    res = compute_coverage(uni, sec_10k_records=sec, threshold_pct=60.0)
    assert res.n_covered == 3
    assert res.coverage_pct == 60.0
    assert res.pass_gate  # at threshold


def test_coverage_below_threshold_fail():
    uni = ["A", "B", "C", "D", "E"]
    sec = {t: _mk_record(t, ok=(t in {"A", "B"})) for t in uni}
    res = compute_coverage(uni, sec_10k_records=sec, threshold_pct=60.0)
    assert res.coverage_pct == 40.0
    assert not res.pass_gate


def test_coverage_via_facility_db():
    uni = ["A", "B", "C", "D", "E"]
    fdb = pd.DataFrame([{"firm": "A"}, {"firm": "B"}, {"firm": "C"}, {"firm": "D"}, {"firm": "E"}])
    res = compute_coverage(uni, facility_db=fdb)
    assert res.coverage_pct == 100.0
    assert res.pass_gate


def test_coverage_combined_sources():
    uni = ["A", "B", "C", "D", "E"]
    sec = {t: _mk_record(t, ok=(t in {"A", "B"})) for t in uni}
    fdb = pd.DataFrame([{"firm": "C"}, {"firm": "D"}])
    res = compute_coverage(uni, sec_10k_records=sec, facility_db=fdb)
    assert res.n_covered == 4
    assert res.coverage_pct == 80.0
    assert res.pass_gate
    assert res.uncovered_firms == ["E"]
