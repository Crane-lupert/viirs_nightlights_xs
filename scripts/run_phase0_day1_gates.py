"""Phase 0 Day 1 P0 critical gate evaluation entry-point.

Runs in sequence (with caching):
  - Build facility DB (hyperscaler + REIT listings + EIA + EPA + SEC 10-K)
  - P0-K1 saturation/bloom single-firm isolation check
  - P0-K2 10-K + facility-DB coverage check
  - P0-K6 Y3 sibling check
  - P0-K7 data center sub-vertical check
  - P0-K4 Y11 overlap diversification deferred status report

P0-K3 (Meng collider bias) requires Phase 1 GEE batch + BEA GDP merge — pilot deferred.
P0-K5 (Granger orthogonality) is Day 3.

Outputs:
  - data/cache/phase0_day1_gates.json
  - data/cache/sec_10k_records.parquet
  - data/cache/facility_db.parquet
"""
from __future__ import annotations

import json
import logging
import time
from pathlib import Path

import pandas as pd

from viirs_nightlights_xs.coverage_10k_check import compute_coverage
from viirs_nightlights_xs.datacenter_hyperscaler_listings import all_hyperscaler_reit_facilities
from viirs_nightlights_xs.facility_geolocation_db import build_facility_db, save_facility_db
from viirs_nightlights_xs.facility_pixel_attribution import single_firm_isolation_check
from viirs_nightlights_xs.firm_universe import all_firms, universe_size
from viirs_nightlights_xs.pair_sufficiency import y3_sibling_check
from viirs_nightlights_xs.sec_edgar_10k_parser import parse_firm_10k
from viirs_nightlights_xs.y11_overlap_diversification_check import deferred_status_report

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger(__name__)


def main() -> dict:
    out_dir = Path("data/cache")
    out_dir.mkdir(parents=True, exist_ok=True)

    firms = all_firms()
    universe = [f.ticker for f in firms]
    logger.info("Y16 universe size: %d firms across 5 industries", universe_size())

    # 1. Hyperscaler/REIT facility listings
    hyper = all_hyperscaler_reit_facilities()
    logger.info("hyperscaler+REIT facility records: %d", len(hyper))

    # 2. SEC EDGAR 10-K parse (cached per firm)
    sec_records: dict = {}
    cache_sec = out_dir / "sec_10k_records.parquet"
    if cache_sec.exists():
        df_cache = pd.read_parquet(cache_sec)
        # reconstruct minimal records dict from cached frame
        for _, r in df_cache.iterrows():
            from viirs_nightlights_xs.sec_edgar_10k_parser import FirmTenK, FacilityMention
            mentions = []
            if r["mentions_json"]:
                for m in json.loads(r["mentions_json"]):
                    mentions.append(FacilityMention(**m))
            sec_records[r["ticker"]] = FirmTenK(
                ticker=r["ticker"], cik=r["cik"], accession=r["accession"],
                filing_date=r["filing_date"], mentions=mentions,
                coverage_ok=bool(r["coverage_ok"]),
            )
        logger.info("SEC 10-K records loaded from cache: %d firms", len(sec_records))
    else:
        logger.info("parsing SEC 10-K for %d firms (~30s)...", len(universe))
        t0 = time.time()
        records_for_cache: list[dict] = []
        for ticker in universe:
            try:
                rec = parse_firm_10k(ticker)
            except Exception as e:
                logger.warning("%s SEC 10-K parse error: %s", ticker, str(e)[:80])
                from viirs_nightlights_xs.sec_edgar_10k_parser import FirmTenK
                rec = FirmTenK(ticker=ticker, cik="", accession="", filing_date="", coverage_ok=False)
            sec_records[ticker] = rec
            records_for_cache.append({
                "ticker": rec.ticker, "cik": rec.cik, "accession": rec.accession,
                "filing_date": rec.filing_date, "coverage_ok": rec.coverage_ok,
                "n_mentions": len(rec.mentions),
                "mentions_json": json.dumps([{
                    "state": m.state, "abbr": m.abbr, "count_hint": m.count_hint,
                    "item_section": m.item_section,
                } for m in rec.mentions]),
            })
        pd.DataFrame(records_for_cache).to_parquet(cache_sec, compression="snappy")
        logger.info("SEC 10-K parse done in %.1fs", time.time() - t0)

    # 3. Build facility DB (hyperscaler + REIT only for Day 1; EIA/EPA can be added)
    facility_db = build_facility_db(hyperscaler_df=hyper, universe_tickers=universe)
    save_facility_db(facility_db, out_dir / "facility_db.parquet")
    logger.info("facility DB: %d records across %d firms", len(facility_db), facility_db["firm"].nunique())

    # 4. P0-K1 saturation/bloom single-firm isolation
    iso = single_firm_isolation_check(facility_db, buffer_km=1.5, other_firm_threshold=2, pass_pct_threshold=30.0)
    logger.info("P0-K1 isolation: %d/%d isolated = %.1f%% (threshold %.1f%%) %s",
                iso.n_facilities_isolated, iso.n_facilities_total, iso.isolated_pct, iso.threshold_pct,
                "PASS" if iso.pass_gate else "FAIL")

    # 5. P0-K2 10-K + facility-DB coverage
    cov = compute_coverage(universe, sec_10k_records=sec_records, facility_db=facility_db, threshold_pct=60.0)
    logger.info("P0-K2 coverage: %d/%d = %.1f%% (threshold %.1f%%) %s",
                cov.n_covered, cov.n_universe, cov.coverage_pct, cov.threshold_pct,
                "PASS" if cov.pass_gate else "FAIL")

    # 6. P0-K6 Y3 sibling — use union of facility_db firms + SEC 10-K parseable firms
    covered_union = set(facility_db["firm"].unique()) | {t for t, r in sec_records.items() if r.coverage_ok}
    y3 = y3_sibling_check(facility_db, universe, covered_firms_override=covered_union)
    logger.info("P0-K6 Y3 sibling: n_post=%d (>=30: %s), industries_ge_5=%d (>=3: %s)",
                y3.n_universe_post_attribution, y3.pass_min_universe_30,
                y3.industries_with_ge_5_firms, y3.pass_y3_sibling)

    # 7. P0-K7 data center sub-vertical
    logger.info("P0-K7 datacenter sub-vertical: hyper+REIT=%d (>=10: %s)",
                y3.industry_firm_counts.get("hyperscaler", 0) + y3.industry_firm_counts.get("reit", 0),
                y3.pass_p0_k7_datacenter_subvertical)

    # 8. P0-K4 Y11 overlap (deferred)
    y11 = deferred_status_report()
    logger.info("P0-K4 Y11 overlap: status=%s — %s", y11.status, y11.note)

    # 9. Consolidate gate report
    report = {
        "phase": 0, "day": 1,
        "universe_size": universe_size(),
        "facility_db_records": len(facility_db),
        "facility_db_firms_covered": int(facility_db["firm"].nunique()),
        "sec_10k_coverage_firms": sum(1 for r in sec_records.values() if r.coverage_ok),
        "gates": {
            "p0_k1_saturation_isolation": {
                "n_total": iso.n_facilities_total, "n_isolated": iso.n_facilities_isolated,
                "pct": iso.isolated_pct, "threshold_pct": iso.threshold_pct, "pass": iso.pass_gate,
            },
            "p0_k2_coverage": {
                "n_covered": cov.n_covered, "n_universe": cov.n_universe,
                "pct": cov.coverage_pct, "threshold_pct": cov.threshold_pct, "pass": cov.pass_gate,
                "uncovered_firms": cov.uncovered_firms,
            },
            "p0_k3_meng_collider_bias": {"status": "deferred_phase1_full_sample", "note": "requires GEE full-sample VIIRS + BEA county GDP merge"},
            "p0_k4_y11_overlap": {"status": y11.status, "note": y11.note},
            "p0_k5_granger_orthogonality": {"status": "scheduled_day3"},
            "p0_k6_y3_sibling": {
                "n_post_attribution": y3.n_universe_post_attribution,
                "min_universe_30_pass": y3.pass_min_universe_30,
                "industries_ge_5_firms": y3.industries_with_ge_5_firms,
                "y3_sibling_pass": y3.pass_y3_sibling,
                "industry_counts": y3.industry_firm_counts,
            },
            "p0_k7_datacenter_subvertical": {
                "n_datacenter_firms": y3.industry_firm_counts.get("hyperscaler", 0) + y3.industry_firm_counts.get("reit", 0),
                "threshold": 10,
                "pass": y3.pass_p0_k7_datacenter_subvertical,
            },
        },
    }
    out_json = out_dir / "phase0_day1_gates.json"
    out_json.write_text(json.dumps(report, indent=2, default=str))
    logger.info("gates report written to %s", out_json)
    return report


if __name__ == "__main__":
    main()
