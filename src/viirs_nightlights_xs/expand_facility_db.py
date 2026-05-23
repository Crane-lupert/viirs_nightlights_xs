"""Expand facility DB with 10-K top-state centroid for firms missing precise lat/lon.

For each universe firm not already in the hyperscaler/REIT facility DB, look up its
SEC 10-K state mentions, pick the top-N states by count_hint, attach state centroid
as facility lat/lon. Tagged source='10k_state_centroid_fallback' confidence=0.4.
"""
from __future__ import annotations

import json
import logging
from pathlib import Path

import pandas as pd

from .state_centroids import get_centroid

logger = logging.getLogger(__name__)


def expand_with_state_centroids(
    facility_db: pd.DataFrame,
    sec_10k_cache_path: Path = Path("data/cache/sec_10k_records.parquet"),
    universe_tickers: list[str] | None = None,
    top_n_states_per_firm: int = 5,
) -> pd.DataFrame:
    """For firms NOT already in facility_db, add up to top-N state centroids from 10-K."""
    if not sec_10k_cache_path.exists():
        logger.warning("no SEC 10-K cache at %s; cannot expand", sec_10k_cache_path)
        return facility_db
    sec_df = pd.read_parquet(sec_10k_cache_path)
    already_covered = set(facility_db["firm"].unique()) if not facility_db.empty else set()
    universe = set(universe_tickers or [])

    new_rows: list[dict] = []
    for _, row in sec_df.iterrows():
        ticker = row["ticker"]
        if ticker in already_covered:
            continue
        if universe and ticker not in universe:
            continue
        if not row.get("mentions_json"):
            continue
        mentions = json.loads(row["mentions_json"])
        if not mentions:
            continue
        top = sorted(mentions, key=lambda m: -m.get("count_hint", 0))[:top_n_states_per_firm]
        for i, m in enumerate(top):
            abbr = m["abbr"]
            centroid = get_centroid(abbr)
            if centroid is None:
                continue
            lat, lon = centroid
            new_rows.append({
                "firm": ticker,
                "source": "10k_state_centroid_fallback",
                "facility_name": f"{ticker}_top_state_{abbr}",
                "city": "(state centroid)",
                "state": abbr,
                "lat": lat, "lon": lon,
                "facility_type": "state_centroid_proxy",
                "confidence": 0.4,
            })

    if not new_rows:
        return facility_db
    expanded = pd.concat([facility_db, pd.DataFrame(new_rows)], ignore_index=True)
    logger.info("expanded facility DB: +%d state-centroid records; total rows=%d firms=%d",
                len(new_rows), len(expanded), expanded["firm"].nunique())
    return expanded
