# viirs_nightlights_xs (Y16)
> **Token efficiency** (meta-harness 2026-05-25 v2): `<internal>/meta-harness/templates/token-efficiency-policy.md` 의 전 §부 (§1-§9) 준수. 핵심: research·설계·결정 토의 컨텍스트는 collaboration-value 보존 (auto-verbose — risk/trade-off/대안 surface 의무) / 단순 lookup·status·code-only 만 caveman terse / Agent `model` 명시 의무 (research synthesis=opus, mechanical=sonnet 또는 haiku) / Bash anti-pattern (tail/head/grep/cat/ls/echo) 금지 / MEMORY index 1줄 권장 / Reference > restate / TodoWrite for plan / No-redup tool calls / shared_utils first. 도입 audit `audits/2026-05-24-token-efficiency-codification.md` (+ Amendment §7 2026-05-25 공동 연구자 lock).


NOAA VIIRS Day-Night Band (DNB) free monthly composites VNP46A2 (500m, 2012-present, ~12 year) × facility geolocation matching (10-K property + EIA Form 860 + EPA FRS + **data center hyperscaler listings** AWS AZ + Azure + GCP + EQIX/DLR REIT, rule-based parsing) GIS overlay → firm-level activity proxy log-light z-score (VNP46A2 cloud-free + stray-light + lunar BRDF corrected) → cross-section **30 firms × 5 industries × 6 firms each (옵션 A, BLOCKER_2+3 recovery 2026-05-24)**: steel NUE/STLD/CLF/CMC/WOR/CRS (X delisted 2025-06-18 Nippon Steel acquisition + ZEUS/HAYN/SCHN/USAP yfinance unfetchable post-M&A → CMC/WOR/CRS 대체 추가) + retail WMT/TGT/COST/HD/KR/LOW + REIT EQIX/DLR/IRM/COR/AMT/PSA + hyperscaler MSFT/AMZN/GOOG/META/ORCL/CRM + logistics FDX/UPS/XPO/JBHT/CHRW/ODFL — equity drift T+5~T+30 PEAD-analogue L/S + 4 sector ETF hedge (XLI/XLY/XLK/XLB). **Most unique angle**: **AI data center hyperscaler nightlight surge** (post-2022 generative AI capex boom — satellite truth-layer vs quarterly capex disclosure). **ZERO-LLM architecture (6th instance, A4+Y3+Y1+Y9+Y11+Y16 critique direct response inheritance)**. **X7-lesson Granger Day 3 pre-flight by design (4th proactive instance — Y9 first + Y11 second + Y16 third)**. **Y3 PG&E LOO principle 답습 (per-industry LOO R6 mandatory)**. **⚠️ Y11 overlap diversification check (사용자 명시 risk P0-K4) — deferred-pending-Y11-Day-1-EOD (Y11 inbox watchdog, conservative scope-reduce fallback)**. Pure structured geospatial (xarray + rasterio + geopandas + shapely + earthengine-api + netCDF4). Pod: Geographic Economic Activity (NEW — 20번째 portfolio pod 1st instance, Y11 atmospheric chemistry NO2/SO2 와 distinct mechanism 단 partial industrial firm universe overlap risk). Bonferroni-50 (or 25 cell-power relax — 5 industry × 5 light-Δ × 2 hedge). F6 escape 9/9 명시. F1-1 sample-ample strict 20 (universe ~4980 firm-month obs base = 30 × ~166 month).

## 0. ZERO-LLM 6TH INSTANCE + X7-LESSON GRANGER DAY 3 BY DESIGN 4TH PROACTIVE + Y3 PG&E LOO 답습 + Y11 OVERLAP DIVERSIFICATION (사용자 명시)

A4+Y3+Y1+Y9+Y11+Y16 critique direct response inheritance chain 6th zero-LLM instance — vendor model deprecation 회피. Y16 = Geographic Economic Activity satellite domain (Y11 atmospheric chemistry / Y3 fire-ignition / A4 CDS-equity / Y1 maritime / Y9 trade flow 와 distinct). **NO LLM dependency on critical path**:
1. Primary signal = pure structured geospatial (VIIRS raster + facility GIS overlay + shapely)
2. NO LLM-as-feature in alpha generation pipeline
3. 10-K property/segment rule-based regex/XBRL parsing + entity_matcher (shared_utils.entity_matcher) — NO LLM
4. Emergency LLM cap $1 only for rare facility metadata text classification (≤ 1% firms)
5. **P0-K10 trigger**: LLM-as-feature usage detected → immediate audit + restart
6. **P0-K5 CRITICAL Day 3 Granger pre-flight by design (X7-lesson direct, 4th proactive instance)**: IBES revenue revisions → VIIRS nightlight signal lag-1 Granger F p<0.05 in >40% firms AND reverse F > forward F majority lags → IMMEDIATE ABANDON endogeneity sub-mode 3rd instance (reverse-causal expansion chain firm sales → 시설 증설 → 더 밝음 발현)
7. **Per-industry LOO R6 mandatory (Y3 PG&E LOO 답습)**: 4 industries each LOO, residual / full IC ratio ≥ 0.5 PASS, residual IC < 0.30 ABANDON (single-industry-dominance sub-mode 신설 candidate)
8. **⚠️ Y11 overlap diversification check (사용자 명시 risk P0-K4 CRITICAL)**: Y11 NO2 facility z-score vs Y16 nightlight facility z-score Spearman correlation across overlapping firms (NUE/STLD/X/CLF steel + CVX/XOM/COP refining 등) > 0.7 → scope reduce to data center + retail + logistics only (industrial drop) OR ABANDON. 한 satellite stack 안 isomorphic signal 회피 의무

## 1. 강제 규칙 (QR Scout discovery, zero-LLM 6th + Granger Day 3 pre-flight 4th + per-industry LOO + Y11 overlap diversification + AI data center hyperscaler core)

1. **LLM cap=$1 emergency-only** — `shared_utils.openrouter_client(project="viirs_nightlights_xs" cap=$1)`. API key load 는 portfolio-coordination 중앙 config 가 처리. **Default $0 spend expected** (zero-LLM 6th instance).
2. **Zero-LLM architecture Lock (6th instance)** — Anthropic Claude / Gemma / Llama / DeepSeek / Qwen 등 **모든 LLM 의 critical-path 사용 금지**.
3. **NASA Earthdata VIIRS VNP46A2 + GEE access Day 1 CRITICAL** — `urs.earthdata.nasa.gov` free register + `blackmarble.gsfc.nasa.gov` VNP46A2 + GEE `NOAA/VIIRS/DNB/MONTHLY_V1` 무료 access verify. 미충족 시 ABANDONED-pre-Phase0.
4. **Facility geolocation database Day 1 obligation** — 10-K property + EIA Form 860 + EPA FRS + **data center hyperscaler listings** (AWS AZ + Azure + GCP + EQIX/DLR REIT) → ~200-500 facilities cross ~50 firms 의무.
5. **VNP46A2 corrections (cloud-free + stray-light + lunar BRDF) Day 1 implementation 의무** — VIIRS standard corrections suite.
6. **VIIRS saturation/bloom single-firm signal isolation ≥ 30% Day 1 validation gate CRITICAL** — facility-firm pair with ≥2 other firm-owned facilities within 1.5×1.5 km buffer (Houston refining cluster + Gary IN steel co-located) → scope shrink to data center sub-vertical only OR P0-K1 CRITICAL.
7. **10-K property table firm coverage ≥ 60% Day 1 CRITICAL** — data center secrecy (AWS/Azure/GCP precise GPS masked) + manufacturing aggregate disclosure → < 60% → ABANDON P0-K2.
8. **Meng 2024 collider bias regional GDP residual IC ≥ 0.03 Day 1 CRITICAL** — BEA county-level GDP control variable partial out (lights ← regional GDP → firm sales chain), residual signal IC ≥ 0.03 PASS, < 0.03 → mechanism redundancy ABANDON P0-K3.
9. **⚠️ Y11 overlap diversification check — deferred-pending-Y11-Day-1-EOD (2026-05-24 사용자 결정, Y11 사이블링 아직 Day 0 blocked)**: Y11 NO2 facility z-score 데이터가 Y16 inbox 폴더 (`<internal>/viirs_nightlights_xs/data/inbox/`) 에 도착 후 retro-run. overlapping firms (~6-12 steel/REIT 일부) Spearman correlation ≤ 0.7 Phase 1 entry binding (Phase 0 Day 1 mandatory 였으나 Y11 dependency 로 deferred). > 0.7 → scope reduce to non-overlapping (data center hyperscaler-only + retail + logistics — steel drop) OR ABANDON P0-K4. Y11 inbox watchdog 가 새 데이터 감지 → retro-check trigger 후 Phase 1 entry 결정. Y11 이 영영 안 도착 + Phase 1 entry 임박 시 conservative fallback (overlap > 0.7 가정 → scope reduce 자동 발동).
10. **X7-LESSON DIRECT Granger Day 3 pre-flight CRITICAL by design** — statsmodels.tsa.stattools.grangercausalitytests at lags 1, 2, 3, 5, 10, 15 BOTH directions (IBES revenue revisions ↔ VIIRS nightlight signal). PASS only if forward dominant majority lags AND reverse never reaches p<0.05 in >40% firms. FAIL → IMMEDIATE ABANDON endogeneity sub-mode 3rd instance (reverse-causal expansion chain firm sales → 시설 증설 → 더 밝음 발현). IV candidate enumeration ≥ 3 (COVID lockdown / state utility rate / AWS/Azure/GCP region announcement) by design proactive.
11. **Per-industry LOO R6 mandatory Lock (Y3 PG&E LOO 답습)** — 4 industries (industrial / retail / data center / logistics) each LOO mandatory, residual / full IC ratio ≥ 0.5 PASS Phase 1.5 Gate K binding. residual IC < 0.30 → P0-K6 CRITICAL ABANDON (single-industry-dominance sub-mode 신설 candidate).
12. **F1-1 minority-class n_min 20 strict (sample-ample J11-lesson)** — universe ~4980 firm-month base (30 firms × ~166 month 2012-04 to 2025-12 monthly), well above F1-1 standard. per (industry-tier × light-Δ-tier × hedge-type) cell n_with_event ≥ 20 events (live-safe floor strict). dedup-by-default per (firm_id, month) unique tuple (F6 downgrade Lock A).
13. **B2 lesson Lock 5 — dedicated Phase 1.5 Gate K (AMENDED 2026-05-24 Path 2)**: **3 sub-period** sign reversal check on **2016-2025 mature-VIIRS sample** (mature 2016-2019 / **COVID lockdown 2020-2021 lights drop natural experiment** / post-COVID + **AI data center surge 2022-2025**). Sign stability check is **significance-aware** (Spearman IC p<0.05 required for reversal count). Early VIIRS 2012-2015 **explicitly excluded** due to (a) VNP46A2 algorithm commissioning + cloud-mask immaturity, (b) META IPO mid-2012 (<12 months 2012 data), (c) AWS/Azure/GCP pre-commercialization, (d) VIIRS DNB launch 2011-10 first-2-years transition. Path 2 amendment rationale: full audits/2026-05-24-Y16-gate-k-revised-followup.md.
14. **B2 lesson Lock 6 — Phase 1 inflated n trap warning**: sub-period 1+ insignificant 시 frozen-two-layer warning.
15. **Universe lock — 30 US-listed firms × 5 industries × 6 firms each (옵션 A, BLOCKER_2+3 recovery 2026-05-24 사용자 결정)**: steel NUE/STLD/CLF/CMC/WOR/CRS (X delisted 2025-06-18 Nippon Steel acquisition + ZEUS/HAYN/SCHN/USAP/MTUS yfinance unfetchable post-M&A → CMC/WOR/CRS 대체 추가) + retail WMT/TGT/COST/HD/KR/LOW + REIT EQIX/DLR/IRM/COR/AMT/PSA + hyperscaler MSFT/AMZN/GOOG/META/ORCL/CRM + logistics FDX/UPS/XPO/JBHT/CHRW/ODFL. (firm, month) tuple ~4980 base (30 × ~166 month 2012-04 to 2025-12). Universe min 30 firms post-attribution + ≥ 3 industries each ≥ 5 firms (P0-K6 Y3 sibling check — 6/6/6/6/6 모두 ≥5 충족). **Note WOR**: Worthington Industries spun off steel-processing arm 2023-12 (now Worthington Enterprises post-spinoff focus on industrial); pre-spinoff (2012-04 to 2023-12) pure steel-processor included, post-spinoff acceptable approximation. **Note CRS**: Carpenter Technology = specialty alloys (aerospace-grade), broader than carbon steel — acceptable industry-bucket fit.
16. **Sector ETF hedge mapping lock — 4 sector ETF** : steel→XLB (materials, was XLI) / retail→XLY / REIT→XLK (proxy via data center concentration in XLK) / hyperscaler→XLK / logistics→XLI. D8 architecture 답습, 4-sector class variant (steel separated from logistics → distinct material vs industrial).
17. **Forward horizons lock** — {5, 10, 20, 30 trading day} post-nightlight-detection equity drift window. 4 horizons. Bonferroni-K = 5 industry-tier × 5 light-Δ-tier × 2 hedge-type = **50 cells**, critical t ≈ **3.07** 양측 α=0.05. **Bonferroni-25 cell-power relax**: 5 industry × 5 light-Δ-tier = **25 cells**, critical t ≈ **2.97**.
18. **F6 escape mechanism 9 명시** — event-study CAR spread ✓ / firm pre-strat (industry × light-Δ × hedge) ✓ / minority n ≥ 20 strict + sample-ample ✓ / VIIRS nightlight baseline-外 component ✓ / **NEW item 5: pure structured geospatial + zero-LLM 6th instance** ✓ / **NEW item 6: market-neutral L/S via 3-sector ETF (D8 답습)** ✓ / **NEW item 7: AI data center hyperscaler sub-vertical core (post-2022 generative AI capex boom narrow novel)** ✓ / **NEW item 8: X7-lesson Granger Day 3 pre-flight by design 4th proactive + Y3 PG&E LOO 답습** ✓ / **NEW item 9: Y11 overlap diversification 사용자 명시 cross-satellite stack discipline** ✓.
19. **Cross-vehicle dedup-by-default rule (F6 downgrade Lock A)** — per (firm_id, month) unique tuple dedup DEFAULT. Welch/t-test/Bonferroni-K 모두 dedup tuple 단위. row-iteration aggregation 사용 시 *explicit* `pre_dedup_raw_for_audit` key 분리 의무 + paper §methodology disclosure.
20. **Layer D 5-component baseline lock** — **FF5 + Mom + 4 sector ETF (XLI/XLY/XLK/XLB) + tech-sector capex baseline (NDX + QQQ + SKYY/CLOU + VNQ REIT) + BEA county-level regional GDP control variable (Meng 2024 collider bias mitigation)**. Day 5 commit hash 안 박힘.
21. **F6 absorption gate Δ Sharpe ≥ 0.30** — T+5~T+30 holding, 4-sector-ETF-hedged net Sharpe binding (AI data center hyperscaler satellite truth-layer residual signal Δ Sharpe ≥ 0.30 PASS 의무 after Layer D 5-component baseline absorb).
22. **Layer A vs Layer D 분리 보고** — F1-6 inheritance. mechanism PASS / tradability FAIL 가 valid frozen-two-layer.
23. **Walk-forward 3-fold CV (AMENDED 2026-05-24 Path 2)** — 3-fold chronological split on post-2016 sample (mature 2016-2019 / COVID 2020-2021 / AI-surge 2022-2025), ≥ 2/3 fold positive net-cost Sharpe.
24. **Gate L nightlight signal latency shift sweep 1→30 days mandatory Lock** — lag exploitation framing. shift_n / shift_1 Sharpe ratio ≥ 0.5 PASS, < 0.5 → P2-K3 frozen-two-layer.
25. **Gate M net-of-cost** — cross-section decile L/S 4-sector ETF hedge. equity rebalance ~5bp + 2bp market impact + firm equity borrow 30bp annualized (mid-cap MED) ~ **10bp roundtrip cost**. gross_alpha / annual_cost ≥ 2 strict.
26. **Day 5 lookahead lock** — Phase 1 Day 5 EOD 안 light-z-score-sign-direction + decile-cutoff 모두 `data/lookahead_lock.json` commit. git hash 안 박힘 (C1/C1.1/V1/D8/J11/A4/Y1/Y3/Y9/Y11 cross-repo invariant). post-hoc verifiable via `git log -p data/lookahead_lock.json`. 위반 시 P1-K5 immediate frozen-two-layer. **추가**: dedup-by-default Lock A/B + B2 Lock 5/6 + Per-industry LOO Lock + Gate L Lock + zero-LLM 6th instance architecture + X7-lesson one-way causal + Y11 overlap re-check 도 P1-K5 trigger.
27. **F6 downgrade audit Lock C inheritance** — PUBLIC + LAYER A LOCKED status 변경 시 self-correction commit + paper §X + repo front page + README badge 정합 모두 의무.
28. **Phase 0 #9 Product-market trigger 강화 (Henderson-Storeygard-Weil + Mukherjee + Meng 2024 firm-level/VIIRS-side extension monitor)** — weekly Day 1 + Day 3 + Day 5 + Day 12 자동 search: "VIIRS firm-level cross-section equity 2024-2026" / "Henderson Storeygard Weil 2024-2026 firm-level VIIRS extension" / "Mukherjee 2024-2026 VIIRS nighttime extension" / "Meng 2024 2025 2026 firm rollup nightlight extension" / "AI data center hyperscaler satellite nightlight 2024-2026" / "NOAA Black Marble firm equity cross-section 2024-2026" / "geographic economic activity satellite firm cross-section 2024-2026". 출현 시 즉시 freeze. Scoop risk LOW-MED (sub-agent #1 2nd pick after Y11).
29. **LT-1 declare** — Phase 1 full sample VIIRS extraction (GEE batch 2012-2025) + facility-pixel attribution (~200-500 facility × ~150 month) + Layer A statistical batch protected long task. declared duration max 168h hard cap + heartbeat 3-hour interval (LT-2) + actual vs declared (LT-3) at Phase EOD + early termination audit (LT-4) + fake validator block (LT-5).
30. **Karpathy 4원칙** + drift-watchdog 매 phase + abandon-criteria 매 phase + karpathy-guidelines 신규 task + protected-long-task (Phase 1 GEE batch + statistical) + repo-autonomy-overnight + tdd. **Tests 의무** — 모듈마다 unit test, total ≥ 40 tests Day 14 까지. uv-pytest. **Resume harness** — `shared_utils.checkpoint` atomic save 매 step.

## 2. 데이터 sources

- **NOAA VIIRS VNP46A2 (Tier-0, free)**: 500m monthly NASA Black Marble cloud-free + stray-light + lunar BRDF corrected 2012+ operational. https://blackmarble.gsfc.nasa.gov/ + https://urs.earthdata.nasa.gov/ free register
- **Google Earth Engine `NOAA/VIIRS/DNB/MONTHLY_V1` (Tier-0, free)**: managed mirror. 250GB/month free tier
- **EIA Form 860 (Tier-0, free)**: power plant geolocation + capacity + fuel type. https://www.eia.gov/electricity/data/eia860/
- **EPA FRS (Tier-0, free)**: Facility Registry Service industrial facility geolocation + NAICS. https://www.epa.gov/frs
- **SEC EDGAR (Tier-0, free)**: 10-K property table rule-based parsing (Item 2 Property + Item 7 MD&A). NO LLM
- **Data center hyperscaler listings (Tier-0, free)**: AWS Availability Zone (aws.amazon.com/about-aws/global-infrastructure/regions_az/) + Azure regions (azure.microsoft.com/en-us/explore/global-infrastructure/geographies/) + GCP datacenter (cloud.google.com/about/locations) + EQIX/DLR/IRM REIT facility (10-K Schedule III + Investor Relations)
- **BEA county-level regional GDP (Tier-0, free)**: bea.gov regional GDP annual. Meng 2024 collider bias mitigation control variable
- **Yahoo/Stooq (Tier-0, free)**: ~50 firm equity + XLI/XLY/XLK sector ETF + QQQ/SKYY/CLOU/VNQ tech-sector capex baseline + FF5/Momentum (Ken French CSV)
- **NO WRDS daemon** — pure free public data only (A4 distinct = WRDS Tier-2; Y16 = Tier-0 only, Y3/Y11 lineage)

## 3. Project type / Pod

- **Project type**: discovery-form alpha-research. Gate G v1.2 lock.
- **Pod**: **Geographic Economic Activity pod NEW first instance** (20번째 portfolio pod 1st instance, Y11 atmospheric chemistry NO2/SO2 와 distinct mechanism 단 partial industrial firm universe overlap risk — P0-K4 Y11 overlap diversification check 사용자 명시 mandatory)
- **Daemon-free**: ✓ (모든 data source Tier-0 free public)
- **Sample window**: 2012-2025 primary (~12 year), 4 sub-period split (B2 Lock 5)

## 4. Phase 0/1/2 plan (14d hard cap, ~72-168h overnight autopilot)

| Day | Task | Trigger / Gate |
|---|---|---|
| 1 | **Day 1 OBLIGATORY FIRST TASK (6 sub-tasks)**: (a) NASA Earthdata VIIRS VNP46A2 + GEE access verify + (b) Facility geolocation DB build (10-K + EIA Form 860 + EPA FRS + data center hyperscaler listings) + (c) **CRITICAL P0-K4 Y11 overlap diversification check (사용자 명시)** + (d) **CRITICAL P0-K1** VIIRS saturation/bloom single-firm isolation < 30% → scope shrink to data center sub-vertical + (e) **CRITICAL P0-K3** Meng 2024 collider bias regional GDP residual IC < 0.03 → ABANDON + (f) Pair sufficiency (firm, month) ≥ 5K + per-cell n_min ≥ 20 + Y3 sibling check sector universe ≥ 30 firms + ≥ 3 industries each ≥ 5 firms + scoop re-check #1 | **P0-K1 CRITICAL, P0-K2 CRITICAL, P0-K3 CRITICAL, P0-K4 CRITICAL Y11 overlap, P0-K6, P0-K7, P0-#9** |
| 2 | Day 1 result audit + scope reduce decision (conditional) + Phase 0 Day 2 audit | (governance) |
| 3 | **CRITICAL X7-LESSON DIRECT BY DESIGN (P0-K5) 4th proactive**: Granger orthogonality pre-flight (IBES revenue revisions ↔ VIIRS nightlight lags 1/2/3/5/10/15 bidirectional) sector-aggregate + per-firm + Phase 0 Day 3 EOD CRITICAL audit + Telegram alert | **P0-K5 CRITICAL** |
| 4 | Full sample VIIRS extraction (2012-2025 GEE batch) + facility-pixel attribution per firm + 10-K geographic-weight rollup | (computation) |
| 5 | Signal construction (firm-level log-light z-score) + Cell construction + dedup audit + **Day 5 lookahead lock commit** + per-industry LOO pilot + scoop re-check #2 | P1-K5, P0-#9 |
| 6-7 | Bonferroni-50 (or 25 relax) cell t-test + F-test (4 horizons) | P1-K1, P1-K2 |
| 8 | **Phase 1.5 dedicated Gate K (B2 Lock 5)** 4 sub-period sign reversal + B2 Lock 6 + **Per-industry LOO mandatory (Y3 답습)** + Phase 1 EOD audit + outcome decision | P1-K6, (governance) |
| 9-11 | Long-short cross-section decile + 4-sector ETF hedge + cost adjustment + Gate K Phase 2 + **Gate L nightlight latency 1→30** + Gate M | P2-K1, P2-K2, P2-K3, P2-K4 |
| 12 | Walk-forward 4-fold CV + scoop re-check #3 | P2-K6, P0-#9 |
| 13 | Phase 2 EOD audit + LAYER A LOCKED OR frozen-two-layer 결정 | (governance) |
| 14 | paper_v1 draft (~300-400 lines) + reproducibility README + status file → **STOP, no gh push from viirs_nightlights_xs** (governance review at meta-harness) | hard cap |

## 5. Outcome class (QR Scout discovery)

Y16 안에서는 **status file + draft artifacts 까지만** 작성. **GitHub public push 본 repo 안 직접 수행 X** — Day 14 후 사용자 meta-harness 복귀, governance review 후 meta-harness 에서 gh public push 결정/실행. **F6 downgrade audit Lock C self-correction discipline 의무 적용**.

- **LAYER A LOCKED**: 14-gate strict + B2 Lock 5/6 + Per-industry LOO + Gate L nightlight latency + zero-LLM 6th instance invariance + X7-lesson one-way causal invariance + **Y11 overlap diversification invariance (사용자 명시)** + VNP46A2 corrections verified (≥ 5 Bonferroni-40 OR ≥ 3 Bonferroni-20 PASS + F-test ≥ 3/4 + Net Sharpe ≥ 0.30 binding 3-sector-ETF-hedged + Phase 1.5 Gate K + B2 Lock 6 + Per-industry LOO IC ratio ≥ 0.5 all 4 industries + Phase 2 Gate K + Gate L nightlight latency 1→30 ratio ≥ 0.5 + Gate M + WF 3-of-4 + Day 5 lookahead + dedup-by-default Lock A/B/C + zero-LLM 6th instance + X7-lesson one-way causal + Y11 overlap correlation ≤ 0.7 + VNP46A2 corrections) → `LAYER_A_LOCKED.md` + paper_v1 draft + reproducibility README → **STOP** → 사용자 meta-harness 복귀 → governance review → **Geographic Economic Activity pod first LOCKED instance + AI data center hyperscaler sub-vertical core narrative** 결정 → meta-harness 에서 gh public push 실행
- **frozen-two-layer**: Layer A PASS + Layer D FAIL → `FROZEN_TWO_LAYER.md` + post-mortem-negative-result-template draft → **STOP** → meta-harness review. 9th+ frozen-two-layer instance candidate.
- **ABANDONED-pre-Phase0 attribution (P0-K1)**: VIIRS saturation/bloom < 30% + scope reduce to data center sub-vertical fail → `ABANDONED.md` (saturation/bloom sub-mode 신설 candidate)
- **ABANDONED-pre-Phase0 coverage (P0-K2)**: 10-K coverage < 60% → `ABANDONED.md` (data center secrecy sub-mode 신설 candidate)
- **ABANDONED-pre-Phase0 Meng collider (P0-K3)**: regional GDP residual IC < 0.03 → `ABANDONED.md` (mechanism redundancy sub-mode)
- **ABANDONED-pre-Phase0 Y11 overlap (P0-K4 사용자 명시)**: Y11 NO2 vs Y16 nightlight overlapping firm correlation > 0.7 + scope reduce fail → `ABANDONED.md` (cross-satellite-stack-isomorphic sub-mode 신설 candidate)
- **ABANDONED-pre-Phase0 endogeneity (X7-lesson direct, 3rd instance by design)**: P0-K5 CRITICAL Day 3 Granger reverse-fire → `ABANDONED.md` (endogeneity sub-mode 3rd instance — reverse-causal expansion chain 발현)
- **ABANDONED P0-K6 single-industry-dominance**: Per-industry LOO residual IC < 0.30 for 1+ industries → `ABANDONED.md` (Y3 single-firm-dominance variant)
- **ABANDONED P0-K7 data center sub-vertical insufficient**: data center hyperscaler < 10 firms → `ABANDONED.md`
- **Scoop trigger**: weekly monitor → 14d 안 freeze 가능 → STOP → meta-harness review (Henderson-Storeygard-Weil/Mukherjee firm-level/VIIRS extension LOW-MED monitor)

## 6. 비대상

- Live-trading deployment (Y16 = QR Scout discovery)
- Y11 sentinel5p_no2_industrial_xs territory (Y16 = distinct sensor VIIRS DNB vs Sentinel-5P TROPOMI + distinct mechanism visible light vs atmospheric chemistry, 단 partial industrial firm universe overlap risk → P0-K4 사용자 명시 mandatory)
- Y3 firms_wildfire_utility_xs territory (Y16 = distinct sensor + universe + mechanism)
- Henderson-Storeygard-Weil 2012 AER macro territory (Y16 = firm-level cross-section, NOT macro country-level)
- Chen-Nordhaus 2011 PNAS macro territory (Y16 = firm-level)
- Pinkovskiy-Sala-i-Martin 2016 macro Africa territory (Y16 = US firm-level)
- Meng 2024 China & World Economy 정보환경 territory (Y16 = firm rollup mechanism, NOT 정보환경 angle — 단 collider bias source 으로 P0-K3 mitigation)
- Mukherjee parking-lot 2017+ paid daytime EO territory (Y16 = free VIIRS DNB nighttime)
- A4 / Y1 / Y9 territory (distinct domain)
- LLM-as-feature in alpha generation pipeline (zero-LLM 6th instance architecture by design)
- GitHub public push 본 repo 안 직접 수행 (governance review at meta-harness 후 결정)
- OpenRouter API key 본 repo `.env` 직접 명시 (portfolio-coordination 중앙 config 가 처리)
- GITHUB_TOKEN 본 repo `.env` 직접 명시 (governance gate at meta-harness)
- **Anthropic API endpoint access 금지** (WebFetch deny: api.anthropic.com / claude.ai / console.anthropic.com — zero-LLM 6th instance infrastructure enforcement, A4+Y3+Y1+Y9+Y11+Y16 precedent direct inheritance)