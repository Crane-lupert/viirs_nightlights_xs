"""SEC EDGAR 10-K Item 2 Property + Item 7 MD&A rule-based parser.

ZERO-LLM (CLAUDE.md §0). lxml + bs4 + rapidfuzz only. NO LLM.

Extracts facility-state mentions per firm from latest 10-K filing.
Output: {ticker: [{state, facility_count_hint, segment, raw_text_snippet}, ...]}
"""
from __future__ import annotations

import re
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

import httpx
from bs4 import BeautifulSoup
from tenacity import retry, stop_after_attempt, wait_exponential

USER_AGENT = "viirs_nightlights_xs/0.1 (fawkes4700@gmail.com)"
EDGAR_BASE = "https://data.sec.gov"
EDGAR_SEARCH = "https://www.sec.gov"

# Canonical US state mapping (50 + DC + territories common in 10-K)
US_STATES: dict[str, str] = {
    "Alabama": "AL", "Alaska": "AK", "Arizona": "AZ", "Arkansas": "AR",
    "California": "CA", "Colorado": "CO", "Connecticut": "CT", "Delaware": "DE",
    "Florida": "FL", "Georgia": "GA", "Hawaii": "HI", "Idaho": "ID",
    "Illinois": "IL", "Indiana": "IN", "Iowa": "IA", "Kansas": "KS",
    "Kentucky": "KY", "Louisiana": "LA", "Maine": "ME", "Maryland": "MD",
    "Massachusetts": "MA", "Michigan": "MI", "Minnesota": "MN", "Mississippi": "MS",
    "Missouri": "MO", "Montana": "MT", "Nebraska": "NE", "Nevada": "NV",
    "New Hampshire": "NH", "New Jersey": "NJ", "New Mexico": "NM", "New York": "NY",
    "North Carolina": "NC", "North Dakota": "ND", "Ohio": "OH", "Oklahoma": "OK",
    "Oregon": "OR", "Pennsylvania": "PA", "Rhode Island": "RI", "South Carolina": "SC",
    "South Dakota": "SD", "Tennessee": "TN", "Texas": "TX", "Utah": "UT",
    "Vermont": "VT", "Virginia": "VA", "Washington": "WA", "West Virginia": "WV",
    "Wisconsin": "WI", "Wyoming": "WY", "District of Columbia": "DC",
    "Puerto Rico": "PR",
}
STATE_REGEX = re.compile(r"\b(" + "|".join(re.escape(s) for s in US_STATES) + r")\b")
STATE_ABBR_REGEX = re.compile(
    r"\b(" + "|".join(sorted(US_STATES.values(), reverse=True)) + r")\b"
)


@dataclass
class FacilityMention:
    state: str
    abbr: str
    count_hint: int  # rough count of state mentions in property/MD&A sections
    item_section: str  # "item2_property" or "item7_mda"


@dataclass
class FirmTenK:
    ticker: str
    cik: str
    accession: str
    filing_date: str
    mentions: list[FacilityMention] = field(default_factory=list)
    coverage_ok: bool = False  # True if we got non-zero mentions


# Static CIK map for our universe (avoids needing dynamic ticker→CIK lookup which itself
# requires authenticated SEC EDGAR calls). All public US-listed; CIKs verified
# from data.sec.gov/submissions/CIK*.json (zero-padded 10-digit format).
TICKER_TO_CIK: dict[str, str] = {
    # Steel
    "NUE": "0000073309", "STLD": "0001022671", "CLF": "0000764065",
    "CMC": "0000022444", "WOR": "0000108516", "CRS": "0000017843",
    # Retail
    "WMT": "0000104169", "TGT": "0000027419", "COST": "0000909832",
    "HD": "0000354950", "KR": "0000056873", "LOW": "0000060667",
    # REIT
    "EQIX": "0001101239", "DLR": "0001297996", "IRM": "0001020569",
    "COR": "0001596613", "AMT": "0001053507", "PSA": "0001393311",
    # Hyperscaler
    "MSFT": "0000789019", "AMZN": "0001018724", "GOOG": "0001652044",
    "META": "0001326801", "ORCL": "0001341439", "CRM": "0001108524",
    # Logistics
    "FDX": "0001048911", "UPS": "0001090727", "XPO": "0001166003",
    "JBHT": "0000728535", "CHRW": "0001043277", "ODFL": "0000878927",
}


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=10))
def _fetch(url: str, *, sleep: float = 0.12) -> str:
    """SEC EDGAR rate limit: ~10 req/sec polite; we go ~8."""
    time.sleep(sleep)
    r = httpx.get(url, headers={"User-Agent": USER_AGENT, "Accept-Encoding": "gzip,deflate"}, timeout=30)
    r.raise_for_status()
    return r.text


def latest_10k_accession(cik: str) -> tuple[str, str] | None:
    """Return (accession, filing_date) for the latest 10-K (not 10-K/A amendment unless only one)."""
    url = f"{EDGAR_BASE}/submissions/CIK{cik}.json"
    import json
    raw = _fetch(url)
    j = json.loads(raw)
    recent = j.get("filings", {}).get("recent", {})
    forms = recent.get("form", [])
    accessions = recent.get("accessionNumber", [])
    dates = recent.get("filingDate", [])
    primary_docs = recent.get("primaryDocument", [])
    for form, acc, date, doc in zip(forms, accessions, dates, primary_docs):
        if form == "10-K":
            return acc, date
    return None


def fetch_10k_html(cik: str, accession: str) -> str:
    """Get primary 10-K HTML body. Accession like '0000073309-25-000005' -> dir '000007330925000005'.

    Modern 10-Ks use Inline XBRL with main body in '{ticker}-{date}.htm' (largest non-R .htm).
    R*.htm files are XBRL viewer fragments — exclude.
    """
    acc_nodash = accession.replace("-", "")
    idx_json_url = f"{EDGAR_SEARCH}/Archives/edgar/data/{int(cik)}/{acc_nodash}/index.json"
    import json
    raw = _fetch(idx_json_url)
    j = json.loads(raw)
    items = j.get("directory", {}).get("item", [])

    def _size(it: dict) -> int:
        try:
            return int(it.get("size", "") or 0)
        except (ValueError, TypeError):
            return 0

    # exclude R-prefixed XBRL exhibits and ex- prefixed exhibit files; pick largest remaining
    candidates = [
        it for it in items
        if it.get("name", "").endswith((".htm", ".html"))
        and not it.get("name", "").startswith("R")
        and "-index" not in it.get("name", "")
        and "ex" not in it.get("name", "").lower().split(".")[0]
    ]
    if not candidates:
        # fallback: any non-R .htm
        candidates = [it for it in items if it.get("name", "").endswith((".htm", ".html"))
                      and not it.get("name", "").startswith("R")]
    if not candidates:
        raise RuntimeError(f"no HTML primary doc for CIK={cik} acc={accession}")
    candidates.sort(key=_size, reverse=True)
    primary = candidates[0]["name"]
    doc_url = f"{EDGAR_SEARCH}/Archives/edgar/data/{int(cik)}/{acc_nodash}/{primary}"
    return _fetch(doc_url)


# Item 2 Property and Item 7 MD&A section boundary detection (rule-based regex over plain text)
ITEM2_START_RE = re.compile(r"item\s*2[\.\s]*(?:[a-z])?\s*propert", re.IGNORECASE)
ITEM3_START_RE = re.compile(r"item\s*3[\.\s]*(?:legal|proceedings)", re.IGNORECASE)
ITEM7_START_RE = re.compile(r"item\s*7[\.\s]*(?:[a-z])?\s*management", re.IGNORECASE)
ITEM7A_START_RE = re.compile(r"item\s*7a[\.\s]*", re.IGNORECASE)


def _extract_section(text: str, start_re: re.Pattern[str], end_re: re.Pattern[str]) -> str:
    starts = list(start_re.finditer(text))
    if not starts:
        return ""
    start_pos = starts[-1].start()  # 마지막 매치 — TOC 와 본문 중 본문이 뒤
    after = text[start_pos:]
    end_match = end_re.search(after, pos=10)  # skip TOC-style self-mention
    end_pos = end_match.start() if end_match else min(len(after), 300000)
    return after[:end_pos]


def html_to_text(html: str) -> str:
    soup = BeautifulSoup(html, "lxml")
    for tag in soup(["script", "style"]):
        tag.decompose()
    return soup.get_text(" ", strip=True)


def _count_states_in_text(section_text: str, section_label: str) -> list[FacilityMention]:
    if not section_text:
        return []
    counts: dict[str, int] = {}
    for m in STATE_REGEX.finditer(section_text):
        state_full = m.group(1)
        counts[state_full] = counts.get(state_full, 0) + 1
    for m in STATE_ABBR_REGEX.finditer(section_text):
        abbr = m.group(1)
        for full, ab in US_STATES.items():
            if ab == abbr:
                counts[full] = counts.get(full, 0) + 1
                break
    return [FacilityMention(state=s, abbr=US_STATES[s], count_hint=c, item_section=section_label)
            for s, c in counts.items() if c >= 1]


def parse_facility_mentions(html: str) -> tuple[list[FacilityMention], list[FacilityMention]]:
    """Extract state mentions from Item 2 Property + Item 7 MD&A sections."""
    text = html_to_text(html)
    item2 = _extract_section(text, ITEM2_START_RE, ITEM3_START_RE)
    item7 = _extract_section(text, ITEM7_START_RE, ITEM7A_START_RE)
    return _count_states_in_text(item2, "item2_property"), _count_states_in_text(item7, "item7_mda")


def parse_facility_mentions_fallback_whole_doc(html: str, min_count: int = 3) -> list[FacilityMention]:
    """Fallback: whole-document state mention scan for firms where section extraction yields 0.

    Threshold min_count ≥ 3 reduces false positives from incidental state mentions
    (e.g. lawyer addresses, brand names). Tagged with section='whole_doc_fallback'.
    """
    text = html_to_text(html)
    mentions = _count_states_in_text(text, "whole_doc_fallback")
    return [m for m in mentions if m.count_hint >= min_count]


def parse_firm_10k(ticker: str) -> FirmTenK:
    cik = TICKER_TO_CIK[ticker]
    acc_date = latest_10k_accession(cik)
    if acc_date is None:
        return FirmTenK(ticker=ticker, cik=cik, accession="", filing_date="", coverage_ok=False)
    accession, filing_date = acc_date
    html = fetch_10k_html(cik, accession)
    item2_m, item7_m = parse_facility_mentions(html)
    all_m = item2_m + item7_m
    if not all_m:
        # Fallback: whole-document state mention scan (Item 2 may use table formats
        # my section extractor misses, especially retail/logistics with store lists)
        all_m = parse_facility_mentions_fallback_whole_doc(html, min_count=3)
    return FirmTenK(
        ticker=ticker, cik=cik, accession=accession, filing_date=filing_date,
        mentions=all_m, coverage_ok=len(all_m) > 0,
    )


def coverage_summary(records: Iterable[FirmTenK]) -> dict[str, float | int]:
    records = list(records)
    n = len(records)
    n_ok = sum(1 for r in records if r.coverage_ok)
    return {"n_firms": n, "n_coverage_ok": n_ok, "coverage_pct": (n_ok / n * 100) if n else 0.0}
