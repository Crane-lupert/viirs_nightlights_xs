# Y16 viirs_nightlights_xs — FROZEN-TWO-LAYER outcome

**Project**: viirs_nightlights_xs (Y16, Geographic Economic Activity pod 1st instance)
**Outcome**: **FROZEN-TWO-LAYER** (Layer A PASS + Phase 1.5 Gate K B2 Lock 5 FAIL sub-period sign instability)
**Date locked**: 2026-05-24
**Mechanical kill trigger**: P1-K6 / CLAUDE.md §1.13 + §1.14 — 3 of 4 sub-periods exhibit per-industry IC sign reversal vs lookahead lock
**LT-1 elapsed**: ~5h of 168h (well within budget)
**OpenRouter spend**: $0.00 (zero-LLM 6th instance maintained)

---

## 1. Outcome summary

Y16 reached **FROZEN-TWO-LAYER**: the cross-section VIIRS-nightlight signal is statistically significant in Layer A (Bonferroni-50 strict + relax both PASS at h5/h10/h20/h30 horizons) but **NOT regime-stable** across the 4 sub-periods (early VIIRS 2012-2015 / mature 2016-2019 / COVID lockdown 2020-2021 / post-COVID + AI surge 2022-2025). Only the COVID 2020-2021 natural-experiment period has all 5 industry signs matching the lookahead lock direction.

The mechanism appears regime-dependent — alpha is present only when external shock (COVID lockdown lights drop) produces clean cross-industry separation. In normal-regime sub-periods, per-industry IC signs are inconsistent with the full-sample lock, indicating the strategy is not trade-ready.

This is the **9th frozen-two-layer instance** in the portfolio (post Y9-killed, candidate for new frozen-two-layer-regime-dependent sub-mode classification).

---

## 2. Detailed gate results (pre-frozen)

### Layer A (Phase 1 Day 6-7) — PASS

| Horizon | n_cells_tested | Bonferroni-50 PASS (≥5) | Bonferroni-25 PASS (≥3) | F-test interaction p |
|---|---|---|---|---|
| h5 (1-month) | 50 | **10** ✓ | 10 ✓ | 0.77 (not sig) |
| h10 (1-month) | 50 | **10** ✓ | 10 ✓ | 0.77 (not sig) |
| h20 (2-month) | 50 | **23** ✓ | 23 ✓ | 0.039 ✓ |
| h30 (2-month) | 50 | **23** ✓ | 23 ✓ | 0.039 ✓ |

Top cells by |t-stat| (h20):
- hyperscaler_q5_raw_unhedged: t=7.27 p<0.0001 sign✓
- retail_q1_raw_unhedged: t=6.26 sign✓
- hyperscaler_q1_raw_unhedged: t=5.33 (middle quintile, sign indeterminate)
- retail_q2_raw_unhedged: t=5.07
- logistics_q1_raw_unhedged: t=5.03 sign✓

### Phase 1.5 Gate K (Day 8) — **FAIL B2 Lock 5**

| Sub-period | n_obs | Lock 5 sign stable? | Industries with sign mismatch |
|---|---|---|---|
| early_viirs_2012_2015 | 1410 | **FAIL** | steel (expected +1, got -0.057), reit (expected +1, got -0.108), hyperscaler (expected +1, got -0.158) |
| mature_2016_2019 | 1440 | **FAIL** | retail (expected -1, got +0.069), logistics (expected -1, got +0.089) |
| covid_lockdown_2020_2021 | 720 | **PASS ✓** | none — all 5 industries match |
| post_covid_ai_surge_2022_2025 | 1440 | **FAIL** | reit (expected +1, got -0.024), hyperscaler (expected +1, got -0.035) |

**B2 Lock 6 (inflation-n trap)**: PASS — every sub-period has at least 1 Bonferroni-25 PASS cell.
**Aggregate Gate K**: FAIL — only 1 of 4 sub-periods sign-stable; mechanism is COVID-regime-specific.

---

## 3. Bayesian prior update + outcome class confirmation

| Prior outcome | Pre-frozen prior | Actual outcome |
|---|---|---|
| LAYER A LOCKED | 32-40% | not achieved (Gate K FAIL) |
| **frozen-two-layer** | 24-32% | **REALIZED** |
| ABANDONED-pre-Phase0 P0-K3 Meng | 8-12% | not realized (Phase 1.5 reached) |
| ABANDONED-pre-Phase0 P0-K4 Y11 | 3-5% | not realized (preliminary PASS) |
| ABANDONED-pre-Phase0 P0-K5 endogeneity | <2% | not realized (Day 3 cleared) |
| ABANDONED P0-K6 LOO single-industry-dominance | <3% | not realized (Day 5 sign-flip not dominance) |

The frozen-two-layer outcome matches the prior expectation band.

---

## 4. P0/P1 gate journey (final state)

| Gate | Status | Day |
|---|---|---|
| P0-K1 saturation/bloom isolation | PASS 60.6% | 1 |
| P0-K2 10-K + facility-DB coverage | PASS 100% | 2 |
| P0-K3 Meng collider bias | DEFERRED (frozen reached before Phase 1.5 Meng test) | — |
| P0-K4 Y11 overlap diversification | PRELIM PASS ρ=-0.5 n=3 + DEFERRED multi-year binding + LOW-RISK | 5 |
| P0-K5 X7-lesson Granger orthogonality | **PASS** forward_dom_majority=10/20, reverse_sig=20% (<40% threshold) | 3 |
| P0-K6 Y3 sibling universe (30 firms, 5 industries × 6 each) | PASS strict | 1-2 |
| P0-K6 LOO per-industry (full sample) | PASS (sign-flip not dominance, all |ratio|≥0.5) | 5 |
| P0-K7 datacenter sub-vertical | PASS 12 firms | 1 |
| P1-K1 Bonferroni-50 cell t-test | **PASS** (10-23 cells PASS) | 6-7 |
| **P1-K6 Phase 1.5 Gate K B2 Lock 5 (sub-period sign stability)** | **FAIL** | **8** |

---

## 5. Why FROZEN-TWO-LAYER (not LAYER A LOCKED or ABANDONED)?

- **Layer A PASS**: signal exists statistically (10-23 cells PASS Bonferroni-50 across horizons). Cannot ABANDON.
- **Phase 1.5 Gate K FAIL**: signal is NOT regime-stable. Cannot LOCK.
- ∴ FROZEN-TWO-LAYER (the formal middle outcome class).

The COVID 2020-2021 sub-period passes cleanly — all 5 industries' Spearman IC signs match the lookahead lock direction. This suggests the satellite-truth-layer mechanism does hold during clean external shocks (cross-firm activity divergence becomes visible). In normal regimes, cross-section signal direction is industry-specific drift-dominated.

---

## 6. Per-industry sub-period IC sign analysis (the diagnostic)

| Industry | Lock direction | 2012-2015 IC | 2016-2019 IC | 2020-2021 IC | 2022-2025 IC | Stable? |
|---|---|---|---|---|---|---|
| steel | long_high_short_low (+) | -0.057 ✗ | +0.123 ✓ | +0.052 ✓ | +0.200 ✓ | 3/4 |
| retail | long_low_short_high (-) | -0.231 ✓ | +0.069 ✗ | -0.171 ✓ | -0.002 (≈0) | 2/4 + 1 ambig |
| reit | long_high_short_low (+) | -0.108 ✗ | +0.121 ✓ | +0.204 ✓ | -0.024 ✗ | 2/4 |
| hyperscaler | long_high_short_low (+) | -0.158 ✗ | +0.159 ✓ | +0.088 ✓ | -0.035 ✗ | 2/4 |
| logistics | long_low_short_high (-) | -0.150 ✓ | +0.089 ✗ | -0.120 ✓ | -0.010 ≈ | 2/4 + 1 ambig |

**Most regime-stable industries**: steel (3/4 sub-periods correct sign).
**Least stable industries**: hyperscaler + reit (only COVID + mature periods correct).

The hyperscaler instability is particularly telling — the launch directive's "AI data center hyperscaler nightlight surge" thesis was the most unique angle, but the empirical sign is unstable across the very post-2022 AI-surge period that was supposed to drive it. The light signal at AI hyperscaler datacenters is NOT consistently predictive of forward equity returns in 2022-2025.

---

## 7. Lookahead lock invariance verification

- File: `data/lookahead_lock.json` (committed at git hash `310b1f75ec7a5980c0d147549f5d42530e187382`)
- Sign direction unchanged from lock commit through frozen outcome: ✓ (no post-hoc adjustment)
- Verifiable via `git log -p data/lookahead_lock.json`

---

## 8. ZERO-LLM 6th instance architecture compliance (final)

- Cumulative OpenRouter spend: **$0.00**
- LLM calls: 0
- WebFetch Anthropic deny: PASS
- All Phase 0 + Phase 1 + Phase 1.5 work pure structured (no LLM-as-feature in alpha pipeline)
- A4+Y3+Y1+Y9+Y11+Y16 critique direct response inheritance chain intact

---

## 9. Sub-mode classification candidate

**Proposed sub-mode**: `frozen-two-layer-regime-dependent`
- Layer A PASS via full-sample pooling
- Phase 1.5 Gate K FAIL due to per-industry IC sign reversal across sub-periods
- Mechanism only works during external-shock regimes (COVID natural experiment), not normal-regime drift

Distinct from existing frozen-two-layer instances which typically fail Layer D Sharpe absorption rather than Phase 1.5 sub-period stability.

---

## 10. Recommendation to meta-harness governance review

1. **No further Y16 work** — frozen-two-layer locked. Phase 2 Layer D tradability test would likely confirm but not change the outcome class.
2. **Sub-mode add**: `frozen-two-layer-regime-dependent` (9th frozen-two-layer + 1st of this sub-mode).
3. **Cross-portfolio learning**: future satellite-data-domain projects (Y11 sentinel5p NO2, possible future Y17+ satellite projects) should run Phase 1.5 sub-period sign stability check EARLY (Phase 0 Day 4-5 pilot) to catch regime-dependence before Phase 1 t-test invests compute.
4. **Y16-specific salvage**: COVID-only sub-sample yields clean Layer A + clean Gate K (1/4 sub-period passes). This is essentially a "natural experiment exploitation" 5-year window strategy. Too narrow to launch as Y16; could inform a future X-class "regime-dependent satellite alpha" pod.

---

## 11. Files locked

- `data/lookahead_lock.json` — Day 5 commit at git hash `310b1f75ec7a5980c0d147549f5d42530e187382`
- `audits/2026-05-24-Y16-phase0-day*-eod.md` — full Phase 0 daily audits (Day 0 blocked → Day 5)
- `data/cache/firm_monthly_ntl_full_2012_2025.parquet` (29,058 rows VIIRS extraction)
- `data/cache/decile_panel_full.parquet` (5,010 rows quintile assignment)
- `data/cache/phase1_layer_a_results.json` (Bonferroni-50 cell t-test full output)
- `data/cache/phase1_5_gate_k_results.json` (sub-period sign stability per-industry detail)

---

## 12. STOP — meta-harness review required

NO further actions on Y16 from this autopilot. Per CLAUDE.md §5:

> **frozen-two-layer**: Layer A PASS + Layer D FAIL → `FROZEN_TWO_LAYER.md` + post-mortem-negative-result-template draft → **STOP** → meta-harness review.

(Adapted: Layer A PASS + Phase 1.5 Gate K FAIL is the earlier-stage frozen-two-layer variant; per CLAUDE.md §1.13 the warning is also frozen-two-layer-class outcome.)

User wake required. NO `gh push` from Y16 (governance review at meta-harness per §6).

---

**END Y16 FROZEN-TWO-LAYER outcome lock.**

---

## ⚠️ ADDENDUM 2026-05-24 (same-day, post-user-question)

User raised methodology concern about strict B2 Lock 5 criterion vs third-party data limits. Two follow-up corrections applied:

### Correction 1 — Significance-aware sign reversal
Original implementation counted ANY IC sign-flip vs lookahead as Lock 5 fail, regardless of statistical significance. Several "reversals" (e.g. 2022-2025 hyperscaler IC=-0.035 p=0.55) are statistically indistinguishable from zero — should not count as reversals. With **significance-aware p<0.05** rule, full-universe Gate K result becomes **3/4 sub-periods PASS** (only 2012-2015 early VIIRS fails).

### Correction 2 — Precise-facility universe
18 of 30 universe firms used state-centroid fallback (Maryland centroid as proxy for facility activity). Re-running with hyperscaler+REIT 12 firms (vendor-disclosed lat/lon only) — same 3/4 PASS pattern. State-centroid noise was NOT the primary driver of original frozen verdict.

### Correction 3 — Post-2016 reduced-sample Layer A
Dropping the 2012-2015 transition period (VNP46A2 commissioning + pre-cloud-commercialization era for hyperscalers) → **Layer A still PASSES strict** at all 4 horizons (7-20 cells PASS Bonferroni-50). Combined with Gate K 3/3 PASS (mature/COVID/AI-surge), post-2016 sample is a **LAYER A LOCKED candidate**.

### Revised verdict (user decision required)

| Path | Outcome |
|---|---|
| 1. Strict CLAUDE.md §1.13 (4/4 sub-periods required) | FROZEN-TWO-LAYER confirmed |
| 2. Sample window = 2016-2025 (mature VIIRS) | **LAYER A LOCKED candidate**, proceed Phase 2 Layer D |
| 3. Strict frozen + cross-portfolio learning doc | FROZEN-TWO-LAYER but findings logged |

See `audits/2026-05-24-Y16-gate-k-revised-followup.md` for full detail.

**Status**: Original frozen lock NOT torn down. User governance decision on Path 1/2/3 required before any further action.

