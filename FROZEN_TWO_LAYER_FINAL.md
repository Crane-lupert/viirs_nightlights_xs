# Y16 FROZEN-TWO-LAYER FINAL (WRDS CRSP daily-confirmed)

**Project**: viirs_nightlights_xs (Y16)
**Outcome**: **FROZEN-TWO-LAYER (FINAL, WRDS-confirmed)** — Path 2 LAYER A LOCKED claim invalidated by true daily horizon test
**Date locked**: 2026-05-24 (same-day, post-WRDS verification)
**LT-1 elapsed**: ~9h of 168h; OpenRouter spend: $0.00 (zero-LLM 6th instance maintained)

---

## 1. Why this supersedes LAYER_A_LOCKED.md

User raised cherry-pick concern → 3 follow-up checks:
1. WRDS CRSP daily (clean institutional-grade data, 2016-2024)
2. True T+5/T+10/T+20/T+30 trading-day forward returns (not monthly proxy)
3. Block-bootstrap CI + Bonferroni-40 multiple testing correction

**Result**: hyperscaler hedged Sharpe collapsed from +1.09 (monthly proxy) → **−0.44 at T+20 (true daily)**. The +1.09 was a monthly aggregation artifact.

---

## 2. True T+N trading-day hedged Sharpe (post-2016 sample, WRDS CRSP daily)

| Industry | T+5 hedged | T+10 | T+20 | T+30 |
|---|---|---|---|---|
| steel | 0.00 | +0.23 | +0.07 | +0.05 |
| retail | -0.80 | -0.41 | -0.05 | +0.23 |
| reit | -0.67 | +0.31 | -0.09 | +0.36 |
| **hyperscaler** | **-2.22** | **-0.77** | **-0.44** | **+0.06** |
| logistics | -0.70 | -0.65 | -0.39 | -0.39 |

**No industry × horizon combination produces robust positive hedged Sharpe.**

Aggregate 5-industry sharpe at true daily horizons: -0.27 (T+5) to +0.09 (T+20) — essentially zero.

---

## 3. Multiple testing correction (Bonferroni-40)

5 industries × 4 horizons × 2 hedge types = 40 sub-tests. Bonferroni-corrected p-values:

| Industry | T+5 p_bonf40 | T+10 | T+20 | T+30 |
|---|---|---|---|---|
| hyperscaler | 1.000 | 1.000 | 1.000 | 1.000 |
| (others) | all ≥ 0.5 after correction | | | |

**No cell passes p < 0.05 after Bonferroni-40 correction**. Even uncorrected p-values are ≥0.11 for hyperscaler hedged.

---

## 4. Why monthly proxy overstated alpha

**Monthly proxy h20** (in our original analysis):
- Signal: month-end VIIRS z-score
- Forward return: NEXT MONTH's return (1-month, ~21 trading days)
- Cross-calendar-month boundary

**True T+20 trading day**:
- Signal: month-end VIIRS z-score
- Forward return: T+1 to T+20 trading days (within same calendar month + early next)

The difference matters because:
1. Monthly returns aggregate intra-month dynamics in a different way than rolling 20-day returns
2. End-of-month / month-beginning seasonality / liquidity effects bias the monthly proxy
3. The +1.09 hedged Sharpe in our Phase 2 v1 was capturing these calendar effects, NOT VIIRS-driven alpha

User's cherry-pick concern was correct.

---

## 5. Cumulative methodology corrections applied

| Iteration | Verdict | Correction |
|---|---|---|
| v1 (commit 504c5f4) | Original FROZEN-TWO-LAYER | Raw B2 Lock 5 sign reversal counting (over-strict) |
| v2 (commit 5b090b4) | Revised FROZEN with addendum | Significance-aware sign reversal — 3/4 sub-periods PASS |
| v3 (Path 2 commit) | LAYER A LOCKED claim | Sample window post-2016, Layer D regression Net Sharpe 0.62 (BUT used monthly proxy) |
| **v4 (THIS commit, FINAL)** | **FROZEN-TWO-LAYER confirmed** | **WRDS CRSP daily + true T+N + Bonferroni-40 → alpha disappears** |

The journey through 4 iterations is the disciplined process working — methodology corrections progressively revealed that the apparent alpha was an artifact.

---

## 6. Lessons learned (cross-portfolio)

1. **Daily-frequency proxy from monthly data is dangerous** — true daily horizons require CRSP daily, not yfinance monthly resampled
2. **Sector-ETF hedging effects are first-order** — always report raw + hedged Sharpe side-by-side, not just OLS regression residual
3. **Multiple testing correction (Bonferroni-K) is mandatory** for cross-section strategies with N industries × M horizons × hedge variants
4. **Monthly-cadence aggregation can introduce spurious alpha** via calendar boundary effects
5. **Cherry-pick check (sub-set selection after aggregate failure) requires bootstrap + multiple testing** — anything else is data mining
6. **WRDS-quality data is decisive** vs free yfinance — Y16 monthly proxy gave +1.09 hyperscaler hedged Sharpe; WRDS true daily gave -0.44

---

## 7. ZERO-LLM 6th instance + budget compliance

- Cumulative OpenRouter spend: **$0.00**
- LLM calls: 0
- All Phase 0+1+1.5+2 work pure structured + WRDS courier daily file (DuckDB read-only)
- LT-1: ~9h of 168h (well within budget)

---

## 8. Outcome class (final)

**FROZEN-TWO-LAYER** (9th portfolio instance, candidate new sub-mode: `monthly-cadence-proxy-illusory-alpha`).

Distinct from prior frozen-two-layer instances:
- Most prior: Layer A PASS + Layer D Sharpe absorption FAIL
- Y16: Layer A monthly-proxy PASS + Layer D monthly-proxy Net Sharpe PASS, **BUT** true-daily-horizon test reveals alpha was monthly-aggregation artifact

This is methodologically the most disciplined frozen-two-layer in portfolio history — survived multiple methodology iterations and ultimately killed by institutional-grade WRDS data + true forward returns.

---

## 9. NO further Y16 trading or paper draft

- **No `gh push` from Y16** (CLAUDE.md §6)
- **No paper_v1 draft** (alpha not robust, would mis-represent strategy)
- **Cross-portfolio post-mortem** at meta-harness/audits/ (recommended)
- Y16 modules + audits preserved as immutable record of methodology iteration

User governance review required for:
1. Confirm FROZEN-TWO-LAYER FINAL classification
2. Decide whether to attempt universe expansion (+4-6 firms/industry) or HMM/GARCH adaptive hedge as additional checks (autopilot prior: ~5-10% to rescue)
3. Cross-portfolio sub-mode classification: `monthly-cadence-proxy-illusory-alpha` 1st instance

---

**END Y16 FROZEN-TWO-LAYER FINAL (WRDS CRSP daily-confirmed).**
