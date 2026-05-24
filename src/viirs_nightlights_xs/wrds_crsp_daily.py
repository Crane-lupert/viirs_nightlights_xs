"""WRDS CRSP daily returns loader via DuckDB (read-only csv.gz query).

Sources WRDS courier dump:
  - crsp_a_stock.dsenames (PERMNO ↔ ticker mapping, ~2.6 MB)
  - crsp_a_stock.dsf (daily stock returns, 2 GB compressed)

Pattern lineage: passive_active_flow_disagreement_llm/wrds_courier_adapter.py
"""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Final

import duckdb
import pandas as pd

logger = logging.getLogger(__name__)

WRDS_DUMP: Final[Path] = Path("e:/wrds-data-courier/output/dump")
DSENAMES = WRDS_DUMP / "crsp_a_stock.dsenames.csv.gz"
DSF = WRDS_DUMP / "crsp_a_stock.dsf.csv.gz"

# Canonical ticker -> PERMNO map for Y16 universe (verified against DSENAMES, active 2024)
TICKER_TO_PERMNO: Final[dict[str, int]] = {
    # Steel
    "NUE": 34817, "STLD": 84262, "CLF": 27422, "CMC": 30680, "WOR": 83601, "CRS": 20618,
    # Retail
    "WMT": 55976, "TGT": 49154, "COST": 87055, "HD": 66181, "KR": 16678, "LOW": 61399,
    # REIT
    "EQIX": 89617, "DLR": 90373, "IRM": 83143, "COR": 81540, "AMT": 86111, "PSA": 64653,
    # Hyperscaler
    "MSFT": 10107, "AMZN": 84788, "GOOG": 14542, "META": 13407, "ORCL": 10104, "CRM": 90215,
    # Logistics
    "FDX": 60628, "UPS": 87447, "XPO": 90175, "JBHT": 42877, "CHRW": 85459, "ODFL": 77037,
}


def verify_ticker_permnos(start_date: str = "2016-01-01") -> pd.DataFrame:
    """Confirm each universe ticker has valid PERMNO active post-cutoff."""
    con = duckdb.connect()
    universe_str = ",".join(repr(t) for t in TICKER_TO_PERMNO)
    qry = f"""
    SELECT ticker, permno, namedt, nameendt, comnam
    FROM read_csv_auto('{DSENAMES.as_posix()}')
    WHERE ticker IN ({universe_str})
      AND nameendt >= DATE '{start_date}'
    ORDER BY ticker, namedt DESC
    """
    return con.execute(qry).fetchdf()


def load_daily_returns(
    start_date: str = "2016-01-01",
    end_date: str = "2025-12-31",
    cache_dir: Path = Path("data/cache"),
) -> pd.DataFrame:
    """Load CRSP daily returns for Y16 universe via DuckDB filter.

    Returns wide-panel: index=date, columns=ticker, values=ret (decimal).
    Cached as parquet.
    """
    cache = cache_dir / f"crsp_daily_returns_{start_date}_{end_date}.parquet"
    if cache.exists():
        return pd.read_parquet(cache)

    permno_list = list(TICKER_TO_PERMNO.values())
    permno_str = ",".join(str(p) for p in permno_list)
    con = duckdb.connect()
    logger.info("loading CRSP daily returns 2016-2025 for %d permnos (DuckDB filter on 2GB dsf)...",
                len(permno_list))
    qry = f"""
    SELECT permno, date, ret
    FROM read_csv_auto('{DSF.as_posix()}')
    WHERE permno IN ({permno_str})
      AND date >= DATE '{start_date}'
      AND date <= DATE '{end_date}'
      AND ret IS NOT NULL
    ORDER BY permno, date
    """
    df = con.execute(qry).fetchdf()
    logger.info("loaded %d permno-date rows", len(df))

    # map permno -> ticker
    permno_to_ticker = {v: k for k, v in TICKER_TO_PERMNO.items()}
    df["ticker"] = df["permno"].map(permno_to_ticker)
    df["date"] = pd.to_datetime(df["date"])

    # pivot to wide panel
    wide = df.pivot_table(index="date", columns="ticker", values="ret").sort_index()
    cache.parent.mkdir(parents=True, exist_ok=True)
    wide.to_parquet(cache, compression="snappy")
    logger.info("wide panel: %d trading days × %d firms -> %s", len(wide), wide.shape[1], cache)
    return wide


def build_true_forward_returns(
    daily_returns: pd.DataFrame,
    horizons_trading_days: tuple[int, ...] = (5, 10, 20, 30),
) -> pd.DataFrame:
    """True T+N trading-day cumulative forward returns per firm.

    Returns long DataFrame: ticker, date (signal-receipt date), forward_ret_h{N} for each N.
    """
    long = daily_returns.stack().reset_index()
    long.columns = ["date", "ticker", "ret"]
    out = long.copy()
    for h in horizons_trading_days:
        # cumulative log-return over next h trading days
        log_ret = (1 + daily_returns).apply(lambda c: c.shift(-1).rolling(h).apply(lambda s: s.prod() - 1, raw=False))
        # simpler: (1+r).rolling.prod() - 1 over shift(-1) to shift(-h)
        cum = (1 + daily_returns.fillna(0)).rolling(h).apply(lambda s: s.prod(), raw=True)
        # for forward: cumulative product from t+1 to t+h
        # shift the cum forward by h (so date t value = product over t+1..t+h)
        fwd = cum.shift(-h)
        fwd_long = fwd.stack().reset_index()
        fwd_long.columns = ["date", "ticker", f"forward_ret_h{h}"]
        # convert from cum product to return
        fwd_long[f"forward_ret_h{h}"] = fwd_long[f"forward_ret_h{h}"] - 1
        out = out.merge(fwd_long, on=["date", "ticker"], how="left")
    return out.drop(columns=["ret"])
