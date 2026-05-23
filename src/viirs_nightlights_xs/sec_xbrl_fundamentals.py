"""SEC EDGAR XBRL companyconcept API — quarterly Revenue + Net Income time series.

ZERO-LLM. Used as IBES-revenue-revisions PROXY for X7-lesson Granger Day 3 pre-flight
(Y16 P0-K5 CRITICAL by design 4th proactive instance).

API: https://data.sec.gov/api/xbrl/companyconcept/CIK{cik}/us-gaap/{concept}.json
Public, no key, deep history (often back to first XBRL filing ~2009-2010).
"""
from __future__ import annotations

import json
import logging
import time
from pathlib import Path

import httpx
import pandas as pd
from tenacity import retry, stop_after_attempt, wait_exponential

logger = logging.getLogger(__name__)

USER_AGENT = "viirs_nightlights_xs/0.1 (fawkes4700@gmail.com)"
XBRL_BASE = "https://data.sec.gov/api/xbrl/companyconcept"
# Candidate revenue concepts (firms use different ones depending on industry)
REVENUE_CONCEPTS = (
    "Revenues",
    "RevenueFromContractWithCustomerExcludingAssessedTax",
    "SalesRevenueNet",
    "SalesRevenueGoodsNet",
)


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=10))
def _fetch(url: str, sleep: float = 0.15) -> str | None:
    time.sleep(sleep)
    r = httpx.get(url, headers={"User-Agent": USER_AGENT}, timeout=30)
    if r.status_code == 404:
        return None
    r.raise_for_status()
    return r.text


def fetch_concept(cik: str, concept: str) -> pd.DataFrame | None:
    """Fetch all reported facts for one concept. Returns DataFrame or None if concept not used."""
    url = f"{XBRL_BASE}/CIK{cik}/us-gaap/{concept}.json"
    raw = _fetch(url)
    if raw is None:
        return None
    j = json.loads(raw)
    units = j.get("units", {})
    usd = units.get("USD", [])
    if not usd:
        return None
    df = pd.DataFrame(usd)
    # filter to quarterly (period length ~90 days) or annual (~365 days)
    df["start"] = pd.to_datetime(df["start"])
    df["end"] = pd.to_datetime(df["end"])
    df["period_days"] = (df["end"] - df["start"]).dt.days
    return df


def quarterly_revenue(cik: str) -> pd.DataFrame:
    """Return quarterly revenue (~85-95 day period) DataFrame: end_date, value, fp, fy.

    Tries multiple GAAP concept names in order until one returns data.
    """
    for concept in REVENUE_CONCEPTS:
        df = fetch_concept(cik, concept)
        if df is None or df.empty:
            continue
        quarterly = df[(df["period_days"] >= 80) & (df["period_days"] <= 100)]
        if quarterly.empty:
            continue
        return quarterly[["end", "val", "fp", "fy", "accn", "filed"]].rename(
            columns={"val": "revenue_usd"}
        )
    return pd.DataFrame(columns=["end", "revenue_usd", "fp", "fy", "accn", "filed"])


def annual_revenue(cik: str) -> pd.DataFrame:
    """Return annual revenue (~360-370 day period)."""
    for concept in REVENUE_CONCEPTS:
        df = fetch_concept(cik, concept)
        if df is None or df.empty:
            continue
        annual = df[(df["period_days"] >= 360) & (df["period_days"] <= 370)]
        if annual.empty:
            continue
        return annual[["end", "val", "fp", "fy", "accn", "filed"]].rename(
            columns={"val": "revenue_usd"}
        )
    return pd.DataFrame(columns=["end", "revenue_usd", "fp", "fy", "accn", "filed"])


def fundamentals_revision_proxy(
    cik: str, ticker: str
) -> pd.DataFrame:
    """Monthly fundamentals revision proxy series:
       - quarterly_revenue YoY growth (4-quarter lag log diff)
       - filing-date-stamped (info arrival timestamp, not period-end)
       Resampled to monthly via forward-fill from filing date.

    Returns columns: firm, month, revenue_yoy_growth, filed_date.
    """
    qr = quarterly_revenue(cik)
    if qr.empty:
        return pd.DataFrame(columns=["firm", "month", "revenue_yoy_growth", "filed_date"])
    qr = qr.sort_values("end").drop_duplicates(subset="end", keep="last")
    qr["filed"] = pd.to_datetime(qr["filed"])
    # year-over-year growth: this Q's revenue / same-Q-prior-year - 1
    qr["revenue_lag4"] = qr["revenue_usd"].shift(4)
    qr["revenue_yoy_growth"] = (qr["revenue_usd"] / qr["revenue_lag4"]) - 1
    qr = qr.dropna(subset=["revenue_yoy_growth"])
    # Each filing's information becomes available at filed date — month-ify on filed
    qr["month"] = qr["filed"].dt.to_period("M")
    out = qr[["month", "revenue_yoy_growth", "filed"]].copy()
    out["firm"] = ticker
    out = out.rename(columns={"filed": "filed_date"})
    return out[["firm", "month", "revenue_yoy_growth", "filed_date"]]


def build_universe_fundamentals(
    ticker_to_cik: dict[str, str], cache_path: Path
) -> pd.DataFrame:
    """Fetch fundamentals revision proxy for all firms in universe. Caches result."""
    if cache_path.exists():
        return pd.read_parquet(cache_path)
    rows: list[pd.DataFrame] = []
    for ticker, cik in ticker_to_cik.items():
        try:
            df = fundamentals_revision_proxy(cik, ticker)
            if not df.empty:
                rows.append(df)
                logger.info("XBRL %s: %d quarterly obs (firm fundamentals proxy)", ticker, len(df))
            else:
                logger.warning("XBRL %s: no quarterly revenue found", ticker)
        except Exception as e:
            logger.warning("XBRL %s error: %s", ticker, str(e)[:120])
    if not rows:
        return pd.DataFrame()
    out = pd.concat(rows, ignore_index=True)
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    out.to_parquet(cache_path, compression="snappy")
    logger.info("universe fundamentals proxy cached: %d rows -> %s", len(out), cache_path)
    return out
