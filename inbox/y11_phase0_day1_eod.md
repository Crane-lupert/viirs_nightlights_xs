# Y11 Phase 0 Day 1 — EOD audit

**Date**: 2026-05-24
**Phase**: 0 (Day 1)
**Status**: **PARTIAL_COMPLETE** — 4 of 5 sub-tasks complete; sub-task (d) P0-K2 R² gate DEFERRED due to EPA Envirofacts API outage
**Verdict**: PROCEED to Day 2/3 with SCOPE_REDUCE cohort (13 clean facilities); P0-K2 retry scheduled when Envirofacts recovers
**LT-1**: not declared (still pre-Phase 1)
**Zero-LLM 5th instance architecture**: invariant verified ✅, $0 spend cumulative

## Sub-task status summary

| Sub-task | Description | Status | Gate verdict |
|---|---|---|---|
| (a) | ESA Copernicus + GEE access verify | ✅ PASS | OAuth Bearer 30min; OFFL S5P NO2 + SO2 collections accessible |
| (b1) | Facility geolocation DB (ECHO Exporter parser + seed list + P0-K1) | ✅ PASS | **P0-K1 = SCOPE_REDUCE** (8/21 flagged, 13 clean) |
| (b2) | SEC EDGAR 10-K Item 2 Property parser | ⏸ DEFERRED to Phase 1 Day 4 (not blocking Day 1 EOD) | |
| (b3) | EPA TRI loader (Envirofacts REST API) | ⚠ MODULE READY, API DOWN | Envirofacts returning 500s + ReadTimeout across queries today |
| (c) | Wind field + flux-divergence correction (Goldberg simplified) | ✅ PASS | 13 facilities × 12 months × 2023 monthly mean wind computed |
| (d1) | NO2 activity index (TROPOMI OFFL × ERA5 wind, flux-divergence-corrected) | ✅ PASS | 13/13 facilities × 12/12 months = 156 panel rows |
| (d2) | P0-K2 CRITICAL R² gate (TROPOMI ↔ TRI annual) | ⚠ DEFERRED | TRI quantity data unavailable today; gate **PENDING_TRI** |
| (e) | Firm universe + equity loader + sector ETF + pair sufficiency | ✅ PASS | 21 firms × 1949 daily rows; X via WRDS snapshot integrated |

## Key results

### P0-K1 CRITICAL gate — SCOPE_REDUCE (commit 645b1fd, refined later in 2a36a01)

Iterated through 2 implementation versions:
- **v1 (any-industrial-emitter screen)**: 100% flag rate → FATAL_ABANDON false alarm. Misinterpreted CLAUDE.md §1.7 spec by counting all EPA FRS industrial emitters (cross-industry random sources are R² noise, not attribution ambiguity).
- **v2 (same-industry NAICS prefix + same-firm alias dedup)**: tight NAICS per industry (steel=3311, refining=32411, airline=4811, defense=3366+3364, chemical=325) + alias dedup (BATH IRON WORKS = same as GD seed, US NAVY SUPERVISE = HII oversight not competitor, Praxair=Linde, etc.) → **38.1% flag rate (8/21)** → **SCOPE_REDUCE verdict** per CLAUDE.md §5 recovery path 1.

**Flagged (8 — excluded from P0-K2 cohort, Phase 1 attribution unsafe)**:
| Firm | Facility | Reason |
|---|---|---|
| CLF | Cleveland Works (urban Cleveland OH) | 160 any-industrial within 7km |
| X | US Steel Gary Works (Gary IN) | ArcelorMittal IH cluster |
| MTUS | Metallus Faircrest (Canton OH) | Republic Steel + Republic Special Metals within 7km |
| AAL | DFW International | DFW maintenance facility + tenant ops within 7km |
| HII | Newport News Shipbuilding | Davis Boat Works + East Coast Repair within 7km |
| DOW | Freeport TX complex | BASF + Shintech + Olin Blue Cube cluster |
| LIN | Linde La Porte TX | Houston Ship Channel cluster (39 same-industry within 7km) |
| APD | Air Products Pasadena TX | Houston Ship Channel cluster (32 same-industry within 7km) |

**Clean (13 — proceed to P0-K2 cohort)**:
NUE, STLD, CMC, NWPX steel; LUV, DAL airline; MPC, COP, CVX, XOM refining (all 4); GD, LMT defense; EMN chemical. All 5 industries represented; refining fully covered.

### Sub-task (d1) NO2 activity index — 13/13 facilities × 12 months × 2023 PASS

Cached at `data/cache/no2_activity_index_day1_smoke.parquet` (156 rows) + `data/cache/no2_activity_index_day1_annual.parquet` (13 annual aggregates) + `data/cache/no2_facility_zscore_day1_pilot_2023.parquet` (annual + cross-section z-score for Y16 delivery).

Annual flux-divergence-corrected activity proxy ranges:
- Highest z-score: CVX El Segundo (+1.70), LUV Dallas Love Field (+1.59), XOM Baytown (+1.35) — urban + LA Basin
- Lowest z-score: GD Bath ME (-1.05), EMN Kingsport TN (-0.98), NUE Berkeley SC (-0.85) — rural single-facility

Pattern is physically sensible: urban + heavy refining → high NO2; rural defense + chemical → low NO2. The z-score spread (~2.7σ range) suggests sufficient cross-section variance for the R² gate IF TRI data were available.

### P0-K2 CRITICAL gate — DEFERRED (pending Envirofacts recovery)

EPA Envirofacts REST API at `data.epa.gov/efservice/*` was returning HTTP 500 INTERNAL SERVER ERROR and ReadTimeout on every TRI quantity query during the Day 1 smoke window (16:00-18:15 UTC 2026-05-24). Both individual queries (`TRI_REPORTING_FORM/TRI_FACILITY_ID/...`) and bulk endpoints (`/downloads/tri/mv_tri_basic_download/2023_US/csv`) returned 500.

What WAS achieved on the TRI side:
- TRI matcher rewrite via ECHO REGISTRY_ID join path (was: lat/lon-only in TRI_FACILITY, mostly-empty column; now: ECHO firm-name-alias-matched facility → REGISTRY_ID → TRI_FACILITY.EPA_REGISTRY_ID → tri_facility_id)
- 11/13 facilities matched to a TRI tri_facility_id via ECHO; 2 unmatched (LUV Dallas Love Field, LMT Marietta) likely don't have TRI reporting facilities at airport / military assembly sites

P0-K2 verdict status: **PENDING_TRI_DATA — re-run when Envirofacts recovers, OR switch to TRI Basic CSV bulk download once URL stabilizes**

Note: spec re-interpretation documented in `epa_tri_loader.py` docstring — TRI does NOT robustly report NOx specifically (CAA NOx is in EPA NEI). Y11 adopts the BROADER interpretation: total annual air releases (all chemicals) as the self-reported pollution proxy, comparable to Hsu-Li-Tsou Pollution Premium framing.

## Universe B+ confirmation (commit bb61e80)

Smoke equity load PASS: 21 firms × ~1949 daily rows = 40,552 rows + 4 sector ETFs × 1550 = 6,200 rows + 1,936 (firm, month) tuples + dedup-by-default Lock A verified.

DOW (chemical) starts 2019-03-20 (post Dow Inc spinoff April 2019 from DowDuPont) — partial coverage, known correctness.
X (US Steel) integrated via WRDS CRSP dsf_v2 snapshot 2018-01-02 → 2025-06-18 (1876 rows). Delisting row dlydelflg=Y tradingstatusflg=D 정확 캡쳐.

P0-K4 seed-only check: 1/5 industries hit ≥5 firms (steel=7). NAICS expansion via firm_universe_builder.build_expanded_universe() pending Phase 1 Day 4 to reach the 50-100 firms target.

## Files produced this Day 1

### Python modules (committed)
- `src/sentinel5p_no2_industrial_xs/env.py` (NEW)
- `src/sentinel5p_no2_industrial_xs/cdse_api_client.py` (NEW)
- `src/sentinel5p_no2_industrial_xs/gee_tropomi_loader.py` (NEW, mosaic-then-reduce pattern)
- `src/sentinel5p_no2_industrial_xs/firm_universe_builder.py` (NEW, B+ seed)
- `src/sentinel5p_no2_industrial_xs/firm_equity_loader.py` (NEW, yfinance + WRDS X snapshot fusion)
- `src/sentinel5p_no2_industrial_xs/sector_etf_hedge_builder.py` (NEW, D8 architecture 5-sector variant)
- `src/sentinel5p_no2_industrial_xs/pair_sufficiency_check.py` (NEW, P0-K4 sibling check)
- `src/sentinel5p_no2_industrial_xs/facility_seed.py` (NEW, top-20 single-facility test cases)
- `src/sentinel5p_no2_industrial_xs/echo_exporter_loader.py` (NEW, ECHO bulk parser + external-emitter screen)
- `src/sentinel5p_no2_industrial_xs/facility_pixel_attribution.py` (NEW, P0-K1 CRITICAL gate v2)
- `src/sentinel5p_no2_industrial_xs/wind_field_loader.py` (NEW, ERA5_LAND DAILY_AGGR via GEE)
- `src/sentinel5p_no2_industrial_xs/flux_divergence_correction.py` (NEW, Goldberg simplified)
- `src/sentinel5p_no2_industrial_xs/no2_activity_index.py` (NEW, per-facility monthly proxy)
- `src/sentinel5p_no2_industrial_xs/epa_tri_loader.py` (NEW, Envirofacts REST API + ECHO join)
- `src/sentinel5p_no2_industrial_xs/tropomi_epa_tri_r2_check.py` (NEW, Pearson + log + Spearman R²)
- `scripts/day1_smoke_p0_k2.py` (NEW, end-to-end P0-K2 smoke runner)
- `tests/__init__.py`, `tests/test_env_and_universe.py` (8 tests, all PASS)
- `docs/x_snapshot_methodology.md` (NEW, X-WRDS hybrid disclosure)

### Data artifacts
- `data/external_snapshots/x_us_steel_2018_to_2025-06-18.csv` (committed, 272 KB)
- `data/raw/echo_exporter.zip` (downloaded, gitignored, 422 MB)
- `data/cache/echo_industrial_emitters.parquet` (gitignored, 105,795 emitters)
- `data/cache/iou_equity_panel.parquet` (gitignored, 40,552 rows)
- `data/cache/sector_etf_panel.parquet` (gitignored, 6,200 rows)
- `data/cache/p0_k1_intra_universe_preliminary.json` (gitignored, intra-only v1)
- `data/cache/p0_k1_final_with_external.json` (gitignored, v1 broad-screen)
- `data/cache/p0_k1_final_corrected_same_industry.json` (gitignored, intermediate)
- `data/cache/p0_k1_final_v2.json` (gitignored, FINAL P0-K1 verdict)
- `data/cache/no2_activity_index_day1_smoke.parquet` (gitignored, 156 monthly rows)
- `data/cache/no2_activity_index_day1_annual.parquet` (gitignored, 13 annual rows)
- `data/cache/no2_facility_zscore_day1_pilot_2023.parquet` (gitignored, 13 facility z-scores)
- `data/cache/p0_k2_smoke_2023.json` (gitignored, INSUFFICIENT_DATA pending TRI)
- `data/manifest_phase_status.json` (committed)
- `audits/2026-05-23-Y11-phase0-day0-bootstrap-blocked.md` (committed)
- `audits/2026-05-24-Y11-phase0-day1-eod.md` (this file)

### Commits this Day 1
- bb61e80 Sub-task (a)+(e) + Universe B+ + Steel X-WRDS snapshot
- 645b1fd Sub-task (b1) facility seed + ECHO loader + P0-K1 v2 SCOPE_REDUCE
- (b3)+(c)+(d) commit Phase 0 Day 1 sub-task module batch
- f5a951d GEE mosaic-then-reduce fix
- 2a36a01 ERA5_LAND collection + TRI EPA_REGISTRY_ID column fixes

## Bayesian prior update (post Day 1 evidence)

Original prior (pre-Day-1):
- LAYER A LOCKED ✅: 25-35%
- frozen-two-layer: 30-40%
- ABANDONED P0-K1/K2/K3: 15-20%
- ABANDONED P0-K5 (X7-lesson Granger): 5-10%
- 기타: 15-20%

Day 1 evidence:
- ✅ P0-K1 = SCOPE_REDUCE (NOT fatal) — 13 clean cohort viable; updates ABANDONED-P0-K1 from priorMass to ~5% residual (only if Phase 1 NAICS expansion fails to maintain ≥3 industries × ≥5 firms in clean cohort)
- ⚠ P0-K2 verdict UNKNOWN today — defers but does not update prior; both ABANDONED-K2 ~15% and LAYER-A ~28% remain plausible until TRI recovery
- ✅ TROPOMI + ERA5 pipeline working — physical proxy makes sense (urban+refining high z, rural defense low z)

Updated posterior (Day 1 EOD, P0-K2 still pending):
- LAYER A LOCKED ✅: **30-40%** (P0-K1 cleared the way; conditional on P0-K2 PASS)
- frozen-two-layer: 30-40% (unchanged)
- ABANDONED-P0-K2 mechanism unmeasurable: **10-20%** (lower than prior since 13 clean cohort exists; conditional on TRI showing zero correlation)
- ABANDONED-P0-K5 Granger Day 3: 5-10% (unchanged)
- 기타: 15-20% (unchanged)

## Day 2 (Phase 0) plan

Per CLAUDE.md §4 Phase 0 schedule:
- Day 2: P0-K1 result audit + scope decision (SCOPE_REDUCE → proceed with 13) + Granger Day 3 prep (IBES revenue revisions monthly time series + TROPOMI NO2 monthly time series for Granger)
- Day 3: P0-K5 CRITICAL Granger orthogonality pre-flight (X7-lesson 3rd proactive instance) — IBES revisions ↔ TROPOMI NO2 lags 1/2/3/5/10/15 bidirectional

Additional Day 2 work:
- Re-run P0-K2 R² gate when Envirofacts recovers (or switch to alternate TRI source like TRI Basic CSV bulk download)
- Build NAICS-expanded universe (firm_universe_builder.build_expanded_universe) for ≥3 industries × ≥5 firms target

## Scope decisions for downstream phases

1. **Clean cohort lock**: NUE, STLD, CMC, NWPX, LUV, DAL, MPC, COP, CVX, XOM, GD, LMT, EMN (13 facilities) proceed to Phase 1 attribution. Flagged 8 (CLF/X/MTUS/AAL/HII/DOW/LIN/APD) excluded from facility-level R² but RETAIN in firm-level cross-section L/S (Phase 2 Layer A/D) — only the facility-pixel attribution test is restricted; the equity-side L/S uses firm-level NO2 z-score aggregated across ALL facilities owned by the firm.

2. **X retention**: X stays in steel universe via WRDS historical snapshot for the 2018-04~2025-06-18 window. Post-2025-07 X is dropped (delisted). Phase 1.5 Gate K sub-period split must handle the asymmetric X presence (full sample in pre-COVID + COVID + most of recovery; absent in 2025-Q3+).

3. **DOW partial history**: DOW (chemical) has yfinance coverage only 2019-03-20 onwards (post-spinoff from DowDuPont). Pre-spinoff history requires DOW.OLD or DWDP merger child accounting — defer to Phase 1 Day 4 for full pre-2019 history reconciliation.

4. **TRI quantity source**: if Envirofacts continues to fail, fall back to TRI Basic CSV bulk file once a working URL is identified — likely via the TRI Search Plus tool's export endpoint or a direct www3.epa.gov tri/current URL pattern. Y3 PG&E LOO principle and B2 Lock 5/6 still apply downstream.

## Co-pod delivery (Y16 correlation)

Per project memory `project_y16_correlation_delivery`:
- After Day 1 EOD complete: copy `data/cache/no2_facility_zscore_day1_pilot_2023.parquet` + this EOD markdown to `<internal>/viirs_nightlights_xs/inbox/`
- Include INDEX.md describing column dictionary + data scope (13 facilities × 2023 annual z-score)
- Triggered immediately after this audit lands

## Honest summary

The autopilot delivered:
- All foundational infrastructure for the Y11 pipeline (CDSE + GEE + facility DB + flux-divergence + TROPOMI activity index + TRI loader skeleton)
- P0-K1 CRITICAL CRITICAL gate ran end-to-end with a meaningful verdict (SCOPE_REDUCE not FATAL_ABANDON, recovery path locked in)
- 13 facility × 12 month × 2023 TROPOMI activity proxy with flux-divergence correction (Goldberg simplified) — this is the primary mechanism deliverable
- Tests + commits + clear remediation path for the only failed sub-task (P0-K2 due to upstream API outage)

The autopilot did NOT deliver today:
- The P0-K2 R² CRITICAL gate verdict (Envirofacts API outage; module ready, queue for retry)
- SEC EDGAR 10-K Item 2 parser (deferred to Phase 1 Day 4 — not blocking Day 1)
- NAICS-expanded firm universe (deferred to Phase 1 Day 4)

Status: **PROCEED to Day 2** (Granger Day 3 prep + P0-K2 retry) **with SCOPE_REDUCE cohort locked**.
