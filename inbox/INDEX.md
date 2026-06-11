# Y11 → Y16 delivery — NO2 facility z-score + EOD audit

**Sender**: Y11 sentinel5p_no2_industrial_xs (Climate Sentinel-5P pod)
**Date**: 2026-05-24
**Purpose**: Y16 (VIIRS nightlights cross-section) correlation cross-check input
**Trigger**: Y11 Phase 0 Day 1 EOD audit complete (audits/2026-05-24-Y11-phase0-day1-eod.md, sender side)

## Files in this delivery

### 1. `y11_no2_facility_zscore_2023.parquet`

13-facility annual NO2 activity proxy (flux-divergence-corrected) + cross-section z-score for 2023.

Generated from Y11 Phase 0 Day 1 P0-K1 SCOPE_REDUCE clean cohort (13 of 21 seed facilities passed the same-industry attribution screen — flagged 8 are Houston/Gary/Cleveland clusters excluded for facility-level attribution).

| Column | Type | Description |
|---|---|---|
| `facility_name` | str | Full facility name (with city + descriptor) |
| `firm_ticker` | str | NYSE/NASDAQ equity ticker (one of: NUE, STLD, CMC, NWPX, LUV, DAL, MPC, COP, CVX, XOM, GD, LMT, EMN) |
| `industry` | str | One of: steel, airline, refining, defense, chemical |
| `year` | int | 2023 |
| `no2_mean_mol_per_m2` | float | TROPOMI OFFL L3 tropospheric NO2 column, monthly mean → annual mean over a 7 km buffer around the facility. Source: `COPERNICUS/S5P/OFFL/L3_NO2` |
| `wind_speed_mean_m_per_s` | float | ERA5_LAND daily 10m wind speed (sqrt(u²+v²)), monthly mean → annual mean over same 7 km buffer. Source: `ECMWF/ERA5_LAND/DAILY_AGGR` u_component_of_wind_10m + v_component_of_wind_10m |
| `activity_proxy_mol_per_ms` | float | NO2 × wind speed = flux-divergence-corrected activity proxy (Goldberg et al 2022 ACP simplified form). Units: mol/(m·s) |
| `n_months` | int | 12 (all months covered) |
| `no2_zscore_2023` | float | Cross-section z-score of `activity_proxy_mol_per_ms` across the 13 facilities for 2023. (value − mean) / std. |

### 2. `y11_phase0_day1_eod.md`

Y11 sentinel5p_no2_industrial_xs Phase 0 Day 1 end-of-day audit. Contains:
- Sub-task status (a-e)
- P0-K1 CRITICAL gate verdict (SCOPE_REDUCE) with flagged/clean facility lists
- P0-K2 status (DEFERRED — EPA Envirofacts API outage 2026-05-24)
- Files produced + commits + Bayesian prior update + Day 2 plan

### 3. `INDEX.md`

This file.

## Scope caveats for Y16

1. **Phase 0 pilot scope**: this is 2023-only, 13 single-facility-firm pilot. Phase 1 Day 4 will expand to 2018-2025 full sample and the broader NAICS-expanded universe.
2. **Flagged 8 not included**: CLF (Cleveland), X (Gary), MTUS (Canton), AAL (DFW), HII (Newport News), DOW (Freeport), LIN/APD (Houston Ship Channel) excluded due to P0-K1 same-industry co-location ambiguity. If Y16 needs THESE facilities included, contact Y11 — facility-level activity proxy can still be computed there but with attribution caveat.
3. **Truthfulness arbitrage angle**: Y11 measures the **TROPOMI satellite signal (objective, daily/monthly)**. Y16 measures VIIRS nightlights (a different proxy — luminance ≈ economic activity). A high correlation across the two satellite channels indicates concordant detection of facility-level activity; a low correlation suggests one channel is contaminated or measures a different latent variable. Either result is informative.
4. **Buffer size**: 7 km around facility centroid (≈ 1 TROPOMI L3 pixel). If Y16 uses a different buffer for VIIRS aggregation, align before correlation — sub-pixel structure differs across satellites.
5. **z-score is cross-section across 13 facilities for 2023 only** — comparable to a same-year same-cohort Y16 z-score. For panel correlation across years, use raw `activity_proxy_mol_per_ms` and z-score within Y16's framework.

## Reproduction in Y11 repo

```bash
cd <internal>/sentinel5p_no2_industrial_xs
PYTHONIOENCODING=utf-8 uv run python scripts/day1_smoke_p0_k2.py
# Outputs in data/cache/, including no2_facility_zscore_day1_pilot_2023.parquet
```

Requires Y11 .env credentials (Copernicus + GEE) and the `data/raw/echo_exporter.zip` cache (re-downloaded if missing — ~422 MB from https://echo.epa.gov/files/echodownloads/echo_exporter.zip).

## One-time delivery

This is a Phase 0 Day 1 snapshot — not a recurring feed. Y11 will re-deliver if/when Day 1 EOD is re-run (e.g., after P0-K2 retry succeeds and the audit is updated). For ongoing collaboration, request specific deliverables from Y11 with absolute paths.
