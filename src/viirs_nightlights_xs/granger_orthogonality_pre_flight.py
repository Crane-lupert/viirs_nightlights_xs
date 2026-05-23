"""P0-K5 CRITICAL — X7-lesson direct 4th proactive instance.

CLAUDE.md §1.10: bidirectional Granger at lags 1, 2, 3, 5, 10, 15 between
IBES revenue revisions ↔ VIIRS nightlight signal.

PASS:
  - forward dominant ≥4 of 6 lags AND
  - (forward at least one lag p<0.10 OR reverse never reaches p<0.05 in >40% firms)

FAIL (reverse-causal expansion chain — firm sales → 시설 증설 → 더 밝음):
  - reverse dominant majority of lags AND
  - reverse one lag p<0.05 in >40% firms
  → ABANDONED-pre-Phase0 endogeneity sub-mode 3rd instance (X7 + Y9 + Y16)

Day 2 prep: SEC XBRL quarterly revenue YoY growth as IBES proxy (forward-filled to monthly).
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Iterable

import numpy as np
import pandas as pd
from statsmodels.tools.sm_exceptions import InfeasibleTestError
from statsmodels.tsa.stattools import grangercausalitytests

logger = logging.getLogger(__name__)

LAGS = (1, 2, 3, 5, 10, 15)


@dataclass
class FirmGrangerResult:
    firm: str
    n_obs: int
    # forward: x = IBES_proxy, y = light_z, lag k. Tests "x Granger-causes y"
    forward_f_per_lag: dict[int, float] = field(default_factory=dict)
    forward_p_per_lag: dict[int, float] = field(default_factory=dict)
    # reverse: x = light_z, y = IBES_proxy
    reverse_f_per_lag: dict[int, float] = field(default_factory=dict)
    reverse_p_per_lag: dict[int, float] = field(default_factory=dict)
    error: str | None = None

    def forward_dominant_lag_count(self) -> int:
        """Number of lags where forward F > reverse F."""
        return sum(
            1 for k in LAGS
            if self.forward_f_per_lag.get(k, 0) > self.reverse_f_per_lag.get(k, 0)
        )

    def reverse_significant_at_5pct(self) -> bool:
        """True if at least 1 reverse lag has p < 0.05."""
        return any(p < 0.05 for p in self.reverse_p_per_lag.values() if not np.isnan(p))


@dataclass
class AggregateGrangerResult:
    n_firms_tested: int
    n_firms_error: int
    forward_dominant_majority: int  # firms where forward dominates ≥4/6 lags
    reverse_significant_firms: int  # firms where reverse p<0.05 at least 1 lag
    reverse_significant_pct: float
    forward_one_lag_p_lt_010_pct: float
    pass_gate: bool
    fail_reason: str = ""

    @property
    def status(self) -> str:
        if self.pass_gate:
            return "PASS — Granger forward-dominant + reverse non-significant"
        return f"FAIL — {self.fail_reason}"


def _granger_one_direction(x: pd.Series, y: pd.Series, max_lag: int) -> dict[int, tuple[float, float]]:
    """Run grangercausalitytests for x→y. Returns {lag: (F, p)} subset to our LAGS."""
    df = pd.concat([y.rename("y"), x.rename("x")], axis=1).dropna()
    if len(df) < max_lag + 5 or df["x"].std() == 0 or df["y"].std() == 0:
        return {}
    try:
        results = grangercausalitytests(df[["y", "x"]].values, maxlag=max_lag, verbose=False)
    except (ValueError, np.linalg.LinAlgError, InfeasibleTestError):
        return {}
    out: dict[int, tuple[float, float]] = {}
    for k in LAGS:
        if k > max_lag:
            continue
        if k not in results:
            continue
        test_stats = results[k][0]
        f_test = test_stats.get("ssr_ftest")
        if f_test is None:
            continue
        f_stat, p_val, _, _ = f_test
        out[k] = (float(f_stat), float(p_val))
    return out


def per_firm_granger(
    firm: str, light_z: pd.Series, ibes_proxy: pd.Series, max_lag: int = 15
) -> FirmGrangerResult:
    """Bidirectional Granger for single firm. Both series indexed by Period(M)."""
    common = pd.concat([light_z.rename("light"), ibes_proxy.rename("ibes")], axis=1, join="inner").dropna()
    n = len(common)
    if n < max_lag + 5:
        return FirmGrangerResult(firm=firm, n_obs=n, error=f"insufficient obs ({n} < {max_lag + 5})")

    # forward: IBES_proxy → light (does fundamentals predict light?)
    fwd = _granger_one_direction(common["ibes"], common["light"], max_lag)
    # reverse: light → IBES_proxy (does light predict fundamentals? bad — reverse causality)
    rev = _granger_one_direction(common["light"], common["ibes"], max_lag)

    return FirmGrangerResult(
        firm=firm, n_obs=n,
        forward_f_per_lag={k: f for k, (f, _) in fwd.items()},
        forward_p_per_lag={k: p for k, (_, p) in fwd.items()},
        reverse_f_per_lag={k: f for k, (f, _) in rev.items()},
        reverse_p_per_lag={k: p for k, (_, p) in rev.items()},
    )


def aggregate_judgment(
    per_firm_results: list[FirmGrangerResult],
    forward_dominant_min_lags: int = 4,
    reverse_sig_firm_pct_threshold: float = 40.0,
) -> AggregateGrangerResult:
    valid = [r for r in per_firm_results if r.error is None and r.forward_f_per_lag]
    n_tested = len(valid)
    n_error = len(per_firm_results) - n_tested
    if n_tested == 0:
        return AggregateGrangerResult(
            n_firms_tested=0, n_firms_error=n_error, forward_dominant_majority=0,
            reverse_significant_firms=0, reverse_significant_pct=0.0,
            forward_one_lag_p_lt_010_pct=0.0,
            pass_gate=False, fail_reason="no firms with valid Granger test results",
        )
    forward_dom = sum(1 for r in valid if r.forward_dominant_lag_count() >= forward_dominant_min_lags)
    rev_sig = sum(1 for r in valid if r.reverse_significant_at_5pct())
    rev_sig_pct = 100.0 * rev_sig / n_tested
    fwd_p010 = sum(1 for r in valid if any(p < 0.10 for p in r.forward_p_per_lag.values() if not np.isnan(p)))
    fwd_p010_pct = 100.0 * fwd_p010 / n_tested

    # CLAUDE.md §1.10: PASS only if forward dominant majority lags AND
    # reverse never reaches p<0.05 in >40% firms.
    # Reverse-significant-in->40%-firms is the X7-lesson reverse-causal expansion
    # chain signature; this is the hard ABANDON trigger regardless of forward strength.
    forward_dom_majority = forward_dom >= (n_tested * 0.5)
    reverse_non_sig_minority = rev_sig_pct <= reverse_sig_firm_pct_threshold

    pass_gate = forward_dom_majority and reverse_non_sig_minority
    reason_parts: list[str] = []
    if not forward_dom_majority:
        reason_parts.append(f"forward not dominant majority ({forward_dom}/{n_tested})")
    if not reverse_non_sig_minority:
        reason_parts.append(
            f"reverse significant in {rev_sig_pct:.1f}% firms (>{reverse_sig_firm_pct_threshold:.0f}% threshold — X7-lesson reverse-causal signature)"
        )
    return AggregateGrangerResult(
        n_firms_tested=n_tested, n_firms_error=n_error,
        forward_dominant_majority=forward_dom,
        reverse_significant_firms=rev_sig,
        reverse_significant_pct=rev_sig_pct,
        forward_one_lag_p_lt_010_pct=fwd_p010_pct,
        pass_gate=pass_gate, fail_reason="; ".join(reason_parts),
    )


def run_universe_granger(
    light_panel: pd.DataFrame,  # cols: firm, month, firm_log_ntl_z_mean
    ibes_proxy_panel: pd.DataFrame,  # cols: firm, month, revenue_yoy_growth
    max_lag: int = 15,
) -> tuple[list[FirmGrangerResult], AggregateGrangerResult]:
    """Run bidirectional Granger per firm, then aggregate."""
    results: list[FirmGrangerResult] = []
    firms_with_both = sorted(set(light_panel["firm"]) & set(ibes_proxy_panel["firm"]))
    logger.info("running Granger for %d firms (light × IBES proxy intersect)", len(firms_with_both))

    for firm in firms_with_both:
        # dedup by (firm, month) — XBRL amendments + light panel re-extractions may dup
        lp = light_panel[light_panel["firm"] == firm].drop_duplicates(subset="month", keep="last")
        ip = ibes_proxy_panel[ibes_proxy_panel["firm"] == firm].drop_duplicates(subset="month", keep="last")
        light_s = lp.set_index("month")["firm_log_ntl_z_mean"].sort_index()
        ibes_s = ip.set_index("month")["revenue_yoy_growth"].sort_index()
        # forward-fill IBES quarterly → monthly within the light_s month range
        full_idx = light_s.index.union(ibes_s.index).sort_values()
        ibes_filled = ibes_s.reindex(full_idx).ffill()
        r = per_firm_granger(firm, light_s, ibes_filled, max_lag=max_lag)
        results.append(r)
        if r.error:
            logger.info("  %s: ERROR %s", firm, r.error)
        else:
            fwd_dom = r.forward_dominant_lag_count()
            rev_sig = r.reverse_significant_at_5pct()
            logger.info("  %s: n=%d forward_dom=%d/6 reverse_sig5%%=%s",
                        firm, r.n_obs, fwd_dom, rev_sig)

    agg = aggregate_judgment(results)
    return results, agg
